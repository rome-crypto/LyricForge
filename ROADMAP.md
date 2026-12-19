# Roadmap

| Phase | Deliverable | Exit check |
|---|---|---|
| 0 — Discovery | Source and reference measurements; [audit five upstream engines](docs/engine-audit.md) | Done for the audited revisions; [reuse decision](docs/adr/0002-orchestrate-existing-engines.md) recorded |
| 1 — Visual proof | Private prototypes; Dusk Impact revision informed by the fourth reference | Reference direction approved for iteration; keep tuning cut intensity and typography |
| 2 — Core | Preserve FFmpeg/libass backend, portable templates, timed lyric import and optional muvid beat maps | Implemented in the desktop alpha. Next: portable projects and recovery, editable line/word timing, qualification of an opt-in alignment worker |
| 3 — Batch | Seeded variants and serial export | Alpha can plan 40 variants of one excerpt. Next: multiple excerpts and presets in one job, similarity scoring, locks, and resumable jobs |
| 4 — Studio | Reusable template workflow, excerpt controls, shot plan, 720p preview and 1080p export | Russian desktop alpha with external preview playback. Next: timeline editing, proxies, EN localization and Windows smoke test |
| 5 — Optimization | Measure real workloads, CPU fallback, optional AMF/VAAPI | Benchmark the target laptop and Linux, including memory and 40 exports |
| 6 — Distribution | Native CI and tagged builds, runtime packaging and license review, installer and demo | Smoke both OS packages; publish a prerelease, then qualify stable on target hardware |

Keep iterating on the chosen look through templates while building the
orchestration workflow. The release phase owns verified installers, license
notices, public demo media and release artifacts.
