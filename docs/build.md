# Native desktop builds

Run on the target operating system. On Linux, Python must include Tk (for
example, `python3-tk` on Debian). The official Windows Python installer includes
Tk when the Tcl/Tk option is enabled. From the repository in a clean virtual
environment:

```sh
python -m pip install -r requirements-runtime.txt "pyinstaller==6.22.3"
python -m PyInstaller --onedir --windowed --name LyricForge lyricforge.py
```

Launch `dist/LyricForge/LyricForge` on Linux or
`dist\LyricForge\LyricForge.exe` on Windows. The whole directory is required.
Stage `ffmpeg` and `ffprobe` (or `.exe` binaries on Windows) under `bin/`.
Use an x64 build with `libass`, the `ass` filter, `xfade`, `chromashift`,
`astats`, `libx264` and AAC. A portable DejaVu Sans file can be staged at
`fonts/DejaVuSans.ttf` with its notice. Select your own local font in the UI;
private fonts and media do not belong in distributions.

Check `LyricForge --smoke` launches on a graphical desktop, then import a
fixture, build the timeline, export both sizes, and verify codecs, frame count
and duration with FFprobe. `python -m unittest discover -s tests -v` checks the
orchestrator and FFmpeg integration on source builds.

The development Linux build is not yet a qualified AppImage/deb. Native Windows
packaging, application signing, runtime redistribution review and release CI
remain release gates. Do not copy an arbitrary FFmpeg build into a release
without accounting for its distribution obligations.

The manually triggered workflow prepared at `.github/workflows/native-smoke.yml`
builds and launches native Windows and Linux test executables. It uses
runner-installed FFmpeg and does not publish an installer. The workflow file
is local until GitHub credentials with `workflow` scope are provided.

## Windows x64 portable package

On Windows with Python 3.13 x64, run the native build from PowerShell:

```powershell
.\scripts\build-windows.ps1
```

The script downloads SHA-256-pinned FFmpeg and DejaVu Sans archives, builds the
desktop with PyInstaller, runs the test suite and launches the packaged GUI in
smoke mode. It writes `dist-windows\LyricForge-windows-x64-dev.zip` and its
SHA-256 file. Extract the complete ZIP and run `LyricForge\LyricForge.exe`;
the packaged app does not require Python or a separate FFmpeg installation.
The portable ZIP is an unsigned development build.

The local `.github/workflows/windows-package.yml` calls the same script on a
Windows x64 runner and uploads the ZIP and checksum as private run artifacts.

## Linux development checks

- The packaged GUI launched under Xvfb. The desktop workflow imported a muvid
  grid and SRT, built a timeline and exported a 720×1280 MP4 with AAC. The
  reference-driven test on real production media exported 1080×1920 locally.
- Serial batch: 40/40 synthetic 10-second MP4s at 180×320 and 30 fps passed
  FFprobe verification in 71.4 seconds on the Debian 13 development host
  (Ryzen 5 2400G). This measures the batch pipeline on small fixtures, not
  1080p throughput or performance on the user's Windows laptop.
