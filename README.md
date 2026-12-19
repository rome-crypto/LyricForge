# LyricForge

An offline desktop studio for building 9:16 lyric videos from reusable templates.
LyricForge orchestrates FFmpeg/libass and accepts timed subtitles and beat maps
from existing tools. See the [roadmap](ROADMAP.md) and [engine audit](docs/engine-audit.md).

## Desktop workflow

1. Select the track, lyric file and one or more background photos or clips.
2. Set the excerpt start and duration (10–20 s). Choose **Dusk Impact** or
   **Steel Pulse** and edit the transition cycle, text entrances, grading and
   font. Save the settings as a JSON template and reopen it with other media.
3. Use **Перестроить** to inspect the shot/transition plan, **Черновик 720p**
   to check the look, or **Экспорт 1080p** to write the delivery file.
   **Пакет…** renders seeded variations of the same excerpt sequentially to a
   new output directory.

Timed lyrics: LRC, SRT, VTT, or ASS. Plain TXT is spread across the excerpt as
a draft; use a timed file for reliable vocal synchronization. The optional
muvid JSON can replace the default FFmpeg accent suggestions. Use **Шрифт…**
to select a local file; for the supplied font, set its family to `Druk Cyr`.
The app does not download models or touch reference files unless explicitly selected.

For development, install Python 3.13 with Tk, install runtime requirements,
and launch from the repository:

```sh
python3 -m pip install -r requirements-runtime.txt
python3 lyricforge.py
```

FFmpeg and FFprobe can live beside the desktop executable (or in its `bin/`
directory) or on `PATH`. See [native builds](docs/build.md) for developer packaging
and known distribution gaps.

## Run a visual proof

Use Python 3.13 and FFmpeg with `libx264`, `libass`, the `ass` filter and AAC.
`ffprobe` is needed for verification. Analysis dependencies and fonts are separate
from the renderer. These developer instructions describe the visual proof.

```sh
python3 tools/render.py /path/to/materials /path/to/recipe.json /path/to/proof.mp4 \
  --font /path/to/Font.ttf --family 'Font Family'
python3 -m unittest discover -s tests -v
```

See [Visual proof](docs/visual-proof.md) for measurements and the recipe format.
Keep materials, populated recipes, contact sheets and exports in local directories
outside the checkout. The renderer accepts footage under `assets/`, reads the
soundtrack under `audio/`, and reads lyrics from `lyrics.txt`.

## Analyze local references

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-analysis.txt
.venv/bin/python -m pip install --no-deps scenedetect==0.7.4
.venv/bin/python tools/analyze.py /path/to/materials /path/to/private-cache
```

Use `.venv\Scripts\python.exe` on Windows. The analysis tool produces timed sheets
and a JSON report. Use a new cache directory to compare analyzer/tool builds.
