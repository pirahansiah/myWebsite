---
layout: farshid_default
title: "Computer Vision & Edge AI in Deutschland — Offen für Stellen"
permalink: /notes/edge-ai-beratung/
description: "Dr. Farshid Pirahansiah sucht eine Stelle als Computer-Vision- / Edge-AI-Entwickler in Deutschland. 10+ Jahre, C++, CUDA, TensorRT, OpenVINO, NVIDIA Jetson. Sofort verfügbar."
tags: [edge-ai-beratung, computer-vision-beratung, deutschland, embedded-ai, nvidia-jetson, tensorrt, cuda, openvino, quantisierung, industrielle-bildverarbeitung, cpp]
lang: de
translation: edge-ai-consulting-germany
---

# Computer Vision & Edge AI in Deutschland — offen für Stellen

Ich bin **Dr. Farshid Pirahansiah** — Computer-Vision- und Edge-AI-Entwickler in **Germany, Deutschland**, und **auf der Suche nach meiner nächsten Entwicklerrolle in Deutschland**: Germany und bundesweit, vor Ort, hybrid oder remote, sofort verfügbar. **10+ Jahre** Berufserfahrung, **21 Publikationen**, **3 Patente**.

Die Arbeit unten ist das, was ich in ein Engineering-Team bringe: ein Modell, eine Platine, ein Termin — und ein System, das zu langsam, zu heiß oder auf der Zielhardware nicht reproduzierbar läuft. *English version:* [Computer Vision & Edge AI Expertise in Germany](/farshid/content/edge-ai-consulting-germany.md).

## Was ich in ein Team bringe

- **Produktionsreife Vision-Pipelines** — Kameraerfassung, Kalibrierung, Vor- und
  Nachverarbeitung und Inferenz so verdrahtet, dass die Bildrate auch unter Last hält.
- **Hardware-nahe Optimierung** — Quantisierung, Kernel- und Graph-Optimierung, plus eine
  belastbare Messung dessen, was die Zielplattform wirklich leisten kann.
- **Prototypen-Rettung & technische Bewertung** — vom funktionierenden Demo zum Produkt,
  oder eine Hardware-/KI-Entscheidung, die vor der Budgetfreigabe fallen muss.
- **Wissen im Team** — gemeinsames Arbeiten und Code-Review, damit das Know-how im
  Unternehmen bleibt und nicht in einer Präsentation.

## Hardware und Software, auf der ich optimiere

| Ebene | Werkzeuge und Plattformen |
|---|---|
| Edge-Beschleuniger | NVIDIA Jetson (AGX Orin, Orin Nano, Xavier), Google Coral TPU, Hailo-8, Intel NCS2, Kria KV260 (FPGA) |
| [GPU](https://en.wikipedia.org/wiki/Graphics_processing_unit) & Runtime | CUDA, [TensorRT](https://developer.nvidia.com/tensorrt), cuDNN, OpenVINO, ONNX Runtime, GGUF/llama.cpp, MLX/CoreML auf Apple Silicon |
| Präzision & Kompression | INT8-/FP16-Quantisierung, Kalibrierung, Layer-Fusion, strukturiertes Pruning, Speicher-Budgetierung |
| Vision & C++ | C++17/20, OpenCV, G-API, [PyTorch](https://en.wikipedia.org/wiki/PyTorch) → TensorRT Deployment, Python/Numba/Cython-Hotspots |
| Mikrocontroller & [RISC-V](https://en.wikipedia.org/wiki/RISC-V) | [ESP32](https://en.wikipedia.org/wiki/ESP32) / [ESP32-C3](https://www.espressif.com/en/products/socs/esp32) (ESP-IDF, [Arduino](https://en.wikipedia.org/wiki/Arduino), BLE HID, OLED-UI, TinyML), [RISC-V](https://riscv.org/) RV32/RV64 (RISC-V-Kerne im ESP32-C3/C6, Vision-SoCs der K210/K230-Klasse) |
| Systeme | Echtzeit-Pipelines, Multi-Kamera-Synchronisation, RDMA/Thunderbolt-Capture, Thermal- und Power-Limits, MIPI/GStreamer |

## Typische Fragestellungen aus der Praxis

### „Unser Detektor läuft mit 4 FPS auf dem bestellten Jetson"

Ein FP32-PyTorch-Modell auf einem Embedded-Gerät ist der Klassiker. Die Arbeit: ein
TensorRT-Engine für genau diese Zielplattform bauen, INT8 auf den eigenen Bildern
kalibrieren, die Vorverarbeitung auf die [GPU](https://www.nvidia.com/) verlagern und batchten, was sich batchen
lässt. Hintergrundnotizen: [CV-, DL- & ML-Optimierungsleitfaden](/farshid/content/optimization-index.md)
und [PyCUDA: C-Kernel aus Python](/farshid/content/note-pycuda.md).

### „Auf dem Rechner läuft es, auf dem Gerät nicht"

Speichergrenzen, Thermal Throttling und ein anderer Operator-Satz sind drei verschiedene
Probleme, die gleich aussehen. Die Arbeit: das echte Budget auf dem Gerät messen, das
Profil auswerten, und das Modell so weit verkleinern, dass es in den vorhandenen Speicher
passt — dieselbe Methode, mit der ich ein Sprachmodell auf 8 GB zum Laufen bringe
([Notizen](/farshid/content/local-llm-hermes-low-ram.md)).

### „Wir haben Kameras, aber das System sieht nicht zuverlässig"

Kalibrierung, Synchronisation und Geometrie kommen vor den neuronalen Netzen:
Multi-Kamera-Rigs, die nicht deckungsgleich sind, Optischer Fluss, der bei schneller
Bewegung oder wechselndem Licht bricht, 3D-Rekonstruktion, die driftet. Siehe
[3D-Vision & Multi-Kamera-Systeme](/farshid/content/note-3d-vision.md),
[Optical Flow: Herausforderungen und Lösungen](/farshid/content/note-optical-flow.md) und
[Verkabelung für Multi-Kamera-Capture](/farshid/content/cable-hub.md).

### „Das Problem beginnt unterhalb von Linux: ein Mikrocontroller und ein paar hundert Kilobyte"

ESP32-/ESP32-C3-Firmware (ein RISC-V-Kern): Sensorik und Kamera, BLE HID, OLED-UI und
ein Modell, das klein genug ist — geflasht und vermessen mit ESP-IDF oder [Arduino](https://www.arduino.cc/).
Funktionierendes Beispiel auf dieser Seite:
[vier Firmwares auf einem 3-Euro-RISC-V-Board](/farshid/content/esp32-c3-oled.md).
ISA- und Toolchain-Notizen: [RISC-V for AI](/farshid/content/course-risc-v.md).

### „Das Modell muss aufs Gerät — ohne Cloud, ohne GPU"

Kleine Modelle für Edge-Geräte: passende Architektur wählen, quantisieren, lokal
ausführen — vom 1-Bit-4B-Sprachmodell auf einem alten Laptop bis zur
[Bildgenerierung mit 8 GB](/farshid/content/qwen-image-21-local.md) und der
[ESP32-C3-Board-Arbeit](/farshid/content/esp32-c3-oled.md), bei der das gesamte Budget ein
paar hundert Kilobyte beträgt.

## Wie ich arbeite

1. **Den eigentlichen Engpass verstehen** — Modell, Hardware, Termin und die Genauigkeit,
   die nicht verhandelbar ist. Keine Folien, kein Hand-waving.
2. **Auf dem Zielgerät messen** — Profiling und eine schriftliche Einschätzung: was
   langsam ist, was machbar ist, was nicht passt, wo das Risiko liegt.
3. **Umsetzen und reviewen** — C++, Python und CUDA in der vorhandenen Toolchain und CI,
   mit einer Referenz, die das Team weiterführen kann.
4. **Übergabe dokumentieren** — Pipelines, Profiling-Skripte und Begründung, damit die
   nächste Entwicklerin oder der nächste Entwickler es reproduzieren kann.

## Standort & Verfügbarkeit

- **Ansässig in Germany, Deutschland** — offen für Stellen in Germany und bundesweit.
- **Sofort verfügbar**, vor Ort, hybrid oder remote.

## Nachweise

- **21 Publikationen** — Fachartikel, Konferenzbeiträge und Buchkapitel:
  [Liste](/farshid/content/atlas.md#publications).
- **3 Patente** — Erkennung bewegter Fahrzeuge, Gesichtsanalyse für Werbung,
  GAN-basierte Gesichtsaugmentation: [Patentseiten](/farshid/content/atlas.md#publications).
- **Google Scholar** — [Zitationsprofil](https://scholar.google.com/citations?user=GvCEy4QAAAAJ&hl=en),
  h-Index 8, 142 Zitierungen.
- **Vollständiger CV** — [Rollen, Ausbildung und Projekte](/farshid/content/computer-vision.md).
- **Rechtliches** — [Impressum](/farshid/content/impressum.md) und
  [Datenschutzerklärung](/farshid/content/privacy.md).

## Kontakt

- **Stellensuche** — [offen für Stellen in Deutschland](/farshid/content/job-germany.md).
- **LinkedIn** — [https://www.linkedin.com/in/pirahansiah/](https://www.linkedin.com/in/pirahansiah/), mit Rolle, Team und Problem.
- **Alles Weitere** — [Atlas](/farshid/content/atlas.md) oder
  [alle Seiten](/farshid/content/wiki.md).

*English version: [Computer Vision & Edge AI Expertise in Germany](/farshid/content/edge-ai-consulting-germany.md).*
