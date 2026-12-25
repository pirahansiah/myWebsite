#!/usr/bin/env bash
# Launch the RealSense Object Inspector (colour + aligned depth + measurement + tracking + recording).
#
#   bash /run/media/farshid/50gb/ros2/start_realsense_inspector.sh
#
# Uses Intel RealSense SDK (pyrealsense2) directly — no ROS needed. The interpreter is the
# project venv /home/farshid/.venv (pyrealsense2, PyQt6, cv2, numpy).
#
# Usage: start_realsense_inspector.sh [--color-res 1920x1080] [--depth-res 1280x720] [--fps 30]
#                                      [--out DIR] [--selftest]
#
#   drag on colour or depth = select object     click = quick box
#   right-click = clear                         R = start/stop recording
#   Q / Esc = quit
#
# Outputs (default base = this folder):
#   recordings/rec_<timestamp>/  rgb.mp4 (H.264) + depth.mkv (FFV1 lossless 16-bit mm)
#                                + frames.jsonl + session.json + objects.jsonl + track.jsonl
#   measurements/objects.jsonl   every selection, measurements/selections/sel_*.png crops
set -u
export DISPLAY="${DISPLAY:-:0}"
DIR="$(cd "$(dirname "$0")" && pwd)"
# ROS 2 publishing is optional: source the ROS setup when it exists so the tracked object is
# published on /object_inspector/track (+/bbox, /centroid, /distance) while the app runs.
if [ -f /opt/ros/lyrical/setup.bash ]; then
  set +u
  # shellcheck disable=SC1091
  source /opt/ros/lyrical/setup.bash
  set -u
fi
exec /home/farshid/.venv/bin/python "$DIR/viewer/realsense_object_inspector.py" "$@"
