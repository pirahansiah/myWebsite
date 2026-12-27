---
layout: farshid_default
title: "OAK-D WiFi on macOS — depth over USB, video over WiFi"
permalink: /projects/oak-d-wifi/
description: "Full setup log of a DM1098OAKD_WIFI on macOS: DepthAI depth over USB, flashing the blank ESP32, MJPEG over SPI + 2.4 GHz Wi-Fi, and a live RGB + depth dashboard. Code, commands, numbers and 8 X post cards."
---

# OAK-D WiFi on macOS — depth over USB, video over WiFi

Background: [ESP32](https://en.wikipedia.org/wiki/ESP32), [Wi-Fi](https://en.wikipedia.org/wiki/Wi-Fi), [USB-C](https://en.wikipedia.org/wiki/USB-C).

Full documentation of bringing a **DM1098OAKD_WIFI** (OAK-D WiFi / OAK-D-IoT-75 carrier) to life on macOS:
Myriad X stereo depth over USB-C, a blank ESP32 flashed with ESP-IDF 4.4.8, a live 1080p MJPEG stream
over SPI + 2.4 GHz Wi-Fi in Safari, and a combined RGB + depth dashboard.

**Open the full page (text + all code + images + cards):** [index.html](index.html)

![OAK-D WiFi board](images/hardware_photo.jpg)

![Live RGB + depth dashboard](images/dashboard.png)

## What is inside

- **Full page** — [index.html](index.html): hardware, DepthAI 3.13 depth over USB, ESP32 bring-up, Wi-Fi join, end-to-end MJPEG stream, depth dashboard, gotchas, runbook, all source code, 8 cards.
- **Code** — [code/](code/): `oak_depth_live.py`, `oak_depth_snapshot.py`, `oak_feeder_depth_server.py`, `oak_make_cards.py`, `oak_doc_assets.py`, `reflash_esp32.sh`, `idf_run.sh`, `setup_idf.sh`, `feeder_main.py`.
- **Images** — [images/](images/): board photo from `a.DNG` (`hardware_photo.jpg`), dashboard screenshot (`dashboard.png` from `b.png`), `depth_vis.png`, `depth16.png`, `depth_vis_raw.png`.
- **X post cards** — [cards/](cards/): `x_post_01_cover.png` … `x_post_08_runbook.png` (1080×1350, 4 images per post, 2-post thread).
- **Docs** — [docs/README.txt](docs/README.txt) (runbook text) and [docs/X_POST.md](docs/X_POST.md) (post copy + alt text).
- **3D print** — [cad/](cad/): printable enclosure (`oak_box_tray.stl`, `oak_box_lid.stl`), robot adapter plate for the Lexibook POWERMAN MASTER (`robot_mount_plate.stl`), previews, parametric `build_oak_box.py` and [cad/README.txt](cad/README.txt).

## Quick facts

| Item | Value |
|---|---|
| Board | DM1098OAKD_WIFI · Myriad X (RVC2) MXID 14442C10E1B25ED700 · ESP32-WROOM-32D |
| Cameras | CAM_A IMX378 12 MP colour · CAM_B + CAM_C OV9282 mono stereo |
| Depth over USB | DepthAI 3.13 (Python 3.12) · 320×200 uint16 mm · 30 fps |
| ESP32 firmware | Luxonis `esp32-spi-message-demo` / `mjpeg_streaming_wifi` · ESP-IDF 4.4.8 |
| MJPEG over Wi-Fi | 1920×1080 · 278–318 KB/frame · ~1.5 fps · ~400 KB/s at `http://192.168.68.60/` |
| Depth dashboard | `oak_feeder_depth_server.py` (depthai 2.15.3, x86_64 Rosetta) · `http://192.168.68.56:8080/` |
| Pin that matters | depthai 2.15.3 for the 2021 SPI library (no arm64 wheel → x86_64 Python 3.9 venv) |
| Chip temp | 60–66 °C under full load (normal) |
