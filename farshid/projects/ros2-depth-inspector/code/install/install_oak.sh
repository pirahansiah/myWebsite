#!/usr/bin/env bash
# Install ROS 2 DepthAI driver for the OAK-D camera + USB access rule.
# Run from a user shell (it calls sudo itself):
#   bash /run/media/farshid/50gb/ros2/install/install_oak.sh
set -euo pipefail

echo "==> [1/4] apt update"
sudo apt-get update

echo "==> [2/4] Installing ros-lyrical-depthai-ros (driver, bridge, examples)"
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y ros-lyrical-depthai-ros

echo "==> [3/4] Installing udev rule so the user can open the Movidius/OAK USB device"
cat <<'EOF' | sudo tee /etc/udev/rules.d/80-depthai.rules >/dev/null
# OAK / Luxonis DepthAI devices (Intel Movidius Myriad X) - vendor 03e7
SUBSYSTEM=="usb", ATTRS{idVendor}=="03e7", MODE="0666"
EOF
sudo udevadm control --reload-rules
sudo udevadm trigger --subsystem-match=usb || true
sleep 2

echo "==> [4/4] Verifying"
ls -l /etc/udev/rules.d/80-depthai.rules
ls -l /dev/bus/usb/007/002 2>/dev/null || true
ls /opt/ros/lyrical/share | grep -i depthai
echo "Done."
