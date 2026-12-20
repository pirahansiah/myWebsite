---
layout: farshid_default
title: "3D SLAM and Humanoid Robot Linkages"
permalink: /notes/pubs/journals/3d-slam-humanoid/
description: "Survey of 3D SLAM techniques for localization, mapping, and humanoid robot applications."
---

Survey of 3D [SLAM](https://en.wikipedia.org/wiki/Simultaneous_localization_and_mapping) techniques for localization, mapping, and humanoid [robot](https://en.wikipedia.org/wiki/Robot) applications.

3D_SLAM_Simultaneous_Localization_And_Mapping_Trends_And_Humanoid_Robot_Linkages

https://www.pirahansiah.com/notes/pubs/journals/3D_SLAM_Simultaneous_Localization_And_Mapping_Trends_And_Humanoid_Robot_Linkages/

[spotify](https://podcasters.spotify.com/pod/show/pirahansiah/episodes/3D-SLAM-Simultaneous-Localization-And-Mapping-Trends-And-Humanoid-Robot-Linkages-e2prg07)

[PDF Download](http://journalarticle.ukm.my/6644/1/4429-10302-1-SM.pdf  )

  ![3D SLAM Simultaneous Localization And Mapping Trends And Humanoid Robot Linkages](/farshid/content/3d-slam-humanoid-robots.png)

  <img src="/farshid/content/3d-slam-humanoid-robots.png" alt="Simultaneous Localization And Mapping Trends And Humanoid Robot Linkages" style="max-width: 100%; height: auto;">

# Simultaneous Localization and Mapping Trends and Humanoid [Robot](https://www.ifr.org/) Linkages

## 1. Introduction
- [SLAM](https://openslam-org.github.io/): Simultaneous Localization and Mapping
  - Real-time map creation and localization
  - [Robotics](https://www.ieee-ras.org/) application: goal determination, motion planning
  - Usage in rescue missions, medical field, pipeline inspection, and more
  - Challenges: sensor uncertainty, correspondence, loop closing, time complexity

## 2. SLAM Methods
- [Kalman Filter](https://en.wikipedia.org/wiki/Kalman_filter) (KF)
  - Bayesian filter handling uncertainty
  - Extended KF (EKF), Unscented KF (UKF), SEIF improvements
  - Challenges: computational resources, landmark growth
- Particle Filter
  - Non-parametric recursive algorithm
  - Handles non-linearity and non-Gaussian noise
  - FastSLAM algorithms: O(P log L) complexity
- Graph-based SLAM
  - Nodes as robot poses, edges as spatial constraints
  - State-of-the-art for speed and accuracy
- Feature-based SLAM
  - Describes environments using point features
  - Laser ranging systems for mapping

## 3. SLAM Evaluation Methods
- Allocated Resources
  - Processing time and memory usage
  - EKF, CEKF, and UKF comparisons
- Precision and Noise
  - Reducing drift and noise
  - Odometry, laser, radar, [camera](https://en.wikipedia.org/wiki/Camera) usage
- Environmental Factors
  - Outdoor, indoor, underwater, dynamic environments
  - 3D maps, point maps for environmental challenges

## 4. SLAM for Humanoid Robots
- Humanoid challenges: degrees of freedom, camera variability
- Solutions:
  - [Stereo vision](https://en.wikipedia.org/wiki/Computer_stereo_vision) setup
  - Local 3D maps for footstep planning
  - Real-time VSLAM using single camera (e.g., HRP-2)
  - GPU-accelerated tracking for humanoid tasks

## 5. Datasets for SLAM
- Online datasets for SLAM research
  - Indoor and outdoor datasets
  - Popular datasets: Intel research lab, MIT CSAIL, FHW Museum
- Benchmark datasets
  - Ground truth needed for accurate mapping

## 6. Conclusion and Future Work
- New combinatory SLAM methods: grid-based FastSLAM, graph-based SLAM
- Challenges: 3D SLAM for humanoid robots, noisy vision from robot motion
- Future research: [stereo vision](https://docs.opencv.org/4.x/dd/d53/tutorial_py_depthmap.html) SLAM in real-world environments, stereo video stabilization, [3D mapping](https://www.ros.org/)