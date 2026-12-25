# Two depth cameras, one window, and an object that stays tracked — RealSense D415 + OAK-D on ROS 2

*LinkedIn post / article draft — based on the project in `/run/media/farshid/50gb/ros2`
(ROS 2 Lyrical · Intel RealSense D415 · Luxonis OAK-D / OAK-D-LITE · Python · OpenCV · PyQt6).*

---

## Part A — short LinkedIn feed post (copy-paste ready)

I spent a day making two depth cameras agree with each other — and with what I see in the image.

Setup: Intel RealSense D415 (pyrealsense2) and Luxonis OAK-D-LITE (ROS 2 + depthai_ros_driver) on one Ubuntu laptop, both shown side by side in one window: RGB on top, colourised aligned depth underneath, drag on any view to select an object and a live box + distance follows it.

What I learned the hard way:

🔹 The RealSense wins on blank walls: 97–98 % valid depth because it has an IR pattern projector. The OAK-D is passive stereo → 40–60 % valid, speckled. Same scene, physics, not a bug.

🔹 The OAK-D depth can still be fixed in software. I swept stereo filter configs on the real device: raw 22.5 fps / 57.3 % valid → spatial(1)+temporal+threshold 7.6 fps / 72.8 % valid (82.9 % in the ROI). More filters ≠ better: speckle and left-right check lowered coverage/fps with no accuracy gain.

🔹 The OAK-D-LITE needs its own config: OV7251 monos are 640×480 only, so stereo runs at 640×400, not 1280×800. The app auto-detects the board (depthai SDK) and passes the right `camera_model` and stream sizes.

🔹 A single-cue tracker is not enough. Depth band + HSV colour back-projection + SIFT + NCC template matching, fused with an 8-state Kalman filter on the box. Each cue has a guard: colour is disabled when it has no contrast (blue-grey wall), NCC only runs on textured templates and needs a clear peak, depth components are scored by IoU with the prediction so a speck can't drag the box away. When nothing is plausible the box is held, not drifted.

🔹 Everything speaks ROS 2: the OAK feed comes in on `/oak/rgb/image_raw` + `/oak/stereo/image_raw`, and both inspectors publish each tracked result on `/object_inspector/track` (JSON), `/track/bbox`, `/track/centroid` (PointStamped) and `/track/distance` — ready for RViz, rosbag, or any ROS node.

Tested end to end on real hardware (both cameras live, `--selftest` drags a box through the real UI handlers): tracked distance stable, lost=False, tests/test_tracker.py ALL PASSED.

Next: feed the tracked centroid into RViz / a robot.

#ROS2 #ComputerVision #DepthCamera #RealSense #OAKD #Luxonis #OpenCV #KalmanFilter #SIFT #Robotics #Python

---

## Part B — long-form version (LinkedIn article / newsletter)

### Title: What I learned building a live depth-tracking workbench with a RealSense D415 and an OAK-D(-LITE)

Two cameras, two very different ways of measuring depth, one object that has to stay tracked while it moves.

I built a small workbench on Ubuntu 26.04 with ROS 2 Lyrical:

- **Intel RealSense D415** — accessed directly with `pyrealsense2`
- **Luxonis OAK-D / OAK-D-LITE** — accessed through `depthai_ros_driver` on ROS 2
- **One PyQt6 window** that shows both cameras' RGB and colourised aligned depth, and lets me drag a box around any object on any of the four views; a live box and robust distance then follow it.

The goal was simple to describe and surprisingly tricky to make reliable: *see both depths at once, select an object, and get its distance frame after frame.*

---

### 1. The scene I was measuring

Everything started on a plain wall. That is a brutal scene for stereo cameras and it immediately separated the two devices:

| | Intel RealSense D415 | Luxonis OAK-D (original) |
|---|---|---|
| Depth method | active IR pattern projector + stereo | passive stereo, no projector |
| Valid depth on the blank wall | **97–98 %** | 40–60 %, speckled |
| Colour | 1920×1080 @ 30 fps | IMX378 |
| Depth stream | 1280×720 → aligned to 1080p | 1280×800 → aligned |
| Basic | 55 mm | 75 mm |

The RealSense has an IR pattern projector: it paints texture on a blank wall so the stereo matcher always has something to correlate. The OAK-D has to find texture that isn't there. That's physics — no firmware setting makes an IR pattern appear on a passive stereo camera.

So the honest comparison ("why is the RealSense cleaner here?") is: **active vs passive stereo.**

But that doesn't mean the OAK-D depth is unfixable.

---

### 2. Fixing the OAK-D depth with measurements, not defaults

The depthai ROS driver exposes a chain of on-device post-processing filters. I swept them on the real camera, one config at a time, on the same scene (~1.2 m away, aligned 1080×1920 depth), measuring depth fps, valid-pixel %, ROI valid-% (ROI 0.36–0.64 × 0.32–0.62), median distance and robust sigma:

| Stereo filter config | depth fps | valid % | ROI valid % | ROI median | ROI sigma |
|---|---|---|---|---|---|
| raw (no filters) | 22.5 | 57.3 | 70.5 | 1216 mm | 89 mm |
| temporal + threshold | 11.9 | 64.4 | 76.2 | 1197 mm | 79 mm |
| spatial(1) + threshold, 1280×720 | 10.8 | 65.4 | 78.0 | 1200 mm | 80 mm |
| **spatial(1) + temporal + threshold ← chosen** | **7.6** | **72.8** | **82.9** | 1198 mm | 79 mm |
| spatial(1) + speckle + threshold | 5.3 | 54.8 | 73.4 | 1190 mm | 79 mm |
| spatial(1) + temporal + speckle + threshold | 4.6 | 61.4 | 78.6 | 1192 mm | 79 mm |
| spatial(2) + temporal + speckle + LR-check + threshold | 3.2 | 64.5 | 82.2 | 1182 mm | 80 mm |
| spatial(2) + threshold | 5.0 | 67.7 | 82.2 | 1191 mm | 80 mm |

Takeaways:

- **More filtering is not better.** Speckle filtering reduced coverage and fps on this unit; turning the left-right check on/off produced *identical* numbers, so it came out.
- **spatial (1 iteration) + temporal + threshold** gave the best coverage: 57 → 73 % valid overall, 70 → 83 % in the ROI, with a reasonable 7.6 depth fps (colour stays ~29 fps).
- Filters live in `viewer/oak_driver_params.py` so the OAK inspector and the dual-camera window share the exact same config.

#### Then I swapped to an OAK-D-LITE — and had to make the config model-aware

The compact OAK-D-LITE (what people often call the "mini" OAK-D) has very different sensors: IMX214 colour (4208×3120) + **2× OV7251 mono that only do 640×480**, 75 mm baseline. Running stereo at 1280×800 is impossible on those mono cameras.

Now the framework detects the board model through the depthai SDK (or a subprocess to the venv Python when the app runs under `/usr/bin/python3`), and adapts:

| model | stereo | RGB (1080p mode) | fullres |
|---|---|---|---|
| OAK-D / OAK-D-S2 / Pro | 1280×800 | 1920×1080 | max |
| **OAK-D-LITE** | **640×400** | 1920×1080 | 4208×3120 |

and launches `depthai_ros_driver` with the matching `camera_model:=<MODEL>`. On the Lite the same filtered config ran at **~22 fps RGB and ~22 fps aligned depth** — the small sensors are much faster, though depth is naturally coarser (640×400 upscaled).

---

### 3. Tracking: four cues, one Kalman filter, and a lot of guards

Selecting an object gives a box and a distance. The hard part is keeping them when the object moves, the depth gets sparse, or the background shares the object's depth.

I ended up with a `MultiCueTracker` (shared by both single-camera apps and the dual window) that fuses on every frame:

| Cue | What it does | Guard (what I had to add) |
|---|---|---|
| **Depth band** | pixels within ±8/16/28 % of the object distance inside the Kalman-predicted box; connected components scored by **IoU with the predicted box** | a component >1.7× the predicted box is rejected (a same-depth wall used to flood the window and grow the box to the whole frame); IoU scoring stops a 72×21 px speck from winning over the real object |
| **HSV colour** | back-projection of a 30×16 hue×saturation histogram (multi-colour: keeps every dominant colour of the selection) | switched off when the median back-projection inside the box and in the ring around it differ by <40/255 — on a blue-grey wall the histogram saturates everywhere and produces noise |
| **SIFT** | keypoint matching against a template crop → RANSAC similarity transform (position + scale) | inliers ≥12, inlier ratio ≥0.25, every 10th frame validation, whole-frame re-acquisition after 2 missed frames |
| **NCC** | `cv2.matchTemplate(TM_CCOEFF_NORMED)` at 3 scales | only for textured templates (mean \|Sobel\| ≥6, std ≥8) and only when the best peak beats the second peak by ≥0.03 — a featureless wall gives a fake 0.9+ match at a random position |
| **Kalman** | 8-state constant-velocity filter on (cx, cy, w, h + velocities) | predicts the search window, smooths the box, carries it through short occlusions, snaps on a genuine jump; large measurement noise on w/h keeps size adaptation slow (no shrink ratchet) |

Fusion order: `depth+color > depth > color > SIFT > NCC > hold`. A candidate is only plausible when its area is 0.30–1.7× the prediction, aspect 0.45–2.2×, centre shift ≤0.22. When nothing is plausible the Kalman prediction is held — the box does **not** drift — and the distance is re-measured only within ±20 % of the previous distance. `lost` only after 45 frames with neither visual cue nor matching depth, and it clears itself when matching depth returns.

What this gave (regression suite `tests/test_tracker.py`, no camera needed):

- moving object on a different-depth background: IoU 0.92
- moving object at the same depth as the wall: 0.96
- flat featureless plane: IoU 1.00 — the box never expands
- jump in position + depth + scale: SIFT re-acquires
- object approaching: IoU 0.83, 30 mm median depth error
- 4-frame occlusion then reappearance: 0.97
- real D415 blank-wall capture: IoU 1.00, z 1804 ± 4 mm, no lost

---

### 4. The ROS 2 side (how it fits together)

#### Input — the OAK-D through `depthai_ros_driver`

The driver is launched (by the app or by hand) with the generated parameter file:

```bash
source /opt/ros/lyrical/setup.bash
ros2 launch depthai_ros_driver driver.launch.py \
  camera_model:=OAK-D-LITE \
  params_file:=~/.cache/oak_inspector/params_1080p_OAK-D-LITE.yaml
```

Relevant topics:

| topic | type | content |
|---|---|---|
| `/oak/rgb/image_raw` | sensor_msgs/Image (`bgr8`) | colour |
| `/oak/stereo/image_raw` | sensor_msgs/Image (`16UC1`, mm) | aligned depth |
| `/oak/rgb/camera_info`, `/oak/stereo/camera_info` | CameraInfo | intrinsics |

The app subscribes with **RELIABLE** QoS (the driver publishes depth RELIABLE; a BEST_EFFORT subscription silently received 0 frames at 12 MP).

```bash
ros2 topic list | grep /oak
ros2 topic hz /oak/rgb/image_raw
ros2 topic hz /oak/stereo/image_raw
```

#### Output — tracked object published by the inspectors

Both the OAK inspector and the RealSense inspector publish every tracked result (the dual window is pure viewer):

| topic | type | content |
|---|---|---|
| `/object_inspector/track` | `std_msgs/String` | JSON: distance, centroid_xyz_m, bbox_norm, colour, cue source, lost/held, tracker |
| `/object_inspector/track/bbox` | `std_msgs/Float32MultiArray` | `[x0, y0, x1, y1]` normalised |
| `/object_inspector/track/centroid` | `geometry_msgs/PointStamped` | object centroid X, Y, Z in metres |
| `/object_inspector/track/distance` | `std_msgs/Float32` | robust distance (metres) |

Frames: `camera_color_optical_frame` (RealSense), `oak_rgb_camera_optical_frame` (OAK).

```bash
ros2 topic list | grep object_inspector
ros2 topic echo /object_inspector/track --once
ros2 topic echo /object_inspector/track/centroid --once
ros2 topic hz /object_inspector/track/distance
ros2 bag record -o ~/bags/tracked /object_inspector/track /object_inspector/track/centroid
```

The publisher runs in its own daemon thread on an `rclpy` node, so it works from the Qt GUI threads. When ROS isn't sourced it just stays off (no crash). For the venv interpreter `rclpy` needed `pip install empy==3.3.4 pyyaml lark`.

#### Quick path to try it

```bash
# one window, both cameras, selection + tracking
bash /run/media/farshid/50gb/ros2/start_dual_inspector.sh

# OAK-D only (auto-starts the driver, detects the board model)
bash /run/media/farshid/50gb/ros2/start_inspector.sh

# RealSense D415 only (no ROS needed)
bash /run/media/farshid/50gb/ros2/start_realsense_inspector.sh

# automated UI selftests
bash /run/media/farshid/50gb/ros2/start_dual_inspector.sh --selftest
bash /run/media/farshid/50gb/ros2/start_inspector.sh --selftest

# tracker regression tests (no camera needed)
/home/farshid/.venv/bin/python /run/media/farshid/50gb/ros2/tests/test_tracker.py

# synthetic OAK publisher when the camera is not plugged in
bash -lc 'source /opt/ros/lyrical/setup.bash && /usr/bin/python3 /run/media/farshid/50gb/ros2/tests/fake_oak.py 60'
```

---

### 5. Architecture on one slide

```
 camera hardware                framework (viewer/)                         outputs
 ───────────────                ───────────────────                         ───────
 RealSense D415 ── pyrealsense2 ─┐
   RGB 1080p + aligned depth     ├─► MultiCueTracker (object_tracker.py)
 OAK-D / OAK-D-LITE ── /oak/* ───┘      depth band + HSV colour + SIFT + NCC + Kalman
   via depthai_ros_driver               │
   (model auto-detect, filtered         ├─► measurements / crops / recordings (MP4 + lossless FFV1 MKV)
    stereo config)                      ├─► /object_inspector/track* (ROS 2, standard messages)
                                        └─► PyQt6 UI: dual window or single-camera inspector
```

- Single-file apps: `realsense_object_inspector.py`, `oak_object_inspector.py`, `dual_object_inspector.py`
- Shared modules: `object_tracker.py`, `ros_track_publisher.py`, `oak_driver_params.py`
- Tests: `tests/test_tracker.py`, `tests/fake_oak.py`, D415 blank-wall fixture

---

### 6. Lessons worth remembering

1. **Measure the filter chain; don't trust defaults.** The "full" OAK stereo chain was slower and no better than a 3-filter subset on my unit.
2. **A featureless plane is the enemy of every tracker cue.** Colour on a wall saturates, NCC finds fake 0.9+ matches, depth floods the box. Each cue needs a guard and a "hold instead of drift" fallback.
3. **Depth is a cue, not the answer.** Fusing depth with colour, SIFT and NCC and smoothing with a Kalman filter made the distance usable on scenes where raw depth alone is 6–11 % valid.
4. **Don't hardcode the camera model.** OAK-D-LITE's 640×480 mono sensors cannot do 1280×800 stereo. Auto-detect the board, adjust streams, pass `camera_model` to the driver.
5. **State the physical limits.** On a dark perforated mesh at 0.4–0.9 m both sensors dropped to ~6–7 % valid in the ROI; no software fixes IR absorption.
6. **Always test the whole UI.** Each app has a `--selftest` that drives the real mouse handlers, records, screenshots and prints results; plus synthetic hardware (`fake_oak.py`) for when a camera isn't plugged in.

---

### 7. What's next

- Feed `/object_inspector/track/centroid` into RViz / a robot arm (the PointStamped is already in metres, optical frame).
- Try the OAK neural-depth option if the board supports it.
- Record scenes + tracked distance into ROS bags for replay and regression.

If you are building anything with depth cameras + ROS 2 and want to compare notes — especially on OAK-D-LITE vs D415 or on tracking with sparse depth — say hi.

*Tools used: Ubuntu 26.04 · ROS 2 Lyrical · Intel RealSense D415 · Luxonis OAK-D / OAK-D-LITE · Python · pyrealsense2 · depthai_ros_driver · OpenCV · PyQt6*

#ROS2 #ComputerVision #DepthSensor #RealSense #OAKD #Luxonis #OpenCV #KalmanFilter #SIFT #ObjectTracking #Robotics #Python #Ubuntu
