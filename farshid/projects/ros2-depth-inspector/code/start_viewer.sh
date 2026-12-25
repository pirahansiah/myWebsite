#!/usr/bin/env bash
# Start the OAK-D ROS 2 driver (if it is not already running) and open the
# all-cameras viewer window (OAK RGB + OAK depth + laptop webcam).
#
#   bash /run/media/farshid/50gb/ros2/start_viewer.sh
#
# Close the viewer with Q or Esc. To stop the driver afterwards:
#   pkill -f 'ros2 launch depthai_ros_driver'
# Note: do NOT enable `set -u` before sourcing ROS setup.bash — it reads unset vars.
source /opt/ros/lyrical/setup.bash
set -u
export DISPLAY="${DISPLAY:-:0}"
DIR="$(cd "$(dirname "$0")" && pwd)"

if ! pgrep -f 'depthai_ros_driver' >/dev/null 2>&1; then
  echo "Starting depthai_ros_driver (camera_model:=OAK-D) ..."
  nohup ros2 launch depthai_ros_driver driver.launch.py \
      camera_model:=OAK-D > /tmp/oak_driver.log 2>&1 &
  # wait for "Driver ready!" in the log (max ~25 s)
  for i in $(seq 1 25); do
    grep -q 'Driver ready!' /tmp/oak_driver.log 2>/dev/null && break
    sleep 1
  done
  grep -q 'Driver ready!' /tmp/oak_driver.log || {
    echo "Driver did not become ready — see /tmp/oak_driver.log"; tail -20 /tmp/oak_driver.log
    exit 1
  }
  echo "Driver ready."
fi

echo "Opening viewer window ..."
exec /usr/bin/python3 "$DIR/viewer/oak_camera_viewer.py"
