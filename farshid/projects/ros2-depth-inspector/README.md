---
layout: farshid_default
title: "Two depth cameras, one window — RealSense D415 + OAK-D on ROS 2"
permalink: /projects/ros2-depth-inspector/
description: "A ROS 2 Lyrical workbench for an Intel RealSense D415 and a Luxonis OAK-D / OAK-D-LITE: live RGB + aligned depth in one window, drag-to-select multi-cue object tracking (depth + colour + SIFT + NCC + Kalman), live distance and 3D measurements, and tracked results published on /object_inspector/track."
---

# Two depth cameras, one window — RealSense D415 + OAK-D on ROS 2

Background: [Robot Operating System](https://en.wikipedia.org/wiki/Robot_Operating_System), [RealSense](https://en.wikipedia.org/wiki/RealSense), [computer stereo vision](https://en.wikipedia.org/wiki/Computer_stereo_vision).

Main goal: **see both cameras' RGB and aligned depth in one window, drag a box on any object, and get its live distance and 3D position tracked frame after frame — with the same result published on ROS 2.**

**Open the full page (text + every source file + install steps + test results):** [index.html](index.html)

![RealSense D415 Object Inspector](images/realsense_inspector_ui.jpg)

## Quick facts

| Item | Value |
|---|---|
| OS and ROS 2 | Ubuntu 26.04.1 LTS "resolute" · ROS 2 Lyrical Luth |
| RealSense camera | Intel RealSense D415 · pyrealsense2 2.59.2 · colour 1920×1080 @ 30 fps + depth 1280×720 aligned to 1080p |
| OAK camera | Luxonis OAK-D / OAK-D-LITE · depthai_ros_driver 3.5.0 · depthai-core 3.13.0 |
| Apps | `dual_object_inspector.py` (both cameras in one window), `realsense_object_inspector.py`, `oak_object_inspector.py`, `oak_camera_viewer.py` |
| Tracking | `MultiCueTracker`: depth band + HSV colour + SIFT + NCC + 8-state Kalman filter |
| ROS 2 output | `/object_inspector/track`, `/object_inspector/track/bbox`, `/object_inspector/track/centroid`, `/object_inspector/track/distance` |
| Depth measured | D415 blank wall 97.7 % valid · OAK-D raw 57.3 % valid → 72.8 % with spatial(1) + temporal + threshold (7.6 depth fps) |
| Verified | Tracker regression tests pass; UI selftests pass on the D415 and OAK-D-LITE; both cameras live in one window; ROS 2 topics read back live |

## What is inside

- **Full page** — [index.html](index.html): main goal, the two depth physics, OAK-D filter sweep, OAK-D-LITE model auto-detection, the four-cue tracker and its guards, the dual window, ROS 2 topics, install steps, verification, gotchas, runbook and every source file.
- **Code** — [code/](code/): `viewer/` (the four apps and shared modules), start scripts, `install/`, `tests/` and the driver log.
- **Docs** — [docs/](docs/): `USAGE.md`, `object-inspector.md`, `framework.md`, `realsense.md`, `depthai-oak.md`, `depth-diagnostics.md`, `install-and-distro.md`, the 25 Dec session report and the LinkedIn post draft.
- **Images** — [images/](images/): web-sized screenshots of the RealSense inspector, OAK inspector and OAK-D-LITE selftest.

## Files

- **Apps and shared code** — [dual_object_inspector.py](code/viewer/dual_object_inspector.py), [realsense_object_inspector.py](code/viewer/realsense_object_inspector.py), [oak_object_inspector.py](code/viewer/oak_object_inspector.py), [oak_camera_viewer.py](code/viewer/oak_camera_viewer.py), [object_tracker.py](code/viewer/object_tracker.py), [ros_track_publisher.py](code/viewer/ros_track_publisher.py), [oak_driver_params.py](code/viewer/oak_driver_params.py).
- **Start scripts** — [start_dual_inspector.sh](code/start_dual_inspector.sh), [start_inspector.sh](code/start_inspector.sh), [start_realsense_inspector.sh](code/start_realsense_inspector.sh), [start_viewer.sh](code/start_viewer.sh).
- **Install** — [install_ros2.sh](code/install/install_ros2.sh), [install_oak.sh](code/install/install_oak.sh).
- **Tests** — [test_tracker.py](code/tests/test_tracker.py), [fake_oak.py](code/tests/fake_oak.py), D415 blank-wall fixture in `code/tests/fixtures/`.
- **Logs and sample** — [driver_run.log](code/logs/driver_run.log), [sample_session.json](docs/sample_session.json).
