---
layout: farshid_default
title: "Multi-Threshold for License Plate Recognition"
permalink: /notes/pubs/papers/multi-threshold-plate/
description: "Adaptive multi-threshold approach using MLP for license plate recognition systems."
---

Adaptive multi-threshold approach using [MLP](https://en.wikipedia.org/wiki/Multilayer_perceptron) for [license plate recognition](https://en.wikipedia.org/wiki/Automatic_number-plate_recognition) systems.

Multi-threshold_Approach_for_License_Plate_Recognition_System

https://www.pirahansiah.com/notes/pubs/papers/Multi-threshold_Approach_for_License_Plate_Recognition_System

[spotify]( https://podcasters.spotify.com/pod/show/pirahansiah/episodes/My-Conference-Paper-Multi-threshold-Approach-for-License-Plate-Recognition-System-e2ps2fe)

[PDF Download My Conference Paper]( http://waset.org/publications/3636 )

  ![My Conference Paper  Multi-threshold Approach for License Plate Recognition System ](/farshid/content/multi-threshold-license-plate.png)

  <img src="/farshid/content/multi-threshold-license-plate.png" alt="My Conference Paper:  Multi-threshold Approach for License Plate Recognition System"  style="max-width: 100%; height: auto;">

# Multi-threshold Approach for [License Plate Recognition](https://github.com/openalpr/openalpr) System

## 1. Introduction
   - **Objective**: Propose an adaptive multi-threshold approach for [image segmentation](https://en.wikipedia.org/wiki/Image_segmentation), specifically in [object detection](https://en.wikipedia.org/wiki/Object_detection).
   - **Application**: Malaysian License Plate Recognition (LPR) system.
   - **Challenge**: Different types of license plates require varied detection techniques depending on the country.

## 2. Adaptive Multi-threshold Approach
   - **Key Method**:
     - [Multi Layer Perceptron](https://scikit-learn.org/stable/modules/neural_networks_supervised.html) (MLP) trained by [backpropagation](https://en.wikipedia.org/wiki/Backpropagation) to optimize threshold values.
     - Finds optimum threshold values by analyzing the peak value from a graph of object count versus threshold ranges.
   - **Advantages**:
     - Adaptive to different types of license plates, including single-line and double-line plates with varying fonts.

## 3. Comparison with Other Threshold Methods
   - **Other Techniques**:
     - Kittler and Illingworth’s Threshold
     - Potential Difference
     - [Otsu’s Method](https://docs.opencv.org/4.x/d7/d4d/tutorial_py_thresholding.html)
   - **Performance**:
     - The adaptive multi-threshold approach improves overall performance compared to these existing methods.

## 4. License Plate Recognition Process
   - **Steps**:
     1. **[Image Segmentation](https://docs.opencv.org/4.x/d3/d47/group__imgproc__segmentation.html)**: Applies multi-thresholding to separate the license plate and individual characters.
     2. **Character Segmentation**: Uses the threshold values to segment characters within the license plate region.
     3. **Recognition**: Classifies the segmented characters to extract the license plate number.

## 5. Conclusion and Future Work
   - **Key Findings**:
     - The proposed adaptive multi-threshold method enhances the performance of the LPR system.
   - **Future Work**:
     - Further improvements are underway to accommodate real-time system specifications.