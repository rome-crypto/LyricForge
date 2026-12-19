# ADR 0001 — Start with one FFmpeg render path

**Status:** accepted for the visual proof; desktop shell deferred until visual approval.

The product must run offline and export H.264/AAC on ordinary integrated-graphics
Windows and Linux laptops. The proof uses FFmpeg for composition, transforms,
filtering and encoding; libass burns Cyrillic typography into the same output.
Python invokes the renderer without an ML dependency. OpenCV, PySceneDetect and
Pillow are separate development/analysis dependencies.

| Option | Packaging and runtime consequences |
|---|---|
| FFmpeg + libass, selected | One native media runtime; CPU software encoding and reusable 720p preview path. Complex animation needs explicit motion math or raster overlays. |
| Remotion | Attractive TypeScript composition tooling, but a packaged Node/Chromium render runtime adds size, startup and integration work. Remotion license eligibility would also need review. |
| Canvas/WebGL as a second compositor | Flexible realtime preview, but two independent rendering paths create fidelity and regression work. Reconsider only if proxy previews fail measured UX needs. |
| Tauri 2 UI around FFmpeg | Reasonable shell candidate; requires testing WebView2 (Windows) and WebKitGTK (Linux), sidecar packaging and platform playback capabilities. Tauri is not required for the CLI proof and no shell has been selected. |

Linux development ran on Debian 13 x86-64, Ryzen 5 2400G, 8 logical CPUs, about
13 GiB OS-visible RAM. The proof uses a locally downloaded FFmpeg development build
with libx264. Its VAAPI device initialization failed; software encoding works.
The CHUWI target configuration, AMD AMF and deployable Linux acceleration remain
unverified. Do not select accelerator defaults based only on the encoder list.

The development FFmpeg build includes GPL components (including libx264). Before
shipping any runtime, choose an auditable build, review corresponding-source,
notices and redistribution obligations, and assess H.264 patent considerations
for the intended distribution. Check fonts, optional ML dependencies and demo
assets separately. No development binaries are included in Git.
