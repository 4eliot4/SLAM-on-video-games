# SLAM on CS2 gameplay

How well do today's monocular visual SLAM systems follow a first-person video game? We record Counter-Strike 2 gameplay from match replays and run SLAM systems on it. A replay stores every player's true position and view angles 64 times per second, so every recorded frame comes with exact ground truth, which ordinary game footage cannot give.

This is our team's mini project for the course Vision Algorithms for Mobile Robotics (VAMR) at the University of Zurich, Fall 2026.

## Week 1 at a glance

We ran six systems on clip B2: 111 s of one player's view, with the HUD and weapon hidden, at 960×540 and 15 fps. The error is the absolute trajectory error after Sim(3) alignment, as a percentage of the path length.

| System | Whole clip | Steady part (31–65 s) | Flicks and dark corridor (65–82 s) | Speed (fps) | Peak GPU (GB) |
|---|---|---|---|---|---|
| ORB-SLAM3 | lost track, 31 % tracked | **0.10 %** | lost | 65.5 (CPU) | – |
| DPV-SLAM | 4.35 % | 0.11 % | 4.59 % | 9.7 | 2.7 |
| DPVO | 6.10 % | 0.23 % | 8.36 % | 10.5 | 2.1 |
| MASt3R-SLAM, no intrinsics | lost at 69 s | 1.91 % | lost | 3.2 | 7.8 |
| VGGT-SLAM 2.0 | **2.60 %** | 0.92 % | **1.71 %** | 14.0 | 5.3 |
| ViPE | 5.74 % | 0.21 % | 8.13 % | 0.11 | 7.8 |

- **Steady movement:** classical ORB-SLAM3 and the optimization-based DPV-SLAM are the most precise, at about 5 game units (12 cm) of error over 117 m.
- **Fast flicks, a dark corridor and a firefight:** most systems lose track or drift. VGGT-SLAM survives them, and that is why it wins the whole clip.
- **Repeat runs:** VGGT-SLAM repeats exactly. DPVO and DPV-SLAM agree to 0.11–0.23 % in the steady part, but range over 3.70–6.10 % on the whole clip, so small whole-clip differences between them are noise.

All tables, notes and findings are in [docs/results_week1.md](docs/results_week1.md).

## Overnight run, 23 November: the HUD test and more views

We ran the same systems on the other clips: A (full HUD) and B (kill feed, weapon and crosshair), which show the same moments as B2; C2 and C, a teammate's view without and with the HUD; and D2 and D, an enemy's view that switches to DEVIL 110 after 30 s. We also repeated the B2 runs and ran B2 at 30 fps.

- **The HUD is the largest effect we measured.** With the full HUD, DPVO's and DPV-SLAM's error in steady motion rises from 0.11 % to 2.24–5.95 %, VGGT-SLAM's triples, and ORB-SLAM3's maps shrink or go wrong. The kill feed with the weapon costs nothing in steady motion, but DPVO and DPV-SLAM reach 9–14 % in the firefight, against 2–5 % clean.
- **No system wins on every view.** VGGT-SLAM is best on B2 but worst on C2. DPV-SLAM is never worse than second. ORB-SLAM3 stays the most precise wherever it holds a map (0.09–0.20 %).
- **The camera switch in D2 breaks every system.** Each half scores 2.6–5.2 %, the whole clip 8.5–10.6 %: they join the two players' paths as one motion.
- **30 fps** helps in the firefight (1.3–1.5 % against 2.0–4.8 %), but DPVO and DPV-SLAM break near the start and do worse on the whole clip. We keep 15 fps.
- **Steady motion on C2 and D2** confirms B2: DPVO, DPV-SLAM and ORB-SLAM3 stay at 0.06–0.12 % of the path, and the HUD makes DPVO and DPV-SLAM 65 to 155 times worse on the same stretches.

Tables and notes are in [docs/results_overnight.md](docs/results_overnight.md), the raw numbers in [`results/overnight_2026-11-23/`](results/overnight_2026-11-23).

## Third overnight run, 15–16 December: every player of a round in one map

We mapped the 20 clips of December offline with structure from motion: rounds 4 and 8, ten players each. Our method maps each player alone, then merges the solo maps where two pairs of pieces agree on the join.

- **One map per round:** with SIFT, all ten players of round 8 are in one map with an ATE of 0.80 m, each within 0.06–0.82 % of their path. Round 4 is 6.57 m off, because some players' solo maps were already distorted.
- **Better than SLAM on each clip:** our median error per player is 0.64 % of the path, against 4.70 % for DPV-SLAM run on each clip alone, and ours is better on 18 of 20 clips. It places 83 % of the frames, DPV-SLAM all of them.
- **The join rule works:** all 52 joins between two accurate pieces were right; all 22 wrong joins involve a distorted solo piece.
- **SIFT, not ALIKED:** ALIKED with LightGlue matches far more views across wide baselines, but 11 of its 20 solo maps are more than 3 m off, and its merged maps 14–20 m. SIFT's solo maps break into more pieces, but 17 of the 20 biggest are within 0.13 m.
- **All players in one SfM fails:** the global SfM is 33 m off with the cameras turned by 130–175°, and the incremental one did not finish in 3 hours.
- **Why some solo maps are wrong (analysis, 17 December):** they are folded. A match between two look-alike places that one player passed at different times puts frames that were truly 10–70 m apart within 3 m of each other: 9 of the 11 wrong ALIKED solo maps, 2 of the 3 wrong SIFT ones. On exactly the frames ours places, ours beats DPV-SLAM on 16 of 20 clips, with a median error 10 times lower.
- **Followed up in the fourth overnight run (below):** ORB-SLAM3 (a scoring bug, now fixed), our SIFT merge of both rounds, and tests of the fixes: solo maps without the far pairs that fold them, one bundle adjustment of each merged map, the join rule from strict to naive, and fairer baselines.

Tables, plots and notes are in [docs/results_night3.md](docs/results_night3.md), the raw numbers in [`results/night3_2026-12-16/`](results/night3_2026-12-16).

## Fourth overnight run, 20 December: both rounds in one map

The fourth run tested those fixes on night 3's frames, matches and solo maps: 128 jobs in 19 hours, of which 126 finished.

- **Both rounds in one map is the best map so far:** with sequential SIFT solo maps (each player mapped from frame pairs at most 2.1 s apart) and one bundle adjustment, all 20 players of rounds 4 and 8 are in one map with an ATE of 1.86 m, and 90 % of the frames are placed. The median player is within 0.29 % of their path, against 4.40–4.70 % for DPV-SLAM's three runs, and ours is lower than DPV-SLAM's median run on 19 of 20 clips.
- **The same pieces merged one round at a time fail** (22.5 m on round 8, 19.0 m on round 4). In each round, one join between two accurate pieces turned a player by 180° between look-alike places. Both had strong support from a single pair of pieces; joins confirmed by a second pair turned a piece by 6.4° at most. In the merge of both rounds, those pieces had already joined through joins that players of the other round helped confirm.
- **Sequential solo maps stop the folds with SIFT:** only 1 of the 20 biggest pieces still has folded pairs, and ESCO's round-4 piece, night 3's worst at 7.10 m, is now 0.05 m off. But the pieces are smaller, so a merge has more joins to make. ALIKED's pieces stay distorted.
- **Night 3's merges stay the best per round:** 0.80 m on round 8, and 6.22 m on round 4 with a looser join rule (10 frame pairs from 3 moments), which places 94 % of the frames. The naive rule breaks round 8 (9.91 m), and witnesses alone join nothing.
- **Baselines:** one incremental SfM of all players with a strict filter gives the most accurate map of round 8 (0.34 m, 72 % of the frames), but fails on round 4 (17.98 m). Global SfM fails on both rounds (20–33 m). ORB-SLAM3, now scored, keeps 2–4 % of the frames in its biggest map. Refinement helps a little and cannot undo a wrong join.
- **Two jobs did not finish:** the refinement of the sequential ALIKED map of round 8 hit its time limit, and the refinement of round 4 without loop pairs failed on a bug, now fixed in `mpov.py` (runbook M4 runs it again).

Tables, plots and notes are in [docs/results_night4.md](docs/results_night4.md), the raw numbers and the checks of every join in [`results/night4_2026-12-20/`](results/night4_2026-12-20).

## Repository layout

| Path | Contents |
|---|---|
| [`docs/runbook.md`](docs/runbook.md) | Every step and command we ran, from recording the clips to the results tables |
| [`docs/results_week1.md`](docs/results_week1.md) | Week 1 results, findings and the timing correction |
| [`docs/results_overnight.md`](docs/results_overnight.md) | The overnight run of 23 November: repeats, the HUD test, the other views and 30 fps |
| [`docs/results_night3.md`](docs/results_night3.md) | The third overnight run, 15–16 December: every player of a round in one map, our merge against the baselines |
| [`docs/results_night4.md`](docs/results_night4.md) | The fourth overnight run, 20 December: sequential solo maps, refinement, the join rule from strict to naive, fairer baselines, and both rounds in one map |
| [`docs/dataset.md`](docs/dataset.md) | The clips, how they were recorded, the camera intrinsics and what the videos contain |
| [`docs/dataset_multi_pov.md`](docs/dataset_multi_pov.md) | The 20 multi-player clips of December, for the team: which part of each clip to use, timing, ground truth and scoring |
| [`scripts/`](scripts) | Ground truth, conversion and scoring scripts (see below) |
| [`configs/`](configs) | Camera files for DPVO, MASt3R-SLAM and ORB-SLAM3, and the WSL settings |
| [`results/clip1/`](results/clip1) | The scoring output for clip B2, as text and CSV |
| [`results/overnight_2026-11-23/`](results/overnight_2026-11-23) | The overnight run's report, and every run and stretch as CSV |
| [`results/night3_2026-12-16/`](results/night3_2026-12-16) | The third run's report, main table, every map's scores, the checks of every join, and four plots |
| [`results/night4_2026-12-20/`](results/night4_2026-12-20) | The fourth run's report and job list, its tables, every map's scores and joins, the checks (joins, folds, the same frames) and four plots |
| [`overnight/`](overnight) | The unattended runners: one job after another, with time limits, logs and a report, and they can resume. `run_night3.sh` is the multi-player mapping run (runbook Part L), `run_night4.sh` its follow-up (Part M) |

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
| `find_player.py` | The exact in-game name of a player from part of it, for `gt_from_demo.py` |
| `gt_round.py` | The ground truth of every player of a round, found by Steam ID, with per-tick flags (alive, scoped, flashed, hit, near a smoke or fire) |
| `mpov.py` | Several players' views of a round mapped offline with structure from motion (pycolmap with GLOMAP): each player alone, then the solo maps merged where two pairs of pieces agree on the join; `refine` then adjusts each merged map, all players together; also all players in one SfM, the scores and the main table. `team_clips` cuts every clip to the player's own view, with ground truth per frame, for the team |
| `map_checks.py` | Three checks of those maps against the ground truth: `folds` finds solo maps folded by a false loop closure; `same_frames` compares ours with other runs (the median of several) on exactly the frames ours places, and counts where the other frames went; `joins` sorts every join of the merges by how it was accepted and whether its pieces are accurate, and lists the wrong ones |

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
- **MASt3R-SLAM:** once tracking is lost, it rarely relocalizes; it did only on full-HUD clips, and then badly. Keep its output anyway, and compare it on the stretch it tracked.
- **ViPE:** its `pose_only_long` pipeline took 4 to 4.5 hours for 111 s of video on an 8 GB laptop GPU, and more than 6 hours with the full HUD. Turn off sleep first: a sleep pauses the run and spoils its timing.
- **VGGT-SLAM's `Average FPS`:** it counts only the frames it keeps as keyframes. Time the whole run instead.
- **Game HUDs:** score by stretch. Whole-clip scores hid the HUD's effect almost completely.
- **Unattended runs:** start them with `< /dev/null`. Under `timeout`, ffmpeg otherwise stops to wait for the terminal, and the run hangs without an error.
- **Monocular start-up:** no monocular system can measure depth while the player stands still in freeze time. Start the scoring after freeze time, or report it separately.
- **Frame times:** ffmpeg's fps filter takes the last frame of each interval, 117 ms late at 4 fps, which alone added about 0.42 m to our maps. Take the frame stamped at each time instead.
- **Look-alike places:** CS2 reuses buildings and textures. One SfM over all players glues look-alike places together, turned by 90 or 180 degrees; map each player alone first.
- **Time units:** the trajectory ORB-SLAM3 saves in EuRoC format is in nanoseconds. Scored as seconds, it matches no frame, and the run looks like a failure.

## Data

The replay (`.dem`) and the videos are not in this repository: they are large and show other players' names. Ask the team for the shared folder, or record your own with Part A of the runbook. `.gitignore` keeps videos, replays, frames and model weights out of the repository.

**Using the 20 multi-player clips of December? Read [docs/dataset_multi_pov.md](docs/dataset_multi_pov.md) first.** The full recordings include the freeze time, and after a player dies they show the death cam and then the killer's view. The guide gives the part of each clip to use, the timing rules, the ground truth and how to score.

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
| COLMAP 4 with GLOMAP, through pycolmap | [colmap/colmap](https://github.com/colmap/colmap) | BSD 3-Clause |
| LightGlue, with ALIKED and SuperPoint | [cvg/LightGlue](https://github.com/cvg/LightGlue) | Apache 2.0; SuperPoint's weights are non-commercial |
| DINOv2 | [facebookresearch/dinov2](https://github.com/facebookresearch/dinov2) | Apache 2.0 |

None of their code is copied into this repository: the runbook clones each one. The commits we used are listed in [docs/results_week1.md](docs/results_week1.md#versions).

## Status

- **Week 1 (done):** six systems on clip B2, with the timing correction.
- **Overnight run (done, 23 November):** repeats on B2, the HUD test on A and B, the other views C, C2, D and D2, and B2 at 30 fps. ViPE on A and MASt3R-SLAM on C hit their time limits.
- **Multi-player mapping (done, 15–16 December):** 20 new clips, one per player of rounds 4 and 8, also cut for the team at each player's death ([docs/dataset_multi_pov.md](docs/dataset_multi_pov.md)). Our merge of the players' solo SIFT maps puts each round's ten players in one map (0.80 m on round 8, 6.57 m on round 4) and beats DPV-SLAM on 18 of 20 clips; all players in one SfM fails. The analysis of 17 December found that the wrong solo maps are folded by matches between look-alike places.
- **Fourth overnight run (done, 20 December):** sequential solo maps, refinement, the join rule from strict to naive, and fairer baselines ([docs/results_night4.md](docs/results_night4.md)). Both rounds in one map, all 20 players at 1.86 m, is the best map so far; the same pieces merged one round at a time fail on a 180° join between look-alike places, so night 3's merges stay the best per round. One refinement failed on a bug, now fixed (runbook M4).
- **Next:**
  - one pipeline for the report: sequential SIFT solo maps, each player's map cut where it breaks (a step faster than the player can move), joins checked for consistency and not only for support (no player may jump, and joins around a cycle must agree), one refinement, scored on all 20 clips;
  - a held-out test: the checks were designed on these clips, so tune on one round and test on the other;
  - choose the base system and add a HUD mask, then measure how much accuracy comes back on A, C and D;
  - detect the scene cut in D2 and start a new map there;
  - draw the merged maps' paths on the de_mirage map;
  - write the report.
