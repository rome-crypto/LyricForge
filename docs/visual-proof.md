# Visual proof: measurement and recipes

## Reference specifications

The first three references are 1920×1440 at 60 fps. Timed contact sheets were sampled at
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

Short waveform windows from the first three references correlate with multiple regions of the source recording.
For example, the first six seconds of each reference match near 63.025 s at
~0.805 normalized correlation; in two references, 10.5–14.5 s matches material
starting near 58.831 s. There is no single verified offset across each reference.
The proof uses one continuous source excerpt and places cuts near measured
onsets where suitable. The original lyrics are preserved apart from presentation
case and wrapping; line cues are placeholders for visual review. Waveform
matching does not identify sung words, and no vocal model was loaded.

## Dusk Impact revision

The fourth reference is a 16.30 s 4:3 video. Alternating high-contrast park and
near-black rail shots establish the rhythm. The strongest motion is concentrated
around the handheld push around 5.0–5.9 s. The first readable phrase starts around
4.8 s; the two larger red phrases begin around 6.33 and 13.13 s. Brief interference
inserts cluster near 11.6 and 12.8 s. The reference's text alternates readable solid
type with blown-out pulses and a reflection.

The 9:16 adaptation reframes each source shot for a full-bleed vertical image.
Short smears, directional wipes and dips connect selected cuts, and texture
inserts use production photos. Druk Cyr Heavy sits near the center with a small
scale/position settle and blur-to-sharp reveal. Two red cue groups get a
brief warm highlight and a low-opacity reflection. Seven three-second waveform
windows of this reference map to one continuous source excerpt starting at
about 5.233 s (normalized correlation 0.944–0.970). Cue boundaries are taken
from the visible on-screen phrases on that matching excerpt, to about one
15 fps sample; they are not independent word-level vocal alignment.

### Transition preset research

- [GL Transitions](https://gl-transitions.com/) and its
  [source collection](https://github.com/gl-transitions/gl-transitions) provide
  visual examples of directional blur, displacement and other shader transitions.
  Importing shader code would add runtime or porting work and require checking
  each transition's license.
- [Kdenlive's transition library](https://docs.kdenlive.org/en/compositing/transitions/transitions_list.html)
  catalogs push, wipe and luma patterns. These are useful references for how to
  expose transition choices without importing the MLT runtime.
- [xfade-easing](https://github.com/scriptituk/xfade-easing) documents easing and
  expression-based transition variations. The proof uses
  [stock FFmpeg xfade](https://ffmpeg.org/ffmpeg-filters.html#xfade) for the
  implemented transitions, so no patched binaries or third-party preset code
  ship with the project.

## Version 1 proof recipe

JSON root fields: `version: 1`, `audio` (relative path below `audio/`),
`start` (track seconds), `style` (`full`, `shadow`, `finder` or `impact`), `shots`,
`lyrics`, and optional `grade` (`contrast`, `brightness`, `saturation`).

- Each shot has `file` (relative path below `assets/`), `frames` at 30 fps,
  optional `x` and `y` normalized crop anchors and optional `start` (source
  seconds). For a still, use `still: true` and optional `zoom` (end scale minus 1).
- Optional `transition_out` sets `effect` (`smear`, `shutter`, `whip_left`,
  `whip_right`, `breakup`) and `frames` (2–12, shorter than the next shot).
  The transition starts at the cut and uses extra source frames from the
  outgoing shot; it does not change the duration or move lyric cues. Leave
  sufficient source footage after the outgoing shot.
- Each cue has `in` and `out` frame indices (end exclusive), and `line` (1-based
  physical line in the UTF-8 `lyrics.txt`, counting blank lines). Optional
  `words: [first, last]` selects an inclusive, 1-based range from the original
  line. `break_after` and `accent` are 1-based positions within the selected text;
  `uppercase` is boolean. `emphasis: true` applies the animated red cue in
  `impact`. Pass the locally supplied Heavy font with `--font` and `--family 'Druk Cyr'`.
- The destination is an MP4 outside the material directory. The CLI writes
  through a temporary MP4 before replacing the output. Software encoding uses
  H.264 CRF 18 and AAC; output height is selectable for preview.

This recipe is for the visual gate. It is not the eventual project or
user-editable preset format.
