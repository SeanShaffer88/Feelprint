# Verification - December 4, 2026

Project: Feelprint on Windows; source-based installation with Python 3.15.2 and FFmpeg.

## Passed

- `python test_feelprint.py`: 5 tests passed. Generated 240 x 120 lossless reference/build clips at 10 fps, known 10/12 px per unit scales and a known 0.2-second event offset. Decoded white-square pixel centers match ground-truth marks. Correctly normalized paths have zero difference; deliberately using a 10 px/unit build scale gives +1.8 units. Variable frame spacing survives extraction. Invalid scale, missing event mark and missing input give structured errors. Repeated compare output is identical.
- `cmd.exe /c Feelprint.cmd --no-browser --port 18767`: starts the Windows launcher successfully, serves the same application used by the normal browser-opening launcher.
- `node test_browser.cjs`: passed through an isolated headless Chrome using the launcher-served UI. Uploaded both generated clips; clicked manual image marks and independent two-point scale calibrations; set separate event frames; compared known results; scrubbed aligned frames; exercised quarter-speed playback; saved and restored; downloaded and parsed a report; loaded the controlled demo; checked a 780 px viewport for horizontal overflow; rejected a token-free write; no JavaScript runtime errors.
- `cmd.exe /c FeelprintCLI.cmd compare fixtures\controlled-project.json --output fixtures\launcher-report.json`: exit 0, output equals the exact controlled Python report.
- `cmd.exe /c FeelprintCLI.cmd compare fixtures\invalid.json`: exit 1 with one JSON error object.
- `node --check app.js` and Python compile check passed.

Generated evidence files are local outputs; run the tests to regenerate them. The synthetic UI screenshot is published at `docs/images/feelprint.png`.

## Evidence

- `fixtures\controlled-project.json`: ground-truth project.
- `fixtures\known-report.json`: exact CLI measurement report.
- `fixtures\browser-export.json`: report downloaded through the UI, with real mouse landmark precision.
- `fixtures\browser-check.json`: browser test result.
- `fixtures\desktop-check.png`, `fixtures\compact-check.png`: headless UI screenshots. Desktop screenshot visually reviewed.
- `fixtures\launcher-report.json`: report produced through the Windows CLI launcher.

Reference VideoToFrames source used: `..\VideoToFrames\VideoToFrames.ps1`. No edits made there. SHA256 observed: `6AED8C472834874E5202F6E880AAB15545D2C7CF5F603BD30CDE808BE8D21FA5`. Existing local JSON interface is compatible with the upstream 1.0.0 interface supplied in this chat; no upstream fetch or modification was needed.

## Not verified / limits

No actual reference footage, game build, live desktop input or Tidewright sample was used. The normal launcher's default-browser opening branch is implemented but intentionally not executed on the shared desktop; its no-browser branch was tested. This is a source-based Windows application using installed Python and FFmpeg, not a standalone executable or installer. Manual marks and independent distance scales are required; camera transforms and automatic tracking are outside this version. Reported motion cannot identify inputs or physics. Sparse marks are interpolated and clearly labeled; path length is a sampled lower bound. The demo and tests contain only generated footage.
