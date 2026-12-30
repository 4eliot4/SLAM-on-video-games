[Front page](../../../../README.md) · [All parts](../../../README.md) · [This part](../../README.md) · [Wiki](../../../../wiki/Home.md)

# Results of the final run, 29 December 2026

The output of [`final_run/run.py`](../../final_run/run.py) on a rented computer with an NVIDIA RTX A6000. It ran from 12:36 to 19:27. The findings are in [docs/results_final.md](../../docs/results_final.md).

| File | Contents |
|---|---|
| `RESULTS.txt` | All numbers in one page: every map with the share of its frames placed, its ATE and its errors on 20 s windows; every player alone; the 40 repeats of every variant |
| `status.txt`, `times.csv`, `machine.txt` | What every step printed, how long it took (step, minutes, processor cores, exit code), and the computer |
| `figures/map_r07.jpg`, `map_r03.jpg`, `map_all.jpg` | The 3D maps of round 8, round 4 and both rounds, with every player's path |
| `figures/map_*_above_truth.jpg` | The same from above, with the true paths |
| `figures/steps.jpg` | The maps of both rounds after each step of the method |
| `figures/players.jpg` | The error of every player, ours against DPV-SLAM |
| `figures/gaps.jpg` | The frames that are left out of the final maps, or more than 1 m off |
| `poses/refined_r07.csv`, `refined_r03.csv`, `refined_all.csv` | **The final maps:** one row per frame with its rotation and translation (world to camera, any origin and scale). `group` numbers the separate maps in a file |
| `poses/loopround_r07.csv`, `loopround_r03.csv` | LoopMap on all ten players of a round at once, for the comparison |
| `eval/<run>.txt` | Each map in detail: frames placed, ATE, and every player's error |
| `eval/<run>_joins.txt` | The pieces that were joined and why, what the no-jump check, the adjustment and the vote did, and the check against the true paths |
| `eval/<run>_edges.csv` | Every possible join with its support, the decision, and its true error |
| `eval/<run>_repeats.csv` | The 40 repeats, each without a random tenth of the possible joins |
| `eval/windows_*.csv` | The error of every map on windows of 20 s |
| `eval/loopmap_windows.txt`, `.csv` | The same on the 37 windows of the LoopMap part; `map_checks.py loopmap` |
| `eval/posed_*.csv` | Each LoopMap map before and after the refinement with our matches |

**Names of the runs**

| Name | Meaning |
|---|---|
| `refined_*` | **the final maps** |
| `final_*` | the same before the last refinement |
| `v1_*` to `v6_*` | the variants of the merge: `v1` without checks, `v2` with the cut and the no-jump check, `v3` with all joins adjusted together, `v4` with the vote (the same as `final_*`), `v5` only the cut, `v6` only the no-jump check |
| `*_loopclip_*` | solo maps from LoopMap on each player's whole clip: the main result |
| `*_loopwin_*` | solo maps from LoopMap on windows of 20 s |
| `*_seqsift_*`, `*_sift_*` | solo maps from COLMAP with our SIFT matches: only neighbours in time, or all matches |
| `loopround_*` | LoopMap on all ten players at once, without our merge |
| `solo_*` | one player alone |

**Notes**
- **Units:** the ATE in `eval/` is in game units, 1 unit = 2.54 cm. `RESULTS.txt` and the CSVs with `_m` in the column name are in metres.
- **Rounds:** `r07` is round 8, `r03` is round 4 and `all` is both. The names count the rounds already played.
- **Not here, because of their size:** the frames, the maps with depth, the films, the maps for the browser, the pictures in full size, and the camera poses of the other variants. They are on the team's shared drive.
- **Check:** `python scripts/final_checks.py maps final_run/ground_truth.tar.gz results/final_2026-12-29/poses/*.csv`, in the folder `experiments/cs2_slam`, calculates the errors again from the poses.
