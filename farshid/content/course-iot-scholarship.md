---
layout: farshid_default
title: "IoT Scholarship: Edge AI with OpenVINO"
permalink: /notes/courses/iot-scholarship/
description: "IoT and Edge AI with OpenVINO: face recognition, object detection, pose estimation, and semantic segmentation."
---

IoT and [Edge AI](https://en.wikipedia.org/wiki/Edge_computing) with [OpenVINO](https://en.wikipedia.org/wiki/OpenVINO): [face recognition](https://en.wikipedia.org/wiki/Facial_recognition), [object detection](https://en.wikipedia.org/wiki/Object_detection), pose estimation, and semantic [segmentation](https://en.wikipedia.org/wiki/Image_segmentation).

# IoT Scholarship Foundation

## [Edge AI](https://www.ibm.com/think/topics/edge-computing) with [Intel](https://www.intel.com/) [OpenVINO](https://www.intel.com/content/www/us/en/developer/tools/openvino-toolkit/overview.html)

### Key Models
- Face recognition: [OpenCV](https://opencv.org/) 4.1.1
- Image classification: Deep learning with high accuracy
- Object detection: MobileNet SSD (~5 FPS)
- Pose estimation: Very fast and accurate
- Coral TPU: Good performance with modifications
- Intel Movidius Stick 2: Good with OpenCV and Python

### OpenVINO Pipeline
1. Pre-trained models from Open Model Zoo
2. Model Optimizer: TF/PyTorch/Caffe → IR format
3. Inference Engine: Run optimized IR models
4. Edge deployment: Input streams, MQTT, web serving

### Model Types
- Classification (yes/no, 1000 classes, 20K ImageNet)
- Detection (bounding boxes + classification)
- [Segmentation](https://docs.opencv.org/4.x/d3/d47/group__imgproc__segmentation.html) (semantic: all same class; instance: separate objects)
- Pose estimation
- Text recognition
- GANs

#IoT #OpenVINO #EdgeAI #FarshidPirahansiah