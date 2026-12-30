[Front page](../README.md) · [Wiki](Home.md) · [Problem](Problem.md) · [Data](Data.md) · [Method](Method.md) · [Results](Results.md) · [Runs](Runs.md) · [Lessons](Lessons.md) · [Check](Reproduce.md) · [Glossary](Glossary.md) · **Files**

# Where is what

**On this page:** [If you look for something](#if-you-look-for-something) · [The folders](#the-folders) · [File names](#file-names) · [How to read a map](#how-to-read-a-map) · [What is not here](#what-is-not-here)

## If you look for something

| You look for | It is here |
|---|---|
| The final maps as numbers | [`poses/`](../experiments/cs2_slam/results/final_2026-12-29/poses): `refined_r07.csv` (round 8), `refined_r03.csv` (round 4), `refined_all.csv` (both) |
| The final maps as pictures | [round 8](../assets/map_round8.jpg), [round 4](../assets/map_round4.jpg), [both rounds](../assets/map_both_rounds.jpg), [with the true paths](../assets/map_true_paths.jpg) |
| The 3D maps to turn, the films | [`assets/viewer/`](../assets/viewer), [film of round 8](../assets/film_round8.mp4), [film of round 4](../assets/film_round4.mp4) |
| The main results of all parts in one table | [`results.csv`](../experiments/results.csv) |
| All numbers of the final run on one page | [`RESULTS.txt`](../experiments/cs2_slam/results/final_2026-12-29/RESULTS.txt), explained in [results_final.md](../experiments/cs2_slam/docs/results_final.md) |
| The true paths | [`ground_truth.tar.gz`](../experiments/cs2_slam/final_run/ground_truth.tar.gz) for the 20 videos, [`truepaths/`](../experiments/cs2_slam/truepaths) for the clips of November |
| The code of our method | [`mpov.py`](../experiments/cs2_slam/scripts/mpov.py), with a [table from each step to its function](Method.md#where-each-step-is-in-the-code) |
| The code around it | [`loopmap_windows.py`](../experiments/cs2_slam/scripts/loopmap_windows.py) (LoopMap), [`final_map.py`](../experiments/cs2_slam/scripts/final_map.py) (3D maps, films, viewer), [`final_checks.py`](../experiments/cs2_slam/scripts/final_checks.py) (independent check) |
| The program that starts the whole final run | [`run.py`](../experiments/cs2_slam/final_run/run.py), with its [guide](../experiments/cs2_slam/final_run/README.md) |
| Why a join was made or refused | [`final_r07_joins.txt`](../experiments/cs2_slam/results/final_2026-12-29/eval/final_r07_joins.txt); every possible join with its true error: [`final_r07_edges.csv`](../experiments/cs2_slam/results/final_2026-12-29/eval/final_r07_edges.csv) |
| The 40 repeats | the files `*_repeats.csv` in [`eval/`](../experiments/cs2_slam/results/final_2026-12-29/eval), and those of [25 December](../experiments/cs2_slam/results/repeats_2026-12-25) |
| The commands of all runs | the [run book](../experiments/cs2_slam/docs/runbook.md) |

## The folders

```
README.md                    the front page
AGENTS.md                    the facts in short, for AI agents
wiki/                        these pages
assets/                      the pictures, films and 3D maps of these pages
experiments/                 all code and all results
├── README.md                the thirteen steps of the project, with their questions and results
├── results.csv              the main results of all parts in one table
├── cs2_slam/                THE MAIN PART (steps 2, 4, 7, 10, 12, 13)
│   ├── docs/                what came out of every run, the run book, the guides to the data
│   ├── scripts/             the programs; mpov.py is our method
│   ├── final_run/           the final run: setup, start, true paths, and the repair of one step
│   ├── results/             the numbers of every run, one folder per run
│   ├── overnight/           the scripts that started the runs before the final one
│   ├── truepaths/           the true paths of the clips of November
│   ├── configs/             camera settings for the SLAM systems
│   └── masks/               masks that hide the signs on the screen
├── pubg_orb_slam3/          step 1:  a first test with PUBG
├── colmap_first_map/        step 3:  the first 3D map
├── zoom_pose_pilot/         step 5:  does a zoom look like walking?
├── camera_change_pilot/     step 6:  the view switches to another player
├── loopmap_vs_colmap/       step 8:  four methods for the player maps
├── openmvg_two_players/     step 9:  two players in one reconstruction
└── cut_and_rejoin/          step 11: cut broken maps and join them again
```

**The pages in [`cs2_slam/docs/`](../experiments/cs2_slam/docs), in the order of the runs.** They are shorter than this wiki and have all numbers.

| Page | What it is about |
|---|---|
| [results_week1.md](../experiments/cs2_slam/docs/results_week1.md) | 21–23 November: six SLAM systems on one clip |
| [results_overnight.md](../experiments/cs2_slam/docs/results_overnight.md) | 23 November: the same on seven clips, with and without the signs on the screen |
| [results_night2.md](../experiments/cs2_slam/docs/results_night2.md) | 24 November, "the second run": a mask over the signs, and two players in one map with SLAM |
| [results_hud_orbslam3.md](../experiments/cs2_slam/docs/results_hud_orbslam3.md) | 5 December: a better mask for ORB-SLAM3 |
| [results_night3.md](../experiments/cs2_slam/docs/results_night3.md) | 15–16 December, "the third run": the first maps of all ten players |
| [results_night4.md](../experiments/cs2_slam/docs/results_night4.md) | 20 December, "the fourth run": only pictures close in time |
| [results_joins.md](../experiments/cs2_slam/docs/results_joins.md) | 24–25 December: the no-jump check and the 40 repeats |
| [results_final.md](../experiments/cs2_slam/docs/results_final.md) | **29 December: the final run** |
| [dataset_multi_pov.md](../experiments/cs2_slam/docs/dataset_multi_pov.md), [dataset.md](../experiments/cs2_slam/docs/dataset.md) | The 20 recordings of December, and the clips of November |

## File names

| In a file name | Meaning |
|---|---|
| `r07`, `r03`, `all` | round 8, round 4, both rounds. The names count the rounds already played. |
| `m01` | our match, the only one |
| `T_…`, `CT_…` | an attacker, a defender. So `r07_T_berty` is berty in round 8. [All names](Data.md#the-ten-players) |
| `clean`, `hud` | recorded without or with the signs on the screen |

**The maps of the final run** (in [`results/final_2026-12-29/`](../experiments/cs2_slam/results/final_2026-12-29)):

| Name | Meaning |
|---|---|
| **`refined_…`** | **the final maps** |
| `final_…` | the same before the last refinement |
| `v1` | joined without checks |
| `v2` | with the cut and the no-jump check |
| `v3` | and all joins adjusted together |
| `v4` | and the vote: the full method. `final_…` is the same map. |
| `v5`, `v6` | only the cut, only the no-jump check |
| `loopclip` | player maps made by LoopMap from whole videos: the main result |
| `loopwin` | player maps made by LoopMap from stretches of 20 seconds |
| `sift`, `seqsift` | player maps made by COLMAP: with all matches, or only with pictures close in time |
| `loopround` | LoopMap on all ten players at once, without our joining |
| `solo_…` | one player alone |

**The maps of 15 to 20 December** (in `results/night3_2026-12-16/` and `results/night4_2026-12-20/`):

| Name | Meaning |
|---|---|
| `merge_…` | our joined map |
| `ba_…` | the same after a last refinement |
| `wit_…`, `loose_…`, `naive_…` | other rules for joining, from strict to careless |
| `strict_…`, `glob_…` | all ten players in one COLMAP reconstruction, normal and global mode |
| `sift`, `aliked` | which [features](Glossary.md#feature) |
| `seqsift`, `seqaliked` | the same, with player maps only from pictures close in time |
| `dpvslam_…`, `orb_…` | DPV-SLAM and ORB-SLAM3 |

## How to read a map

A file in `poses/` has one line for each picture:

| Column | Meaning |
|---|---|
| `group` | the number of the map, if a file has several. In the final maps it is always 0. |
| `name` | the picture. `r07_T_berty/t002250.jpg` is berty in round 8, at 2.250 s of the recording. |
| `r00` … `r22` | the rotation R, from the world to the camera |
| `tx`, `ty`, `tz` | the shift t, from the world to the camera |

The camera stands at −Rᵀt and looks along the third row of R. The size, the direction and the starting point of the map are arbitrary. So a map has to be laid on the true paths before you compare them. This example prints the first three cameras. Start it in `experiments/cs2_slam`:

```python
import csv
import numpy as np

poses = "results/final_2026-12-29/poses/refined_r07.csv"
for row in list(csv.DictReader(open(poses)))[:3]:
    R = np.array([[float(row[f"r{i}{j}"]) for j in range(3)] for i in range(3)])
    t = np.array([float(row[k]) for k in ("tx", "ty", "tz")])
    print(row["name"], "stands at", -R.T @ t, "and looks along", R[2])
```

**The true paths** (`*.tum`) have one line for each of the 64 positions per second: time in seconds, x, y, z, and the viewing direction as a quaternion (x, y, z, w). The positions are in units of the game: 1 unit = 0.0254 m. The time is that of the recording, so a picture at 2.250 s belongs to the position at 2.250 s.

## What is not here

| What | Where it is, or why it is missing |
|---|---|
| The recordings and the replay | On the team's shared drive. They are large and show the names of other players. |
| The 5,508 pictures (`loopmap_frames.tar`, 371 MB) | On the shared drive |
| The depth of all pictures and the full 3D points of the final maps | On the shared drive. The maps for the browser hold a smaller version. |
| LoopMap, COLMAP, DPV-SLAM and the other tools | On the pages of their makers: [list with licences](../experiments/cs2_slam/README.md#systems-used) |
| The single results of some repeats of 25 December | Lost with a temporary folder. Their [summary](../experiments/cs2_slam/docs/results_joins.md#one-good-result-can-be-luck-40-repeats) is left. |

The parts of the project were made on separate branches. All results are on `main`, and the history of every branch is part of it.

**Back to the [wiki](Home.md) or the [front page](../README.md)**
