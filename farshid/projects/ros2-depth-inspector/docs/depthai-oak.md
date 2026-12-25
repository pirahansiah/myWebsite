# OAK-D / DepthAI on ROS 2

## Detect the device

```bash
lsusb | grep 03e7          # 03e7:2485 Intel Movidius MyriadX  (bootloader state, driver [none])
lsusb -t                   # port speed; depthai logs 'USB SPEED: SUPER' when it negotiated USB3
ls -l /dev/bus/usb/BBB/DDD # root:root rw-rw-r-- until the udev rule is applied -> mode 0666
```

The device sits in Movidius bootloader state until depthai downloads runtime firmware; `lsusb` alone
does not prove the camera is unusable. `bcdUSB 2.00` on the descriptor just means the board advertises
a USB2 id; the driver's "USB SPEED: SUPER" log line is the real negotiated speed.

## Packages

```bash
apt-cache search depthai | grep ros-lyrical        # depthai, depthai-bridge, depthai-descriptions,
                                                   # depthai-examples, depthai-filters, depthai-ros, depthai-ros-driver,
                                                   # depthai-ros-msgs (all installable from packages.ros.org)
apt-get -s install ros-lyrical-depthai-ros         # dry run resolves cleanly, no sudo needed
apt-cache show ros-lyrical-depthai | grep Depends # depthai-core 3.13.x pulls libopencv-dev etc.
```

`ros-lyrical-depthai` contains NO udev rules (verified with `dpkg-deb -c`), so write one yourself:

```bash
cat <<'EOF' | sudo tee /etc/udev/rules.d/80-depthai.rules >/dev/null
SUBSYSTEM=="usb", ATTRS{idVendor}=="03e7", MODE="0666"
EOF
sudo udevadm control --reload-rules && sudo udevadm trigger --subsystem-match=usb
```

## Launch

```bash
source /opt/ros/lyrical/setup.bash
ros2 launch depthai_ros_driver driver.launch.py --show-args   # real argument list
ros2 launch depthai_ros_driver driver.launch.py camera_model:=OAK-D
```

- No `camera.launch.py` in the v3 driver (the file name from older tutorials is gone). Launch files
  present: driver, driver_as_part_of_a_robot, pointcloud, rgbd_pcl, stereo_from_rosbag, vio, rtabmap,
  oaq_t, example_multicam, example_segmentation, calibration, sr_* variants.
- Args include `name` (default `oak`), `camera_model` (default `OAK-D-PRO`), `params_file`
  (`config/driver.yaml`), `use_rviz` (default false), `rviz_config`, `tf_prefix`, `namespace`.
- The driver auto-detects the board (`Device type: DM1098OAKD_WIFI`, logged as `Legacy model fallback -> OAK-D-S2`);
  `camera_model` only selects the URDF/calibration geometry. `pose_source=legacy` warnings are benign.
- Startup takes ~4 s after "Starting driver." — wait for `Driver ready!` in the log before checking topics.

## Topics (RGBD pipeline, default driver.yaml)

| Topic | Type / encoding | Shape |
|---|---|---|
| `/oak/rgb/image_raw` | sensor_msgs/Image, `bgr8` | 640x400 |
| `/oak/stereo/image_raw` | sensor_msgs/Image, `16UC1` depth in **millimetres** | 640x400 |
| `/oak/rgb/camera_info`, `/oak/stereo/camera_info` | CameraInfo | |
| `/oak/imu/data` | IMU (IMU extrinsics warning is benign) | |
| `/robot_description`, `/tf`, `/tf_static`, `/joint_states`, `/diagnostics` | | |

In the RGBD pipeline `/oak/stereo/image_raw` carries depth, not stereo RGB. Transports suffix
`/compressed`, `/compressedDepth`, `/theora`, `/zstd` are created too. Depth turned 16UC1 mm turns into
a readable picture only after clipping (~0.2–4 m) and a colormap; on a blank wall/ceiling expect heavy
banding and speckle — point the camera at a textured scene before calling the depth broken.

## Laptop webcam alongside

- `cv2.VideoCapture(0, cv2.CAP_V4L2)` opens the integrated camera at 640x480; index 2 gave a second
  640x360 stream; 1 and 3 are metadata nodes that fail to open.
- `/usr/bin/python3` has cv2 (4.10) and PyQt6; do not use the PATH `python3` (Hermes venv, no cv2/PyQt6/rclpy).

## The viewer

`scripts/oak_camera_viewer.py` is the tested dashboard: grid of OAK RGB (`/oak/rgb/image_raw`),
colorised OAK depth (`/oak/stereo/image_raw`), and webcam `/dev/video0`; each panel overlays name,
resolution and FPS; Q/Esc closes it. Requires the driver launch running and
`source /opt/ros/lyrical/setup.bash`. Launch it with `DISPLAY=:0` and terminal(background=true),
then verify the window with `xwininfo -root -tree | grep <title>`, grab a screenshot, crop to the window
(`ffmpeg -vf crop=1600:1000:X:Y`), and check visually that all three panels show live frames and FPS.
