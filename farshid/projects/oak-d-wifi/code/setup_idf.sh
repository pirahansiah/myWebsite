#!/bin/bash
set -e
export PATH=/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin
cd "$HOME/oak-depth"
if [ ! -d esp-idf ]; then
  git clone -b v4.4.8 --depth 1 --shallow-submodules --recursive https://github.com/espressif/esp-idf.git esp-idf
fi
cd esp-idf
./install.sh esp32
echo "IDF_INSTALL_DONE"
