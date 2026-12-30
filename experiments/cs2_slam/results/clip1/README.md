[Front page](../../../../README.md) · [All parts](../../../README.md) · [This part](../../README.md) · [Wiki](../../../../wiki/Home.md)

# Results for clip 1 (B2)

Scoring output for clip B2 (`clip1` in the runbook), after the 2/60 s timing correction (runbook step H6).

| File | Contents |
|---|---|
| `h1_rows.txt` | The output of runbook step H1: one results line per run, then its stretches without a pose |
| `h5_stretches.txt` | The output of runbook step H5: every run scored on the same stretches of the clip |
| `summary.csv` | `h1_rows.txt` as a table. `speed_fps_raw` and `wall_seconds` are as measured; see the notes for ViPE, VGGT-SLAM and ORB-SLAM3. VGGT-SLAM's real speed is 14.0 fps, from its repeat run in [`../overnight_2026-11-23/`](../overnight_2026-11-23) |
| `same_stretch.csv` | `h5_stretches.txt` as a table |

**Raw data.** The trajectories, ground truth and evo files are on the laptop, in `~/cs2` inside WSL. They are small (a few MB for clip 1), so they can be added here. From a clone of this repository inside WSL:

```bash
mkdir -p ~/VAMR_CS2/results/clip1/raw
cp ~/cs2/clip1_gt.tum ~/cs2/clip1_gt_raw.tum ~/cs2/results/clip1_*_sec.txt ~/cs2/results/clip1_*.zip ~/cs2/results/clip1_*.pdf ~/VAMR_CS2/results/clip1/raw/
```
