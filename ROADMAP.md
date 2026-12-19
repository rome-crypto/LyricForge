# Roadmap

| Phase | Deliverable | Exit check |
|---|---|---|
| 0 — Discovery | Tool and source audit, reference measurements, initial architecture | Source and reference roles identified; native software encode works |
| 1 — Visual proof | Three private renders and independent reference specifications | User approves a direction and verifies lyric timing against the source |
| 2 — Core | Portable versioned projects and presets, media library, render graph, cached audio analysis, manual line and word timing | Reopen and recover projects, render reliable output, verify Cyrillic and Latin; evaluate optional local alignment |
| 3 — Batch | Seeded variation, similarity checks, locks, resumable serial export | Generate and export 40 candidates without losing queue state |
| 4 — Studio | RU/EN native desktop workflow, proxy preview, scoped timeline and editing | Import through batch export end-to-end from the UI |
| 5 — Optimization | Measure real workloads, CPU fallback, optional AMF/VAAPI | Benchmark the target laptop and Linux, including memory and 40 exports |
| 6 — Distribution | Native CI and tagged builds, runtime packaging and license review, installer and demo | Smoke both OS packages; publish a prerelease, then qualify stable on target hardware |

Phase 1 is the approval gate. Refine the chosen visual direction before investing
in the full editor. Phase 6 owns the release docs, public demo media, screenshots
of the studio, visibility decisions and packages.
