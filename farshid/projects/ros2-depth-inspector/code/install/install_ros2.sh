#!/usr/bin/env bash
# Install ROS 2 Lyrical on Ubuntu 26.04 (resolute) — run with sudo from a user shell:
#   bash /run/media/farshid/50gb/ros2/install/install_ros2.sh
# (the script invokes sudo itself where needed, so don't run the whole thing under sudo)
set -euo pipefail

USER_NAME="${SUDO_USER:-$USER}"
USER_HOME="$(getent passwd "$USER_NAME" | cut -d: -f6)"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DEB="$SCRIPT_DIR/ros2-apt-source_1.3.0.resolute_all.deb"
[ -f "$DEB" ] || DEB="$USER_HOME/.cache/ros2-install/ros2-apt-source.deb"

if [ ! -f "$DEB" ]; then
  echo "ERROR: $DEB not found" >&2; exit 1
fi

echo "==> [1/6] Installing ROS 2 apt source (key + repo for resolute)"
sudo dpkg -i "$DEB"

echo "==> [2/6] apt update"
sudo apt-get update

echo "==> [3/6] Installing ros-lyrical-desktop + ros-dev-tools (this takes a while)"
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y ros-lyrical-desktop ros-dev-tools

echo "==> [4/6] rosdep init + update"
sudo rosdep init || echo "rosdep init already done / skipped"
sudo -u "$USER_NAME" rosdep update || echo "rosdep update skipped"

echo "==> [5/6] Adding source line to $USER_HOME/.bashrc"
if ! grep -q 'source /opt/ros/lyrical/setup.bash' "$USER_HOME/.bashrc"; then
  echo 'source /opt/ros/lyrical/setup.bash' >> "$USER_HOME/.bashrc"
fi
chown "$USER_NAME":"$USER_NAME" "$USER_HOME/.bashrc"

echo "==> [6/6] Verifying"
set +u
source /opt/ros/lyrical/setup.bash
echo "ROS_DISTRO=$ROS_DISTRO"
which ros2 && ros2 --help | head -3
dpkg -l | grep -c '^ii  ros-lyrical'
echo "Done."
