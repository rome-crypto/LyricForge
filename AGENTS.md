# LyricForge contributor instructions

- Keep all source media, rendered previews, lyric text and private analysis artifacts outside Git.
- The reference-proof stage uses one local FFmpeg composition path. See
  [architecture decision 0001](docs/adr/0001-single-render-engine.md).
- Verify renderer changes using `python3 -m unittest discover -s tests -v` with
  FFmpeg and FFprobe on `PATH`. Use synthetic media for tracked tests.
- Preserve the [visual approval gate](ROADMAP.md) before building the full studio.
