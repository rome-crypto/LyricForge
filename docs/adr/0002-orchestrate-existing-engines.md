# ADR 0002 — Orchestrate tested local components

**Status:** accepted. Extends [ADR 0001](0001-single-render-engine.md).

Use the [engine audit](../engine-audit.md) as the entry point when considering
new dependencies. Keep a single FFmpeg/libass render adapter and one portable
frame recipe. The desktop owns material selection, timing and template
management, edit decisions, variation, queueing and export.

- FFmpeg decodes all media, measures baseline audio accents, applies stock
  transforms/transitions/color filters and encodes output. libass handles
  font shaping and ASS moves, easing, reveal and layered text.
- The timed text adapter relies on `pysubs2` for SRT/VTT/ASS. An optional
  muvid analysis is a JSON input at the same orchestration boundary, without
  installing muvid inside the desktop runtime.
- Name and version the input interchange before adopting an upstream executable.
  Keep an entirely offline path with no model, service, package manager or ML
  runtime after installation. No asset or original lyrics are sent to providers.
- Do not replace working presets or switch engines unless measurements or a
  required visual capability justify packaging and verification costs on both OSes.

Full-engine alternatives add duplicate composition logic, dependencies or
ancillary online features. The smaller adapters let individual subsystems
improve without invalidating existing export recipes.
