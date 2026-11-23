# SLAM on CS2 gameplay

How well do today's monocular visual SLAM systems follow a first-person video game? We record Counter-Strike 2 gameplay from match replays and run SLAM systems on it. A replay stores every player's true position and view angles 64 times per second, so every recorded frame comes with exact ground truth, which ordinary game footage cannot give.

This is a mini project for the course Vision Algorithms for Mobile Robotics (VAMR) at the University of Zurich, Fall 2026. The team is Shivamm, Zhenxin and Julian.

## Week 1 at a glance

We ran six systems on clip B2: 111 s of one player's view, with the HUD and weapon hidden, at 960×540 and 15 fps. The error is the absolute trajectory error after Sim(3) alignment, as a percentage of the path length.

| System | Whole clip | Steady part (31–65 s) | Flicks and dark corridor (65–82 s) | Speed (fps) | Peak GPU (GB) |
|---|---|---|---|---|---|
| ORB-SLAM3 | lost track, 31 % tracked | **0.10 %** | lost | 65.5 (CPU) | – |
| DPV-SLAM | 4.35 % | 0.11 % | 4.59 % | 9.7 | 2.7 |
| DPVO | 6.10 % | 0.23 % | 8.36 % | 10.5 | 2.1 |
| MASt3R-SLAM, no intrinsics | lost at 69 s | 1.91 % | lost | 3.2 | 7.8 |
| VGGT-SLAM 2.0 | **2.60 %** | 0.92 % | **1.71 %** | 1.1 | 5.3 |
| ViPE | 5.74 % | 0.21 % | 8.13 % | 0.11 | 7.8 |

- **Steady movement:** classical ORB-SLAM3 and the optimization-based DPV-SLAM are the most precise, at about 5 game units (12 cm) of error over 117 m.
- **Fast flicks, a dark corridor and a firefight:** most systems lose track or drift. VGGT-SLAM survives them, and that is why it wins the whole clip.

All tables, notes and findings are in [docs/results_week1.md](docs/results_week1.md).

## Repository layout

| Path | Contents |
|---|---|
| [`docs/runbook.md`](docs/runbook.md) | Every step and command we ran, from recording the clips to the results tables |
| [`docs/results_week1.md`](docs/results_week1.md) | Week 1 results, findings and the timing correction |
| [`docs/dataset.md`](docs/dataset.md) | The clips, how they were recorded, the camera intrinsics and what the videos contain |
| [`scripts/`](scripts) | Ground truth, conversion and scoring scripts (see below) |
| [`configs/`](configs) | Camera files for DPVO, MASt3R-SLAM and ORB-SLAM3, and the WSL settings |
| [`results/clip1/`](results/clip1) | The scoring output for clip B2, as text and CSV |

| Script | What it does |
|---|---|
| `gt_from_demo.py` | One player's camera path over a tick range of a CS2 replay, in TUM format, and a plot of it on the map |
| `retime.py` | Puts a SLAM trajectory on the ground-truth clock (frame numbers or nanoseconds to seconds) |
| `row.py` | The results line for one run: tracked %, ATE as % of path, speed, peak GPU memory and the gaps without a pose |
| `span.py` | Scores every run on the same stretches of the clip, so runs that lost track can be compared fairly |
| `vipe_to_tum.py` | Converts ViPE's pose output to TUM and prints its estimated intrinsics |
| `make_rgb_list.py` | The image list that ORB-SLAM3's `mono_tum` example reads |
| `shift_gt.py`, `rescore.sh`, `timing_check.sh` | Find and correct a constant delay between the frames and the ground truth, then score every run again |
| `patch_orbslam3.sh` | Our changes to ORB-SLAM3: build on Ubuntu 22.04, save the biggest map, no 3D viewer |

## Reproducing the results

The full procedure is in [docs/runbook.md](docs/runbook.md). In short:

1. **Record (Windows):** CS Demo Manager and HLAE render a player's view over a tick range of the replay. We recorded 1920×1080 at 60 fps, with the HUD on and off.
2. **Set up (WSL2):** Ubuntu 22.04, the CUDA 12.1 toolkit and Miniconda, with one conda environment per system. ViPE brings CUDA 12.8 in its own environment.
3. **Prepare:** reduce the clip to 960×540 at 15 fps and extract the frames. Then make the ground truth with `gt_from_demo.py`.
4. **Run each system** on the same frames. Each run is timed and logs GPU memory with `nvidia-smi`.
5. **Score:** convert each output to TUM in seconds with `retime.py`, then use `evo_ape --align --correct_scale`, `row.py` and `span.py`.
6. **Correct the timing:** our recordings show each frame 33 ms before its timestamp. `timing_check.sh` finds that, and `shift_gt.py` and `rescore.sh` fix it.

To score saved runs again, run these from the working folder (`~/cs2` in the runbook) with the `cs2eval` environment active:

```bash
for z in results/*.zip; do python row.py $(basename $z .zip); done
python span.py clip1 27.4 69.1 31.1:65.3 19.3:65 65:82 82:111
```

## What we learned the hard way

- **Timing:** check it with a precise run before trusting any numbers. A 33 ms offset inflated our most precise results by a third.
- **ORB-SLAM3's viewer:** it crashes under WSL right after `Starting the Viewer`. Its example also saves only the last of its maps, so we patch it to save the biggest one as well.
- **Conda during C++ builds:** leave conda (run `conda deactivate` twice) before building Pangolin or ORB-SLAM3. Otherwise CMake picks up conda's image libraries.
- **VGGT-SLAM:** it needs the SALAD checkpoint `dino_salad.ckpt` for loop closure, and nothing downloads it automatically.
- **MASt3R-SLAM:** once tracking is lost, it often never relocalizes. Keep its output anyway, and compare it on the stretch it tracked.
- **ViPE:** its `pose_only_long` pipeline took about 4 hours for 111 s of video on an 8 GB laptop GPU. Turn off sleep first: a sleep pauses the run and spoils its timing.
- **Monocular start-up:** no monocular system can measure depth while the player stands still in freeze time. Start the scoring after freeze time, or report it separately.

## Data

The replay (`.dem`) and the videos are not in this repository: they are large and show other players' names. Ask the team for the shared folder, or record your own with Part A of the runbook. `.gitignore` keeps videos, replays, frames and model weights out of the repository.

## Systems used

| System | Code | License |
|---|---|---|
| ORB-SLAM3 | [UZ-SLAMLab/ORB_SLAM3](https://github.com/UZ-SLAMLab/ORB_SLAM3) | GPLv3 |
| DPVO and DPV-SLAM | [princeton-vl/DPVO](https://github.com/princeton-vl/DPVO) | MIT |
| MASt3R-SLAM | [rmurai0610/MASt3R-SLAM](https://github.com/rmurai0610/MASt3R-SLAM), `windows` branch | CC BY-NC-SA 4.0 |
| VGGT-SLAM 2.0 | [MIT-SPARK/VGGT-SLAM](https://github.com/MIT-SPARK/VGGT-SLAM) | BSD 2-Clause; the VGGT weights have their own license |
| ViPE | [nv-tlabs/vipe](https://github.com/nv-tlabs/vipe) | Apache 2.0; some models are non-commercial |
| evo | [MichaelGrupp/evo](https://github.com/MichaelGrupp/evo) | GPLv3 |
| demoparser2, awpy | [LaihoE/demoparser](https://github.com/LaihoE/demoparser), [pnxenopoulos/awpy](https://github.com/pnxenopoulos/awpy) | MIT |

None of their code is copied into this repository: the runbook clones each one.

## Status

- **Week 1 (done):** six systems on clip B2, with the timing correction.
- **Next:**
  - a HUD test on clips A and B, which share B2's ground truth;
  - more player views (C2, and D2 with its camera switch);
  - the fast systems at 30 fps.
