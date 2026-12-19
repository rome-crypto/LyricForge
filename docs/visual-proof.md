# Visual proof: measurement and recipes

## Reference specifications

All three references are 1920×1440 at 60 fps. Timed contact sheets were sampled at
1-second intervals, with additional 0.125-second views around the graphic insert
and closing break. ContentDetector events include overlays, camera movement and
black-frame transitions; treat them as candidates rather than verified cuts.
Transient distance is measured to the nearest audio envelope peak. This is a
descriptive statistic, not evidence that every cut is beat-locked.

| Direction | Source observations | Parameters for the vertical adaptation |
|---|---|---|
| **Red Angle** | 18.44 s; 32 events, median gap 0.43 s, median distance to transient 86 ms. Diagonal fence / mid shot alternates with flash-lit, right-weighted close-ups. Sampled palette: `#15110D`, `#4F4439`, `#DEDBD0`, accent red `#BD2833`. Graphic insert ≈3.0–3.4 s, black break ≈15.5–16.9 s. | Full bleed; favor subject when reframing rather than central crop. Alternate mid and close shots, 0.53–1.60 s in the proof. Preserve in-camera light; hard cuts, one graphic insert, hold after last lyric. Uppercase lower-third sans, 72 ASS units, 55 ms entry fade. |
| **Low Key** | 19.88 s; 30 events, median gap 0.50 s, median distance to transient 107 ms. Mostly low-key olive/brown and black with a single red focal cue and some backlit silhouettes (`#070605`, `#231E1A`, `#4E423A`). Rail lines offset subject; close gestures punctuate longer holds. Same graphic insert around 3 s; brief viewfinder insert ≈16.2 s. | Full bleed, no synthetic lighting. Prefer supplied dark stills; per-shot crop, 3.6–7.4% smoothstep push, one ≈0.43 s graphic insert. Ivory sentence case serif, 61 ASS units, 115 ms entry; let last frame hold. |
| **Viewfinder** | 19.97 s; 17 events, median gap 1.07 s, median distance to transient 140 ms. Cool water/sky (`#8CA1B5`) against slate and dark clothing. Thin thirds grid, center guides, saturated red status indicators, mixed handheld scales. Black frame around 16 s followed by a tilted camera shot. | Retain a 4:3 window against charcoal in the vertical frame. Use a faint thirds grid and a single red status square. Use the supplied outdoor park material, with muted grading, 0.70–2.10 s takes and one graphic insert. Keep 62-unit lyrics below the window. |

No persistent lyric layer was visible in the reviewed frames. The lyrics use new
typography with safe margins; exact reference typefaces are unknown. The proofs
use only separately supplied production assets, even when an asset also appears
in a reference.

### Audio

Short waveform windows correlate with multiple regions of the source recording.
For example, the first six seconds of each reference match near 63.025 s at
~0.805 normalized correlation; in two references, 10.5–14.5 s matches material
starting near 58.831 s. There is no single verified offset across each reference.
The proof uses one continuous source excerpt and places cuts near measured
onsets where suitable. The original lyrics are preserved apart from presentation
case and wrapping; line cues are placeholders for visual review. Waveform
matching does not identify sung words, and no vocal model was loaded.

## Version 1 proof recipe

JSON root fields: `version: 1`, `audio` (relative path below `audio/`),
`start` (track seconds), `style` (`full`, `shadow` or `finder`), `shots`,
`lyrics`, and optional `grade` (`contrast`, `brightness`, `saturation`).

- Each shot has `file` (relative path below `assets/`), `frames` at 30 fps,
  optional `x` and `y` normalized crop anchors and optional `start` (source
  seconds). For a still, use `still: true` and optional `zoom` (end scale minus 1).
- Each cue has `in` and `out` frame indices (end exclusive), and `line` (1-based
  physical line in the UTF-8 `lyrics.txt`, counting blank lines). Optional
  `break_after` and `accent` are 1-based word positions; `uppercase` is boolean.
- The destination is an MP4 outside the material directory. The CLI writes
  through a temporary MP4 before replacing the output. Software encoding uses
  H.264 CRF 18 and AAC; output height is selectable for preview.

This recipe is for the visual gate. It is not the eventual project or
user-editable preset format.
