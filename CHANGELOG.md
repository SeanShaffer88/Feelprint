# Changelog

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
