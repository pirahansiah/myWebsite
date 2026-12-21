#!/bin/bash
# Re-flash the ESP32 on the OAK-D WiFi (ESP-IDF 4.4.8, cmake 3 from ~/oak-depth/bin)
set -e
export HOME="${HOME:-/Users/farshid}"
exec env -i HOME="$HOME" TERM=xterm PATH="$HOME/oak-depth/bin:/usr/bin:/bin:/usr/sbin:/sbin" \
  /bin/bash "$HOME/oak-depth/idf_run.sh" "cd '$HOME/oak-depth/esp32-spi-message-demo/mjpeg_streaming_wifi' && idf.py -p /dev/cu.usbserial-150 flash"
