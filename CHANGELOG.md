# Changelog

## 0.2.1

- Added a Windows installer, `Feelprint-Setup-0.2.1.exe`. It installs Feelprint for one user. It adds Start Menu shortcuts and an optional desktop shortcut.
- Added a portable ZIP, `Feelprint-0.2.1-portable.zip`. Extract it and run `Feelprint.cmd`. It needs no install step.
- The release workflow builds the installer and the portable ZIP. It checks the portable ZIP like the source ZIP. `SHA256SUMS.txt` lists one checksum per release file.
- Python and FFmpeg stay as run-time needs. No file in this release bundles them.

## 0.2.0

- Removed the sibling VideoToFrames checkout. Feelprint now calls FFmpeg directly to extract frames.
- Removed the Windows PowerShell run-time need. Python and FFmpeg are the only run-time needs.
- The release workflow no longer checks out a second repository. The source ZIP stays one self-contained package.

## 0.1.0

- Added a tag-driven release workflow, versioned source ZIP, checksums and archive verification.
- Added a local two-clip comparison workbench for one dash, jump or landing.
- Added independent scale calibration, landmark marks and event alignment for each clip.
- Added frame stepping, an aligned trajectory overlay, adjustable viewing speed and motion differences.
- Added local save/restore, a synthetic demonstration and a footage-free JSON report.
- Added deterministic JSON import/compare commands using the existing VideoToFrames extractor unchanged.
- Preserved video presentation timestamps, including variable frame rates, and labeled interpolation and video-only measurement limits.
- Checked controlled positions, scale differences, event offsets, frame timing and the actual browser workflow with an isolated headless Chrome session.

Known limits: annotation is manual; fixed-camera clips work best. This version cannot recover inputs or physics and has not been checked against real game footage.
