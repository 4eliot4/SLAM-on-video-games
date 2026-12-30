[Front page](../../../../README.md) · [All parts](../../../README.md) · [This part](../../README.md) · [Wiki](../../../../wiki/Home.md)

# Results of the fourth overnight run, 20 December 2026

The output of [`overnight/run_night4.sh`](../../overnight/run_night4.sh) on the laptop. It ran from 05:06 on 20 December to 00:11 on 21 December, and works on night 3's frames, match databases and solo maps. The findings are in [docs/results_night4.md](../../docs/results_night4.md).

| File | Contents |
|---|---|
| `REPORT.txt` | The report the runner writes: every job with its result and minutes, the main table in four parts, one line per map, every join checked against the ground truth, the refinement of each map, the solo maps' pieces, every map of several players in detail (each player's ATE), and the end of the logs of the two jobs that did not finish. Home paths are shortened to `~` |
| `status.tsv` | Every job: time finished, name, result and minutes |
| `eval/table4.txt`, `.csv`, `.tex` | The main table, one row per clip, all columns. The same table in four parts: `table4_ours` (ours and its variants), `table4_rules` (the join rule), `table4_base` (ours against the baselines) and `table4_more` (each player alone, both rounds together) |
| `eval/summary4.txt` | One line per map: players merged, frames placed, ATE, median player ATE, number of models |
| `eval/<run>.txt` | Each new run in detail. `merge_seqsift_*` and `merge_seqaliked_*` merge the sequential solo maps, `ba_*` are refined maps, `wit_*`, `loose_*` and `naive_*` other join rules, `glob_sift_*` and `strict_sift_*` all players in one SfM with SIFT, `solo_seq_*` each player alone from frame pairs at most 2.1 s apart, `dpvslam_*_r2` and `_r3` DPV-SLAM's second and third runs, `orb_*` ORB-SLAM3 scored again, `check4_*` the check on two players |
| `eval/*_joins.txt` | For each new merge, the pieces joined and why: one strongly supported pair, or a second pair that agrees |
| `eval/*_edges.csv` | Every candidate join of a new merge: its decision and support, its true error (rotation in degrees, and position relative to the piece's size), and each piece's own ATE |
| `eval/*_paths.png` | True paths and the cameras of the main map: ours with sequential SIFT pieces on both rounds (refined) and on round 8, and all players in one incremental SfM with SIFT on rounds 8 and 4 |
| `checks/joins.txt`, `joins.csv` | Every join of the 12 merges (night 3's and night 4's), by how it was accepted and whether its pieces are accurate; `map_checks.py joins` |
| `checks/folds_seq.txt`, `folds_seq.csv` | The fold check of the 40 sequential solo maps' biggest pieces; `map_checks.py folds --prefix solo_seq_` |
| `checks/same_frames_*.txt` | Ours against DPV-SLAM (median of its 3 runs) on exactly the frames our map places, and where the frames we do not place are; `map_checks.py same_frames` |

**Notes**
- **Units:** ATE in game units; 1 unit = 2.54 cm.
- **Rounds:** file and run names say `r03` and `r07` (rounds already played); in the text they are rounds 4 and 8 of the match.
- **Only what night 4 made or changed is here.** Its eval folder also holds night 3's files unchanged, which are in [`results/night3_2026-12-16/`](../night3_2026-12-16). The six ORB-SLAM3 runs are the ones night 4 scored again.
- **Not copied here:** the per-frame CSVs (`*_frames.csv`, `*_paths.csv`, about 11 MB), the JSON copies of the run reports, the other plots (about 30 MB) and the match tables, which are the same as night 3's. They are on the laptop in `D:\cs2data\night4`.
- **The checks** were run on the Mac with the ground truth from `gt_round.py`. For example: `python scripts/map_checks.py joins <eval>` and `python scripts/map_checks.py same_frames <eval> <gt> --merge ba_seqsift_all --solo 'solo_seq_sift_{clip}' --other 'dpvslam_{clip},dpvslam_{clip}_r2,dpvslam_{clip}_r3' --table table4.csv`.
