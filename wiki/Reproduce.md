[Front page](../README.md) · [Wiki](Home.md) · [Problem](Problem.md) · [Data](Data.md) · [Method](Method.md) · [Results](Results.md) · [Runs](Runs.md) · [Lessons](Lessons.md) · **Check** · [Glossary](Glossary.md) · [Files](Files.md)

# Check our numbers, or make the maps again

| You want to | You need | It takes |
|---|---|---|
| [Look at the maps](#look-at-the-maps) | a browser | a moment |
| [Check the numbers](#the-final-maps) | Python with numpy | about a second for each command |
| [Check the other parts](#the-other-parts) | Python with one or two more packages | a few seconds each |
| [Make the maps again](#make-the-final-maps-again) | a Linux computer with an NVIDIA GPU (24 GB) and two files | 77 minutes for the two maps |
| [Map a round of your own](#a-round-of-your-own) | Counter-Strike 2 on Windows, then the same GPU | recording, then the same steps |

## Look at the maps

Open [round 8](https://raw.githack.com/4eliot4/SLAM-on-video-games/main/assets/viewer/round8.html) or [round 4](https://raw.githack.com/4eliot4/SLAM-on-video-games/main/assets/viewer/round4.html) in the browser. Or download [round8.html](../assets/viewer/round8.html) or [round4.html](../assets/viewer/round4.html) and open the file. You can turn the map, zoom in, play the round, and click a player to look through their eyes.

## The final maps

**What is checked.** The camera positions of our maps are in this repository, and the true paths too. [`final_checks.py`](../experiments/cs2_slam/scripts/final_checks.py) lays each map on the true paths once and calculates all errors again. It shares no code with the programs that made the maps, so it would show a mistake in their scores.

**First, once.** Get the code (about 100 MB) and go into the main part:

```bash
git clone https://github.com/4eliot4/SLAM-on-video-games.git
cd SLAM-on-video-games/experiments/cs2_slam
python -m pip install numpy
P=results/final_2026-12-29/poses
```

**1. The error of every map**

```bash
python scripts/final_checks.py maps final_run/ground_truth.tar.gz $P/*.csv
```

You should see these five lines (cut off at the right here):

```
loopround_r03    10 players, 2607 of 2607 pictures (100.0%), ATE 2.709 m; ...
loopround_r07    10 players, 2901 of 2901 pictures (100.0%), ATE 0.404 m; ...
refined_all      20 players, 5487 of 5508 pictures (99.6%), ATE 0.170 m; ...
refined_r03      10 players, 2591 of 2607 pictures (99.4%), ATE 0.250 m; ...
refined_r07      10 players, 2896 of 2901 pictures (99.8%), ATE 0.161 m; ...
```

`refined_r07` is our final map of round 8, `refined_r03` that of round 4, and `refined_all` that of both rounds. `loopround` is LoopMap on all ten players at once, without our joining.

**2. Our maps against LoopMap on all ten at once,** on exactly the same pictures

```bash
python scripts/final_checks.py same final_run/ground_truth.tar.gz $P/refined_r07.csv $P/loopround_r07.csv
python scripts/final_checks.py same final_run/ground_truth.tar.gz $P/refined_r03.csv $P/loopround_r03.csv
```

You should see 0.161 and 0.166 m for round 8, and 0.250 and 2.125 m for round 4.

**3. Every player against DPV-SLAM,** with its three runs

```bash
python scripts/final_checks.py players final_run/ground_truth.tar.gz $P/refined_r07.csv $P/refined_r03.csv --other 'results/night3_2026-12-16/eval/dpvslam_{clip}.txt' 'results/night4_2026-12-20/eval/dpvslam_{clip}_r2.txt' 'results/night4_2026-12-20/eval/dpvslam_{clip}_r3.txt'
```

The last line should be `ours is lower on 19 of 20 clips; the median is 61 times lower`.

## The other parts

Start each of these in the main folder of the repository.

| Part | Command | Needs | You should see |
|---|---|---|---|
| [Four methods for the player maps](../experiments/loopmap_vs_colmap/README.md) | `cd experiments/loopmap_vs_colmap && python verify.py` | numpy | 0.0742 m for LoopMap and 0.0891 m for COLMAP, 0.7115 m for the shared map |
| [Cut and join again](../experiments/cut_and_rejoin/README.md) | `cd experiments/cut_and_rejoin && bash get_data.sh && python table.py` | numpy, matplotlib | 16.06 m, 27.85 m and 0.52 m in the last three lines |
| [Zoom](../experiments/zoom_pose_pilot/README.md) | `python experiments/zoom_pose_pilot/run_pilot.py --output /tmp/zoom` | numpy, matplotlib, opencv-python | `1.2 fixed_K 6.77…`: the camera is wrong by 6.8 % of the depth |
| [The view switches](../experiments/camera_change_pilot/README.md) | `python experiments/camera_change_pilot/check_boundary.py` | numpy, opencv-python, and a real clone (not a ZIP file) | `denominator_inflation_pct: 31.6…` |

## Make the final maps again

**What you need**

- A Linux computer with an NVIDIA GPU with 24 GB, 8 processor cores, 32 GB of memory and 25 GB of free disk space. We rented one with an RTX A6000.
- **`loopmap_frames.tar`** (371 MB): our 5,508 pictures. They are on the team's shared drive.
- **LoopMap's weights,** `model.safetensors` (4.3 GB), from [Hugging Face](https://huggingface.co/facebook/loopmap). You have to ask for access there. They are for non-commercial research only.

**The steps**

1. Get the code as above, and copy `loopmap_frames.tar` to the computer, for example to `/workspace/`.
2. Set everything up. The last line should start with `READY`. If it starts with `STOP`, it says what is missing.

   ```bash
   cd SLAM-on-video-games/experiments/cs2_slam/final_run
   bash setup.sh
   ```

   One comparison, LoopMap on all ten players at once, needs more than 50 GB of memory. If your computer has less and you want this comparison too, use `bash setup_camera.sh /workspace/final_run` instead. The final maps do not depend on this.

3. Start the run. It keeps running when you close the window.

   ```bash
   bash /workspace/final_run/start.sh
   ```

4. Look at it now and then. First it tries every program on 20 seconds of three players. After about 15 minutes, there should be a line `the short test worked; now the whole run`.

   ```bash
   tail -n 40 /workspace/final_run/status.txt
   ```

5. When `status.txt` says `RESULTS OF THE TWO ROUNDS READY`, the two maps are in `results_main.tar.gz`. When it says `all steps done`, all comparisons are in `results_all.tar.gz`.

With our computer, the two maps were ready after 77 minutes and everything after 6 hours and 51 minutes. The [full guide](../experiments/cs2_slam/final_run/README.md) explains every file, and what to do when something goes wrong.

**Will the numbers be the same?** Close, but perhaps not to the last centimetre. LoopMap, the matches and the last refinement ran only once, so we do not know how much they change from run to run.

## A round of your own

1. **Record** the round once through the eyes of every player: [run book, part A](../experiments/cs2_slam/docs/runbook.md#part-a-windows-record-the-clips-and-share-them). Switch off the signs on the screen.
2. **Get the true paths** from the replay, and take 4 pictures per second: [run book, part L](../experiments/cs2_slam/docs/runbook.md#part-l-in-wsl-the-third-overnight-run-players-maps-merged-into-one-offline). It uses `gt_round.py` and `mpov.py frames`.
3. **Mind the time rules** in the [guide to our 20 recordings](../experiments/cs2_slam/docs/dataset_multi_pov.md#timing). A shift of 2/60 s is easy to miss.
4. **Run the same steps** as [`run.py`](../experiments/cs2_slam/final_run/run.py). The names of the players and the rounds are at the top of this file.

**Next: [Glossary](Glossary.md)**
