# OAK-D depth diagnostics — 2026-12-25

Goal: find out why the depth looks noisy/"doesn't work" and pick settings + check firmware.

## 1. Device facts (read with depthai 3.13.0 Python, `/home/farshid/.venv`)

| Item | Value |
|---|---|
| Product name | `DM1098OAKD_WIFI` (OpenCV AI Kit OAK-D, RVC2) |
| Serial / name | `14442C10E1B25ED700`, name `7.1` |
| RGB sensor (CAM_A) | IMX378, 4056x3040 (12 MP) |
| Stereo sensors | CAM_B / CAM_C: OV9282 1280x800 (global shutter mono) |
| USB speed | `SUPER` (USB 3) |
| Calibration | present in EEPROM: stereo baseline **7.5 cm** (pair CAM_B–CAM_C 7.486 cm) |
| Crash dump | none in EEPROM |
| Firmware | shipped inside the depthai library — `depthai` 3.13.0 (device fw `f9f2bd82…`, bootloader 0.0.29) |
| Updates available | `ros-lyrical-depthai` apt = 3.13.0 = latest; pip depthai latest = 3.13.0 → **no firmware/library update available** |

So: calibration OK, USB3 OK, firmware current.

## 2. Why the depth looks bad: 3 independent reasons

1. **Scene.** The camera currently points at a white wall/ceiling corner with a bright lamp
   (glare/bloom). The OAK-D (original, 2020) is **passive stereo: no IR projector**. A smooth
   textureless wall has nothing to match → sparse, speckled depth with horizontal streaks.
   Evidence: with a held red card (textured, 0.7–1.1 m) the depth cluster was 0.69 m ± 1.5 cm
   (single selftest result: median 0.699 m, std 0.016 m, MAD 0.009 m); the wall around it stayed noisy.
   → For good depth, point the camera at objects with texture/edges (text, books, furniture);
   depth range is best ~0.4–4 m.
2. **The 4000x3000 "fullres" mode.** The stereo depth is computed at 1280x800; in RGBD mode the
   driver aligns it to the RGB frame (`StereoDepth.inputAlignTo`). With `rgb.i_publish_full_resolution`
   the depth gets warped/upscaled to 4000x3000 on the device: the driver logs
   `Stereo alignment error: 1, trying to recover.` and `inputAlignTo is distorted`, the visible map is
   interpolated noise (rough 5.9 %, drift 35 %), and the device got stressed (see §4).
3. **Default stereo config.** The driver default (`i_depth_preset: FAST_ACCURACY`,
   `i_stereo_conf_threshold: 15`, `i_lr_check: true`, `i_subpixel: true`, `i_disparity_width:
   DISPARITY_96`, distortion correction on) leaves speckle; post-processing filters were off.

## 3. Measured configurations

Probe = 4 s warm-up, then 6 frames on `/oak/stereo/image_raw` (RELIABLE QoS);
`valid%` = pixels 0.1–15 m, `rough>3%` = fraction of valid pixels differing from 3x3 median by >3 %,
`drift` = median relative change between consecutive frames, `align` = alignment errors in the log.

| Driver config (RGB / stereo) | fps | valid% | rough>3% | drift | align |
|---|---|---|---|---|---|
| fullres: RGB 4000x3000, stereo 1280x800 | ~5 | 39.4 | 5.9* | 35.4 | 1 error |
| 1920x1080, no filters | 22.4 | 43.3 | 31.5 | 41.5 | 0 |
| 1920x1080 + temporal + threshold | 12.0 | 35.1 | 36.9 | 37.6 | 0 |
| 1920x1080 + spatial + threshold | **12.0** | **49.9** | 23.8 | 44.1 | 0 |
| 1920x1080 + spatial + temporal + threshold | 9.2 | 52.8 | 24.3 | 0.0** | 0 |
| 1280x800 RGB + spatial + temporal + threshold | — | 55.3 | 55.0 | 38.1 | 0 |

\* artificially low because 1280x800 depth is upscaled 3.1x (interpolation smooths pixel noise).
\** temporal filter output repeats previous depth → no change between frames (but this lags moving
objects, which is bad for live tracking).

Chosen default: **1920x1080 RGB + 1280x800 stereo → aligned 1920x1080 depth with spatial filter +
threshold filter (300–8000 mm)** → 12 fps depth, ~50 % valid, no alignment error, no smoothing lag.

Direct depthai (bypassing ROS) tests of the stereo presets at 1280x800 with the driver's
confidence/dlr settings gave 24 % valid (FAST_ACCURACY+conf15) up to 43 % with spatial+temporal —
same conclusion: on this scene only filters help, the scene is the limiting factor.

## 4. Crash dumps found (and what they mean)

`~/.cache/depthai/crashdumps/` contained 4 dumps from today:

- `01:26` — watchdog timeout (1.5 s) after a long run; ended in watchdog reset (`errorId 9001`).
- `01:29` — `MIPI HS error on ctrl 4/2/3` → `Exited with error code 1` in `PlgSrcMipi`.
- `02:12` — watchdog timeout after telemetry run (`errorId 9001`).
- `02:20` — `INTERNAL_ERROR_CORE` (`errorId 30`); timestamp matches **exactly** the moment the
  `component_container` was force-killed (SIGTERM after failing to handle SIGINT for 5 s).

Interpreting: the 02:20 dump is a shutdown artefact of a hard-killed container, not a runtime crash.
The watchdog/MIPI dumps coincide with runs where the device was killed/restarted during heavy
pipeline (12 MP RGB alignment or filter post-processing). No dump appeared during a clean 40 s run of
the chosen config. Recommendation: (a) avoid the 4000x3000 mode, (b) shut the driver down with
SIGINT/Ctrl-C rather than kill -9, (c) if depth ever stays frozen/zero, unplug/replug the camera
(USB power cycle) — that is the firmware "reset" for RVC2 (firmware is re-downloaded by the library
on every connect, so there is nothing else to flash).

## 5. Practical tips

- Textured objects 0.4–4 m: clean depth; blank walls / lamps / glass: noise & holes — expected.
- Selecting an object: the depth-cluster filter in the app (±4 % band) isolates the object from the
  background; make the box cover mostly the object.
- `--res fullres` still exists for RGB detail, but accept 5 fps, upscaled depth and device stress.

## 6. Stereo filter sweep on the real OAK-D (2026-12-25, after the camera was reconnected)

Same scene (~1.2 m away), aligned 1920x1080 depth, ROI 0.36..0.64 x 0.32..0.62, 8 s each,
configs run sequentially through `depthai_ros_driver` (script: scratch `oak_depth_eval*.py`):

| config | depth fps | valid % (frame) | valid % (ROI) | ROI median | ROI sigma (1.4826 MAD) |
|---|---|---|---|---|---|
| raw (no filters) | 22.5 | 57.3 | 70.5 | 1216 mm | 89 mm |
| temporal + threshold only | 11.9 | 64.4 | 76.2 | 1197 mm | 79 mm |
| spatial(1) + threshold, 1280x720 | 10.8 | 65.4 | 78.0 | 1200 mm | 80 mm |
| spatial(1) + temporal + threshold  **(default now)** | **7.6** | **72.8** | **82.9** | 1198 mm | 79 mm |
| spatial(1) + speckle + threshold | 5.3 | 54.8 | 73.4 | 1190 mm | 79 mm |
| spatial(1)+temporal+speckle+threshold | 4.6 | 61.4 | 78.6 | 1192 mm | 79 mm |
| spatial(2) + temporal + speckle + lr + threshold (first version) | 3.2 | 64.5 | 82.2 | 1182 mm | 80 mm |
| spatial(2) + threshold | 5.0 | 67.7 | 82.2 | 1191 mm | 80 mm |

Notes: left-right check on/off made no difference on this driver/hardware (identical numbers),
speckle lowers coverage on this unit, and `spatial iterations 2` costs fps for no gain.
The default in `viewer/oak_driver_params.py` is the bold row (spatial 1 + temporal + threshold).
The telemetry also confirmed the earlier limit: on a dark perforated mesh held 0.4–0.9 m from
the lens both sensors drop to ~6–7 % valid in the ROI (nothing a filter can fix — IR absorption
+ holes); on normal textured objects the filtered chain gives ~73 % overall / ~83 % ROI.

## 7. OAK-D-LITE (replacement unit, 2026-12-25)

Device: `OAK-D-LITE` (depthai 3.13 reports name `OAK-D-LITE`, USB SUPER, board 1844301031BB721200):
IMX214 colour (4208x3120), 2x OV7251 mono (640x480 only), baseline 75 mm. Because the mono
sensors are 640x480, stereo **cannot** run at 1280x800 — `oak_driver_params` now sets stereo
640x400 for this model and passes `camera_model:=OAK-D-LITE`.

Measured with the shared 1080p config (RGB 1920x1080 + stereo 640x400, spatial 1 + temporal +
threshold + subpixel): driver `Device type: OAK-D-LITE`, `Driver ready!`; RGB **22.1 fps**,
aligned depth 1920x1080 (upscaled from 640x400) **22.2 fps**. On a close laptop scene the
selected ROI had 11 % valid depth (surface at 0.39-0.43 m; sparse because of the dark grille and
the tiny baseline-limited stereo at 0.4 m). On the previous unit's ~1.2 m scene the same filter
chain gave 72.8 % valid / 82.9 % ROI. So the Lite is much faster (small sensors) at the same
filter settings, but its depth is coarser (640x400 upscaled 3x to 1920x1080) and its minimum
useful range is larger (75 mm baseline, small pixels).

