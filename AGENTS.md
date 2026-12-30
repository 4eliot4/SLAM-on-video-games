# Guide for AI agents, and for everyone who wants only the facts

**What this is.** The code and the results of a student project: from the first-person videos of all ten players of one Counter-Strike 2 round to one 3D map with the path of every player. Course: Vision Algorithms for Mobile Robotics, ETH Zürich and University of Zürich, Fall 2026. All experiments are finished. The final run was on 29 December 2026.

**In one paragraph.** Each player's video (4 pictures per second) becomes one map with LoopMap, a feed-forward network, refined with SIFT matches. A map is cut where its player would have to move impossibly fast. The maps are joined with 3D-3D similarity transforms from SIFT matches between players. A join needs strong support or a second witness, and it is refused if it makes a player jump. Then all joins are adjusted together (pose graph optimization), and one bundle adjustment refines all ten players. The true paths from the game's replay are used only for the score.

## The result

| Map | Players | Pictures placed | ATE of the whole map | Exact |
|---|---|---|---|---|
| Round 8 | 10 of 10 | 2,896 of 2,901 (99.8 %) | 0.16 m | 0.161 m |
| Round 4 | 10 of 10 | 2,591 of 2,607 (99.4 %) | 0.25 m | 0.250 m |
| Both rounds (an extra, not the main result) | 20 of 20 | 5,487 of 5,508 (99.6 %) | 0.17 m | 0.170 m |

ATE: root mean square of the position errors after one Sim(3) alignment for all players of a map. The area is about 100 × 90 m. The error is lower than that of DPV-SLAM on 19 of 20 videos, 61 times in the median.

## Where the facts are

| Question | File |
|---|---|
| All main results in one table, with their sources | [`experiments/results.csv`](experiments/results.csv) |
| The final run: every number, every player, limits | [`experiments/cs2_slam/docs/results_final.md`](experiments/cs2_slam/docs/results_final.md) |
| Raw numbers of the final run | [`experiments/cs2_slam/results/final_2026-12-29/RESULTS.txt`](experiments/cs2_slam/results/final_2026-12-29/RESULTS.txt) |
| The method in 19 steps, all settings, and the function of each step | [`wiki/Method.md`](wiki/Method.md) |
| What happened in which order, and why | [`wiki/Runs.md`](wiki/Runs.md) |
| The answers to the two research questions, what did not work | [`wiki/Lessons.md`](wiki/Lessons.md) |
| Data: players, times, camera | [`wiki/Data.md`](wiki/Data.md) |
| Folders, file names, file formats | [`wiki/Files.md`](wiki/Files.md) |
| Words | [`wiki/Glossary.md`](wiki/Glossary.md) |
| The parts of the project, one README each | [`experiments/README.md`](experiments/README.md) |

The method is in one file, [`experiments/cs2_slam/scripts/mpov.py`](experiments/cs2_slam/scripts/mpov.py). [`final_run/run.py`](experiments/cs2_slam/final_run/run.py) calls it with the final settings.

## Names and units

- **`r07` is round 8 and `r03` is round 4.** The file names count the rounds already played. In text, we only say round 4 and round 8.
- **Labels:** `r07_T_berty` is the attacker berty in round 8. `CT` means defender.
- **Units:** true paths, and most files in `eval/`, are in units of the game: 1 unit = 0.0254 m. `RESULTS.txt`, columns that end in `_m`, and all pages are in metres.
- **Camera:** pinhole, 960 × 540, focal length 360 pixels, centre (480, 270), no distortion.
- **Poses** (`poses/*.csv`): world to camera, x_cam = R x + t, so the camera stands at −Rᵀt. Origin, direction and scale of a map are arbitrary.
- **Time:** picture number i of a recording, counted from 0, is at (i + 4)/60 s. `t002250.jpg` is at 2.250 s. The true paths use the same clock, already corrected by 2/60 s.
- **Names of the runs:** `refined_*` are the final maps, `final_*` the same before the last refinement, `v1` to `v6` the variants of the merge. The full list is in [`wiki/Files.md`](wiki/Files.md#file-names).

## Numbers that are easy to mix up

1. **0.26, 0.46 and 0.24 m** are the final maps *before* the last refinement. **0.16, 0.25 and 0.17 m** are the maps after it.
2. **The 40 repeats** were measured before the last refinement. Each leaves out a random tenth of the *possible joins*, not of the pictures. "Good" means less than 3 m off.
3. **0.17 m for round 8** in `eval/refined_r07.txt` is the same map as 0.16 m elsewhere. That file compares with the nearest of the 64 true positions per second, the others with the position in between.
4. **1.86 m for both rounds** (20 December) was luck. Of 40 repeats of this merge on 25 December, none was good.
5. **The numbers of 25 December** are the middle of 40 repeats. The 0.2 m of round 4 belong to a map with only 5 of the 10 players.
6. **0.71 and 0.68 m** (17 December, ten LoopMap maps of round 4) are from fewer pictures, 1 to 2 per second, and two players were mapped again after a look at the result. **0.52 m** (20 December) is a map of three players. Do not compare them with the maps of all ten players and all pictures.
7. **DPV-SLAM works online on one video,** our method offline on ten. DPV-SLAM gets one alignment per player, our map one for all. So the comparison is not a fair race in either direction.
8. **Good repeats without checks on COLMAP's pieces** are 5 % on 25 December and 50 % on 29 December, for round 8. The player maps were made again in between, and the repeats do not show this difference.

## What is ours, and what is not

- **Ours:** the recordings and the true paths, the choice of picture pairs, the join rule, the cut and the no-jump check, the common adjustment and the vote (our code, known ideas: pose graph optimization and pairwise consistency), the repeats, the tests of all parts, the 3D maps and the viewer.
- **Not ours:** SIFT, RANSAC, DINOv2, COLMAP, LoopMap, OpenMVG, and the SLAM systems that we compare with. LoopMap is for non-commercial research only.

## What you can run without a GPU

It needs Python with numpy and takes about a second:

```bash
cd experiments/cs2_slam
python scripts/final_checks.py maps final_run/ground_truth.tar.gz results/final_2026-12-29/poses/*.csv
```

More checks, and how to make the maps again: [`wiki/Reproduce.md`](wiki/Reproduce.md).

## What the results do not show

- One match, one city (de_mirage), two rounds. The method was developed on the same two rounds, and there is no test on other data.
- All recordings of December are without the signs on the screen (HUD). Masks were tested only with SLAM systems (24 November, 5 December), not with LoopMap and our joining.
- LoopMap, the matches and the last refinement ran once. Only the joining was repeated.
- LoopMap's paper does not name its training data, so it may have seen this city.
- 21 of 5,508 pictures are left out, all after a flash or in smoke. One picture in the maps is 4.02 m off.
- The replay sets the start and the end of each video and removes pictures seen through a scope.
- Only positions are scored, not viewing directions, and not the surfaces of the 3D map.

## If you change something here

- **Do not edit files in `results/`, `scores/` and `poses/`.** They are the output of runs.
- **Every number in a page needs a source file.** Check it there before you write it.
- **`wiki/Method.md` links to line numbers of `mpov.py`.** Update them when that file changes.
- **Keep people out of the pages:** no names of team members and no keys. The Steam IDs of the players stand only in the two files that need them to find the players in the replay (`docs/dataset_multi_pov.md` and `overnight/lib3.sh`).
- **Recordings, replays, pictures of whole videos and network weights stay out of the repository** (see `.gitignore`).
