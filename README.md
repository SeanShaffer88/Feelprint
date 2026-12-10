# Feelprint

Compare two clips of a game move to see how their motion differs.

**On this page:** [Start here](#start-here) · [Screenshots](#screenshots) · [Guide](#help-and-reference) · [Changelog](CHANGELOG.md)

## Start here

The release provides source, not a ready-to-run app. Follow the Windows setup steps to compare a jump, dash, or landing.

[Downloads](https://github.com/SeanShaffer88/Feelprint/releases)

## Download

Get the latest Windows source ZIP and SHA256 checksum from [Releases](https://github.com/SeanShaffer88/Feelprint/releases/latest). Extract it and follow the setup below. Python, FFmpeg and the sibling VideoToFrames dependency are required; the ZIP is not a standalone executable.

## Screenshots

![Two game clips compared in Feelprint](docs/images/feelprint.png)

## Help and reference

<details>
<summary>Usage and troubleshooting</summary>

A local Windows tool for comparing one dash, jump or landing in two video clips. Select a point on the character in each clip, mark its position over time, calibrate each clip independently and align one visible event. The overlay and report describe observable screen motion.

![Feelprint comparing controlled motion clips](docs/images/feelprint.png)

## Set up on Windows

Requirements:

- Python 3.10 or newer. The application uses only the Python standard library.
- FFmpeg 6 or newer, with ffprobe.exe in the same directory.
- Windows PowerShell 5.1 or newer.
- [VideoToFrames](https://github.com/SeanShaffer88/VideoToFrames), checked out beside Feelprint.

Clone both repositories into the same parent folder:

```powershell
git clone https://github.com/SeanShaffer88/Feelprint.git
git clone https://github.com/SeanShaffer88/VideoToFrames.git
cd Feelprint
```

Expected layout:

```text
YourProjects/
  Feelprint/
    Feelprint.cmd
    feelprint.py
  VideoToFrames/
    VideoToFrames.ps1
```

Feelprint defaults to `C:\FFmpeg\bin\ffmpeg.exe`. If FFmpeg is elsewhere, set its executable path in the current PowerShell session before starting:

```powershell
$env:FEELPRINT_FFMPEG = "D:\Tools\ffmpeg\bin\ffmpeg.exe"
.\Feelprint.cmd
```

`ffprobe.exe` must be beside `ffmpeg.exe`. Nothing is downloaded by the application and no footage is uploaded.

## Run

Double-click **Feelprint.cmd**. It starts a server on `127.0.0.1:8767` and opens your default browser. Keep the console open; close it or press Ctrl+C to stop. If the port is busy, use `Feelprint.cmd --port 8768`. For unattended work use `Feelprint.cmd --no-browser --port 8768`.

The Windows launchers use `FEELPRINT_PYTHON` when set, otherwise an existing `C:\Python315\python.exe` or user Python314 installation, then `python.exe` on PATH. To select another Python installation:

```powershell
$env:FEELPRINT_PYTHON = "D:\Python\python.exe"
.\Feelprint.cmd
```

These variables affect the current process and its children. No global settings or packages are changed. VideoToFrames is called with a process-only PowerShell execution-policy override; the saved execution policy is unchanged.

The existing `..\VideoToFrames\VideoToFrames.ps1 -Video ... -Format png -FFmpegPath ... -Json` interface is reused without changes. Canonical upstream: https://github.com/SeanShaffer88/VideoToFrames. Extraction operates on a Feelprint-owned copy, not beside the original footage.

## First comparison

1. Choose a short reference video and a video from your build. Supported uploads: MP4, MOV, MKV, AVI, M4V and WebM. Limits: 100 MiB, 60 seconds, 1800 decoded frames, 1920 pixels per side. Extraction can take a while. Trim a separate local copy if necessary.
2. Name the event and shared scale unit. Prefer a fixed camera and a consistent point such as the character's center or feet. Each clip has its own landmark label, pixels-per-unit scale and event frame.
3. Set scale independently in each image: click **Set scale**, then two image points exactly one shared unit apart. You can enter the exact pixels-per-unit value instead. A two-point calibration measures distance only, not camera angle or rotation.
4. Scrub each clip with its frame slider, number input or Previous/Next buttons. Click the same landmark in each frame you want to annotate. Click **Use frame as event** on the corresponding visible event in each clip. The event frame must have a mark; at least two marks per clip are required. Mark every frame for the best trace; sparse marks use linear interpolation. **Remove mark** corrects mistakes.
5. Click **Compare marks**. The event marks become aligned time zero and position zero. The teal reference and amber build traces share scale and orientation (+Y up). The aligned scrubber steps through the union of decoded frame timestamps in the overlapping marked interval. Each panel displays its nearest decoded frame and exact video time. The overlay ring follows interpolated annotations, not an automatic tracker. Quarter/half-speed viewing changes playback time only.
6. Inspect build-minus-reference marked span, sampled path and source video event offset. Marked span is the time between your first and last marks, not automatically inferred action duration. The source event offset is an alignment quantity, not input latency. Reports also include net travel, per-frame aligned positions and separation, and whether each position was estimated.
7. **Save locally** stores the working project at `data\project.json`; **Restore saved work** reloads it. **Export report JSON** downloads measurements to your browser's local download location. Reports contain no footage. Only one saved working project is supported; copy its JSON file to retain additional sessions.

**Open controlled demo** loads a locally generated synthetic motion example. Generate it once with `python test_feelprint.py` before using the button. It has scales of 10 and 12 pixels/unit, a 0.2-second event offset, and matching normalized travel. It never loads commercial reference footage. If the demo files are missing, run the test command below to regenerate them.

## Deterministic JSON CLI

From this directory (or use FeelprintCLI.cmd with the same arguments):

```powershell
python feelprint.py import "C:\Videos\own-dash.mp4"
python feelprint.py compare fixtures\controlled-project.json --output report.json
```

Each non-server command writes one JSON object to stdout: `{ "ok": true, "result": ... }`, or `{ "ok": false, "error": ... }` with exit code 1. For a fixed project, compare output has no wall-clock timestamps and is deterministic. Import emits frame presentation times, dimensions and a content-addressed local clip ID. Reimporting the same bytes reuses cached frames.

A project contains `schema`, `event_name`, `unit`, `reference` and `build`. Each track contains `clip` (the import result), `event` (zero-based decoded frame index), positive `pixels_per_unit`, a `landmark` label and `marks` mapping zero-based frame strings to `[x,y]` in original image pixels. Run `python test_feelprint.py` to generate `fixtures\controlled-project.json` as a complete example. Clip paths are relative to the Feelprint data directory; moving project JSON alone does not move its images. The compare CLI can operate on project metadata without opening the footage.

## Limits and local files

This version requires manual landmark annotation and calibration. It does not infer controls, physics, animation state, input lag, collision timing or invisible intent. Camera movement, zoom, perspective and inconsistent landmarks can invalidate comparisons. Sparse sampled path length underestimates curved paths. Timestamps come from FFprobe presentation time, normalized to the first decoded frame; variable frame rates are preserved. The report includes original relative video time, not the player's viewing clock. A video with missing or non-increasing timestamps is rejected.

All copies, extracted PNGs and the working project stay in `Feelprint\data`. Cache files can be large and are retained until you deliberately remove them. Keep private footage out of shared archives. The server binds only to loopback and requires a per-run token for writes. Do not expose it through a proxy. The application has no telemetry, external assets or game integration. Verification used synthetic footage; real game footage and a visible interactive Windows session have not been verified. See [VERIFICATION.md](VERIFICATION.md) for the checks and [CHANGELOG.md](CHANGELOG.md) for changes. Local caches, generated fixtures and saved work are excluded from Git.

## License

[MIT](LICENSE). VideoToFrames and FFmpeg are separate dependencies with their own licenses.

## Release workflow

`.github/workflows/release.yml` tests and packages every main-branch push. Pushing a version tag such as `v0.1.0` also publishes the verified Windows source ZIP and `SHA256SUMS.txt`. The tag must match `VERSION`, and `release-notes/<tag>.md` must exist. Existing releases are never overwritten automatically.

Maintainers: update `VERSION`, the changelog and versioned release notes; commit and push main; wait for the Release workflow to pass; then create and push the matching tag. The package includes tracked source, licenses, docs and a `BUILD-INFO.json` manifest. Local footage, fixtures, caches and development node_modules are excluded.

Local packaging, after committing changes:

```powershell
python test_feelprint.py
python scripts/package_release.py
python scripts/verify_release.py dist/Feelprint-0.1.0-windows-source.zip --project fixtures/controlled-project.json
```

</details>

<details>
<summary>Build, tests and automation</summary>

## Verification

```powershell
python test_feelprint.py

# Optional browser checks: install development dependencies only.
npm ci --prefix .qa
.\Feelprint.cmd --no-browser --port 18767
# In a second terminal, from the Feelprint directory:
node test_browser.cjs
```

The Python checks generate lossless controlled clips and a variable-frame-rate clip inside `fixtures`, then invoke the real import and compare CLI. They validate extracted pixel centers, known 0.2 s alignment, independent scale normalization, a deliberate 1.8-unit travel difference, interpolated samples, repeatable JSON, and structured failure exits. `fixtures\known-report.json` is the exact controlled result.

Browser verification uses project-local development dependencies installed by `npm ci --prefix .qa`. It needs a Feelprint server at port 18767 (`Feelprint.cmd --no-browser --port 18767`), plus Google Chrome at `C:\Program Files\Google\Chrome\Application\chrome.exe` (the path currently used by the test harness). It uses an isolated headless browser, uploads both fixtures, clicks marks and calibration points, aligns events, scrubs, plays, saves/restores, downloads JSON, loads the demo, checks compact layout and checks that writes require a session token. Screenshots and `browser-export.json` are under `fixtures`. Mouse-based coordinates are checked within 0.1 unit, allowing subpixel rounding; exact numerical assertions use CLI fixtures.

</details>
