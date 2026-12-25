#!/usr/bin/env bash
# Launch the OAK-D Object Inspector (single-window RGB + depth + measurement + recording).
#
#   bash /run/media/farshid/50gb/ros2/start_inspector.sh
#
# The app starts the depthai_ros_driver itself if the OAK-D topics are not live
# (default 1080p: 1920x1080 RGB + filtered aligned depth @ ~22 fps; --res fullres = 4000x3000 @ ~5 fps,
#  heavy on the device: alignment errors / firmware watchdog crashes were seen in fullres mode).
#
# Usage:  start_inspector.sh [--res fullres|1080p] [--out DIR] [--no-driver] [--selftest]
#
#   drag on RGB or depth = select object     click = quick box
#   right-click = clear                      R = start/stop recording
#   Q / Esc = quit
#
# Outputs (default base = this folder):
#   recordings/rec_<timestamp>/  rgb.mp4 (H.264) + depth.mkv (FFV1 lossless 16-bit)
#                                + frames.jsonl (ROS stamps) + session.json + objects.jsonl
#   measurements/objects.jsonl   every selection, measurements/ + selections/sel_*.png crops
# source ROS before enabling `set -u` (setup.bash reads unset variables)
source /opt/ros/lyrical/setup.bash
set -u
export DISPLAY="${DISPLAY:-:0}"
DIR="$(cd "$(dirname "$0")" && pwd)"
exec /usr/bin/python3 "$DIR/viewer/oak_object_inspector.py" "$@"
