# PUBG gameplay with ORB-SLAM3

A small CPU-only feasibility test for the VAMR team: feed first-person PUBG gameplay into ORB-SLAM3 and inspect its estimated camera motion, sparse map, and tracking status. No model was trained.

Contribution by Yuan Yu. Imported from [yyyuanfish/pubg-orb-slam3-baseline](https://github.com/yyyuanfish/pubg-orb-slam3-baseline/tree/a48e738414e4638dea5270fa1fc66f68365193e6), commit `a48e738414e4638dea5270fa1fc66f68365193e6`. The experimental code, configurations and recorded measurements are preserved; this team copy adapts documentation links and excludes video binaries, source footage, dependencies and build products.

**Main finding:** tracking can appear successful while many map-associated features lie on the on-screen minimap. Tracking coverage must not be interpreted as camera-position accuracy.

## Watch the results

| Experiment | Input | Tracking OK | Longest continuous tracking | Observed map IDs | Run time |
|---|---:|---:|---:|---:|---:|
| [Initial clip](https://github.com/yyyuanfish/pubg-orb-slam3-baseline/blob/a48e738414e4638dea5270fa1fc66f68365193e6/results/baseline_fov90/tracking_preview.mp4) | 30 s / 900 frames | 28.56% | 8.57 s | 2 | 58.3 s |
| [Walking with HUD](https://github.com/yyyuanfish/pubg-orb-slam3-baseline/blob/a48e738414e4638dea5270fa1fc66f68365193e6/results/walk_fov90/tracking_preview.mp4) | 18 s / 540 frames | 99.26% | 17.87 s | 1 | 29.9 s |
| [Same walking clip, cropped](https://github.com/yyyuanfish/pubg-orb-slam3-baseline/blob/a48e738414e4638dea5270fa1fc66f68365193e6/results/walk_crop_fov90/tracking_preview.mp4) | 18 s / 540 frames | 81.11% | 9.17 s | 2 | 28.8 s |

Open a video link and use **View raw / Download** if GitHub does not play it inline. HUD means the game's on-screen interface, such as its minimap and status bars.

The [English Google Docs report](https://docs.google.com/document/d/1hlAZokxb0QZewiSwVlqTPaW6eOtaFWf-1S1pQiZmT3c/edit) provides a short illustrated overview. The Markdown documentation below contains the experiment details directly in this repository.

![Walking with HUD: diagnostic plot](results/walk_fov90/diagnostics.png)

![Cropped walking clip: diagnostic plot](results/walk_crop_fov90/diagnostics.png)

## What was done

1. Built ORB-SLAM3 on an Apple Silicon Mac with 8 GB RAM, using a headless CPU configuration.
2. Prepared short clips from an existing public PUBG first-person video, resized to 960 × 540 at 30 fps.
3. Ran an initial 30-second clip and an 18-second walking clip.
4. Repeated the walking test after cropping major HUD regions, adjusting the camera principal point accordingly.
5. Exported frame-level tracking states, estimated poses, keyframes, sparse map points, plots, and diagnostic videos.

All three runs exited successfully. The viewer was disabled; upstream tracking, local mapping, and loop closing modules remained enabled. Successful loop closure was not verified.

## What we learned

For the walking clip with HUD, approximately **52.97%** of map-associated feature observations in Tracking OK frames fall within the approximate minimap rectangle. After the first three seconds, this is **74.09%**. These are rectangle counts with repeated observations across frames, not manually verified false-match rates.

Cropping removed the minimap and much of the interface, but the tracker still lost tracking and started another map. Cropping also removes scene content and changes feature distribution, so this test does not isolate the causal effect of HUD alone.

**There is no ground-truth camera trajectory. We have not measured position accuracy, ATE, or RPE.** Camera parameters are assumed, and monocular trajectories have arbitrary scale. Independent maps cannot be directly concatenated.

## Suggested team discussion

- Use one shared short sequence to compare methods and settings.
- Compare full-frame input with HUD feature masking while keeping the scene view and camera parameters fixed.
- Repeat runs and report initialization, tracking losses, continuous tracking duration, and HUD feature association.
- Use a dataset or game environment with verified reference camera poses before making claims about geometric accuracy.

## Files and reproduction

- [RESULTS.md](RESULTS.md): measurements, interpretation, and limitations.
- [REPRODUCING.md](REPRODUCING.md): environment and rerun instructions.
- `scripts/`: C++ runner, headless adapter, build and analysis scripts.
- `source_changes.patch`: changes against the pinned upstream ORB-SLAM3 revision.
- `data/`: camera settings and source metadata; original footage and extracted frames are not bundled.
- `results/`: diagnostic images, frame-level outputs, logs, and summaries. Videos are linked above from the original repository.

Local absolute paths in exported text files have been replaced with `<PROJECT_ROOT>`. Here, the project root means this `experiments/pubg_orb_slam3` directory. This is a sharing copy of the completed experiment, not a fresh independent replication.

## Source and attribution

Gameplay: [PUBG PC GAMEPLAY IN ERANGEL FULL FPP GAMEPLAY (NO COMMENTARY)](https://www.youtube.com/watch?v=zyeUfeHmA3Q), Xeon. Approximate source intervals: 02:12–02:42 and 02:36–02:54. The diagnostic clips contain third-party gameplay footage; ownership remains with the respective rights holders.

SLAM implementation: [UZ-SLAMLab/ORB_SLAM3](https://github.com/UZ-SLAMLab/ORB_SLAM3), revision `4452a3c4ab75b1cde34e5505a36ec3f9edcdc4c4`. ORB-SLAM3 is GPL-3.0 licensed; see [LICENSE](LICENSE). The code and adaptations in this repository are distributed under GPL-3.0. This license does not grant rights to third-party gameplay footage.

Experiment date: 21 November 2026.
