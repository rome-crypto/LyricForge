"""Local, cached reference inspection. All outputs contain private source derivatives."""

import argparse
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageOps
from scenedetect import ContentDetector, detect


RATE = 4000


def decode(executable, path, *options):
    return subprocess.check_output(
        [executable, "-v", "error", "-i", str(path), *options, "-"]
    )


def audio(executable, path):
    raw = decode(executable, path, "-vn", "-ac", "1", "-ar", str(RATE), "-f", "f32le")
    return np.frombuffer(raw, dtype="<f4").astype(float)


def align(track, excerpt):
    """Find an exact recording excerpt via normalized waveform cross-correlation."""
    length = len(excerpt)
    if not length or length > len(track):
        return None
    excerpt = excerpt - excerpt.mean()
    if not np.any(excerpt):
        return None
    size = 1 << (len(track) + length - 2).bit_length()
    scores = np.fft.irfft(np.fft.rfft(track, size) * np.fft.rfft(excerpt, size).conj())
    sums = np.r_[0, np.cumsum(track)]
    squares = np.r_[0, np.cumsum(track**2)]
    energy = squares[length:] - squares[:-length] - (sums[length:] - sums[:-length])**2 / length
    scores = scores[: len(energy)] / np.sqrt(np.maximum(energy, 1e-12) * np.dot(excerpt, excerpt))
    best = int(np.argmax(np.abs(scores)))
    return {"at": round(best / RATE, 4), "correlation": round(float(scores[best]), 4)}


def accents(samples):
    step = RATE // 50
    levels = np.sqrt(np.mean(samples[: len(samples) // step * step].reshape(-1, step)**2, axis=1))
    novelty = np.maximum(0, np.diff(levels, prepend=0))
    threshold = np.quantile(novelty, 0.93)
    peaks = []
    for i in range(2, len(novelty) - 2):
        if novelty[i] > threshold and novelty[i] == max(novelty[i-2:i+3]):
            peaks.append(round(i * step / RATE, 2))
    return peaks


def contact_sheet(items, output, cell=(240, 180), columns=5):
    rows = (len(items) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * cell[0], rows * (cell[1] + 20)), "#242427")
    labels = ImageDraw.Draw(sheet)
    for index, (label, frame) in enumerate(items):
        x = index % columns * cell[0]
        y = index // columns * (cell[1] + 20)
        frame = ImageOps.contain(frame, cell)
        sheet.paste(frame, (x + (cell[0] - frame.width) // 2, y))
        labels.text((x + 5, y + cell[1] + 2), label, fill="white")
    sheet.save(output)


def frames(executable, path, width, height, fps):
    raw = decode(executable, path, "-an", "-vf", f"fps={fps},scale={width}:{height}",
                 "-pix_fmt", "rgb24", "-f", "rawvideo")
    return np.frombuffer(raw, dtype=np.uint8).reshape(-1, height, width, 3)


def inspect(args, path, track):
    metadata = json.loads(subprocess.check_output(
        [args.ffprobe, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)]
    ))
    video = next(stream for stream in metadata["streams"] if stream["codec_type"] == "video")
    width = 240
    height = round(video["height"] / video["width"] * width)
    samples = frames(args.ffmpeg, path, width, height, 4)
    contact_sheet([(f"{i / 4:05.2f}s", Image.fromarray(frame)) for i, frame in enumerate(samples) if i % 4 == 0],
                  args.cache / f"{path.stem}.jpg")
    hsv = np.stack([cv2.cvtColor(frame, cv2.COLOR_RGB2HSV) for frame in samples])
    gray = [cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY) for frame in samples]
    flows = []
    for before, after in zip(gray, gray[1:]):
        flow = cv2.calcOpticalFlowFarneback(before, after, None, 0.5, 3, 15, 3, 5, 1.2, 0)
        flows.append(float(np.quantile(np.linalg.norm(flow, axis=2), 0.75)))
    centers = np.linspace(0, len(samples) - 1, min(24, len(samples)), dtype=int)
    pixels = samples[centers, ::6, ::6].reshape(-1, 3).astype(np.float32)
    cv2.setRNGSeed(7)
    _, assignments, colors = cv2.kmeans(
        pixels, 5, None, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5),
        3, cv2.KMEANS_PP_CENTERS
    )
    palette = [
        {"rgb": colors[i].round().astype(int).tolist(),
         "fraction": round(float(np.mean(assignments == i)), 3)}
        for i in range(len(colors))
    ]
    content = detect(str(path), ContentDetector(threshold=27, min_scene_len=12), start_in_scene=True)
    cuts = [round(start.seconds, 3) for start, _ in content][1:]
    soundtrack = audio(args.ffmpeg, path)
    marks = accents(soundtrack)
    return {
        "width": video["width"], "height": video["height"], "fps": video["avg_frame_rate"],
        "duration": float(metadata["format"]["duration"]),
        "cuts": cuts, "audio_transients": marks,
        "cut_to_nearest_transient_s": [round(min(abs(cut - mark) for mark in marks), 3) for cut in cuts] if marks else [],
        "palette": sorted(palette, key=lambda entry: -entry["fraction"]),
        "median_saturation": float(np.median(hsv[..., 1])),
        "median_value": float(np.median(hsv[..., 2])),
        "motion_p75_median_px_per_quarter_second": round(float(np.median(flows)), 3),
        "track_match_head": align(track, soundtrack[: RATE * 6]),
        "track_match_tail": align(track, soundtrack[-RATE * 6:]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("materials", type=Path)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--ffprobe", default="ffprobe")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    paths = sorted(
        path for directory in ("references", "assets/videos")
        for path in (args.materials / directory).glob("*")
        if path.is_file() and path.suffix.lower() in {".mp4", ".mov", ".webm"}
    )
    photo_paths = sorted(args.materials.glob("assets/photos/*.png"))
    source = args.materials / "audio/track.mp3"
    code = Path(__file__).stat().st_mtime_ns
    key = {str(path): [path.stat().st_size, path.stat().st_mtime_ns]
           for path in [source, *paths, *photo_paths]}
    report_file = args.cache / "measurements.json"
    if report_file.exists():
        cached = json.loads(report_file.read_text())
        if cached["sources"] == key and cached["script"] == code:
            return
    track = audio(args.ffmpeg, source)
    results = {path.stem: inspect(args, path, track) for path in paths}
    photos = []
    for path in photo_paths:
        with Image.open(path) as image:
            photos.append((path.stem, ImageOps.contain(image.convert("RGB"), (156, 140))))
    if photos:
        contact_sheet(photos, args.cache / "photos.jpg", (156, 140), 6)
    report_file.write_text(json.dumps({"sources": key, "script": code, "results": results}, indent=2))


if __name__ == "__main__":
    main()
