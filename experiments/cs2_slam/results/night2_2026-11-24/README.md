[Front page](../../../../README.md) · [All parts](../../../README.md) · [This part](../../README.md) · [Wiki](../../../../wiki/Home.md)

# Results of the second overnight run, 24 November 2026

The output of [`overnight/run_night2.sh`](../../overnight/run_night2.sh) on the laptop, from 05:02 to 09:24. The findings are in [docs/results_night2.md](../../docs/results_night2.md).

| File | Contents |
|---|---|
| `REPORT.txt` | The report that the runner writes: every job with its result and minutes, what the masks cover, one line per run, ORB-SLAM3's number of maps, the scene cuts, the two players in one map, every run on the same stretches, and the end of the two logs that failed. The home folder is shortened to `~`. |
| `runs.csv` | One line per run over the whole clip: tracked %, ATE in % of the path, RMSE and path length in game units, speed, wall time and peak GPU memory |
| `stretches.csv` | The same runs, and those of 23 November, on the same stretches of each clip, with the first and the last pose in the stretch |
| `two_players.csv` | The runs on two clips played as one video: how many players are in the map, the error of both together, and each player's part with its error in the joint fit and alone |

**Names of the runs**
- `hudmask`: with the mask over the HUD. `playermask`: with the masks over the other players. `_r2`, `_r3`: a repeat.
- `clip1` is clip B2. `clipBC` is B2 and then C2 as one video, `clipCB` the other way round.
- `clipD2a` and `clipD2b` are D2 before and after 48.2 s. This is not where the view switches (30 s), so these runs say nothing about the switch.
- `big` at the end of an ORB-SLAM3 run is its biggest map, without `big` its last one.

**Tracked %** counts from the first to the last pose, so it hides gaps in between.
