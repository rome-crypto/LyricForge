# Local engine audit

The five candidates were inspected as pinned source snapshots. Tests and renders
used synthetic local media; no models, provider credentials or user media were
used for upstream evaluation. Reported licenses apply to repository code, not
automatically to dependencies, example media, fonts or model weights.

| Candidate | Design and dependencies | Exercised on Linux | Decision |
|---|---|---|---|
| [karaokefx · `d3169a8`](https://github.com/imzodev/karaokefx/tree/d3169a8b2adbc3700a5872a04cd92c2defb63cab) | Python CLI, LRC, MoviePy/Pillow renderer, system FFmpeg; Whisper, pedalboard and librosa in requirements. No repository license found. | Sync suite: 4 passed, 1 failed because the test passes a removed `num_lines` keyword. Full render not attempted. | Do not copy or ship its code. |
| [lyrical-video · `89bc3fc`](https://github.com/Dinesh-codeswell/lyrical-video/tree/89bc3fc4d9c5af26290e8e5646dbc0e51cafcb8f) | MIT; MoviePy/Pillow/Python render, PyQt desktop and separate Node/FastAPI web interfaces; optional AssemblyAI transcription. Timed JSON and vertical canvases supported. | Exported 12 s 360×640 H.264/AAC on supplied timestamps. The default headless font selection showed missing Cyrillic glyphs on this run. Upstream render test suite fails collection: `render_transition` is no longer exported. | Useful typography and theme reference. Its full renderer and desktop dependencies overlap with the tested FFmpeg path. |
| [muvid · `3cc00c3`](https://github.com/reeleehq/muvid/tree/3cc00c36f0bac2a97f78fd7fe1f05ccd3d7ba3ff) | MIT; independent FFmpeg montage, beat-analysis and lyric modules, plus unrelated optional AI services. Core installation pulls `mixing[media]`, NumPy and OpenCV; fixed-tempo NumPy analysis can run from a source checkout. | Synthetic 120 BPM audio measured at 119.99 BPM, 24 beats. Exported an 11-slot 1920×1080 montage; generated `analyze_song` JSON. | Integrate the beat-map output, not its renderer or full runtime. LyricForge reuses its native FFmpeg/libass path for the vertical reference treatment. |
| [lyricvid-cli · `166741f`](https://github.com/iamrichmack111/lyricvid-cli/tree/166741f6758233f0cd26d66d85c8cb9ad015bdcb) | MIT; faster-whisper provides acoustic timing; exact-text alignment maps back to authored lyrics. Full CLI adds Mutagen, Google publishing clients, Node/Remotion and FFmpeg. | Five authored-text/metadata tests passed. No model or Remotion export exercised. | Candidate for an optional local alignment worker only. Keep publishing and its renderer out of the studio. |
| [dynamic-typography-videos · `a641b23`](https://github.com/dcmcand/dynamic-typography-videos/tree/a641b238250e1bd4980fe76355305d338c9a847e) | Apache-2.0; Python stable-ts/Whisper then Remotion/React. Word pop, slide, slam, fades and karaoke wipe; composition defaults are landscape. Remotion has [separate license terms](https://www.remotion.dev/docs/license). | 24 Python tests, 55 Vitest tests and TypeScript check passed. After provisioning Chromium's NSS/NSPR libraries, rendered a still and 90 frames at 480×270 from the built-in animated demo. No vocal model exercised. | Reuse the motion patterns with native ASS tags. Evaluate stable-ts separately against Russian vocals and explicit local checkpoints. |

Render smoke tests check successful decoding and layout on synthetic footage.
They do not rank the upstream tools for a real lyric video or qualify Windows.
For short-form pacing, [CapCut beat templates](https://www.capcut.com/explore/beat-sync-music)
and [TikTok lyric/text examples](https://www.tiktok.com/discover/best-text-templates-capcut?lang=en)
informed the transition and text patterns; no assets or template binaries from
those services are required.

## What LyricForge uses

- **Rendering and visual filters:** FFmpeg stock filters, libass and x264/AAC,
  called through one adapter. Template data defines what to apply and when.
- **Default audio accents:** FFmpeg `lowpass`, `astats` and per-window metadata.
  The orchestrator ranks attacks and aligns planned edit points. These accents
  are not a full beat/downbeat map.
- **Optional beat map:** load the `beats` array from `muvid.montage.tools.analyze_song`
  or `python -m muvid.montage analyze TRACK --beats numpy` in a separately
  installed muvid environment. Supply a JSON analysis of the same recording.
- **Timed lyric import:** `pysubs2` (MIT) reads SRT, VTT and ASS. LyricForge
  preserves text and times; preset typography takes precedence over imported styles.
  LRC remains supported. Untimed text is a draft; no recognizer runs automatically.

Do not add a second compositor to get a new look. Before enabling automatic
alignment, compare the authored-text worker candidates on representative
Cyrillic and English vocals (including dense backing tracks): preserve words,
measure time errors, execution time and memory, and require explicit local
model provisioning. Review the engine and weight licenses independently.
