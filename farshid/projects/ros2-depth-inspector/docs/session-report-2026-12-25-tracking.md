# Session report — RealSense vs OAK-D depth, OAK depth fix, multi-cue object tracking

Date: 2026-12-25 (11:30 CET)
Project: /run/media/farshid/50gb/ros2  (NTFS partition nvme0n1p4 "50gb", mounted with
`udisksctl mount -b /dev/nvme0n1p4`; the configured report folder /home/farshid/win-d is
still the empty root-owned /media/share-drive and not writable, so the report is saved here)

## 1. Hardware state found in this session

| Device | USB | Notes |
|---|---|---|
| Intel RealSense D415 | `8086:0ad3` on bus 8 (USB 3.2) | measured 97.7–98.1 % valid depth, `rs.context().devices` lists it — BUT after many open/close cycles it stopped re-enumerating in pyrealsense2 (still visible in `lsusb`). Needs a physical re-plug before the next live run. |
| Luxonis OAK-D | **not on USB** (`lsusb | grep 03e7` empty the whole session) | the depthai driver cannot start and no `/oak/*` topics exist. Nothing could be measured on the real OAK-D. |
| Laptop camera | `30c9:011c` | only for the old 3-panel viewer |

## 2. Why the RealSense D415 depth is better than the OAK-D here (confirmed, docs/realsense.md)

1. **Active IR projector** in the D415 textures blank walls → stereo always has something to
   match → 97.7–98.1 % valid, smooth plane. The OAK-D (DM1098OAKD_WIFI, original OAK-D) is
   **passive stereo, no projector** → on a white/blue wall + indoor light it gives 40–60 % valid,
   speckle, bands. Physics, not a bug.
2. Depth resolution/alignment: D415 depth is 1280x720 aligned to 1080p colour (smooth, no
   alignment errors); OAK fullres upscales 1280x800 to 4000x3000 (`Stereo alignment error: 1`),
   1080p mode avoids that.
3. Librealsense post-processing is on by default; the depthai ROS driver only did what was set.

## 3. OAK-D depth fix (code ready; measurement blocked by missing camera)

`viewer/oak_object_inspector.py::_stereo_block()` now generates these driver parameters for the
stereo node (for both `1080p` and `fullres` modes):

    i_width/i_height: 1280x800
    i_enable_spatial_filter: true, iterations 2, hole_filling_radius 2
    i_enable_temporal_filter: true, alpha 0.4, delta 20, persistency VALID_2_IN_LAST_4
    i_enable_speckle_filter: true, range 50
    i_enable_threshold_filter: true, 300–8000 mm
    i_lr_check: true, i_lrc_threshold: 10
    i_subpixel: true

When the OAK-D is plugged in: `bash start_inspector.sh` (driver params regenerated in
~/.cache/oak_inspector/params_1080p.yaml), then measure valid-% as in docs/depth-diagnostics.md.
Also kept: `velocity/i_depth` fallbacks in the tracker for sparse OAK depth (depth band + colour
fused mask; temporal median of the object distance).

## 4. Multi-cue tracking (SIFT + multi-colour HSV + NCC + Kalman + depth)

New shared module `viewer/object_tracker.py` (`MultiCueTracker`, `BoxKalman`), used by BOTH
inspectors (`realsense_object_inspector.py`, `oak_object_inspector.py`); old depth-blob
`track_depth()` and the intermediate tracker were removed from the app files.

Per frame:
- **Depth** — band around the object distance inside the Kalman-predicted box; connected
  components scored by overlap; component > 1.7× predicted box area rejected (same-depth wall
  flooding the window → box no longer grows to the frame).
- **HSV colour** — 30×16 H-S histogram back-projection of all object colours (multi-colour),
  fused with the depth band; switched OFF when the median back-projection inside the box and in
  the ring around it have < 40/255 contrast (blank/shaded wall).
- **SIFT** — template crop (25 % padding), BFMatcher knn 0.78, RANSAC affinePartial2D, needs
  ≥ 12 inliers and inlier/good ≥ 0.25; every 10th frame validation, whole-frame re-acquisition
  after 2 missed frames; rebuilds the templates on confident re-acquisition.
- **NCC** — gray template match at 3 scales; only when the template is textured (mean |Sobel|
  ≥ 6, std ≥ 8) and the peak beats the second peak by ≥ 0.03 (blocks fake 0.9+ matches on a
  featureless wall).
- **Kalman** `cv2.KalmanFilter(8,4)` on (cx, cy, w, h, vcx, vcy, vw, vh): predicts the box,
  smooths measurements, carries the box through short occlusions (velocity ×0.55 per frame),
  snaps (reset) on a genuine jump (IoU < 0.15).
- Fusion order: `depth+color > depth > color > SIFT > NCC > hold`. Plausibility: area
  0.30–1.7×, aspect 0.45–2.2×, centre shift ≤ 0.22.
- Hold / lost: no cue → Kalman prediction held, distance re-measured only within ±20 % of the
  previous distance; `lost` only after 45 frames with no cue AND no matching depth; clears
  itself when matching depth returns; after 90 frames lost the distance re-anchors to the depth
  in the box. `z_measured` flag stops a stale prior mask from zeroing the measurement.
- `analyze()` in both apps now accepts `priormask` (fallback to unfiltered if it removes too
  much) — object statistics stay on the tracked pixels.

## 5. ROS 2 integration (`viewer/ros_track_publisher.py`)

Both apps publish every tracked result on:
- `/object_inspector/track` — std_msgs/String JSON (distance, centroid_xyz, bbox, colour, cue
  source, lost/held, tracker name)
- `/object_inspector/track/bbox` — std_msgs/Float32MultiArray [x0,y0,x1,y1] normalised
- `/object_inspector/track/centroid` — geometry_msgs/PointStamped (frame
  `camera_color_optical_frame` for RS, `oak_rgb_camera_optical_frame` for OAK)
- `/object_inspector/track/distance` — std_msgs/Float32

Own daemon thread + rclpy node; launcher `start_realsense_inspector.sh` now sources
`/opt/ros/lyrical/setup.bash` when present (venv rclpy needed `pip install empy==3.3.4 pyyaml
lark` — installed). Without ROS sourced the publisher silently stays off.

## 6. Verification actually executed

| Check | Result |
|---|---|
| `tests/test_tracker.py` (venv cv2 5.0 and /usr/bin/python3 cv2 4.10) | **ALL TESTS PASSED**: diff-depth move IoU 0.92; same-depth wall 0.96; flat plane 1.00 no expansion; jump recovered by SIFT; approach 0.92 (z err 30 mm); 4-frame occlusion 0.96; real D415 wall fixture IoU 1.00, z 1804 ± 4 mm, lost 0 |
| Real D415 saved wall capture (`fixtures/wall_d415_1080p.npz`, 6 frames) | hold, IoU 1.00, no lost, z stable |
| D415 live loop (grabber + tracker + analyze, 30 fps, 358 frames) | box IoU 1.00, source hold throughout, no drift |
| RS app `--selftest` (when scene was clear) | 60–90 live updates / 5 s, box on selection, dist 1.805–1.807 m, source hold; ROS topics visible (`/object_inspector/track`, `/centroid` PointStamped, `/distance` 1.003 m echoed) |
| OAK app `--no-driver --selftest` with synthetic OAK publisher (`fake_oak.py`: 1280x720 RGB, 58 %-valid noisy 16UC1 depth, moving textured object) | **SELFTEST_OK**, 122 live updates, dist 1.399 m, box follows object, lost=False, source depth+color, ROS topics live |
| OAK real camera | NOT possible — device absent from USB |
| D415 after many cycles | pyrealsense2 lists 0 devices (still on lsusb) → needs re-plug |

Known environment quirks seen:
- D415 needs ~10–20 s to re-enumerate after a process closes the pipeline; after dozens of
  open/close cycles it can stay stuck until re-plugged.
- A killed process while streaming can leave the D415 stuck until its watchdog / re-plug.
- `win-d` (/media/share-drive) is an empty root-owned dir — reports cannot be written there.

## 6b. Dual window (follow-up request: both depths in one window with tracking)

`viewer/dual_object_inspector.py` + `start_dual_inspector.sh` (sources ROS, venv python):
left = RealSense D415 RGB + depth, right = OAK-D RGB + depth (ROS 2 topics, decoded from msg.data
without cv_bridge). Drag on any of the 4 views -> per-camera MultiCueTracker, box on RGB+depth,
big distance + cue name. OAK driver auto-start (if device on USB, `/oak/*` silent) via
`viewer/oak_driver_params.py` (shared stereo filter YAML); `--no-oak-driver` disables.

Verified `start_dual_inspector.sh --selftest`:
- D415 live + `tests/fake_oak.py` (local synthetic OAK): `DUAL_SELFTEST_OK`, stage1 {'rs': True, 'oak': True},
  rs live_updates=140 dist=1.807 bbox unchanged source=hold lost=False;
  oak live_updates=52 dist=1.40 bbox followed object source=depth+color lost=False.
- D415 live only (no OAK on USB): rs 163 updates, 1.858 m, hold, lost=False; oak 0 updates,
  header/status show the OAK is absent. Screenshot (both live, fake OAK):
  screenshots/dual_inspector_ui.png.

## 6c. Re-test with BOTH cameras connected + measured OAK filter sweep + shared framework doc

State: D415 on bus 6, OAK-D (03e7:2485) on bus 7; both live.

OAK-D stereo filter sweep (real device, same ~1.2 m scene, 8 s per config, aligned 1920x1080):

| config | fps | valid% | ROI valid% | ROI median | ROI sigma |
|---|---|---|---|---|---|
| raw | 22.5 | 57.3 | 70.5 | 1216 mm | 89 mm |
| temporal + threshold | 11.9 | 64.4 | 76.2 | 1197 mm | 79 mm |
| spatial(1) + threshold, 1280x720 | 10.8 | 65.4 | 78.0 | 1200 mm | 80 mm |
| **spatial(1) + temporal + threshold (new default)** | **7.6** | **72.8** | **82.9** | 1198 mm | 79 mm |
| spatial(1) + speckle + threshold | 5.3 | 54.8 | 73.4 | 1190 mm | 79 mm |
| spatial(1) + temporal + speckle + threshold | 4.6 | 61.4 | 78.6 | 1192 mm | 79 mm |
| spatial(2)+temporal+speckle+lr+threshold (first version) | 3.2 | 64.5 | 82.2 | 1182 mm | 80 mm |
| spatial(2) + threshold | 5.0 | 67.7 | 82.2 | 1191 mm | 80 mm |

=> `oak_driver_params.stereo_block()` (shared by the OAK inspector and the dual app) changed to
spatial 1 iteration + temporal + threshold + subpixel; speckle and left-right check removed
(no accuracy gain, lower fps/coverage on this unit; LR check on/off identical).

Re-tests (real hardware, dark perforated mesh held close — hard scene for IR stereo, 6-18 % ROI
valid for BOTH sensors):
- OAK inspector `start_inspector.sh --selftest`: SELFTEST_OK, 51 live updates, 0.843 m, lost=False
  (cue sift), depth 7.5 fps with the new chain; driver auto-started/stopp
- RealSense inspector `--selftest`: SELFTEST_OK, 74 live updates, 0.428 m, lost=False (cue sift).
- Dual inspector `--selftest` with both real cameras: stage1 {'rs': True, 'oak': True};
  rs 57 updates 0.437 m sift lost=False; oak 57 updates 0.913 m hold lost=False; DUAL_SELFTEST_OK;
  screenshot screenshots/dual_inspector_ui.png (OAK header 11.5 fps, depth 73 % valid,
  7.7 depth fps). Dual selftest grace for the OAK driver boot raised 4 -> 14 s.
- `tests/test_tracker.py`: ALL TESTS PASSED.

Framework: new `docs/framework.md` (shared modules + app matrix); OAK inspector now also uses
`oak_driver_params.usb_present/driver_running/start_driver/stop_driver` (no inline driver code).

## 6d. OAK-D-LITE ("mini") swap — model-aware framework

Connected board now reports `OAK-D-LITE` via depthai SDK (IMX214 colour 4208x3120, 2x OV7251 mono
640x480 max, 75 mm baseline, USB SUPER). Code updated:
- `oak_driver_params.detect_oak_model()` (depthai SDK or venv-python subprocess, cached) +
  `model_cfg()` per-model stream limits; `params_yaml(res, model)` / `start_driver(res, model)`
  pass `camera_model:=<MODEL>` and write `params_<res>_<model>.yaml`.
- OAK-D-LITE: RGB 1920x1080, **stereo 640x400** (1280x800 impossible with OV7251), fullres 4208x3120.
- OAK inspector + dual inspector detect the model, pass it to the driver, show it in the UI
  (window title / column header / view chips). Dual selftest grace for auto-start raised to 24 s
  (5.5 s SDK detection + ~6-8 s driver boot).
- Tracker fix exposed by the Lite's sparse depth: `_pick_cc` now scores CCs by IoU with the
  predicted box (a 72x21 px speck no longer wins) and Kalman w/h measurement noise raised to 2e-2
  (slow size adaptation, stops shrink ratchet).

Real-hardware tests on the OAK-D-LITE + D415:
- OAK inspector selftest: SELFTEST_OK, 69 live updates, 0.424 m, lost=False, RGB 1920x1080
  ~22 fps, aligned depth 1920x1080 ~22 fps; ROI valid 11 % (close laptop scene), box unchanged.
- Dual selftest (both real): rs 63 updates / 2.223 m / sift / lost=False; oak 50 updates /
  0.445 m / hold / lost=False; header `OAK-D-LITE · 10.0 fps · depth 47% valid · 10.0 depth fps`.
- Driver log: `Device type: OAK-D-LITE`, `Driver ready!`.
- `tests/test_tracker.py`: ALL TESTS PASSED (approach IoU 0.83, rest unchanged).
- App left running on the desktop for the user (dual window, both cameras live).

## 7. Files changed / added

    viewer/object_tracker.py              NEW  shared MultiCueTracker + BoxKalman (+ tests helpers)
    viewer/ros_track_publisher.py         NEW  ROS 2 publisher (4 topics)
    viewer/dual_object_inspector.py       NEW  both cameras RGB+depth in one window + tracking
    viewer/oak_driver_params.py           NEW  OAK driver YAML (filtered stereo) + start/stop helpers
    docs/framework.md                     NEW  shared framework overview (module x app matrix)
    start_dual_inspector.sh               NEW  launcher for the dual window (sources ROS, venv python)
    tests/fake_oak.py                     NEW  synthetic /oak/* publisher for tests without OAK hardware
    viewer/realsense_object_inspector.py  tracker import, Analyzer wiring, analyze(priormask), ROS pub
    viewer/oak_object_inspector.py        same + priormask in analyze, full stereo filter chain, ROS pub
    start_realsense_inspector.sh          sources ROS when present (publisher opt-in)
    tests/test_tracker.py                 NEW  regression suite (no camera)
    tests/fixtures/wall_d415_1080p.npz    NEW  real D415 blank-wall frames
    docs/realsense.md, docs/object-inspector.md, README.md   updated

## 8. Next steps on the hardware

1. **Re-plug the RealSense D415** (USB-C, USB3 port), verify:
   `/home/farshid/.venv/bin/python -c "import pyrealsense2 as rs; print([d.get_info(rs.camera_info.name) for d in rs.context().devices])"`
2. **Plug the OAK-D** (data USB-C cable, USB3 port); `lsusb | grep 03e7` must show a device.
   Then `bash /run/media/farshid/50gb/ros2/start_inspector.sh` (starts the driver with the new
   filters) and run `--selftest`; record valid-% and compare with the old 50–60 % baseline.
3. Optional next depth experiments on OAK: `stereo.i_use_neural_depth` if the board reports
   support, manual equal exposure on left/right mono, external IR texture projector.
