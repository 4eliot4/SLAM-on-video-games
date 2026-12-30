[Front page](../../README.md) · [All parts](../README.md) · [Wiki](../../wiki/Home.md)

# Cut broken maps and join them again with other players' views

- **Question:** Can a broken player map be found and repaired without knowing the true path?
- **Result (20 December):** On three players of round 4, yes. A player cannot jump. A map is cut where its player would have to, and a join that makes a player jump is refused. The merged map goes from 16.06 m to 0.52 m.
- **In the project:** The cut and the no-jump check of the final method started here. They were then tested on all ten players ([joins](../cs2_slam/docs/results_joins.md)) and used in the [final run](../cs2_slam/docs/results_final.md).

## About this part

20 December 2026. Built on the [main part](../cs2_slam/README.md) at commit `6a2846f`. No file of that part is changed.

One broken solo map can ruin the merged map of all players. This experiment finds the break without the true positions, cuts the map there, and joins the pieces again with the help of the other players. It refuses a join that would make a player jump.

**This is a first test on three players of one round, not a general result.** See [Limits](#limits).

![The three merges from above](figures/fig1_result.png)

## Result

ESCO, ALL GANJA MAN and Vovchik in round 4 (its files are called `r03`, because they count the rounds already played), 769 frames at 4 per second. Error is the RMSE after one alignment of the whole map.

| Merge of all three players | Error on the same 738 frames | Frames less than 1 m off, out of all 769 |
|---|---:|---:|
| 1. Solo maps as they are | 16.06 m | 49 % |
| 2. Cut at the breaks, then merged | 27.85 m | 59 % |
| 3. Cut, and joins that make a player jump are refused | **0.52 m** | **93 %** |

All merges, also with fewer players, are in [results/table.txt](results/table.txt). The joins that each merge made are in [results/joins.txt](results/joins.txt).

## How it works

1. **Map each player alone** with COLMAP (`mpov.py sift` and `map`).
2. **Find the break** (`break_check.py`). A step is a break if it is more than 2 times faster than the path's 90th-percentile step. The scale of the map does not matter, because both speeds come from the same path.
3. **Cut there** (`cut.py`). Every piece of at least 10 frames becomes a map of its own.
4. **Join the pieces** (`rejoin.py`). This is the greedy merge of `mpov.py merge`, with one more check. When two pieces of one player follow each other within 5 s, the step between them is measured twice: at the seam, and 0.5 s inside both pieces.
   - Too fast both times: the join is refused.
   - Fine both times: this counts as a second witness for the join.
   - Anything else: the seam decides nothing, and the normal support rule applies.
   - An earlier join is undone if more players then walk on smoothly.

The true positions are used only to measure the error.

![ESCO's break at 0:23](figures/fig2_break.png)

On the COLMAP paths of the [LoopMap part's benchmark](../loopmap_vs_colmap/README.md) (37 windows), step 2 finds 10 of the 11 bad windows (error above 1 m) and gives 3 false alarms in the 26 good ones. See [results/break_check.txt](results/break_check.txt).

## What comes from where

| From | What is used here |
|---|---|
| [Main part](../cs2_slam/README.md) | `mpov.py`: matching, solo maps, fitting two pieces, and the greedy merge that `rejoin.py` extends. Also the finding of [15–17 December](../cs2_slam/docs/results_night3.md) that distorted solo maps cause the wrong joins |
| [LoopMap part](../loopmap_vs_colmap/README.md) | True positions (`replay.csv`) and the benchmark paths, copied by `get_data.sh` |
| New here | Finding and cutting breaks automatically, the no-jump check, the test that adds one player at a time, and the video notes in `watch_sheet.csv` |

Checking joins against each other is known from multi-robot SLAM, for example pairwise consistency maximization ([PCM](https://par.nsf.gov/biblio/10354834)).

## Run it

Python 3.14 with `requirements.txt`, and `ffmpeg` for the full run.

The numbers and figure 1, from the saved merges (seconds):

```bash
pip install -r requirements.txt
./get_data.sh
python table.py
python figures.py
```

Everything from the recordings. Put `m01_r03_CT_esco_clean.avi`, `m01_r03_CT_allganja_clean.avi` and `m01_r03_CT_vovchik_clean.avi` from the team Drive into `video/`. It needs about 2 GB of disk and several hours on a laptop without a GPU:

```bash
./run_all.sh
```

For the original results, the same steps were run one by one. After they were put together in `run_all.sh`, everything after the solo maps was run again from the saved matches and solo maps.

Why maps break, round 4 (only needs `get_data.sh`):

| Script | Question |
|---|---|
| `break_causes.py` | How fast does the player move and turn at each break? |
| `same_places.py` | Do the main part's separate solo maps of 15–16 December fail at the same moments? |
| `who_can_help.py`, `help_map.py` | Which other player walked the same stretch? |
| `watch_sheet.csv` | What is on the screen at each break? Notes made by hand. Empty rows are not watched yet |

## Limits

- Three players, one round, one run.
- We designed the no-jump check after seeing which joins were wrong in these three clips. These clips cannot show that it works in general.
- It fails with only ESCO and ALL GANJA MAN. The error goes from 0.22 m (355 frames) to 11.23 m (390 frames), because the check accepts a wrong join with only 6 supporting frame pairs.
- The break at 1:07 in ESCO's map is a false alarm. The two pieces were joined again correctly.
- The numbers cannot be compared with the 6.57 m of the main part (16 December) or the 0.68 m of the LoopMap part for round 4. The players and frames are different.
- `replay.csv` has no view direction, so ignore every rotation error that `mpov.py` prints here.

## What came next

The rules were tested on all ten players of both rounds on 24–29 December, with 40 repeats of each merge: [When can we trust a join?](../cs2_slam/docs/results_joins.md) Refusing a join that makes a player jump helped. The longer rule here (a smooth walk counts as a second witness, and earlier joins are undone) was less reliable, so the final method only refuses.
