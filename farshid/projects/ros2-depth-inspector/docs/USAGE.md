# USAGE — install, ROS 2 setup, configuration, and both cameras together

Complete operator guide for `/run/media/farshid/50gb/ros2`.
Verified on this laptop on 2026-12-25 after the project was rebuilt from the session history.

Hardware used here:

| Camera | USB id | How it is read |
|---|---|---|
| Intel RealSense D415 | `8086:0ad3` | `pyrealsense2` directly (USB 3) |
| Luxonis OAK-D-LITE (OAK-D family) | `03e7:2485` (boots as `OAK-D-LITE`) | ROS 2 `depthai_ros_driver` on topics `/oak/*` |

OS: Ubuntu 26.04.1 LTS "resolute" · ROS 2 **Lyrical Luth** at `/opt/ros/lyrical`.

---

## 0. Quick start (everything is already installed on this laptop)

```bash
# both cameras in one window, selection + tracking on any view
bash /run/media/farshid/50gb/ros2/start_dual_inspector.sh

# automated UI test (both real cameras, ~40 s) — prints DUAL_SELFTEST_OK
bash /run/media/farshid/50gb/ros2/start_dual_inspector.sh --selftest

# camera-specific apps
bash /run/media/farshid/50gb/ros2/start_realsense_inspector.sh   # D415 only, no ROS needed
bash /run/media/farshid/50gb/ros2/start_inspector.sh              # OAK only, auto-starts driver
bash /run/media/farshid/50gb/ros2/start_viewer.sh                 # simple 3-panel monitor

# offline tracker regression test (no camera)
/home/farshid/.venv/bin/python /run/media/farshid/50gb/ros2/tests/test_tracker.py
```

In the dual window: drag a rectangle (or click) on **any** of the four views (RealSense RGB/depth
or OAK RGB/depth) to select and track an object; right-click or `C` clears; `Q` / `Esc` quits.
The OAK driver is started automatically when needed and stopped on exit if the app started it.

---

## 1. Installing from scratch

Both install scripts must be run from your **own terminal** (not through Hermes): they call `sudo`
internally and ask for the password on the terminal.

### 1.1 ROS 2 Lyrical (desktop + dev tools)

```bash
bash /run/media/farshid/50gb/ros2/install/install_ros2.sh
```

What it does:

1. `sudo dpkg -i install/ros2-apt-source_1.3.0.resolute_all.deb` — ROS 2 keyring + apt source for
   `resolute` (Ubuntu 26.04).
2. `sudo apt-get update`
3. `sudo apt-get install -y ros-lyrical-desktop ros-dev-tools`
4. `sudo rosdep init` + `rosdep update` (ignored if already done)
5. adds `source /opt/ros/lyrical/setup.bash` to `~/.bashrc` once
6. prints `ROS_DISTRO=lyrical` and the ros2 help header.

Manual equivalent if you prefer to run the commands yourself:

```bash
sudo dpkg -i install/ros2-apt-source_1.3.0.resolute_all.deb
sudo apt-get update
sudo apt-get install -y ros-lyrical-desktop ros-dev-tools
sudo rosdep init && rosdep update
echo 'source /opt/ros/lyrical/setup.bash' >> ~/.bashrc
```

Verify:

```bash
source /opt/ros/lyrical/setup.bash
ros2 pkg list | wc -l          # ~287 packages
ros2 doctor                    # All 5 checks passed
```

### 1.2 OAK-D / DepthAI ROS 2 driver + USB permissions

```bash
bash /run/media/farshid/50gb/ros2/install/install_oak.sh
```

It installs `ros-lyrical-depthai-ros` (driver, bridge, descriptions, examples, filters, msgs),
writes the mandatory udev rule (the ROS package ships none):

```
/etc/udev/rules.d/80-depthai.rules
SUBSYSTEM=="usb", ATTRS{idVendor}=="03e7", MODE="0666"
```

and reloads udev. Without this rule the device node is `root:root` and user space cannot open the
camera. Check:

```bash
lsusb | grep -i 03e7                      # 03e7:2485 Intel Movidius MyriadX
ls /opt/ros/lyrical/share | grep -i depthai
```

### 1.3 RealSense Python access (venv)

The RealSense apps run with `/home/farshid/.venv/bin/python`, which has `pyrealsense2`, `PyQt6`,
`opencv-python`, `numpy` and the rclpy Python deps (`empy==3.3.4`, `pyyaml`, `lark`) installed by
pip — no sudo needed. To recreate the venv elsewhere:

```bash
/home/farshid/.venv/bin/pip install pyrealsense2 PyQt6 opencv-python numpy empy==3.3.4 pyyaml lark
```

Alternatively `/usr/bin/python3` has ROS 2 (`rclpy`, `cv_bridge`) plus cv2/PyQt6/numpy from apt; the
OAK-only app uses it (the launchers pick the right interpreter).

---

## 2. ROS 2 environment and camera configuration

### 2.1 Environment

Every shell that runs ROS 2 commands (or the apps) needs:

```bash
source /opt/ros/lyrical/setup.bash
```

Always source **before** enabling `set -u` — `setup.bash` reads unset variables.

### 2.2 OAK-D driver configuration (`viewer/oak_driver_params.py`)

The apps manage the driver for you. Manual launch:

```bash
source /opt/ros/lyrical/setup.bash
ros2 launch depthai_ros_driver driver.launch.py \
  camera_model:=OAK-D-LITE \
  params_file:=/home/farshid/.cache/oak_inspector/params_1080p_OAK-D-LITE.yaml
```

Wait for `Driver ready!` (~6–10 s). The launcher/apps generate that YAML from
`viewer/oak_driver_params.py`:

| Function | Purpose |
|---|---|
| `usb_present()` | checks `lsusb` for vendor `03e7` |
| `detect_oak_model()` | asks the depthai SDK for the board name (cached, ~5 s), e.g. `OAK-D-LITE`; falls back to `OAK-D` |
| `model_cfg(model)` | returns per-model stream limits (`rgb`, `stereo`) and the driver `camera_model` string |
| `stereo_block(model)` | YAML for the `stereo:` node with the measured filter chain |
| `params_yaml(res, model)` | complete `/oak: ros__parameters` YAML for `res` in `1080p` or `fullres` |
| `driver_running()` | checks whether a `depthai_ros_driver` launch is already up |
| `start_driver(res)` / `stop_driver(proc)` | spawn (new session) / SIGINT the driver process |

Supported models and streams:

| Model | RGB (1080p mode) | Stereo | fullres RGB |
|---|---|---|---|
| `OAK-D-LITE` | 1920×1080 (IMX214) | **640×400** (2× OV7251 mono are 640×480 max) | 4208×3120 |
| `OAK-D` / `OAK-D-S2` / Pro … | 1920×1080 (IMX378) | 1280×800 (2× OV9282) | max |

Default depth filter chain (measured on the real device, chosen for coverage/fps):
**spatial** (1 iteration, hole-fill radius 2) + **temporal** (alpha 0.4, delta 20,
`VALID_2_IN_LAST_4`) + **threshold** 300–8000 mm + **subpixel**. Speckle and left-right check are
deliberately off (they lowered coverage/fps without accuracy gain). Generated parameter files are
written to `~/.cache/oak_inspector/params_<res>_<MODEL>.yaml`.

`fullres` (4000×3000-class RGB, ~5 fps) stresses the device and the depth is upscaled — only use it
when RGB detail matters more than framerate.

### 2.3 ROS 2 topics

OAK input topics (provider `depthai_ros_driver`, namespace `/oak`):

| Topic | Type | Content |
|---|---|---|
| `/oak/rgb/image_raw` | `sensor_msgs/Image` (`bgr8`) | RGB — 1920×1080 in 1080p config |
| `/oak/stereo/image_raw` | `sensor_msgs/Image` (`16UC1`) | depth in **millimetres**, aligned to RGB |
| `/oak/rgb/camera_info`, `/oak/stereo/camera_info` | `CameraInfo` | intrinsics |

The apps subscribe with **RELIABLE** QoS (the driver publishes depth RELIABLE; a BEST_EFFORT
subscription can receive 0 depth frames).

Tracked results published by the RealSense and OAK inspector apps (`viewer/ros_track_publisher.py`)
when ROS 2 is sourced:

| Topic | Type | Content |
|---|---|---|
| `/object_inspector/track` | `std_msgs/String` | JSON: distance, centroid_xyz_m, bbox_norm, colour, cue source, lost/held, tracker |
| `/object_inspector/track/bbox` | `std_msgs/Float32MultiArray` | `[x0, y0, x1, y1]` normalised |
| `/object_inspector/track/centroid` | `geometry_msgs/PointStamped` | 3-D centroid in metres |
| `/object_inspector/track/distance` | `std_msgs/Float32` | robust distance in metres |

Frame ids: `camera_color_optical_frame` (D415), `oak_rgb_camera_optical_frame` (OAK).
The dual window is a viewer only and does not publish these topics.

Useful checks (second terminal):

```bash
source /opt/ros/lyrical/setup.bash
ros2 topic list | grep -E 'oak|object_inspector'
ros2 topic hz /oak/rgb/image_raw
ros2 topic echo /oak/stereo/image_raw --once --field encoding      # 16UC1
ros2 topic echo /object_inspector/track --once
ros2 topic echo /object_inspector/track/centroid --once
ros2 bag record -o ~/bags/tracked /object_inspector/track /object_inspector/track/centroid
```

---

## 3. Using the apps

### 3.1 Dual Object Inspector — both cameras in ONE window (recommended)

```bash
bash /run/media/farshid/50gb/ros2/start_dual_inspector.sh
bash /run/media/farshid/50gb/ros2/start_dual_inspector.sh --selftest
bash /run/media/farshid/50gb/ros2/start_dual_inspector.sh --no-oak-driver   # never auto-start driver
```

Layout: left column = RealSense D415 RGB + colourised aligned depth; right column = OAK RGB +
colourised aligned depth. Each header shows live fps and depth-valid %, plus the detected OAK model.

- Drag / click on any of the four views to select and track an object in that camera
  (`MultiCueTracker`: depth + HSV colour + SIFT + NCC + Kalman). Each camera tracks independently.
  Right-click / `C` clears; `Q` / `Esc` quits.
- OAK driver: if no `/oak/*` frames arrive and an OAK is on USB, the app starts
  `depthai_ros_driver` itself (model auto-detected, filtered stereo config) and stops it on exit if
  it started it. `--no-oak-driver` disables auto-start.
- RealSense is opened directly with `pyrealsense2`; a missing camera shows an error in its column
  while the other keeps working.
- Selftest verifies both columns end to end (synthetic drag through the real handlers, tracking
  updates, screenshot in `measurements/dual_selftest_ui.png`).

### 3.2 RealSense D415 Inspector (no ROS needed)

```bash
bash /run/media/farshid/50gb/ros2/start_realsense_inspector.sh
bash /run/media/farshid/50gb/ros2/start_realsense_inspector.sh --selftest
```

- Colour 1920×1080 @30 fps + depth 1280×720 @30 fps aligned to colour (1920×1080 depth).
- Select → full measurement panel: robust distance, 3-D geometry (centroid, W×H×T, OBB, yaw),
  colour stats/dominant colours, selection metrics, intrinsics. `COPY JSON` copies the latest result.
- `R` / REC button records: `recordings/rec_<timestamp>/` with `rgb.mp4` (H.264), `depth.mkv`
  (lossless FFV1 16-bit mm), `frames.jsonl`, `session.json`, `objects.jsonl`, `track.jsonl`.
- Selections are appended to `measurements/objects.jsonl`; annotated crops go to
  `measurements/selections/sel_*.png`.
- When ROS 2 is installed, the launcher sources it and the app also publishes the 4
  `/object_inspector/track*` topics. Without ROS the app works standalone.

### 3.3 OAK-D Inspector

```bash
bash /run/media/farshid/50gb/ros2/start_inspector.sh
bash /run/media/farshid/50gb/ros2/start_inspector.sh --selftest
bash /run/media/farshid/50gb/ros2/start_inspector.sh --res fullres
bash /run/media/farshid/50gb/ros2/start_inspector.sh --no-driver
```

- Detects the board model, starts `depthai_ros_driver` if `/oak/*` is not live, shows model in the
  window title, waits for RELIABLE `/oak/*` frames.
- Same measurement/tracking/recording UI as the RealSense app; publishes the 4
  `/object_inspector/track*` topics with frame `oak_rgb_camera_optical_frame`.
- Depth comes from the OAK's passive stereo — best on textured objects 0.4–4 m; blank walls and
  dark mesh give sparse depth (measured 6–18 % valid in the ROI on the mesh), which the tracker
  handles via hold/SIFT while keeping the box stable.

### 3.4 Simple all-cameras viewer

```bash
bash /run/media/farshid/50gb/ros2/start_viewer.sh
```

3-panel monitor: OAK RGB, OAK colourised depth, laptop webcam. No tracking.

---

## 4. How the two cameras work together with ROS 2

```
 RealSense D415 ── pyrealsense2 (USB) ──┐
                                        ├─► MultiCueTracker (viewer/object_tracker.py)
 OAK-D / LITE ── depthai_ros_driver ──► /oak/rgb/image_raw    (ROS 2, bgr8)
                (auto-start, model       /oak/stereo/image_raw (ROS 2, 16UC1 mm)
                 detection, filters)     │
                                         ├─► OAK inspector / Dual window (decode Image msgs)
                                         │
 RealSense inspector / OAK inspector ────┴─► ros_track_publisher ─► /object_inspector/track*
                                              (JSON, bbox, centroid PointStamped, distance)
```

- **OAK** is a genuine ROS 2 camera: the driver publishes RGB + aligned depth; the OAK inspector and
  the dual window subscribe to those topics (the dual window decodes `msg.data` directly, no
  `cv_bridge`; it still works if images are `rgb8`/`mono8`/`32FC1`).
- **RealSense** is read directly through `pyrealsense2` for reliability and speed, not through
  `realsense2_camera`; its tracked result is still bridged onto ROS 2 by the app when ROS is present.
- **Both at once**: run `start_dual_inspector.sh` (it brings up the driver if required) and, in
  another terminal, `source /opt/ros/lyrical/setup.bash && ros2 topic hz /oak/rgb/image_raw` to watch
  the OAK stream; select on either camera in the window. For publishing tracked data, run the
  single-camera inspector (`start_realsense_inspector.sh` or `start_inspector.sh`) and watch
  `/object_inspector/track*`.
- **Shared code**: all three apps use `viewer/object_tracker.py` (`MultiCueTracker`, `BoxKalman`),
  and the OAK apps share `viewer/oak_driver_params.py`. See `docs/framework.md`.

---

## 5. Verification (last run 2026-12-25 13:40)

| Check | Command | Result |
|---|---|---|
| Offline tracker tests | `tests/test_tracker.py` (venv + `/usr/bin/python3`) | `ALL TESTS PASSED` — 7 scenarios incl. real D415 fixture IoU 1.00 |
| Dual window, both real cameras | `start_dual_inspector.sh --selftest` | `DUAL_SELFTEST_OK` — stage 1 `{'rs': True, 'oak': True}`; rs 73 updates / 1.21 m / hold / lost=False; oak 51 updates / 0.434 m / hold / lost=False |
| RealSense inspector | `start_realsense_inspector.sh --selftest` | `SELFTEST_OK` — 123 updates, 2.204 m, lost=False; recording 91 frames in 5.59 s; ROS topics publishing |
| OAK-D-LITE inspector | `start_inspector.sh --selftest` | `SELFTEST_OK` — 65 updates, 0.844 m, lost=False; driver log `Device type: OAK-D-LITE`, `Driver ready!`; `params_1080p_OAK-D-LITE.yaml` (RGB 1920×1080, stereo 640×400) |
| ROS 2 install | `ros2 pkg list \| wc -l`, `ros2 doctor` | 287 packages, 5/5 checks passed |

Screenshots from those runs: `screenshots/dual_inspector_ui.png`,
`screenshots/realsense_inspector_ui.png`, `screenshots/oak_inspector_ui.png`,
`screenshots/oak_lite_selftest_ui.png`.

---

## 6. Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `No device connected` (RealSense) | D415 takes 10–20 s to re-enumerate after a process closed it; wait, or re-plug. Check with `/home/farshid/.venv/bin/python -c "import pyrealsense2 as rs; print([d.get_info(rs.camera_info.name) for d in rs.context().devices])"` |
| OAK not on USB | `lsusb \| grep 03e7` empty → data-capable USB-C cable, USB 3 port, re-plug. Check udev rule `/etc/udev/rules.d/80-depthai.rules` exists (re-run `install_oak.sh`) |
| Driver exits / no `/oak/*` topics | wait 6–10 s after launch; confirm `Driver ready!` in `~/.cache/oak_inspector/driver.log`; stale FastDDS shm after killed clients: `rm -f /dev/shm/fastdds_*` and restart |
| `python3` has no rclpy/PyQt6/cv2 | `python3` on PATH is the Hermes venv; use `/usr/bin/python3` after sourcing ROS, or `/home/farshid/.venv/bin/python` for the dual/RealSense apps (launchers do this) |
| `set -u` + `source setup.bash` fails | source ROS before `set -u` (all launchers already do) |
| `camera.launch.py` not found | driver v3 uses `driver.launch.py` |
| Depth noisy / banded | blank wall or dark mesh — stereo cameras need texture; point at a textured object 0.4–4 m away |
| `ros2 doctor` warnings | "updated to a new version" UserWarnings are normal; check final verdict line |
| Only `OAK-D` geometry warnings | `DEPRECATED model_selection=legacy: OAK-D-LITE -> OAK-D-PRO` is a geometry fallback warning; harmless for the pipeline |
| sudo scripts | run `install_ros2.sh` / `install_oak.sh` from your own terminal; they prompt for the password |

---

## 7. Related documents

- `README.md` — project overview + detailed test/verification history
- `docs/framework.md` — shared modules, which app uses what, supported OAK models
- `docs/realsense.md` — D415 facts and why its depth beats the OAK-D; how to improve the OAK
- `docs/object-inspector.md` — measurement pipeline, JSON schema, recording format, controls
- `docs/depth-diagnostics.md` — OAK depth-quality measurements and filter sweep
- `docs/install-and-distro.md` — ROS 2 apt installation details and distro mapping
- `docs/depthai-oak.md` — OAK device detection, launch args, topics
- `docs/linkedin-post-two-cameras-depth-tracking.md` — public write-up of the project
- `docs/session-report-2026-12-25-tracking.md` — session change log
