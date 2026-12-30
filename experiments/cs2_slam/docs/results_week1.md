[Front page](../../../README.md) · [All parts](../../README.md) · [This part](../README.md) · [Wiki](../../../wiki/Home.md)

# Week 1 results: six SLAM systems on clip B2

**Setup**
- **Clip:** B2, one player's first-person view of round 4 of a CS2 match on de_mirage, with the HUD and the weapon hidden (see [dataset.md](dataset.md)).
- **Frames:** 111.0 s, converted to 1,666 frames at 960×540 and 15 fps.
- **Intrinsics:** fx = fy = 360, cx = 480, cy = 270, no distortion.
- **Hardware:** a laptop RTX 4060 (8 GB) in WSL2 with Ubuntu 22.04.

**Scoring**
- **Alignment:** evo's absolute pose error after Sim(3) alignment (`--align --correct_scale --t_max_diff 0.02`).
- **ATE:** the position RMSE, given as a percentage of the ground-truth path length over the stretch the run covers. One game unit is about one inch, so the whole 11,573-unit path is about 294 m.
- **Tracked:** the time span the run's poses cover, as a share of the clip.
- **Ground truth:** shifted by 2/60 s; see [Timing correction](#timing-correction).

The exact commands are in [runbook.md](runbook.md), and the raw numbers are in [`results/clip1/`](../results/clip1). Repeat runs of these systems, and the other clips, are in [results_overnight.md](results_overnight.md).

## Main table

| System | Tracked (%) | ATE (% of path) | RMSE (game units) | Speed (fps) | Peak GPU memory (GB) | Notes |
|---|---|---|---|---|---|---|
| ORB-SLAM3, biggest map | 31 | 0.10\* | 4.7 | 65.5§ | – (CPU) | Started a map 12 times, so it lost track about 11 times. Its biggest map covers 31.1–65.3 s (141 keyframes); its last map only 107.4–111 s. Repeat runs on 23 Nov: biggest maps over 17 and 29 % of the clip, at 0.20 and 0.09 %. |
| DPV-SLAM | 100 | 4.35 | 503 | 9.7 | 2.7 | DPVO with loop closure. Repeat runs on 23 Nov scored 3.70 and 5.47 %. |
| DPVO | 100 | 6.10 | 706 | 10.5 | 2.1 | No loop closure. Repeat runs on 23 Nov scored 3.94 and 4.65 %, so the 29 % gain from loop closure in this run is within run-to-run noise. |
| MASt3R-SLAM, our intrinsics | 25 | 2.55\* | 24.9 | 5.3 | 7.1 | Lost track at 27.4 s and never relocalized (21 keyframes). |
| MASt3R-SLAM, no intrinsics | 62 | 2.64\* | 184 | 3.2 | 7.8 | Lost track at 69.1 s and never relocalized (100 keyframes). |
| VGGT-SLAM 2.0 | 100 | 2.60 | 300 | 14.0† | 5.3 | Lowest error on the whole clip; 266 keyframes, no gap longer than 3 s. A repeat run gave identical poses. |
| ViPE | 100 | 5.74 | 664 | 0.11‡ | 7.8 | A pose for every frame. Its own focal length estimate, 359.9 px, is within 0.04 % of ours. About 4 h of compute. |

\* Only over the part the run tracked, so it cannot be compared with the full-clip rows; the tables below compare every run on the same stretches.

**Speed notes**
- **Wall-clock time:** speed counts the whole run, including model loading.
- † **VGGT-SLAM:** timed on the repeat run of 23 November: 1,666 frames in 119 s, loading included. The first run took 25 min because it downloaded 5 GB of weights. The `Average FPS` line VGGT-SLAM prints counts only its keyframes.
- ‡ **ViPE:** the laptop slept during the run, so this uses only the awake time, about 4.0 h of the 4.8 h timed. We estimated it from the GPU log, which gains a line about every 1.03 s while the laptop is awake.
- § **ORB-SLAM3:** 1 ÷ its mean tracking time per frame (15.3 ms on the CPU). This leaves out loading the vocabulary and the mapping that runs in parallel threads.

**Peak GPU memory** is the whole card as `nvidia-smi` reports it, including what Windows uses.

## The same stretches

A dash means the run did not cover that stretch, and **bold** marks the best in each column. The keyframe-only systems (MASt3R-SLAM, VGGT-SLAM) have no pose between about 62 and 65 s.

**From the start.** These stretches compare the runs that lost track early with the others.

| System | 0–27.4 s (974 units) | 0–69.1 s (6,954 units) | Whole clip, 0–111 s (11,573 units) |
|---|---|---|---|
| ORB-SLAM3, biggest map | – | – | – |
| DPV-SLAM | 15.33 | 4.90 | 4.35 |
| DPVO | 7.51 | 3.82 | 6.10 |
| MASt3R-SLAM, our intrinsics | 2.55 | – | – |
| MASt3R-SLAM, no intrinsics | 2.90 | 2.64 | – |
| VGGT-SLAM 2.0 | **2.03** | 1.78 | **2.60** |
| ViPE | 5.50 | **1.04** | 5.74 |

**By part of the clip.** Each part is aligned on its own, so this measures accuracy within the part rather than drift from the start. The parts follow what happens in the clip (see below).

| System | Steady, 19.3–65 s (6,491 units) | ORB-SLAM3's map, 31.1–65.3 s (4,602 units) | Flicks and dark corridor, 65–82 s (1,515 units) | Firefight, 82–111 s (3,528 units) | Rest of the clip, 69.1–111 s (4,613 units) |
|---|---|---|---|---|---|
| ORB-SLAM3, biggest map | – | **0.10** | – | – | – |
| DPV-SLAM | 1.01 | 0.11 | 4.59 | 3.64 | 6.07 |
| DPVO | 2.59 | 0.23 | 8.36 | 4.58 | 9.66 |
| MASt3R-SLAM, our intrinsics | – | – | – | – | – |
| MASt3R-SLAM, no intrinsics | 2.22 | 1.91 | – | – | – |
| VGGT-SLAM 2.0 | 1.61 | 0.92 | **1.71** | **2.37** | **1.48** |
| ViPE | **0.21** | 0.21 | 8.13 | 3.50 | 3.53 |

## Findings

1. **Precision and robustness are different winners.**
   - **Steady stretch (31–65 s):** ORB-SLAM3 (0.10 %, 4.7 units, about 12 cm) and DPV-SLAM (0.11 %) are the most precise, with ViPE (0.21 %) and DPVO (0.23 %) close behind. VGGT-SLAM (0.92 %) and MASt3R-SLAM (1.91 %) are several times less precise.
   - **Hard parts:** VGGT-SLAM holds up best, with 1.71 % through the flicks and the dark corridor and 2.37 % in the firefight. In the flicks and corridor, ViPE and DPVO reach about 8 %, and ORB-SLAM3 and MASt3R-SLAM have lost track.
   - So VGGT-SLAM wins the whole clip by surviving the hard parts, not by being the most precise.
2. **The classical baseline cannot start during freeze time.** ORB-SLAM3 started a map 12 times and kept nothing before 31 s. During freeze time (about the first 19 s) the player barely moves, and a single camera has to move, not just turn, to measure depth.
3. **ViPE is the most accurate over 0–69 s (1.04 %).** Most of its whole-clip error comes from the flicks and the dark corridor. It is also by far the slowest: about 4 h of compute for 111 s of video on our GPU.
4. **MASt3R-SLAM never relocalized after losing track.** With our intrinsics it lost track sooner, at 27.4 s instead of 69.1 s. ViPE's own estimate confirms those intrinsics, so wrong intrinsics are not the reason.
5. **Loop closure helps over the whole clip but hurts the start.** DPV-SLAM beats DPVO over the whole clip (4.35 % against 6.10 %), but over the first 27 s it is twice as bad (15.33 % against 7.51 %).
6. **Short stretches are fragile.** The first 27 s contain little movement (974 units) and few keyframes, so small changes move those percentages a lot. For example, the timing correction moved MASt3R-SLAM from 2.22 % to 2.55 % there.

## What happens in clip B2

We found these events by decoding the video frame by frame. They line up with where the systems lost track.

| Time (s) | What happens | Effect on the runs |
|---|---|---|
| 0–19.3 | Freeze time: the player only looks around, including a fast look at 4.3–4.8 s | No movement, so monocular systems cannot measure depth; ORB-SLAM3 cannot start a map |
| 27–28 | Turns at up to 550°/s next to walls | MASt3R-SLAM (our intrinsics) is lost at 27.4 s |
| 29.4–30.5 | Close-up of a plain wall | ORB-SLAM3's biggest map starts right after, at 31.1 s |
| 65.4, 66.8, 69.1, 70.1 | Flicks of 64–76° between two consecutive frames at 15 fps | ORB-SLAM3's biggest map ends at 65.3 s; MASt3R-SLAM (no intrinsics) is lost at 69.1 s |
| 70–82 | A dim corridor with almost no texture | ViPE and DPVO drift (about 8 % in 65–82 s) |
| 81–102 | A firefight with more flicks, up to about 750°/s | |

There are no cuts, flashbangs or motion blur in B2. The median rotation speed is 17°/s, and 3.2 % of the 15 fps steps rotate more than 20°.

## Timing correction

Each recorded frame shows the game 33 ms, or two frames at 60 fps, before its timestamp. We found this by scoring ORB-SLAM3's biggest map with small time offsets (`scripts/timing_check.sh`). Its error was lowest at −0.033 s: 4.7 units, against 7.4 units at 0. The most likely cause is the two empty frames at the start of every recorded video file (see [dataset.md](dataset.md)).

`scripts/shift_gt.py` corrects this by moving the ground truth 2/60 s later. After that, the lowest error is at offset 0, and every run was scored again. The whole-clip numbers barely changed. Precise numbers dropped by up to a third: ORB-SLAM3 went from 7.4 to 4.7 units, and DPV-SLAM on 31–65 s from 7.1 to 5.0 units.

## Versions

Every system was cloned on 21–23 November 2026 from its default branch, except MASt3R-SLAM, which used its `windows` branch. To reproduce exactly, check out these commits after cloning (`git checkout <commit>`):

| Repository | Commit |
|---|---|
| DPVO (DPVO and DPV-SLAM) | `0ac95b6` |
| MASt3R-SLAM, `windows` branch | `6717231` |
| VGGT-SLAM | `35327ac` |
| ViPE | `ead2e00` |
| ORB-SLAM3 | `4452a3c` |
| Pangolin (`v0.8`, ORB-SLAM3's viewer library) | `aff6883c` |

The install commands and the changes we made (ORB-SLAM3 patches, the VGGT-SLAM loop-closure checkpoint) are in [runbook.md](runbook.md).
