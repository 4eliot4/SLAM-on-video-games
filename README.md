# SLAM on Video Games

**Vision Algorithms for Mobile Robotics (VAMR) - Course Project**

## Overview

This project explores the application of **Simultaneous Localization and Mapping (SLAM)** to video game environments using gameplay recordings.

The objective is to reconstruct a 3D representation of a virtual environment while simultaneously estimating the camera trajectory of a player from monocular video. By adapting existing SLAM techniques to video games, we aim to address challenges specific to gameplay footage, including dynamic objects, user interface overlays, and scene transitions.

An additional goal is to **align recordings from multiple players into a shared map**, allowing their trajectories to be visualized within the same reconstructed environment.

## Project Objectives

- **3D Reconstruction:** Recover the geometry of a selected game environment from monocular gameplay recordings.
- **Camera Pose Estimation:** Estimate player camera trajectories using visual SLAM.
- **Robust Visual Tracking:** Handle dynamic objects, HUD overlays, and abrupt scene changes.
- **Loop Closure:** Recognize previously visited locations to reduce accumulated drift.
- **Multi-Player Mapping:** Align trajectories from different gameplay recordings into a common coordinate frame.
- **Visualization:** Display reconstructed environments and player trajectories in a unified map.

## Methodology

The project builds upon existing monocular SLAM and Structure-from-Motion (SfM) techniques, with a focus on adapting them to gameplay footage.

The planned pipeline consists of:

1. **Video Preprocessing:** Extract frames, identify scene transitions, and handle interface overlays.
2. **Feature Extraction and Matching:** Detect and associate visual features across consecutive frames.
3. **Visual SLAM:** Estimate camera motion and reconstruct a sparse 3D map using an existing SLAM framework.
4. **Loop Closure:** Detect revisited regions and improve trajectory consistency.
5. **Multi-Sequence Alignment:** Register recordings from different players into a shared map.
6. **Visualization:** Represent reconstructed game areas and estimated player trajectories.

### Technical Challenges

- Moving objects and non-static environments
- HUD elements and other visual overlays
- Camera cuts, teleportation, and discontinuous motion
- Motion blur and rapid camera rotations
- Scale ambiguity inherent to monocular reconstruction
- Consistent map alignment across independent recordings

## Initial Experiments

Yuan's [PUBG ORB-SLAM3 baseline](experiments/pubg_orb_slam3/README.md) includes the headless macOS runner, camera settings, upstream compatibility patch, reproduction notes, and recorded diagnostics from three short gameplay trials. The comparison highlights how minimap features can inflate the apparent tracking coverage; no ground-truth trajectory accuracy has been measured.

See the [results and limitations](experiments/pubg_orb_slam3/RESULTS.md) and [reproduction instructions](experiments/pubg_orb_slam3/REPRODUCING.md). Replay videos are linked from the experiment README rather than duplicated in this repository. The experiment's code retains its [GPL-3.0 license](experiments/pubg_orb_slam3/LICENSE).

## Tools and References

The project investigates established computer vision frameworks, particularly:

- **ORB-SLAM3:** Visual SLAM, camera tracking, mapping, and loop closure.
- **COLMAP:** Structure-from-Motion and multi-view 3D reconstruction.

### References

1. Campos, C., et al. (2021). *ORB-SLAM3: An Accurate Open-Source Library for Visual, Visual–Inertial, and Multimap SLAM.* IEEE Transactions on Robotics, 37(6), 1874–1890.
2. Schönberger, J. L., & Frahm, J.-M. (2016). *Structure-from-Motion Revisited.* CVPR, 4104–4113.
3. Richter, S. R., et al. (2016). *Playing for Data: Ground Truth from Computer Games.* ECCV.

## Expected Results

The expected outcome is a working pipeline capable of processing gameplay videos, reconstructing selected parts of a game environment, and estimating camera trajectories.

The final visualization will aim to illustrate how different players navigate the same virtual environment by displaying their trajectories within a shared reconstructed map.

## Course Information

- **Course:** Vision Algorithms for Mobile Robotics (VAMR)
- **Institution:** ETH Zürich / University of Zürich
- **Supervisor:** Titus Cieslewski
- **Submission Deadline:** January 4, 2027
- **Course Website:** [Robotics and Perception Group — Teaching](https://rpg.ifi.uzh.ch/teaching.html)

---

*This repository contains the implementation, experiments, and results developed as part of the VAMR course project.*
