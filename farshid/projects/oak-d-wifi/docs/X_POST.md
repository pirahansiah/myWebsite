# X / Twitter post pack — OAK-D WiFi setup

8 cards, 1080×1350 (4:5). X allows max 4 images per post → publish as a 2-post thread.
Files in ~/oak-depth/doc/cards/

Post 1 (attach 01–04):
  x_post_01_cover.png
  x_post_02_hardware.png
  x_post_03_depth.png
  x_post_04_esp32.png

Post 2 (attach 05–08, reply to Post 1):
  x_post_05_wifi.png
  x_post_06_end_to_end.png
  x_post_07_gotchas.png
  x_post_08_runbook.png

------------------------------------------------------------
POST 1 TEXT (use as-is or edit)
------------------------------------------------------------
My OAK-D WiFi (DM1098OAKD_WIFI) shipped with a blank ESP32 and a working Myriad X.

1) Depth over USB: DepthAI 3.13, 30 fps, 320×200 uint16 depth in mm.
2) Flashed the blank ESP32 over its UART with ESP-IDF 4.4.8.

Details + gotchas in the thread 🧵

------------------------------------------------------------
POST 2 TEXT (reply to Post 1)
------------------------------------------------------------
3) ESP32 joins 2.4 GHz WiFi → 192.168.68.60.
4) Host pushes MJPEG over SPI → HTTP → Safari: 1920×1080, ~280 KB/frame, ~1.5 fps.

Gotchas: old SPI lib pins depthai 2.15.3 (Rosetta), reset ESP32 after feeder restart, demo archived.
Runbook in last image.

------------------------------------------------------------
ALT TEXT
------------------------------------------------------------
01 cover: Dark technical doc cover card: "OAK-D WiFi: depth over USB, video over WiFi." Shows a photo of the green OAK-D WiFi board with its cameras and ESP32 next to a screenshot of the live RGB + depth dashboard, plus badges MJPEG 1920×1080, ~1.5 fps over SPI, 2.4 GHz Wi-Fi.

02 hardware: Card "What's on the board" listing DM1098OAKD_WIFI board, Myriad X VPU, IMX378 colour camera, 2× OV9282 stereo cameras, ESP32-WROOM-32D 2.4 GHz Wi-Fi, micro-USB ESP32 UART, with a Cameras → Myriad X → ESP32 block diagram.

03 depth: Card "Depth works out of the box": Turbo depth map, stats 30 fps, 320×200 depth, uint16 millimetres, 640×400 rectified left, and a DepthAI 3 StereoDepth pipeline code snippet.

04 esp32: Card "The Wi-Fi chip shipped blank": ESP32 serial boot log showing flash read err 1000, four fix steps (ESP-IDF 4.4.8, cmake 3.31.6, gnu++14 patch, WiFi creds in sdkconfig), flash output with hash verified, and an after-flash callout.

05 wifi: Card "2.4 GHz only, WPA2, DHCP": ESP32 serial log showing connected with notUse, WPA2-PSK, RSSI −48, station IP 192.168.68.60, three stat cards for SSID, IPv4 and UART baud, plus a curl example.

06 end-to-end: Card "Sensor → Myriad X → SPI → Wi-Fi → Safari": pipeline diagram IMX378 → VideoEncoder MJPEG → SPIOut → ESP32-WROOM-32D → Safari, measured stats 1920×1080, 278–318 KB per frame, ~1.5 fps, ~400 KB/s, a live RGB + depth dashboard screenshot, and MJPEG multipart headers.

07 gotchas: Card "Things that cost time": six cards on version pinning depthai 2.15.3 under Rosetta, archived demo, reset order after feeder restart, USB power crash at 720p RGB, 180° sensor orientation, and a harmless flash size warning.

08 runbook: Card "Reproduce it": commands to run the depth preview, the WiFi feeder under Rosetta, open http://192.168.68.60/ in Safari, re-flash the ESP32 with reflash_esp32.sh, and the file locations under ~/oak-depth.
