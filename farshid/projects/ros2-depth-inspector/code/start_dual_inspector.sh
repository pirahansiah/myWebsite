#!/usr/bin/env bash
# Dual Object Inspector — RealSense D415 + OAK-D depth in ONE window, with live object tracking.
#
#   bash /run/media/farshid/50gb/ros2/start_dual_inspector.sh
#   bash /run/media/farshid/50gb/ros2/start_dual_inspector.sh --selftest
#
# Left column  = Intel RealSense D415 (pyrealsense2, direct USB): RGB + colourised aligned depth.
# Right column = Luxonis OAK-D (ROS 2 topics /oak/rgb/image_raw + /oak/stereo/image_raw):
#                RGB + colourised aligned depth. If no /oak/* images arrive and an OAK-D is on USB
#                the app starts depthai_ros_driver itself with the filtered stereo config
#                (viewer/oak_driver_params.py); --no-oak-driver disables that.
# Drag on any of the four views = select & track an object in that camera (MultiCueTracker:
# depth + HSV colour + SIFT + NCC + Kalman). Right-click / C = clear. Q / Esc = quit.
#
# Interpreter: /home/farshid/.venv/bin/python (pyrealsense2, PyQt6, cv2, numpy). ROS 2 is sourced
# below when present so rclpy works inside the venv (empy/pyyaml/lark installed there).
set -u
export DISPLAY="${DISPLAY:-:0}"
DIR="$(cd "$(dirname "$0")" && pwd)"
if [ -f /opt/ros/lyrical/setup.bash ]; then
  set +u
  # shellcheck disable=SC1091
  source /opt/ros/lyrical/setup.bash
  set -u
fi
exec /home/farshid/.venv/bin/python "$DIR/viewer/dual_object_inspector.py" "$@"
