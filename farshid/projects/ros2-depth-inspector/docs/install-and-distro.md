# Installing ROS 2 on Ubuntu (apt path)

## 1. Pick the distro

```bash
cat /etc/os-release            # -> VERSION_CODENAME
# 26.04 resolute -> Lyrical Luth
# 24.04 noble    -> Jazzy Jalisco
# 22.04 jammy    -> Humble Hawksbill
```

Confirm the repo carries the distro's packages before promising an install:

```bash
curl -sI --max-time 15 http://packages.ros.org/ros2/ubuntu/dists/<codename>/Release | head -1
curl -s --max-time 180 http://packages.ros.org/ros2/ubuntu/dists/<codename>/main/binary-amd64/Packages.gz \
  | zcat | grep -E '^Package: ros-(<distro>-desktop|<distro>-ros-base|dev-tools)$' | sort -u
```

(Lyrical lives under `resolute`; the Packages.gz stream is ~100 MB and takes a few seconds.)

## 2. ros2-apt-source deb (keyring + repo in one)

Fetch the latest release tag from `https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest`,
then download `ros2-apt-source_<ver>.<codename>_all.deb` from
`https://github.com/ros-infrastructure/ros-apt-source/releases/download/<ver>/`.

`dpkg-deb -c` shows what it installs: keyring `/usr/share/keyrings/ros2-archive-keyring.gpg`,
sources `/usr/share/ros-apt-source/ros2.sources`, symlink `/etc/apt/sources.list.d/ros2.sources`.
Inspect the deb in the user cache dir before handing the install to the user — no privileges needed.

## 3. Install script recipe (sudo-blocked hosts)

Hermes refuses to pipe a password to `sudo -S`, and passwordless sudo is not configured here, so the
whole privileged part is one script the user runs. Shape that worked:

```bash
#!/usr/bin/env bash
set -euo pipefail
USER_NAME="${SUDO_USER:-$USER}"
USER_HOME="$(getent passwd "$USER_NAME" | cut -d: -f6)"
DEB="$USER_HOME/.cache/ros2-install/ros2-apt-source.deb"
sudo dpkg -i "$DEB"
sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y ros-<distro>-desktop ros-dev-tools
sudo rosdep init || true
sudo -u "$USER_NAME" rosdep update || true
if ! grep -q 'source /opt/ros/<distro>/setup.bash' "$USER_HOME/.bashrc"; then
  echo 'source /opt/ros/<distro>/setup.bash' >> "$USER_HOME/.bashrc"
fi
chown "$USER_NAME":"$USER_NAME" "$USER_HOME/.bashrc"
set +u; source /opt/ros/<distro>/setup.bash; echo "ROS_DISTRO=$ROS_DISTRO"
```

- `bash -n <script>` before handing it over; `chmod +x` it.
- It works both as `bash script.sh` (sudo prompts per command) and `sudo bash script.sh` (`SUDO_USER` is set then).
- Keep the deb download in `~/.cache/ros2-install/` so the script needs no network for that step.
- If the user skips the script, nothing gets installed — verify before reporting.

## 4. Verification after the user says done

```bash
ls /opt/ros/                                      # distro folder present
source /opt/ros/<distro>/setup.bash; echo $ROS_DISTRO; which ros2 rosdep colcon vcs
ros2 pkg list | wc -l                             # a desktop install is ~280-290 packages
dpkg -l | grep -c '^ii  ros-<distro>'             # ~290
# round trip
(timeout 8 ros2 run demo_nodes_cpp talker > /tmp/talker.log 2>&1 &)
timeout 5 ros2 run demo_nodes_py listener | head -4   # 'I heard: [Hello World: N]'
timeout 20 ros2 doctor | tail -3                  # All 5 checks passed
```

`ros2 doctor` prints "updated to a new version" UserWarnings for packages that have newer builds —
that is normal noise, check the final verdict line.

Leftover to check: `/etc/ros/rosdep/sources.list.d/` exists only after `sudo rosdep init`. If it is missing,
tell the user to run `sudo rosdep init && rosdep update` once before building packages.
