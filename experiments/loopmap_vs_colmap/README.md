[Front page](../../README.md) · [All parts](../README.md) · [Wiki](../../wiki/Home.md)

# Four offline methods on 37 short clips, and ten LoopMap maps in one scene

- **Question:** Which offline method gives camera paths that we can rely on, and can ten separate player maps be joined?
- **Result (17 December):** LoopMap. On 37 windows of round 4 it places every picture, with 0.07 m of error in the median and no window over 1 m. COLMAP is nearly as precise in the median (0.09 m), but 11 of its 37 windows are more than 1 m off. Ten LoopMap maps, joined by matches between the players, are 0.71 m off together.
- **In the project:** The turning point. The [final run](../cs2_slam/docs/results_final.md) makes every player's map with LoopMap because of this test.

## About this part

Can we recover camera motion from first-person gameplay and put ten independently reconstructed routes into one map? We tested four offline estimators on short clips, then used LoopMap and cross-player visual matches to build a shared reconstruction. All recordings come from **one round** of Mirage, round 4 of our match (its files are called `m01_r03`, because they count the rounds already played).

![Ten estimated paths over the reconstructed scene](docs/top.jpg)

[Oblique view](docs/overview.jpg) · [Individual player errors](scores/accuracy.csv) · [Detailed reconstruction commands](mirage/README.md)

## Start here without a GPU

Run from the directory containing this README. The following check needs only Python and NumPy. It uses the saved camera centres and replay samples, so no video, model or account is required.

```bash
python3 -m venv .check
.check/bin/python -m pip install numpy
.check/bin/python verify.py
```

The check fits the short trajectories again, checks coverage, ATE and displacement errors, then checks the shared-map errors. It should finish with approximately 0.71148 m pooled, 9.32566 m original and 0.67826 m refined on common samples. An assertion failure indicates disagreement with the archived tables. This checks scoring only. Neural inference, replay parsing and visual matching require the original inputs.

## Experiment 1 · Which trajectories are reliable?

We extracted **2,610 images** from ten clean first-person recordings, five per team. We split each player's usable frames into balanced, non-overlapping windows with at most 80 frames. This produced 37 windows and 148 method runs. The 37 windows are correlated observations from one round. Players have different recording lengths and share parts of the scene.

| Method | Poses / 2,610 | Median ATE, available | Median ATE, common | Median 1 s error, common | Windows above 1 m ATE, available |
|---|---:|---:|---:|---:|---:|
| COLMAP | 2,301 | 0.089 m | 0.089 m | 0.108 m | 11 / 37 |
| VGGT | 2,610 | 1.409 m | 0.663 m | 0.767 m | 21 / 37 |
| VGGT + BA | 2,522 | 1.314 m | 0.597 m | 0.586 m | 20 / 37 |
| LoopMap | 2,610 | 0.074 m | 0.065 m | 0.079 m | 0 / 37 |

Each median gives one vote to each window. Pose counts sum over frames. COLMAP's median coverage was 100% even though it returned only 88.2% of all sampled poses. For example, on T_logga_00 it registered 71/74 frames with 12.79 m ATE. Coverage alone misses large geometric failures.

**Why LoopMap?** It returned all sampled poses and had the lowest median error in both evaluations. On this round its worst-window behaviour also mattered. VGGT with geometric refinement improved the median modestly and still had large failures. This benchmark does not establish a general ranking across games, rounds or HUD settings.

### What each method receives and returns

All methods receive the same ordered 960 × 540 RGB frames. No model is trained here. See [run_fast.py](run_fast.py).

- **COLMAP** extracts SIFT features, exhaustively matches image pairs, verifies geometry and incrementally estimates cameras and sparse landmarks. It keeps the component with most registered images. The shared pinhole model assumes 106.2602° horizontal FOV, focal length 360 px and principal point (480, 270). No lens distortion is fitted.
- **VGGT** processes a window jointly and predicts cameras and depth. We decode the camera predictions and save the poses. A successful pose prediction can coexist with a poor depth cloud.
- **VGGT + BA**, called `hybrid` in code, seeds COLMAP with VGGT extrinsics. We triangulate using the COLMAP feature database and refine cameras and landmarks by bundle adjustment with fixed intrinsics. Both geometric methods require six 3D observations per exported pose. The hybrid can lose poses.
- **LoopMap** estimates camera poses and scene geometry jointly. The benchmark exports the camera path and saves geometry for the first window of each player. The shared-map experiment below runs fresh inference over longer sequences.

For a world-to-camera transform x = RX + t, the camera centre is **C = −Rᵀt**. TUM files store time, camera centre and camera-to-world quaternion in x, y, z, w order. The evaluation uses positions only. Replay eye positions are a proxy for the rendered camera, especially around crouches, turns and camera effects.

### Synchronization and scoring

The team recordings are 60 fps. Frame indices start at zero. We sample every 15th frame from index 1140 through the player-specific limit in [r03.txt](r03.txt). The exact windows are in [plan.json](plan.json). The first timestamp is 19.0667 s.

1. [gt_round.py](gt_round.py) parses ticks 19680–26784 from the replay, estimates eye positions and marks conditions such as flash or smoke. It shifts tick timestamps by +2/60 s relative to the clip origin.
2. The December AVI convention assigns frame i the time (i + 4)/60 s. [report.py](report.py) linearly interpolates replay positions at those times and multiplies by 0.0254 m per game unit. Do not apply either offset a second time. Recheck synchronization for different recordings or trimmed clips.
3. Pair each estimate with its reference by time and player. Fit a single similarity per method and window by least squares with SVD, enforcing a proper rotation. The fit minimizes the sum of squared distances between sRC + t and the reference. Correspondences are fixed before fitting. The transform removes arbitrary origin, orientation and monocular scale.
4. **Available** fits and scores each method on the poses it returned. **Common** refits all four separately on the intersection of timestamps. The intersection can exclude difficult frames. Coverage always uses the method's original valid count divided by the requested count.
5. **ATE** is the root mean squared 3D position error after alignment, in metres. **ATE %** divides that error by the full sampled reference path length and multiplies by 100. **Displacement RMSE** at 1 or 5 seconds measures the difference between estimated and reference displacement vectors in the aligned world frame. Only pairs with both endpoints valid contribute. This metric excludes orientation. Independent window fits cannot measure drift across windows.

## Experiment 2 · Can ten visual maps be joined?

![Oblique view of the visual merge](docs/overview.jpg)

We built a local map per player, estimated the relationships between maps from image content, then evaluated the combined result. Each player may start in a different location. The matcher receives neither spawn positions nor simultaneous player locations.

1. **Local geometry.** [long.py](mirage/long.py) uses the 4 Hz frame cache at 2 Hz for the first 12 seconds, then 1 Hz plus the final frame. LoopMap provides camera centres, depth and 3D points at image pixels. We sample every third pixel along both axes. At least two neighbouring views must agree in depth within 2.8%.
2. **Visual correspondences.** For each selected image we associate up to 700 RootSIFT descriptors with their predicted 3D positions. [match_long.py](mirage/match_long.py) considers all 45 player pairs, using reciprocal matches, descriptor similarity and a nearest-neighbour ratio test. This gives candidate 3D-to-3D matches across local maps.
3. **Robust alignment.** [fit.py](mirage/fit.py) samples triples of correspondences to estimate pairwise similarities and refines inliers. A similarity has three rotation parameters, three translations and one scale. [merge.py](mirage/merge.py) requires support in at least 25 spatial cells and five view pairs. A spanning tree initializes the transforms. A joint robust optimization reduces disagreement between corresponding points with one map fixed.
4. **Failure analysis.** The first merge showed a distorted T_urugvay route and an isolated large T_logga error. We reran those two players in three overlapping sections each at roughly 2 Hz. [stitch.py](mirage/stitch.py) uses overlapping camera centres and same-pixel 3D matches to stitch the sections. [joint.py](mirage/joint.py) adds a Cauchy refinement after soft-L1 optimization.
5. **Evaluation.** We save the visual transforms before loading reference positions. One further Sim(3) aligns all cameras together to replay coordinates. Every map receives the same global correction. A misplaced player therefore remains visible in the residuals. A separate fit per player would obscure registration errors.

| Evaluation | Player–time samples | Position RMSE |
|---|---:|---:|
| Initial merge on shared timestamps | 783 | 9.326 m |
| Refined merge on shared timestamps | 783 | 0.678 m |
| Refined merge on all its timestamps | 943 | 0.711 m |

The two refined numbers use different samples and different global fits. The 943-pose score weights every pose equally, giving longer and more densely sampled routes more influence. The largest refined per-player ATE was 1.070 m for T_logga. The largest individual error on common timestamps was 5.727 m. The map can look convincing while local errors persist.

**Limits.** We selected the two players after inspecting this round and changed sampling, stitching and the graph loss together. The gain cannot be attributed to any one change. The replay is used for alignment, evaluation and diagnosis. It is absent from the visual correspondences. These are in-sample trajectory scores. We have no reference surface model to measure wall accuracy. The optional replay-assisted baseline in build.py fits each player separately and must stay separate from visual merging.

## Reproduce on a GPU

Use a fresh Linux workspace with an NVIDIA GPU. The recorded runs used a RunPod A40. The scripts expect **/workspace/vamr** and a dedicated **/tmp/vamrfast** cache. Copy this directory there. The target image is `runpod/pytorch:1.0.2-cu1281-torch280-ubuntu2404`. The small score check above works independently of this environment.

### 1. Install dependencies and obtain access

```bash
cd /workspace/vamr
apt-get update && apt-get install -y ffmpeg git curl fonts-dejavu-core
bash setup.sh
.venv/bin/python -m pip install matplotlib scipy pillow opencv-python-headless
python -m venv gt_env
gt_env/bin/python -m pip install -r gt_requirements.txt
.venv/bin/hf auth login
.venv/bin/hf download facebook/loopmap model.safetensors --local-dir weights/loopmap
```

[setup.sh](setup.sh) checks out pinned VGGT and LoopMap revisions, installs PyCOLMAP CUDA 12 version 4.2.1, verifies the downloaded VGGT weights and checks CUDA. LoopMap requires approved [model access](https://huggingface.co/facebook/loopmap). Keep tokens out of the repository. The replay environment is separate to avoid dependency conflicts.

### 2. Prepare the team data

Place the original `m01_de_mirage.dem` and ten `m01_r03_<label>_clean.avi` files in `data/`. For example, use `m01_r03_T_logga_clean.avi`. The four columns in r03.txt are the label, an unused placeholder, the player's Steam ID in the replay and the last usable decoded frame. The Steam IDs are left out of this copy: fill them in before `prepare.sh`, which needs them to read the true paths from the replay. Download links, footage and checkpoints are excluded.

```bash
bash prepare.sh
```

This generates bench/gt, copies the frame plan, stages the checkpoint and decodes the PNG cache. Ready markers are reused. Start with a clean cache when changing the videos or plan. Check space on both /workspace and /tmp. The following two experiments can run independently after preparation. Run one at a time to avoid GPU contention.

### 3. Run the benchmark

```bash
nohup .venv/bin/python -u fast.py >bench/live.log 2>&1 </dev/null &
bash progress.sh
tail -f bench/live.log
```

Use Ctrl-C to leave tail. The worker continues. To pause at the next window boundary, create `bench/pause` with touch. Remove that flag before restarting the same command. Completed windows and existing method markers are skipped, including failed attempts. Inspect bench/jobs.csv and the method logs before retrying a failed window in a fresh directory. A done marker means the worker finished its attempts.

After the worker finishes, refresh and export the results.

```bash
.venv/bin/python report.py
.venv/bin/python save_positions.py
```

New results stay in bench/. The archived scores/ directory is unchanged. Expect 37 windows and 148 method attempts. The first three archived windows used sequential scheduling. The accelerated runner overlaps COLMAP with neural inference. Hybrid timing excludes upstream matching and VGGT inference. GPU memory is sampled device-wide. These timings cannot support an isolated speed comparison.

### 4. Build the shared scene

```bash
bash reconstruct.sh > reconstruction.log 2>&1
```

The wrapper expects a fresh mirage/ directory with no long, pieces or refined outputs. It recomputes all pair matches. For partial runs and match reuse see [the stage guide](mirage/README.md). The graph needs enough visual overlap to connect all players. Inspect the edge counts and route plots if it fails. The main outputs land in `mirage/refined/visual/`.

| Output | Use |
|---|---|
| scene.ply | Filtered RGB scene, 5.5 cm voxel grid, about 3.64 million points |
| scene_dense.ply | Same depth checks without voxel thinning, about 8.82 million points |
| routes.ply / scene_routes.ply | Estimated paths alone or baked into the scene |
| compact.bin | 12 cm grid, centimetre quantization, about 1.19 million scene points after unpacking |
| paths.csv / replay.csv | Estimated and replay eye positions in metres, Z up, with player colours |
| transforms.npy | Local-to-replay transforms in alphabetical player order. The pre-alignment transforms are one directory above in visual_raw.npy |

Point counts describe this run and can vary. Export filters retain points between −12 and 10 m in height, within 22 m of a camera on the corresponding route, with sufficient neighbours. Display paths skip jumps above 9 m. All poses remain in the scores. A PLY is a coloured point cloud with gaps and occasional moving-object artefacts.

### 5. Render with Blender

Use a fresh output folder containing paths.csv, replay.csv and a scene-only PLY in the same frame. The archived scores/ CSVs match the recorded map. Use newly generated CSVs with a fresh reconstruction. Run Blender from that folder, replacing the script path with its actual location.

```bash
blender -b --factory-startup --python-exit-code 1 -P /workspace/vamr/blender/build.py -- scene_dense.ply
```

The script clears its Blender session, writes Mirage_paths.blend and Mirage_compare.blend, and renders check.png. Open Mirage_compare.blend and use F12 or Rendered shading. Estimates are solid and Replay uses the same player colours with a transparent shader. Toggle the collections to see small deviations. The point radius defaults to 5 cm for filenames containing dense and 9.2 cm otherwise. Changing radius changes appearance only. Avoid importing scene_routes.ply with this script because it already contains routes.

[Example Blender render](docs/check.png)

## Archived data and provenance

- [positions.csv](scores/positions.csv) contains 10,043 returned positions across the four methods. Local coordinates are independent per window and method. The reference columns are in metres.
- [metrics.csv](scores/metrics.csv) has 296 rows with both fits. [summary.csv](scores/summary.csv) aggregates them. [jobs.csv](scores/jobs.csv) records attempts and resource samples. [conditions.csv](scores/conditions.csv) groups frames by replay flags. Conditions can overlap. Clean video filenames refer to the interface, while the clean flag excludes gameplay disturbances.
- [paths.csv](scores/paths.csv), [original_paths.csv](scores/original_paths.csv) and [replay.csv](scores/replay.csv) share the columns player, time in seconds, XYZ in metres and RGB. Replay is resampled at 8 Hz for visualization and rounded for storage. The scoring pipeline uses replay ticks directly.
- [accuracy.csv](scores/accuracy.csv) and [original_accuracy.csv](scores/original_accuracy.csv) give per-player errors. solo_ATE_m is a diagnostic independent fit. [comparison.csv](scores/comparison.csv) uses shared timestamps.
- The replay parser comes from the [main part](https://github.com/4eliot4/SLAM-on-video-games/tree/376adaf16a6a2fe035c0b8d7892fb2c374494eaf/experiments/cs2_slam/scripts), as it was then. The merger adapts the 3D correspondence approach of its [`mpov.py`](../cs2_slam/scripts/mpov.py) to LoopMap point maps. The HUD observations of the [PUBG part](../pubg_orb_slam3/README.md) motivated the use of clean inputs. The shared map connects to two other experiments with several players: [cut and rejoin](../cut_and_rejoin/README.md) and [OpenMVG](../openmvg_two_players/README.md).
- External software and weights retain their upstream terms. See [COLMAP](https://colmap.github.io/), [VGGT](https://github.com/facebookresearch/vggt) and [LoopMap](https://github.com/facebookresearch/loopmap). This directory contains project scripts and derived measurements. It does not redistribute the upstream models or CS2 recordings.
