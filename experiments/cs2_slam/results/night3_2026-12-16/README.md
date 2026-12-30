[Front page](../../../../README.md) · [All parts](../../../README.md) · [This part](../../README.md) · [Wiki](../../../../wiki/Home.md)

# Results of the third overnight run, 15–16 December 2026

The output of [`overnight/run_night3.sh`](../../overnight/run_night3.sh) on the laptop. It ran on 15 December from about 10:05 to 12:52, and again on 16 December from 04:14 to 17:47. The findings are in [docs/results_night3.md](../../docs/results_night3.md).

| File | Contents |
|---|---|
| `REPORT.txt` | The report the runner writes: every job with its result and minutes, the main table, one line per map, every map of several players in detail (each player's ATE), the matchability tables, the feature and mapping logs, ORB-SLAM3's map counts, the end of the logs of the jobs that timed out, and the disk. Home paths are shortened to `~` |
| `status.tsv` | Every job: time finished, name, result and minutes. `skipped-disk` marks the 55 jobs skipped on 15 December, which ran on 16 December |
| `eval/table.txt`, `eval/table.csv`, `eval/table.tex` | The main table as the night wrote it, one row per clip. In it, `merged` is ours with ALIKED, `solo` the ALIKED solo maps, `naive_merge` the naive merge, `merged_sift` ours with SIFT and `merged_2rounds` ours with ALIKED on both rounds. `joint_sfm` and `orb3_kf` are empty: the incremental SfM timed out, and ORB-SLAM3 was not scored. [docs/results_night3.md](../../docs/results_night3.md) has the table with ours as SIFT and with the solo SIFT maps and the global SfM |
| `eval/summary.txt` | One line per map: players merged, frames placed, ATE, median player ATE, number of models |
| `eval/<run>.txt` | Each run in detail. `merge_*` are our merges, `naive_*` the naive merges, `glob_*` and `strict_*` all players in one SfM, `solo_sift_*` and `solo_aliked_*` each player alone, and `dpvslam_*` and `orb_*` the online baselines |
| `eval/*_joins.txt` | For each merge, the pieces joined and why: one strongly supported pair, or two or more pairs that agree |
| `eval/*_edges.csv` | Every candidate join of a merge: its decision and support, its true error (rotation in degrees, and position relative to the piece's size), and each piece's own ATE |
| `eval/match_*.txt` | How often two players' frames match, by the distance between the cameras and the angle between their viewing directions |
| `eval/*_paths.png` | True paths and the cameras of the main map: ours with SIFT on rounds 4 and 8, ours with ALIKED on round 8, and all players in one global SfM on round 8 |

**Notes**
- **Units:** ATE in game units; 1 unit = 2.54 cm.
- **Not copied here:** the per-frame CSVs (`*_frames.csv`, `*_paths.csv`, about 6 MB), the JSON copies of the run reports, the full match tables (`match_*.csv`, 4.8 MB each) and the other plots. They are on the laptop in `D:\cs2data\night3`.
- **To be updated:** ORB-SLAM3's scores, our SIFT merge of both rounds, and the main table with ours as SIFT, after runbook L5.
