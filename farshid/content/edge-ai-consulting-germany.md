---
layout: farshid_default
title: "Computer Vision & Edge AI Expertise in Germany — Open to Roles"
permalink: /notes/edge-ai-consulting-germany/
description: "Dr. Farshid Pirahansiah is looking for a computer vision / edge AI engineering role in Germany. 10+ years, C++, CUDA, TensorRT, OpenVINO, NVIDIA Jetson. Available immediately."
tags: [edge-ai-consultant, computer-vision-consultant, germany, embedded-ai, nvidia-jetson, tensorrt, cuda, openvino, quantization, industrial-vision, cpp]
lang: en
translation: edge-ai-beratung
---

# [Computer Vision](https://en.wikipedia.org/wiki/Computer_vision) & Edge AI Expertise in Germany

I am **Dr. Farshid Pirahansiah**: a [computer vision](https://www.thecvf.com/) and edge AI engineer based in **Germany**, and currently **looking for my next engineering role in Germany** — nationwide in Germany, on-site or hybrid, available immediately. **10+ years**, **21 publications**, **3 patents**, and a working rule: the model only counts once it runs on the device in front of the customer.

The work below is what I bring to an engineering team: a model, a board, a deadline, and something that is too slow, too hot, or not reproducible on the hardware that has to ship. *Deutschsprachige Zusammenfassung:*
[Edge AI & Computer Vision in Deutschland](/farshid/content/edge-ai-beratung.md).

## What I bring to a team in Germany

- **Production-ready vision pipelines** — [camera](https://en.wikipedia.org/wiki/Camera) capture, calibration, pre/post-processing
  and inference wired into a system that keeps its frame rate under load.
- **Hardware-level optimization** — quantization, kernel- and graph-level tuning, and a
  realistic measurement of what the target device can actually do.
- **Prototype rescue & technical due diligence** — a working demo that has to become a
  product, or a hardware/AI decision that has to be made before the budget is committed.
- **Team enablement** — paired engineering and review, so the knowledge stays in your team
  instead of in a slide deck.

## Hardware and software I optimize on

| Layer | What I work with |
|---|---|
| Edge accelerators | NVIDIA Jetson (AGX Orin, Orin Nano, Xavier), Google Coral TPU, Hailo-8, Intel NCS2, Kria KV260 FPGA |
| [GPU](https://en.wikipedia.org/wiki/Graphics_processing_unit) & runtime | CUDA, [TensorRT](https://developer.nvidia.com/tensorrt), cuDNN, OpenVINO, ONNX Runtime, GGUF/llama.cpp, MLX/CoreML on Apple silicon |
| Precision & compression | INT8 / FP16 quantization, calibration, layer fusion, structured pruning, KV-cache and memory budgeting |
| Vision & C++ | C++17/20, OpenCV, G-API, PyTorch → TensorRT deployment, Python/Numba/Cython hotspots |
| Microcontrollers & [RISC-V](https://en.wikipedia.org/wiki/RISC-V) | [ESP32](https://en.wikipedia.org/wiki/ESP32) / [ESP32-C3](https://www.espressif.com/en/products/socs/esp32) (ESP-IDF, Arduino, BLE HID, OLED UI, TinyML), [RISC-V](https://riscv.org/) RV32/RV64 targets (ESP32-C3/C6 cores, K210/K230-class vision SoCs) |
| Systems | real-time pipelines, multi-camera synchronization, RDMA/Thunderbolt capture, thermal and power limits, MIPI/GStreamer |

## Problems I have worked on

These are the kinds of problems I have worked on. Each one is a real engineering problem
I have written up on this site — the links go to the notes, so you can judge the depth
before we ever talk.

### "Our detector runs at 4 FPS on the Jetson we already bought"

An FP32 PyTorch model on an embedded device is the classic case. The work: build a
TensorRT engine for the exact target, calibrate INT8 on your own images, move
pre-processing onto the [GPU](https://www.nvidia.com/) so the CPU stops being the bottleneck, and batch what can be
batched. See [CUDA development on Windows](/farshid/content/note-cuda-vscode.md) and
[How PyCUDA compiles and runs C kernels](/farshid/content/note-pycuda.md) for the
toolchain side, and the
[CV, DL & ML optimization guide](/farshid/content/optimization-index.md) for the
method-by-method approach.

### "It works on the workstation and falls apart on the device"

Memory ceilings, thermal throttling and a different operator set are three different
problems that look alike. The work: measure the real budget on the device, profile where
the frames are actually lost, and shrink the model to fit the memory you have.
The [local-LLM-on-a-weak-machine write-up](/farshid/content/local-llm-hermes-low-ram.md)
is the same method applied to a language model on an 8 GB machine.

### "We have cameras, but the system does not see reliably"

Calibration, sync and geometry before networks: multi-camera rigs where the frames do not
line up, optical flow that breaks under fast motion or changing light, 3D reconstruction
that drifts. See
[3D vision & real-time multi-camera systems](/farshid/content/note-3d-vision.md),
[Optical flow: challenges and solutions](/farshid/content/note-optical-flow.md) and the
[cabling notes for multi-camera capture](/farshid/content/cable-hub.md).

### "The problem starts below Linux: a microcontroller and a few hundred kilobytes"

ESP32 / ESP32-C3 firmware (which is a RISC-V core): sensor and camera work, BLE HID,
an OLED UI, and a model small enough to fit — flashed and measured with ESP-IDF or
Arduino. Working example on this site:
[four firmwares on one €3 RISC-V board](/farshid/content/esp32-c3-oled/). Broader ISA
and toolchain notes: [RISC-V for AI](/farshid/content/course-risc-v/).

### "We need a model on the device, without a cloud and without a GPU"

Small-model work for edge devices: choosing an architecture that fits, quantizing it, and
running it locally — from a 1-bit 4B language model on an old laptop
([notes](/farshid/content/local-llm-hermes-low-ram.md)) to
[image generation on 8 GB](/farshid/content/qwen-image-21-local.md), plus
[the ESP32-C3 board work](/farshid/content/esp32-c3-oled.md) where the whole budget is a
few hundred kilobytes.

## How I work

1. **Understand the actual bottleneck** — the model, the hardware, the deadline and the
   accuracy that is non-negotiable. No slide deck, no hand-waving.
2. **Measure on the target device** — profiling, a written finding: what is slow, what is
   fixable, what will not fit, and where the risk sits.
3. **Implement and review** — C++, Python and CUDA in the team's toolchain and CI, with a
   working reference the engineers can extend.
4. **Document the hand-over** — pipelines, profiling scripts and reasoning, so the next
   engineer (or the next model) can reproduce it.

## Location & availability

- **Based in Germany** — open to roles in Germany.
- **Available immediately**, on-site, hybrid or remote.

## Credentials

- **21 publications** — journal articles, conference papers and book chapters:
  [see the list](/farshid/content/atlas.md#publications).
- **3 patents** — moving-vehicle detection, facial analysis for advertising, and GAN-based
  face augmentation: [patent pages](/farshid/content/atlas.md#publications).
- **Google Scholar** — [citation profile](https://scholar.google.com/citations?user=GvCEy4QAAAAJ&hl=en)
  with h-index 8 and 142 citations.
- **Full CV** — [roles, education and project history](/farshid/content/computer-vision.md).
- **Legal & privacy** — [Impressum / legal notice](/farshid/content/impressum.md) and
  [privacy policy](/farshid/content/privacy.md).

## Get in touch

- **Job search page** — [open to work in Germany](/farshid/content/job-germany.md).
- **LinkedIn** — [https://www.linkedin.com/in/pirahansiah/](https://www.linkedin.com/in/pirahansiah/) with the role, the team and the problem.
- **Everything I have published** — [the Atlas](/farshid/content/atlas.md) or [all pages](/farshid/content/wiki.md).

*English version of this page: [Computer Vision & Edge AI Expertise in Germany](/farshid/content/edge-ai-consulting-germany.md); German version: [Edge AI & Computer Vision in Deutschland](/farshid/content/edge-ai-beratung.md).*
