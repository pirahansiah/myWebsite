OAK-D WIFI depth test (macOS, DepthAI 3.13, Python 3.12 venv at ~/.venvs/depthai)

Device: DM1098OAKD_WIFI, MXID 14442C10E1B25ED700, USB SuperSpeed (5 Gbps)
Cameras: CAM_A IMX378 (colour, 4K), CAM_B + CAM_C OV9282 (mono stereo pair, wide FOV)

Live preview (opens 3 OpenCV windows: RGB, depth colour map, rectified left):
  ~/.venvs/depthai/bin/python ~/oak-depth/oak_depth_live.py --rgb
  keys in window: q/Esc quit, s save snapshot, r cycle depth colour range
  options: --rotate 0|90|180|270 (default 180: board sits upside-down on the desk)
           --preset HIGH_DETAIL|DENSITY|DEFAULT|ROBOTICS|...   --size 640x400

Single snapshot (16-bit depth PNG in mm + colourised PNG + left rectified):
  ~/.venvs/depthai/bin/python ~/oak-depth/oak_depth_snapshot.py [--rgb]

Output folder: ~/oak-depth/snapshots/
  depth_raw_*.png  16-bit, 1 unit = 1 mm, 0 = invalid
  depth_vis_*.png  Turbo colour map, black = invalid
  *_rgb_*.png      colour frame, left_rect_*.png

Notes:
  * Depth arrives at 320x200 with size=640x400 (node halves it); left rectified is 640x400.
  * RGB at 1280x720 together with depth alignment crashed the device once
    (X_LINK_DEVICE_NOT_FOUND, device rebooted on its own). 640x360 RGB is stable;
    if it recurs, use a powered USB hub / direct USB-C port.
  * First ~1 s of frames is garbage while auto-exposure settles; scripts discard warm-up frames.

WiFi (ESP32 on the board, flashed 21 Dec 2026)
  Flash port: /dev/cu.usbserial-150 (micro-USB cable, ESP32-WROOM-32D UART bridge)
  Firmware:  ~/oak-depth/esp32-spi-message-demo/mjpeg_streaming_wifi
             ESP-IDF v4.4.8 at ~/oak-depth/esp-idf (built via ~/oak-depth/idf_run.sh, clean PATH)
             Patches vs upstream: -std=gnu++14 added to components/depthai-spi-api/CMakeLists.txt
             and mjpeg_streaming_wifi/main/CMakeLists.txt; WiFi creds in sdkconfig.defaults.
  WiFi:      joins SSID "notUse" (2.4 GHz WPA2; creds also in sdkconfig and ~/.hermes/cache/scratch/wifi.txt)
             IP from DHCP was 192.168.68.60 (gw 192.168.68.1) - may change on reconnect; reconnect
             logs print it on the serial port at 115200.
  Stream:    http://192.168.68.60/  -> MJPEG multipart/x-mixed-replace, 1920x1080 ~1.5 fps
  Feeder:    the DepthAI pipeline must run on the Mac (USB-C) and pushes JPEG over SPI to the ESP32:
               cd ~/oak-depth/esp32-spi-message-demo/mjpeg_streaming_wifi
               arch -x86_64 ~/.venvs/depthai215x86/bin/python main.py
             depthai 2.15.3 is pinned by the ESP32 SPI library; no arm64 wheel exists, so it runs
             under Rosetta (x86_64 Python 3.9 venv). depthai 2.34/2.17 gave garbled SPI framing.
  Re-flash:  env -i HOME=$HOME TERM=xterm PATH=$HOME/oak-depth/bin:/usr/bin:/bin:/usr/sbin:/sbin \
               /bin/bash ~/oak-depth/idf_run.sh 'cd $HOME/oak-depth/esp32-spi-message-demo/mjpeg_streaming_wifi && idf.py -p /dev/cu.usbserial-150 flash'
             (cmake 3 in ~/.venvs/cmake3 symlinked into ~/oak-depth/bin; Homebrew cmake 4 breaks IDF 4.4)
  Notes:     image is upside down because the board sits upside-down; single-client MJPEG works in Safari.
             ESP32 flash is 4 MB but image header says 2 MB (harmless warning).


X / social doc cards (21 Dec 2026)
  ~/oak-depth/doc/cards/x_post_01..08_*.png   8 cards, 1080x1350, render with oak_make_cards.py
  ~/oak-depth/doc/assets/                     RGB, depth map, left, wifi_stream.jpg used in the cards
  ~/oak-depth/doc/X_POST.md                   2-post copy (4 images per post) + alt text
  ~/oak-depth/reflash_esp32.sh                one-command ESP32 re-flash (uses idf_run.sh + ~/oak-depth/bin cmake 3)
  Depth scripts now assume the board is upright (rgb/depth captured upright on 21 Dec 2026);
  oak_depth_live.py still defaults to --rotate 180, pass --rotate 0 if the board sits upright.


Depth over Wi-Fi dashboard (21 Dec 2026)
  ~/oak-depth/oak_feeder_depth_server.py  (run under the x86_64 depthai 2.15.3 venv)
    - one process feeds RGB to the ESP32 (SPI) AND serves colourised stereo depth from the Mac
    - dashboard: http://192.168.68.56:8080/   (Mac IP was 192.168.68.56, en0)
      depth MJPEG: /depth   snapshot: /snapshot.jpg   stats JSON: /stats (fps, center mm, chip temp C)
    - start: arch -x86_64 ~/.venvs/depthai215x86/bin/python ~/oak-depth/oak_feeder_depth_server.py
    - flags: --lo/--hi mm window, --rotate 0|90|180|270, --no-spi (depth only), --rgb-url
    - stop:  pkill -f oak_feeder_depth_server.py   (frees port 8080; ESP32 stream then freezes on its last frame)
    - start a clean one: kill any old instance first, run the script, wait ~8 s, then pulse ESP32 reset (above)
  Clean start order (otherwise the ESP32 MJPEG framing is garbage):
    1) start the feeder script, 2) wait ~8 s, 3) pulse ESP32 reset via serial (RTS),
    4) wait ~10 s for WiFi + 5 s before reading the stream.
  Measured: depth 640x400 Turbo MJPEG at ~30 fps (~1.2 MB/s on LAN), chip temp ~61 C under load.
  Ticking sound: board has no fan/buzzer/speaker (BOM+render). Only moving part is the IMX378
  autofocus VCM (clicks when lens moves); otherwise ceramic capacitors/coils in the DC-DC rails
  tick on load changes (pipeline start/stop, device crash/restart). 61 C under load is normal.


Images added 21 Dec 2026 (user photos)
  ~/oak-depth/doc/a.DNG                      board photo (iPhone 14 Pro Max DNG 4032x3024)
  ~/oak-depth/doc/b.png                      live dashboard screenshot (RGB + depth, 1454x578)
  ~/oak-depth/doc/assets/hardware_photo.jpg  JPEG export of a.DNG (2400x1800) used in card 01
  ~/oak-depth/doc/assets/dashboard.png       copy of b.png used in cards 01 and 06
