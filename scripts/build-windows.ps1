[CmdletBinding()]
param(
    [string]$Python = "python",
    [string]$OutputDirectory = (Join-Path $PSScriptRoot "..\dist-windows")
)

$ErrorActionPreference = "Stop"

if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) {
    throw "Run this build on a native Windows x64 machine or runner."
}

function Invoke-Checked {
    param([string]$Program, [string[]]$Arguments)

    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Program exited with code $LASTEXITCODE."
    }
}

function Get-VerifiedArchive {
    param([string]$Url, [string]$Digest, [string]$Destination)

    Write-Host "Downloading $Url"
    Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $Destination
    if ((Get-FileHash -LiteralPath $Destination -Algorithm SHA256).Hash -ne $Digest) {
        throw "SHA-256 mismatch: $Destination"
    }
}

$repository = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$archiveName = "LyricForge-windows-x64-dev.zip"
$output = [IO.Path]::GetFullPath($OutputDirectory)
$archive = Join-Path $output $archiveName

if ((Test-Path -LiteralPath $archive) -or (Test-Path -LiteralPath "$archive.sha256")) {
    throw "An existing package is in $output. Choose another output directory."
}

Invoke-Checked $Python @(
    "-c",
    "import platform, struct, sys; sys.exit(0 if sys.version_info[:2] == (3, 13) and struct.calcsize('P') == 8 and platform.machine().lower() in ('amd64', 'x86_64') else 'Python 3.13 x64 is required')"
)

$temp = Join-Path ([IO.Path]::GetTempPath()) "lyricforge-build-$([Guid]::NewGuid().ToString('N'))"
New-Item -ItemType Directory -Path $temp | Out-Null
$originalPath = $env:PATH
Push-Location $repository
try {
    $build = "ffmpeg-N-130314-g0fdbea2f63-win64-gpl-shared"
    $release = "https://github.com/BtbN/FFmpeg-Builds/releases/tag/autobuild-2026-12-19-13-21"
    $ffmpegUrl = "$($release.Replace('/tag/', '/download/'))/$build.zip"
    $fontBuild = "dejavu-sans-ttf-2.37"
    $fontUrl = "https://github.com/dejavu-fonts/dejavu-fonts/releases/download/version_2_37/$fontBuild.zip"
    $mediaZip = Join-Path $temp "media.zip"
    $fontZip = Join-Path $temp "font.zip"
    Get-VerifiedArchive $ffmpegUrl "2c19a4e5b52d09e4dab25324e5b9e8aff7b48aa081aeb48a6c2603da43b44531" $mediaZip
    Get-VerifiedArchive $fontUrl "5c6e497a2f36552cb5ffb112c413a6af39c0f3c47653662b90b4fa6499822fd7" $fontZip
    Expand-Archive -LiteralPath $mediaZip -DestinationPath $temp
    Expand-Archive -LiteralPath $fontZip -DestinationPath $temp
    $media = Join-Path $temp $build
    $font = Join-Path $temp $fontBuild
    $tools = Join-Path $media "bin"
    $env:PATH = "$tools;$originalPath"
    Invoke-Checked (Join-Path $tools "ffmpeg.exe") @("-version")
    Invoke-Checked (Join-Path $tools "ffprobe.exe") @("-version")

    $venv = Join-Path $temp "venv"
    Invoke-Checked $Python @("-m", "venv", $venv)
    $venvPython = Join-Path $venv "Scripts\python.exe"
    Invoke-Checked $venvPython @("-m", "pip", "install", "-r", "requirements-runtime.txt", "pyinstaller==6.22.3")
    Invoke-Checked $venvPython @("-m", "unittest", "discover", "-s", "tests", "-v")

    $dist = Join-Path $temp "dist"
    Invoke-Checked $venvPython @(
        "-m", "PyInstaller", "--onedir", "--windowed", "--name", "LyricForge",
        "--distpath", $dist, "--workpath", (Join-Path $temp "work"), "--specpath", $temp, "lyricforge.py"
    )
    $app = Join-Path $dist "LyricForge"
    foreach ($subdirectory in @("bin", "fonts", "notices")) {
        New-Item -ItemType Directory -Path (Join-Path $app $subdirectory) | Out-Null
    }
    Copy-Item (Join-Path $tools "*.dll") (Join-Path $app "bin")
    foreach ($tool in @("ffmpeg.exe", "ffprobe.exe")) {
        Copy-Item -LiteralPath (Join-Path $tools $tool) -Destination (Join-Path $app "bin")
    }
    Copy-Item -LiteralPath (Join-Path $font "ttf\DejaVuSans.ttf") -Destination (Join-Path $app "fonts")
    Copy-Item -LiteralPath (Join-Path $font "LICENSE") -Destination (Join-Path $app "notices\DejaVu.txt")
    Copy-Item -LiteralPath (Join-Path $media "LICENSE.txt") -Destination (Join-Path $app "notices\FFmpeg.txt")
    @"
FFmpeg binaries: $ffmpegUrl
Upstream build and notices: $release
Build scripts: https://github.com/BtbN/FFmpeg-Builds/tree/autobuild-2026-12-19-13-21
FFmpeg source revision: https://github.com/FFmpeg/FFmpeg/tree/0fdbea2f63
DejaVu Sans: $fontUrl
"@ | Set-Content -LiteralPath (Join-Path $app "notices\Sources.txt") -Encoding UTF8

    # Verify the bundled tools without using the download directory on PATH.
    $env:PATH = $originalPath
    Invoke-Checked (Join-Path $app "bin\ffmpeg.exe") @("-version")
    Invoke-Checked (Join-Path $app "bin\ffprobe.exe") @("-version")
    $process = Start-Process -FilePath (Join-Path $app "LyricForge.exe") -ArgumentList "--smoke" -PassThru
    if (-not $process.WaitForExit(30000)) {
        Stop-Process -Id $process.Id -ErrorAction SilentlyContinue
        throw "LyricForge did not exit after its GUI smoke test."
    }
    if ($process.ExitCode -ne 0) {
        throw "LyricForge GUI smoke test failed: $($process.ExitCode)"
    }

    New-Item -ItemType Directory -Path $output -Force | Out-Null
    $stagedArchive = Join-Path $temp $archiveName
    Compress-Archive -LiteralPath $app -DestinationPath $stagedArchive
    Move-Item -LiteralPath $stagedArchive -Destination $archive
    $hash = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
    "$hash  $archiveName" | Set-Content -LiteralPath "$archive.sha256" -Encoding ASCII
    Write-Host "Package: $archive"
}
finally {
    $env:PATH = $originalPath
    Pop-Location
    Remove-Item -LiteralPath $temp -Recurse -Force
}
