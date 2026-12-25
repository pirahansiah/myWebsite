# OAK-D Object Inspector — functional reference

Single-file app: `viewer/oak_object_inspector.py`
Launcher: `start_inspector.sh` (sources ROS, sets `DISPLAY`, runs the app with `/usr/bin/python3`)

The launcher starts `depthai_ros_driver` itself if the `/oak/*` topics are not live
(`--no-driver` disables that). Driver parameters are generated in `~/.cache/oak_inspector/params_<res>.yaml`:

* `1080p` (default, recommended): RGB 1920x1080 (`i_use_max_resolution_possible: true`),
  stereo 1280x800 aligned with the measured filter chain (`stereo_block()` in
  `oak_driver_params.py`, shared with the dual app): **spatial** (1 iteration, hole-fill
  radius 2) + **temporal** (alpha 0.4, delta 20, persistency VALID_2_IN_LAST_4) +
  **threshold** (300–8000 mm) + subpixel disparity → aligned depth 1920x1080 (uint16 mm).
  Measured on the real OAK-D (docs/depth-diagnostics.md §6): 7.6 fps depth, 72.8 % valid
  (82.9 % in the ROI) vs raw 22.5 fps / 57.3 % (70.5 %). Speckle filter and left-right check
  were dropped after the sweep — they lowered coverage and fps without accuracy gain.
* `fullres`: RGB 4000x3000 (`i_publish_full_resolution: true`) + aligned depth upscaled to 4000x3000
  at ~5 fps — stresses the device (stereo alignment error at start, firmware crash dumps observed);
  the raw depth is only 1280x800, the rest is interpolation. Use only when RGB detail matters more
  than depth quality/framerate.

Depth tuning experiments and device diagnostics: `docs/depth-diagnostics.md`.

The board model is auto-detected (`oak_driver_params.detect_oak_model()`) and passed as
`camera_model:=<MODEL>` to the driver. `OAK-D-LITE` runs RGB 1920x1080 + stereo **640x400**
(its OV7251 mono sensors are 640x480 max); OAK-D family uses stereo 1280x800. The model is
shown in the window title. See `docs/framework.md` / `docs/USAGE.md`.

## Controls

| Input | Action |
|---|---|
| drag on RGB or depth view | select the object (starts multi-cue tracking) |
| single click | quick box (9% of frame) around the point |
| right click | clear selection / stop tracking |
| `C` / CLEAR button | same as right click |
| `R` / REC button | start / stop recording |
| COPY JSON | put the latest measurement JSON on the clipboard |
| `Q` / `Esc` | quit (stops recording, shuts down the driver if this app started it) |

## Measurement pipeline (`analyze()`)

Inputs: current RGB frame (BGR), current depth frame (uint16 mm, aligned to RGB),
depth-frame intrinsics `Kd = {fx, fy, cx, cy}` (from `/oak/stereo/camera_info`, scaled if the
depth image size differs from the CameraInfo size), and the selection rect in normalised
coordinates.

1. **Valid mask** — `80 mm < d < 20000 mm`; 0 and 65535 (invalid/far) are rejected.
2. **ROI statistics** — percentiles p1/p5/p25/p50/p75/p95/p99, mean, std, MAD, IQR of valid pixels.
3. **Depth cluster (background suppression)** — histogram of valid depths in 25 mm bins; the
   peak bin is the object candidate; a second pass keeps pixels within `max(30 mm, 4 % of
   the peak)` of the cluster median. When tracking, a hint restricts the peak search to
   ±25 % around the previous distance so the cluster cannot jump to the background.
4. **Robust distance** — median of the cluster (mm → m), MAD, robust σ = 1.4826·MAD,
   trimmed mean (p5–p95), percentiles, object/valid pixel counts.
5. **3-D back-projection** (only cluster pixels, subsampled to ≤ 250 000 points):
   `Z = d/1000`, `X = (u − cx)·Z/fx`, `Y = (v − cy)·Z/fy`. A joint 2–98 % inlier mask on X/Y
   is applied; centroid = mean(X,Y) + median(Z); Euclidean distance = |centroid|;
   extents = p98−p2 of X, Y and Z; oriented bbox = PCA on (X,Y) → major/minor extents and
   yaw (normalised to (−90°, 90°]); nearest/farthest = p2/p98 of Z. Also `size_from_bbox_m`
   = bbox px / fx · Z.
6. **Colour** (only cluster pixels, ≤ 400k sampled): mean/median RGB, mean HSV (hue = saturation·value
   weighted circular mean), std S/V, CIELAB mean (L* 0–100, a*/b* ±128), hue entropy
   (36-bin saturation·value-weighted histogram, normalised to 0–1), colour name (HSV rules),
   k-means (k=3, k-means++ on ≤ 15k samples) dominant colours with percentages and names.
7. **Live tracking (`MultiCueTracker` in `viewer/object_tracker.py`, shared with the RealSense
   app)** — fuses depth band + HSV colour back-projection (multi-colour HS histogram) + SIFT
   similarity matching + NCC template matching, with an 8-state Kalman filter on the box
   (cx, cy, w, h + velocities) predicting the search window and smoothing the result.
   Connected components are scored by overlap with the prediction; a same-depth plane that
   floods the window (area > 1.7x the box) is rejected instead of growing the box; the colour
   cue switches itself off when it has no contrast between the box and its ring; SIFT/NCC are
   gated (inlier ratio >= 0.25; texture mean|Sobel| >= 6 and std >= 8; NCC peak margin >= 0.03).
   No cue -> Kalman prediction is held (`source='hold'`, box does not drift, distance only
   re-measured within ±20 % of the previous value); `lost` after 45 frames with neither cue nor
   matching depth, clearing itself when matching depth returns. See README section 7 and the
   regression test `tests/test_tracker.py` (real D415 blank-wall fixture included).

## Outputs

Base directory = folder containing `viewer/` (= `/run/media/farshid/50gb/ros2`), override with `--out`.

    measurements/objects.jsonl          one JSON line per selection (full result, see below)
    measurements/selections/sel_*.png   annotated crop: RGB crop + rectangle + 3 text lines, depth crop below
    recordings/rec_<YYYYmmdd_HHMMSS>/
        rgb.mp4        H.264 libx264 veryfast crf 18 yuv420p, 4000x3000 (or 1920x1080), 30 fps container
        depth.mkv      FFV1 lossless, gray16le, millimetres, invalid = 0 / >= 20000
        frames.jsonl   {"i": index, "t_rgb": ROS stamp seconds, "t_wall": unix time} per recorded pair
        session.json   resolutions, codecs, K_depth, frames, dropped, duration, effective fps, errors, file sizes
        objects.jsonl  selections made during this session
        track.jsonl    one line per tracked frame while recording: distance_m, valid_pct, object_px,
                       size_wh_m, color, bbox_norm, lost
        selections/sel_*.png

Both video streams are written in *pairs* at the RGB frame rate (a new depth frame is only
written when the depth counter changed). Container fps is fixed at 30; real timing is in
`frames.jsonl` (`t_rgb`). Effective capture rate at full resolution is ~3.5–5 fps
(12 MP conversion + display + encode), ~20 fps at 1080p.

Reading a recording back (lossless depth):

    ffprobe -v error -show_entries stream=codec_name,width,height,pix_fmt -of default=nw=1 depth.mkv
    /usr/bin/python3 - <<'PY'
    import cv2, numpy as np
    cap = cv2.VideoCapture('recordings/rec_XXX/depth.mkv')
    ok, d = cap.read()           # uint16 (H, W), millimetres
    print(ok, d.shape, d.dtype, float(np.median(d[d > 0])) / 1000.0, 'm')
    PY

## Measurement JSON layout (abridged)

    selection : bbox_rgb_px, bbox_depth_px, size_px, center_px, center_norm, area_px, area_pct
    depth     : median_m, smoothed_m, mean_trimmed_m, mean_m, std_m, mad_m, sigma_robust_m, iqr_m,
                p1/p5/p25/p75/p95/p99_m, min_m, max_m, roi_*_mm (raw selection), valid_px, valid_pct,
                object_px, object_pct_of_valid, cluster_tolerance_mm, cluster_band_mm, histogram_peak_mm
    geometry3d: centroid_xyz_m, euclidean_dist_m, depth_median_m, width_m, height_m, thickness_m,
                obb_major_m, obb_minor_m, yaw_deg, dist_nearest_m, dist_farthest_m, points_used,
                size_from_bbox_m
    color     : name, mean_rgb, median_rgb, mean_hex, mean_hsv [H°,S,V], std_s, std_v, lab_mean [L*,a*,b*],
                hue_entropy, dominant [{rgb, hex, name, pct}], pixels_analyzed
    meta      : stamp_sec, wall_iso, rgb_size, depth_size, K_depth, depth_aligned_to_rgb
    tracking  : live, lost, held, misses, bbox_norm, tracker, source, z_measured,
                cues {fused, depth, color, sift, ncc}   (added by the tracking layer)

## Notes and pitfalls found while building this

* **QoS:** the depthai driver publishes `/oak/stereo/image_raw` with **RELIABLE** reliability and
  12 MP frames are ~24 MB. A `BEST_EFFORT` (`qos_profile_sensor_data`) rclpy subscription received
  **0** depth messages in 15 s, while a RELIABLE depth-10 subscription got 50 in 10 s. Both
  subscriptions in this app are RELIABLE, KEEP_LAST(10), VOLATILE.
* **Stale FastDDS shared memory:** after a client is killed with SIGKILL, leftover
  `/dev/shm/fastdds_*` files can stop new participants from receiving data (rx silently 0).
  Fix: stop the publisher, `rm -f /dev/shm/fastdds_*`, restart the driver.
* **Full-resolution cost:** 4000x3000 RGB (36 MB/msg) + aligned depth (24 MB/msg) at ~5 fps.
  The stereo alignment warning `Stereo alignment error: 1, trying to recover.` in the driver log
  still delivers valid aligned depth (RGB lens distortion is not undistorted); 1080p avoids it
  and gives ~22 fps.
* **`set -u` and ROS setup:** `source /opt/ros/lyrical/setup.bash` under `set -u` dies on
  `AMENT_TRACE_SETUP_FILES: unbound variable` — source before enabling `set -u` in launcher scripts.
* **Python:** run with `/usr/bin/python3` (rclpy, cv_bridge, cv2 4.10 with SIFT/Kalman, PyQt6);
  the `python3` on PATH is a Hermes venv without those.
* **ROS 2 output:** every tracked result is also published via `viewer/ros_track_publisher.py`
  on `/object_inspector/track` (std_msgs/String JSON), `/object_inspector/track/bbox`
  (Float32MultiArray), `/object_inspector/track/centroid` (geometry_msgs/PointStamped, frame
  `oak_rgb_camera_optical_frame`) and `/object_inspector/track/distance` (std_msgs/Float32).
* **Selftest:** `start_inspector.sh --selftest` drives the real UI (synthetic drag through the mouse
  handlers, waits for the measurement, records 5 s, saves `measurements/selftest_ui.png`, prints
  `SELFTEST_OK` + session summary) — used to verify the app end to end.

## Dual window (RealSense + OAK-D together)

`viewer/dual_object_inspector.py` (`start_dual_inspector.sh`) shows both cameras' RGB and depth in
one window with per-camera selection/tracking. It imports `ImageView`, `RealSenseGrabber` and
`colorize_depth` from this project's `realsense_object_inspector.py`, the shared
`object_tracker.py`, and the OAK driver parameters from `oak_driver_params.py` (the same
`stereo_block()/params_yaml()` used by `_params_yaml()` here). Tracking a selection reports the
robust median depth of the tracked box (3-frame median while stable) and the winning cue.
