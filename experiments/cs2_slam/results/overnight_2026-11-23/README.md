[Front page](../../../../README.md) · [All parts](../../../README.md) · [This part](../../README.md) · [Wiki](../../../../wiki/Home.md)

# Results of the overnight run, 23 November 2026

The output of [`overnight/run_overnight.sh`](../../overnight/run_overnight.sh) on the laptop, from 05:13 to 19:38. The findings are in [docs/results_overnight.md](../../docs/results_overnight.md).

| File | Contents |
|---|---|
| `REPORT.txt` | The report the runner writes: every job with its result and minutes, one results line per run, ORB-SLAM3's map count, VGGT-SLAM's keyframes per second, every run on the same stretches, and the end of the two logs that timed out. ViPE's progress bars are cut short. |
| `runs.csv` | The results lines as a table: tracked %, ATE as % of path, RMSE and path length in game units, speed, wall time and peak GPU memory |
| `stretches.csv` | The same-stretch scores as a table, one row per run and stretch, with the first and last pose inside the stretch. The last 24 rows come from `extra.txt` |
| `extra.txt` | Added on 24 November: C2, C, D2 and D scored on the stretches where ORB-SLAM3 held its biggest clean map, a check of DPVO's run on D, and every run's results line with its stretches without a pose (`results/h1_all.txt` on the laptop) |

**Notes**
- **Jobs:** 66 of 68 finished. `clipC_mast3r` stopped at its 60 min limit and `clipA_vipe` at its 360 min limit; the runner now allows 180 and 720 min.
- **The skipped jobs at 05:14:** the first start skipped every job from `gt_clipC` on, because D: had less than the 15 GB the runner then required. After freeing space and lowering the limit to 6 GB, the run resumed at 05:28.
- **Week 1 runs:** the stretch tables also list the week 1 runs of clip 1 (`clip1_dpvo`, `clip1_dpvslam`, `clip1_orbslam3`, `clip1_mast3r_*`, `clip1_vggtslam`, `clip1_vipe`), scored again with the same ground truth.
- **Tracked %:** first to last pose. Large gaps inside that span: `clipA_mast3r_nocalib` has no pose from 21 to 78 s, `clipC_vggtslam` none from 82 to 97 s, and `clipD_vggtslam` none from 3 to 39 s.
- **`vggt_keyframes_per_s`:** the `Average FPS` that VGGT-SLAM prints. It counts only keyframes, so use `speed_fps` to compare systems.
- **Raw data:** the trajectories, ground truth and logs stay on the laptop, in `~/cs2/results` and `~/cs2/overnight/logs` inside WSL.
