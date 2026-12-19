"""Render a local LyricForge visual-proof recipe with FFmpeg and libass."""

import argparse
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path


FPS = 30
STYLES = {
    "full": {"size": 72, "y": 1455, "spacing": 1.5, "outline": 2, "bold": -1, "fade": 55},
    "shadow": {"size": 61, "y": 1370, "spacing": 0.6, "outline": 1, "bold": 0, "fade": 115},
    "finder": {"size": 62, "y": 1430, "spacing": 1.2, "outline": 0, "bold": -1, "fade": 65},
    "impact": {"size": 100, "y": 1040, "spacing": 0.2, "outline": 2, "bold": 0, "fade": 55},
}
TRANSITIONS = {
    "smear": "hblur", "shutter": "fadeblack", "whip_left": "smoothleft",
    "whip_right": "smoothright", "breakup": "dissolve",
    "snap_zoom": "zoomin", "rgb_slice": "hlslice", "squeeze": "squeezeh",
}
TEXT_ANIMATIONS = ("settle", "pop", "slide", "glitch")


def material(root, name, category):
    base = (root / category).resolve(strict=True)
    if not base.is_relative_to(root) or Path(name).is_absolute():
        raise ValueError(f"Expected a relative path under {category}: {name}")
    path = (root / name).resolve(strict=True)
    if not path.is_file() or not path.is_relative_to(base):
        raise ValueError(f"Expected a file under {category}: {name}")
    return path


def number(value, lower, upper):
    if type(value) not in (int, float) or not math.isfinite(value) or not lower <= value <= upper:
        raise ValueError(f"Expected a number in [{lower}, {upper}], got {value!r}")
    return value


def integer(value, lower, upper):
    if type(value) is not int:
        raise ValueError(f"Expected an integer, got {value!r}")
    return number(value, lower, upper)


def timestamp(frame):
    centiseconds = frame * 100 // FPS
    seconds, fraction = divmod(centiseconds, 100)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02d}:{seconds:02d}.{fraction:02d}"


def impact_layers(y, emphasis, animation):
    if not emphasis:
        if animation == "pop":
            return [(2, rf"\an5\pos(520,{y})\fad(26,52)\fscx74\fscy126\blur1.6"
                        r"\t(0,65,0.65,\fscx109\fscy110\blur0)"
                        r"\t(65,145,0.7,\fscx100\fscy100)")]
        if animation == "slide":
            return [(2, rf"\an5\move(479,{y},520,{y},0,105)\fad(30,52)\blur2.6"
                        r"\t(0,95,0.6,\blur0)")]
        if animation == "glitch":
            return [
                (1, rf"\an5\move(531,{y + 3},521,{y},0,105)\bord0\blur0.6"
                    r"\1c&H5456FF&\alpha&H80&\t(20,105,\alpha&HFF&)"),
                (2, rf"\an5\move(509,{y - 2},520,{y},0,90)\fad(25,60)\fscx112"
                    r"\t(0,85,0.5,\fscx100)"),
            ]
        return [(2, rf"\an5\move(520,{y + 13},520,{y},0,130)\fad(48,55)"
                    r"\fscx94\fscy107\blur2.4\t(0,125,0.65,\blur0.25\fscx100\fscy100)")]
    return [
        (0, rf"\an5\pos(520,{y + 90})\frx180\fs142\fscy52\blur2\bord0"
            r"\1c&H4B4BFF&\alpha&HFF&\t(65,195,\alpha&HC4&)\fad(0,110)"),
        (1, rf"\an5\pos(520,{y})\fs142\blur16\bord10\3c&H1A14FF&"
            r"\1c&H2422FF&\alpha&H82&\fad(45,115)"),
        (2, rf"\an5\move(520,{y + 10},520,{y},0,115)\fs142\bord1.5\3c&H1D1438&"
            r"\fscx108\fscy110\blur2.4\1c&HDBE0FF&\fad(35,90)"
            r"\t(25,150,0.65,\fscx100\fscy100\blur0.35\1c&H4D54FF&)"),
    ]


def subtitles(recipe, lyrics, font, length):
    style = STYLES[recipe["style"]]
    document = [
        "[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920",
        "WrapStyle: 0", "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Lyrics,{font},{style['size']},&H00EAF2F4,&H00EAF2F4,&H44080708,&H70080708,"
        f"{style['bold']},0,0,0,100,100,{style['spacing']},0,1,{style['outline']},0,8,105,145,0,1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for cue in recipe["lyrics"]:
        start = integer(cue["in"], 0, length - 1)
        end = integer(cue["out"], start + 1, length)
        line = integer(cue["line"], 1, len(lyrics))
        words = lyrics[line - 1].split()
        if "words" in cue:
            first, last = cue["words"]
            first = integer(first, 1, len(words))
            last = integer(last, first, len(words))
            words = words[first - 1:last]
        if not words:
            raise ValueError(f"Lyric line {line} is blank")
        # Lyric text must never be treated as ASS override syntax.
        words = [word.replace("\\", "＼").replace("{", "｛").replace("}", "｝") for word in words]
        if cue.get("uppercase"):
            words = [word.upper() for word in words]
        if "accent" in cue:
            accent = integer(cue["accent"], 1, len(words)) - 1
            words[accent] = r"{\c&H6869F4&}" + words[accent] + r"{\c}"
        text = " ".join(words)
        if "break_after" in cue:
            split = integer(cue["break_after"], 1, len(words) - 1)
            text = " ".join(words[:split]) + r"\N" + " ".join(words[split:])
        if recipe["style"] == "impact":
            animation = cue.get("animation", "settle")
            if animation not in TEXT_ANIMATIONS:
                raise ValueError(f"Unknown text animation: {animation}")
            layers = impact_layers(style["y"], cue.get("emphasis", False), animation)
        else:
            layers = [(0, rf"\fad({style['fade']},65)\pos(520,{style['y']})")]
        for layer, tags in layers:
            document.append(
                f"Dialogue: {layer},{timestamp(start)},{timestamp(end)},Lyrics,,0,0,0,,{{{tags}}}{text}"
            )
    return "\n".join(document) + "\n"


def shot_filter(shot, width, height, count, framed, pixel_format):
    x = number(shot.get("x", 0.5), 0, 1)
    y = number(shot.get("y", 0.5), 0, 1)
    if framed:
        height = round(width * 3 / 8) * 2
    filters = [
        f"scale={width}:{height}:force_original_aspect_ratio=increase:force_divisible_by=2:flags=lanczos",
        f"crop={width}:{height}:(iw-ow)*{x}:(ih-oh)*{y}", "setsar=1",
    ]
    if shot.get("still"):
        zoom = number(shot.get("zoom", 0.045), 0, 0.2)
        # Smoothstep with zero velocity at both ends.
        t = f"(on/{max(count - 1, 1)})"
        filters += [
            "scale=iw*2:ih*2",
            f"zoompan=z='1+{zoom}*{t}*{t}*(3-2*{t})':"
            f"x='(iw-iw/zoom)*{x}':y='(ih-ih/zoom)*{y}':d={count}:s={width}x{height}:fps={FPS}",
        ]
    else:
        filters.append(f"fps={FPS}")
        if shot.get("hold_tail"):
            filters.append(f"tpad=stop_mode=clone:stop={count}")
    filters += [f"trim=end_frame={count}", f"settb=1/{FPS}", "setpts=N",
                "setsar=1", f"format={pixel_format}"]
    return ",".join(filters)


def montage_filters(shots, lengths, overlaps):
    if not any(overlaps):
        labels = "".join(f"[s{i}]" for i in range(len(shots)))
        return [f"{labels}concat=n={len(shots)}:v=1:a=0[montage]"]

    graph = []
    previous = "s0"
    boundary = lengths[0]
    for index in range(1, len(shots)):
        overlap = overlaps[index - 1]
        if overlap:
            transition = TRANSITIONS[shots[index - 1]["transition_out"]["effect"]]
            merge = f"xfade=transition={transition}:duration={overlap / FPS:.9f}:offset={boundary / FPS:.9f}"
        else:
            merge = "concat=n=2:v=1:a=0"
        target = "montage" if index == len(shots) - 1 else f"joined{index}"
        graph.append(f"[{previous}][s{index}]{merge},settb=1/{FPS},setpts=N[{target}]")
        previous = target
        boundary += lengths[index]
    return graph


def render(args, recipe, *, explicit=None):
    if recipe["version"] != 1:
        raise ValueError("Unsupported recipe version")
    output = args.output.resolve()
    if output.suffix.lower() != ".mp4":
        raise ValueError("Output must be an MP4")
    if explicit is None:
        root = args.materials.resolve(strict=True)
        if output.is_relative_to(root):
            raise ValueError("Output must be outside the materials folder")
        audio = material(root, recipe["audio"], "audio")
        lyrics = (root / "lyrics.txt").read_text(encoding="utf-8-sig").splitlines()
    else:
        audio, backgrounds, lyrics = explicit
        if any(output == source.resolve() for source in (audio, *backgrounds)):
            raise ValueError("Output would overwrite an input file")
    output.parent.mkdir(parents=True, exist_ok=True)
    start = number(recipe["start"], 0, 86400)
    height = args.height
    width = round(height * 9 / 32) * 2
    framed = recipe["style"] == "finder"
    command = [args.ffmpeg, "-hide_banner", "-loglevel", "error", "-filter_complex_threads", "2"]
    graph = []
    shots = recipe["shots"]
    lengths = [integer(shot["frames"], 1, 600) for shot in shots]
    if not lengths:
        raise ValueError("At least one shot is required")
    overlaps = [0] * len(shots)
    for index, shot in enumerate(shots):
        if "transition_out" in shot:
            if index + 1 == len(shots):
                raise ValueError("A transition requires a following shot")
            spec = shot["transition_out"]
            if spec["effect"] not in TRANSITIONS:
                raise ValueError(f"Unknown transition: {spec['effect']}")
            overlaps[index] = integer(spec["frames"], 2, min(12, lengths[index + 1] - 1))
    pixel_format = "yuv444p" if any(overlaps) else "yuv420p"
    for index, shot in enumerate(shots):
        count = lengths[index] + overlaps[index]
        if explicit is None:
            path = material(root, shot["file"], "assets")
        else:
            path = backgrounds[integer(shot["file"], 0, len(backgrounds) - 1)].resolve(strict=True)
        command.extend(["-threads", "2"])
        if not shot.get("still"):
            command.extend(["-ss", str(number(shot.get("start", 0), 0, 86400))])
        command.extend(["-i", str(path)])
        graph.append(f"[{index}:v]{shot_filter(shot, width, height, count, framed, pixel_format)}[s{index}]")
    length = sum(lengths)
    duration = f"{length / FPS:.9f}"
    command.extend(["-ss", str(start), "-i", str(audio)])
    graph.extend(montage_filters(shots, lengths, overlaps))
    grade = recipe.get("grade", {})
    contrast = number(grade.get("contrast", 1), 0.5, 1.4)
    brightness = number(grade.get("brightness", 0), -0.15, 0.15)
    saturation = number(grade.get("saturation", 1), 0, 1.5)
    finish = [f"eq=contrast={contrast}:brightness={brightness}:saturation={saturation}"]
    sharpness = number(grade.get("sharpen", 0), 0, 0.8)
    if sharpness:
        finish.append(f"unsharp=5:5:{sharpness}:5:5:0")
    cool = number(grade.get("cool_shadows", 0), 0, 0.16)
    if cool:
        finish.append(f"colorbalance=rs={-cool}:gs={cool / 4}:bs={cool}:pl=1,format={pixel_format}")
    split_windows = []
    boundary = 0
    for shot, count, overlap in zip(shots, lengths, overlaps):
        boundary += count
        if overlap and shot["transition_out"]["effect"] == "rgb_slice":
            split_windows.append(f"between(n,{boundary},{boundary + overlap - 1})")
    if split_windows:
        enable = "+".join(split_windows)
        offset = max(3, round(width * 0.012))
        finish.append(f"chromashift=cbh={-offset}:crh={offset}:enable='{enable}'")
    if framed:
        inset = round(height * 0.24 / 2) * 2
        window_height = round(width * 3 / 8) * 2
        edge = max(1, round(height / 960))
        finish.extend([
            f"pad={width}:{height}:0:{inset}:color=0x141417",
            f"drawbox=x=0:y={inset}:w=iw:h={edge}:color=white@0.3:t=fill",
            f"drawbox=x=0:y={inset + window_height}:w=iw:h={edge}:color=white@0.3:t=fill",
            f"drawbox=x=iw/3:y={inset}:w={edge}:h={window_height}:color=white@0.19:t=fill",
            f"drawbox=x=iw*2/3:y={inset}:w={edge}:h={window_height}:color=white@0.19:t=fill",
            f"drawbox=x=0:y={inset + window_height // 3}:w=iw:h={edge}:color=white@0.19:t=fill",
            f"drawbox=x=0:y={inset + 2 * window_height // 3}:w=iw:h={edge}:color=white@0.19:t=fill",
            f"drawbox=x=iw*0.08:y={inset - round(height / 42)}:w=iw*0.015:h=iw*0.015:color=0xF46968:t=fill",
        ])
    font = args.family
    if any(char in font for char in ",\n\r"):
        raise ValueError("Invalid font family")
    finish += ["ass=lyrics.ass:fontsdir=fonts", "format=yuv420p"]
    graph.append("[montage]" + ",".join(finish) + "[video]")
    audio_index = len(recipe["shots"])
    with tempfile.TemporaryDirectory(prefix=".lyricforge-", dir=output.parent) as temp:
        work = Path(temp)
        (work / "lyrics.ass").write_text(subtitles(recipe, lyrics, font, length), encoding="utf-8")
        (work / "fonts").mkdir()
        if args.font:
            shutil.copyfile(args.font, work / "fonts" / args.font.name)
        target = work / "result.mp4"
        command.extend([
            "-filter_complex", ";".join(graph), "-map", "[video]", "-map", f"{audio_index}:a:0",
            "-t", duration, "-r", str(FPS), "-c:v", "libx264", "-threads", "4", "-preset", "fast",
            "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", str(target),
        ])
        subprocess.run(
            command, cwd=work, check=True, capture_output=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        target.replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("materials", type=Path)
    parser.add_argument("recipe", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--height", type=int, default=1920, choices=(320, 1280, 1920))
    parser.add_argument("--font", type=Path)
    parser.add_argument("--family", default="DejaVu Sans")
    args = parser.parse_args()
    try:
        render(args, json.loads(args.recipe.read_text(encoding="utf-8")))
    except subprocess.CalledProcessError as error:
        parser.exit(1, f"Render failed:\n{error.stderr.decode(errors='replace')}\n")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Render failed: {error}\n")


if __name__ == "__main__":
    main()
