"""Reusable templates, local audio accents and frame plans for the desktop studio."""

import json
import math
import random
import re
import subprocess
import tempfile
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import pysubs2

from tools.render import FPS, TEXT_ANIMATIONS, TRANSITIONS, integer, number


NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
STAMP = re.compile(r"\[(\d+):([0-5]\d)(?:[.,](\d{1,3}))?\]")
PHOTOS = {".png", ".jpg", ".jpeg", ".webp"}
SUBTITLE_FORMATS = {".ass", ".srt", ".vtt"}


@dataclass(frozen=True)
class Template:
    name: str = "Dusk Impact"
    shot_seconds: float = 0.54
    transition_frames: int = 5
    transitions: tuple[str, ...] = ("snap_zoom", "smear", "whip_left", "rgb_slice", "shutter", "whip_right")
    animations: tuple[str, ...] = ("pop", "slide", "glitch", "settle")
    emphasis_every: int = 3
    contrast: float = 1.14
    brightness: float = -0.02
    saturation: float = 0.91
    cool_shadows: float = 0.035
    sharpen: float = 0.28
    seed: int = 17
    font: str = ""
    family: str = "DejaVu Sans"

    def __post_init__(self):
        if not self.name.strip() or not self.family.strip():
            raise ValueError("Укажите название шаблона и семейство шрифта.")
        number(self.shot_seconds, 0.30, 2.5)
        integer(self.transition_frames, 2, 12)
        integer(self.emphasis_every, 0, 20)
        integer(self.seed, 0, 2**31 - 1)
        number(self.contrast, 0.5, 1.4)
        number(self.brightness, -0.15, 0.15)
        number(self.saturation, 0, 1.5)
        number(self.cool_shadows, 0, 0.16)
        number(self.sharpen, 0, 0.8)
        if not self.transitions or set(self.transitions) - TRANSITIONS.keys():
            raise ValueError("Шаблон содержит неизвестный переход или пустой список.")
        if not self.animations or set(self.animations) - set(TEXT_ANIMATIONS):
            raise ValueError("Шаблон содержит неизвестную анимацию текста или пустой список.")


@dataclass(frozen=True)
class Background:
    path: Path
    duration: float | None


def load_template(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or data.pop("version", None) != 1:
        raise ValueError("Эта версия шаблона не поддерживается.")
    data["transitions"] = tuple(data["transitions"])
    data["animations"] = tuple(data["animations"])
    if data.get("font"):
        data["font"] = str((path.parent / data["font"]).resolve())
    return Template(**data)


def save_template(path, template):
    data = {"version": 1, **asdict(template)}
    if data["font"]:
        font = Path(data["font"]).resolve()
        if font.is_relative_to(path.parent.resolve()):
            data["font"] = font.relative_to(path.parent.resolve()).as_posix()
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as stream:
        temp = Path(stream.name)
    try:
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def probe_duration(ffprobe, path, stream):
    result = subprocess.run(
        [ffprobe, "-v", "error", "-select_streams", stream, "-show_entries",
         "stream=duration:format=duration", "-of", "json", str(path.resolve(strict=True))],
        capture_output=True, check=True, creationflags=NO_WINDOW,
    )
    info = json.loads(result.stdout)
    if not info.get("streams"):
        raise ValueError(f"В файле нет нужной аудио- или видеодорожки: {path.name}")
    values = (info["streams"][0].get("duration"), info.get("format", {}).get("duration"))
    for value in values:
        if value not in (None, "N/A") and math.isfinite(float(value)) and float(value) > 0:
            return float(value)
    raise ValueError(f"Не удалось определить длительность: {path.name}")


def audio_accents(ffmpeg, path, start, duration):
    """Rank rising FFmpeg low-band and broadband RMS windows at 100 Hz."""
    metering = (
        "[0:a]atrim=duration={duration},"
        "aformat=sample_rates=8000:channel_layouts=mono,asplit[wide][in];"
        "[in]lowpass=f=145[low];"
        "[wide][low]join=inputs=2:channel_layout=stereo:map=0.0-FL|1.0-FR,"
        "asetnsamples=n=80:p=0,"
        "astats=metadata=1:reset=1:measure_perchannel=RMS_level:measure_overall=none,"
        "ametadata=mode=print:file=-"
    ).format(duration=duration)
    result = subprocess.run(
        [ffmpeg, "-v", "error", "-ss", str(start), "-i", str(path.resolve(strict=True)),
         "-vn", "-filter_complex", metering, "-f", "null", "-"],
        capture_output=True, check=True, creationflags=NO_WINDOW,
    )
    low = [0.0]
    high = [0.0]
    for channel, db in re.findall(rb"lavfi\.astats\.([12])\.RMS_level=([^\r\n]+)", result.stdout):
        readings = high if channel == b"1" else low
        readings.append(math.log1p(136 * 10 ** (float(db) / 20)))
    if len(low) < 12:
        return []
    flux = [0.0]
    for i in range(1, len(low)):
        before = max(0, i - 2)
        flux.append(0.7 * max(0, low[i] - low[before]) + 0.3 * max(0, high[i] - high[before]))
    threshold = max(0.04, sorted(flux)[int(len(flux) * 0.87)] * 0.68)
    return sorted({
        round((i - 1) * FPS / 100) for i in range(1, len(flux) - 1)
        if flux[i] >= threshold and flux[i] == max(flux[max(0, i - 5):i + 6])
    })


def import_beat_grid(path, start, duration):
    """Translate muvid's absolute-second JSON beats into local export frames."""
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or not isinstance(data.get("beats"), list):
        raise ValueError("JSON анализа muvid должен содержать массив beats.")
    beats = [number(value, 0, 86400) for value in data["beats"]]
    return sorted({round((time - start) * FPS) for time in beats if start <= time < start + duration})


def import_subtitles(path):
    try:
        captions = pysubs2.load(str(path), encoding="utf-8-sig")
    except pysubs2.exceptions.Pysubs2Error as error:
        raise ValueError(f"Файл субтитров не прочитан: {path.name}") from error
    return [(line.start / 1000, line.end / 1000, " ".join(line.plaintext.split()))
            for line in captions if not line.is_comment and line.plaintext.strip()]


def lyric_cues(text, start, length, template, lyric_delay, timed_lyrics):
    rows = []
    timed = []
    for line in text.splitlines():
        stamps = STAMP.findall(line)
        content = STAMP.sub("", line).strip()
        if stamps and content:
            for minute, seconds, decimal in stamps:
                instant = 60 * int(minute) + int(seconds) + int(decimal.ljust(3, "0")) / 1000
                timed.append((instant, content))
        elif content and not content.startswith("["):
            rows.append(content)
    delay = round(lyric_delay * FPS)
    slots = []
    if timed_lyrics is not None:
        for first_s, last_s, content in sorted(timed_lyrics):
            first = max(0, round((first_s - start) * FPS) + delay)
            last = min(length, round((last_s - start) * FPS) + delay)
            if first < last:
                slots.append((first, last, content))
    elif timed:
        timed.sort(key=lambda item: item[0])
        points = [(round((instant - start) * FPS) + delay, line) for instant, line in timed]
        for index, (first, content) in enumerate(points):
            last = points[index + 1][0] if index + 1 < len(points) else length
            if max(0, first) < min(last, length):
                slots.append((max(0, first), min(last, length), content))
    else:
        if not rows:
            raise ValueError("В текстовом файле нет строк.")
        rows = rows[:max(1, (length - delay) // 17)]
        for i, line in enumerate(rows):
            first = delay + round(i * (length - delay) / len(rows))
            last = delay + round((i + 1) * (length - delay) / len(rows))
            if max(0, first) < last:
                slots.append((max(0, first), last, line))
    if not slots:
        raise ValueError("В выбранном фрагменте нет строк текста. Проверьте начало или таймкоды LRC.")
    cues = []
    for index, (first, last, content) in enumerate(slots):
        cue = {"in": first, "out": last, "line": index + 1,
               "animation": template.animations[index % len(template.animations)]}
        if template.emphasis_every and (index + 1) % template.emphasis_every == 0:
            cue["emphasis"] = True
        words = content.split()
        if len(content) > 27 and len(words) > 2:
            cue["break_after"] = min(
                range(1, len(words)), key=lambda split: abs(len(" ".join(words[:split])) - len(content) / 2)
            )
        cues.append(cue)
    return cues, [content for _, _, content in slots]


def build_recipe(template, backgrounds, lyric_text, start, duration, accents, lyric_delay=0, *, timed_lyrics=None):
    if not backgrounds:
        raise ValueError("Добавьте фото или видео в качестве фона.")
    number(start, 0, 86400)
    number(duration, 10, 20)
    number(lyric_delay, -10, max(0, duration - 0.5))
    length = round(duration * FPS)
    cues, lyrics = lyric_cues(lyric_text, start, length, template, lyric_delay, timed_lyrics)
    pace = round(template.shot_seconds * FPS)
    span = min(7, pace // 3)
    plan = []
    previous = 0
    for target in range(pace, length - 5, pace):
        nearby = [mark for mark in accents if abs(mark - target) <= span and previous + 6 <= mark <= length - 6]
        anchor = min(nearby, key=lambda mark: abs(mark - target), default=target)
        overlap = min(template.transition_frames, max(2, (anchor - previous) // 2))
        boundary = anchor - overlap // 2
        if boundary - previous < 4:
            continue
        effect = template.transitions[len(plan) % len(template.transitions)]
        plan.append((boundary, {"effect": effect, "frames": overlap}))
        previous = boundary
    plan.append((length, None))

    shots = []
    generator = random.Random(template.seed)
    previous = 0
    for i, (boundary, transition) in enumerate(plan):
        index = i % len(backgrounds)
        asset = backgrounds[index]
        count = boundary - previous
        shot = {"file": index, "frames": count, "x": round(generator.uniform(0.43, 0.57), 3)}
        if transition:
            transition["frames"] = min(transition["frames"], plan[i + 1][0] - boundary - 1)
            shot["transition_out"] = transition
        if asset.duration is None:
            shot.update(still=True, zoom=round(generator.uniform(0.04, 0.11), 3))
        else:
            wanted = (count + (transition["frames"] if transition else 0) + 2) / FPS
            latest = max(0.0, asset.duration - wanted)
            span_index = i // len(backgrounds)
            offset = (span_index * template.shot_seconds * 1.27) % (latest + 0.001)
            shot.update(start=round(min(latest, offset), 4), hold_tail=True)
        shots.append(shot)
        previous = boundary
    return {
        "version": 1, "start": start, "style": "impact", "shots": shots, "lyrics": cues,
        "grade": {key: getattr(template, key) for key in
                  ("contrast", "brightness", "saturation", "cool_shadows", "sharpen")},
    }, lyrics


def batch_recipes(template, backgrounds, lyric_text, start, duration, accents, lyric_delay,
                  count, *, timed_lyrics=None):
    """Vary pace, effect cycle, source order and framing within the chosen template."""
    integer(count, 1, 100)
    if not backgrounds:
        raise ValueError("Добавьте фото или видео в качестве фона.")
    rng = random.Random(template.seed)
    used_orders = set()
    indices = range(len(backgrounds))
    for _ in range(count):
        for _attempt in range(16):
            order = tuple(rng.sample(indices, len(indices)))
            if order not in used_orders:
                used_orders.add(order)
                break
        rotate = rng.randrange(len(template.transitions))
        variant = replace(
            template, seed=rng.randrange(2**31),
            shot_seconds=max(0.30, min(2.5, template.shot_seconds * rng.uniform(0.84, 1.16))),
            transitions=template.transitions[rotate:] + template.transitions[:rotate],
        )
        recipe, lyrics = build_recipe(
            variant, [backgrounds[i] for i in order], lyric_text, start, duration, accents,
            lyric_delay, timed_lyrics=timed_lyrics,
        )
        for shot in recipe["shots"]:
            shot["file"] = order[shot["file"]]
        yield recipe, lyrics
