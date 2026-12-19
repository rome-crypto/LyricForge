# LyricForge

Local tools for producing short vertical lyric videos. The current milestone is
reference analysis and approval of three visual proofs. See the [roadmap](ROADMAP.md)
and [render architecture decision](docs/adr/0001-single-render-engine.md).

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
