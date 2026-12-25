# Shared framework (viewer/ modules used by all three apps)

Three apps sit on one small shared framework so that RealSense and OAK-D behave the same and a
fix in one place reaches both cameras:

| Module | Role | Used by |
|---|---|---|
| `object_tracker.py` | `MultiCueTracker` + `BoxKalman`: depth band + HSV colour back-projection + SIFT + NCC + Kalman, hold/lost logic, `z_measured` | RealSense inspector, OAK inspector, Dual inspector |
| `ros_track_publisher.py` | optional ROS 2 publisher (`/object_inspector/track` JSON, `/track/bbox`, `/track/centroid` PointStamped, `/track/distance`) in its own daemon thread; silent no-op when ROS is not sourced | RealSense inspector, OAK inspector |
| `oak_driver_params.py` | measured `stereo_block()` / `params_yaml(res)` for `depthai_ros_driver`, plus `usb_present()`, `driver_running()`, `start_driver()`, `stop_driver()` | OAK inspector, Dual inspector |
| `realsense_object_inspector.py` | also exports `ImageView` (aspect-fit view + drag selection overlay), `RealSenseGrabber` (pyrealsense2 thread), `colorize_depth()` | Dual inspector imports these |
| `oak_object_inspector.py` | single-camera OAK app: `analyze()` measurement engine (3-D geometry, colour, depth stats) + ROS bridge with cv_bridge | OAK app itself |
| `dual_object_inspector.py` | one window, both cameras: `make_oak_bridge()` decodes `/oak/*` Image messages without cv_bridge, per-camera `TrackWorker` around `MultiCueTracker`, `robust_z_mm()` distance | dual window |

Launchers (`start_realsense_inspector.sh`, `start_inspector.sh`, `start_dual_inspector.sh`) all
source `/opt/ros/lyrical/setup.bash` when present (before `set -u`), so `rclpy` works inside the
project venv; the venv has `empy`, `pyyaml`, `lark` for that (rclpy's rosidl runtime needs them).

## What each app uses

| | RealSense inspector | OAK-D inspector | Dual inspector |
|---|---|---|---|
| Camera feed | pyrealsense2 1920x1080 RGB + 1280x720→aligned depth | ROS 2 `/oak/*` via cv_bridge, driver auto-started | RealSense direct + `/oak/*` decoded from `msg.data`; OAK driver auto-started |
| Driver config | — | `oak_driver_params.params_yaml(res)` | `oak_driver_params` (auto-start on open, stop on close) |
| Tracking | `MultiCueTracker` | `MultiCueTracker` | `MultiCueTracker` (one per camera) |
| Measurement | full `analyze()` (distance, 3-D geometry, colour, stats) | same `analyze()` | robust distance `robust_z_mm()` + tracker box + cue name |
| ROS 2 out | `ros_track_publisher` (4 topics) | `ros_track_publisher` (4 topics) | not published (viewer only) |
| Recording | rgb.mp4 + depth.mkv FFV1 + jsonl | same | — |
| Selftest | `--selftest` | `--selftest` | `--selftest` |
| Interpreter | `/home/farshid/.venv/bin/python` | `/usr/bin/python3` (ROS env) | `/home/farshid/.venv/bin/python` + sourced ROS |

## Tests / tools

* `tests/test_tracker.py` — offline tracker regression (synthetic scenes + real D415 blank-wall
  fixture); runs under both the venv python and `/usr/bin/python3`.
* `tests/fake_oak.py` — synthetic `/oak/rgb/image_raw` + `/oak/stereo/image_raw` publisher
  (1280x720, 58 %-valid noisy 16UC1 depth, moving textured object) for testing the OAK and dual
  apps without the OAK hardware:
  `bash -lc 'source /opt/ros/lyrical/setup.bash && /usr/bin/python3 tests/fake_oak.py 60'`

## Known environment quirks

* The D415 can take 10–20 s to re-enumerate after a process closes the pipeline; after many
  open/close cycles, or after a killed process, it may need a physical re-plug.
* The OAK-D driver needs the camera on USB (`lsusb | grep 03e7`); `depthai_ros_driver` takes
  ~6–10 s from launch to first images. Stop it with SIGINT (the launchers/app close handlers do).
* Depth on dark, glossy or perforated objects is sparse for both sensors (measured 6–7 % valid
  in the ROI on a dark mesh at 0.4–0.9 m) — physics of IR stereo, not a bug; the tracker holds
  the object via SIFT/depth when the cue is weak.

## Supported OAK models (auto-detected)

`oak_driver_params.detect_oak_model()` connects through the depthai SDK (from the venv python,
or a subprocess calling the venv python when the app runs under `/usr/bin/python3`) and reads the
board name; it takes ~5 s once per app start. `model_cfg()` then picks stream limits and
`params_yaml()` / `start_driver()` pass `camera_model:=<MODEL>` to `depthai_ros_driver`:

| model | colour sensor | mono sensors | RGB (1080p mode) | stereo | fullres RGB |
|---|---|---|---|---|---|
| OAK-D-LITE | IMX214 (4208x3120) | 2x OV7251 (640x480 max, 75 mm) | 1920x1080 | **640x400** | 4208x3120 |
| OAK-D / OAK-D-S2 / Pro … | IMX378 / … | 2x OV9282 (1280x800) | 1920x1080 | 1280x800 | max |

The apps show the detected model in their header ("OAK-D-LITE · 10.0 fps · depth 47 % valid ·
10.0 depth fps" in the dual window; window title in the OAK inspector). On the real OAK-D-LITE
the 1080p chain (RGB 1920x1080 + stereo 640x400, spatial 1 + temporal + threshold) ran at
22 fps RGB/depth on a laptop scene; the tracker handled the sparse depth (10–11 % valid in the
ROI at 0.4 m) by going to hold / SIFT and keeping the box stable.

