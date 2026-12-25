# RealSense D415 — device facts, app, and why it beats the OAK-D on this scene

## Device (read with pyrealsense2 2.59.2)

| Item | Value |
|---|---|
| Model | Intel RealSense D415 (USB PID 0x0AD3) |
| Serial | 002422060771 |
| Firmware | 5.17.0.10 |
| USB | 3.2 (5000 Mbps link) |
| Colour stream | 1920x1080 @ 30 fps, BGR8 (also 1280x720 etc.) |
| Depth stream | 1280x720 @ 30 fps, Z16 (uint16 **millimetres**), 848x480 @ 90 fps optional |
| Depth alignment | `rs.align(rs.stream.color)` → depth warped to the colour frame; intrinsics then belong to the colour frame |
| Aligned intrinsics (1920x1080) | fx 1373.24, fy 1373.04, cx 947.79, cy 532.21 (inverse Brown-Conrady model) |
| Measured on the same scene as the OAK test | **97.7 % valid**, smooth plane, 30 fps — vs OAK-D 40–60 % valid, speckled |

## The app: `viewer/realsense_object_inspector.py` (+ `start_realsense_inspector.sh`)

Single file, pyrealsense2 + PyQt6, **no ROS required**. It is the same inspector as the OAK version
(same measurement engine `analyze()`, same shared multi-cue tracker `viewer/object_tracker.py`,
same UI, same recording) with the ROS/depthai bridge replaced by `RealSenseGrabber` (a daemon
thread running a `rs.pipeline` with `rs.align(rs.stream.color)`).

* Colour 1920x1080 @ 30 fps + depth aligned to colour 1920x1080 (from the 1280x720 depth sensor).
* Drag/click to select → live distance, 3-D geometry, colour stats, multi-cue tracking.
* Tracker = depth band + HSV colour back-projection + SIFT + NCC + Kalman (README section 7);
  on a featureless wall it holds the box and keeps measuring the distance instead of expanding
  the box to the frame.
* ROS 2: optional — when the launcher can source `/opt/ros/lyrical/setup.bash` the tracked
  result is published on `/object_inspector/track` (+ `/bbox`, `/centroid`, `/distance`), frame
  `camera_color_optical_frame`. Not sourced -> publisher silently off.
* Regression test without a camera: `tests/test_tracker.py` (includes a real D415 blank-wall
  capture, `tests/fixtures/wall_d415_1080p.npz`).
* Recording: H.264 colour (rgb.mp4) + lossless FFV1 16-bit depth (depth.mkv) + frames.jsonl.
  Measured at 1080p: 94 frames in 5.6 s (~17 fps) while recording.
* CLI: `--color-res 1920x1080`, `--depth-res 1280x720`, `--fps 30`, `--out DIR`, `--selftest`.

Runtime: `/home/farshid/.venv/bin/python` (venv with `pyrealsense2`, `PyQt6`, `cv2` 5.0 headless,
`numpy`). The system `/usr/bin/python3` has no pip; the venv is the cleanest way to get pyrealsense2
without sudo.

Selftest (verified): `SELFTEST_OK`, 122 live updates in ~5 s, tracking lost=0, recording
94 frames → rgb.mp4 1920x1080 h264 + depth.mkv 1920x1080 ffv1 gray16le.

## Why the RealSense depth is so much better than the OAK-D here

1. **Active IR illumination.** The D415 has an IR pattern projector: it projects artificial texture
   onto blank walls, so the stereo matcher always has something to correlate → dense depth on a
   featureless white wall (97.7 % valid). The OAK-D (original "OpenCV AI Kit" OAK-D, model
   `DM1098OAKD_WIFI`, IMX378 colour + 2× OV9282 stereo) is **passive stereo — no projector**: on the
   same blank wall + lamp glare it produced 24–60 % valid pixels, mostly speckle and streaks, with
   horizontal banding. On a textured object (held red card) the OAK gave 0.70 m ± 1.6 cm (std) —
   the hardware is fine; the scene simply has no texture for passive stereo.
2. **No resolution mismatch.** D415 depth is computed at 1280x720 and aligned to the 1080p colour
   frame (1.5x, smooth). The OAK RGBD pipeline computes 1280x800 depth and aligns it to the RGB
   frame; in the "fullres" 12 MP configuration that became a 3.1x upscale to 4000x3000 with
   `Stereo alignment error: 1, trying to recover` and `inputAlignTo is distorted`, which is
   interpolated noise (visible in the app as the awful streaky map).
3. **Default post-processing.** Librealsense runs the depth through its own spatial/decimation
   pipeline by default, whereas depthai only does what you enable. Enabling the OAK spatial filter
   got 50 % valid — still limited by point 1.
4. **Different stereo geometry.** D415: 55 mm baseline, 69.4°x42.5° FOV, rolling-shutter depth,
   optimum ~0.3–3 m. OAK-D: 75 mm baseline, wider FOV, global-shutter mono — better for fast
   motion/far range *when the scene has texture*.

## How to get the most out of the OAK-D

- **Give it texture.** Point it at objects with structure (text, furniture, patterned surfaces),
  keep the lamp out of the frame (glare wipes the exposure), distance 0.4–4 m. It cannot be as
  clean as the D415 on a bare wall — that is physics, not a bug.
- **Add light if you must use a wall**: an external IR projector / patterned IR LED (or the
  successor OAK-D Pro which has an IR laser) gives active stereo.
- **Settings that helped (measured)**: 1920x1080 colour + 1280x800 stereo aligned at 1080p,
  spatial filter + threshold filter (300–8000 mm) → ~50 % valid at 12 fps (vs 43 % unfiltered at
  22 fps). Avoid the 4000x3000 mode (device stress, alignment errors).
- **Possible next step**: the driver has `stereo.i_use_neural_depth: true` with models
  `NEURAL_DEPTH_SMALL/MEDIUM/LARGE`; check `dai.Device.isNeuralDepthSupported()` with the camera
  connected — if supported on this RVC2 unit it can fill textureless areas from a learned prior.
- **Exposure**: avoid mismatched exposure between left/right mono cameras in mixed lighting
  (manual exposure for both, same value) — a bright lamp in frame can diverge them.
- Clean the stereo lenses (smudges act like glare) and make sure the protective film is off.
- Firmware: RVC2 firmware ships inside the depthai library; 3.13.0 is the latest (pip + ROS apt),
  so nothing to flash.

## Improvement notes added with the multi-cue tracker (OAK depth + tracking)

* **OAK-D depth fix (`oak_driver_params.stereo_block()`, used by the OAK and dual apps)**:
  a sweep on the real OAK-D (same scene, sequential configs) gave:
  raw 22.5 fps / 57.3 % valid (70.5 % in ROI) → spatial(1 it)+temporal+threshold
  **7.6 fps / 72.8 % valid (82.9 % ROI)**, ROI sigma 79 mm; spatial(2)+threshold 5.0 fps /
  67.7 %; spatial+temporal+speckle+lr_check 3.2 fps / 64.5 %; temporal+threshold only 11.9 fps /
  64.4 %. So the default is spatial(1 iteration, hole radius 2) + temporal (alpha 0.4, delta 20,
  persistency VALID_2_IN_LAST_4) + threshold 0.3–8 m + subpixel; speckle and LR check are left
  out (they cost fps/coverage on this unit). Full table: docs/depth-diagnostics.md §6.
* **Tracking used to find depth**: object depth is now the median of the tracked object box only
  (plus a 3-frame median, and only inside ±20 % of the previous distance while the tracker is
  coasting), instead of relying on the raw ROI histogram. Depth is also used as a cue (see
  README section 7).
* **D415 quirk**: after a program closes the pipeline the device can take 10–20 s to
  re-enumerate (`No device connected` in between) — wait and retry; the app itself handles it
  by showing the error in the status bar.

## Dual Object Inspector (both cameras in one window)

`viewer/dual_object_inspector.py` + `start_dual_inspector.sh` — one window with the D415 and the
OAK-D side by side, each showing RGB + colourised aligned depth, each with its own drag-to-select
multi-cue tracking (shared `object_tracker.py`) and a big distance readout under the column.
The OAK feed is subscribed directly from `/oak/rgb/image_raw` and `/oak/stereo/image_raw` in the
same venv process (ROS sourced by the launcher; no cv_bridge — Image messages are decoded from
`msg.data`). If no `/oak/*` images arrive within 4 s and a Luxonis USB device (vendor 03e7) is
present, the app auto-starts `depthai_ros_driver` with `viewer/oak_driver_params.py`
(`--no-oak-driver` disables it). Without a RealSense device the left column shows the error text.

Selftest (`start_dual_inspector.sh --selftest`): with the D415 on the blank wall + `tests/fake_oak.py`
publishing a synthetic 1280x720 OAK stream — `DUAL_SELFTEST_OK`, RS 140 updates / 1.807 m / hold /
lost=False, OAK 52 updates / 1.40 m / depth+color / lost=False; with the fake OAK stopped only the
RS column is tracked (163 updates) and the OAK column reports the device is absent.
Screenshot: `screenshots/dual_inspector_ui.png`.
