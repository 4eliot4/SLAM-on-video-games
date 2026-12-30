[Front page](../../../README.md) · [All parts](../../README.md) · [This part](../README.md) · [Wiki](../../../wiki/Home.md)

# When can we trust a join? The no-jump check, 40 repeats and the relative error (24–29 December)

The fourth run ([results_night4.md](results_night4.md)) left one question open. Its best map (both rounds, 1.86 m) was made from the same pieces that failed when each round was merged alone (22.5 m on round 8, 19.0 m on round 4). This page shows why, what helps, and how sure we can be. The windows, the seams and the counts of wrong joins come from the fourth run's own files. For the 40 repeats, and for the numbers on cutting and on longer pieces next to them, the frames, matches and solo maps were made again on 25 December, from the same clips with the same settings, so those pieces differ a little from the fourth run's. The final run ([results_final.md](results_final.md)) builds on it.

A **piece** is an unbroken part of one player's map. A **join** lays one piece onto another, with one Sim(3).

## One wrong join ruins the ATE, not the map

The relative error next to the ATE: each clip is cut into windows of at most 20 s, 80 in all, and each window is aligned alone. The 1 s error is the error of the displacement over 1 s. From `map_checks.py windows`; files in [`checks/windows.txt`](../results/night4_2026-12-20/checks/windows.txt).

| Map (fourth run) | Frames placed | ATE | Median ATE of the windows | Windows over 1 m | 1 s error |
|---|---:|---:|---:|---:|---:|
| **Ours, both rounds, refined** | 90.1 % | **1.86 m** | 0.071 m | 8 of 78 | 0.085 m |
| Ours, both rounds, merged | 90.1 % | 2.08 m | 0.094 m | 12 of 78 | 0.108 m |
| **Ours, per round, sequential (one wrong join each)** | 58.5 % | **20.78 m** | **0.082 m** | 12 of 55 | 0.104 m |
| Ours, per round, night 3's solo maps | 82.1 % | 3.68 m | 0.073 m | 8 of 74 | 0.090 m |
| All in one SfM, strict filter | 70.2 % | 9.16 m | 0.065 m | 11 of 63 | 0.081 m |
| All in one global SfM, SIFT | 99.3 % | 26.48 m | 0.679 m | 35 of 80 | 0.969 m |
| DPV-SLAM, three runs | 100 % | 12.12–13.12 m | 1.000–1.187 m | 40–44 of 80 | 0.880–1.206 m |
| ORB-SLAM3, three runs | 2.5–2.9 % | 0.14–0.46 m | 0.064–0.109 m | 0 of 10–12 | 0.091–0.179 m |

With one map per clip or round, the ATE is the median of the maps' ATEs. The merges with a wrong join are as accurate on 20 s windows as the good ones: the parts are right, but they are put together wrongly.

## Wrong joins make a player jump

Both wrong joins turned a player by 180° between two places that look alike. Both had strong support (111 and 36 frame pairs), so no rule based on support can refuse them. The check uses the player instead: after a join, nobody may jump. The idea and the numbers in it (twice the speed, 5 s, 0.5 s) come from the team's map-repair experiment of 20 December.

**The no-jump check** (`mpov.py merge --no_jump`) uses no ground truth. It looks at every place where a player's next piece starts at most 5 s after the last one ends (a seam). The speed needed to get from one to the other is compared with twice the player's own 90th-percentile speed, at the seam and 0.5 s inside both pieces. If it is too fast both times, the join is refused, however many frame pairs support it. In all other cases the check changes nothing.

The experiment used a longer rule: a smooth walk also counted as a second witness, and joins were undone when more players then walked on smoothly (`--smooth_witness --undo`). In our repeats that rule was less reliable (table below), so we only refuse.

Seams of the fourth run's maps, each as a multiple of the fastest possible step, at the seam and 0.5 s inside:

| Map | Impossible seams |
|---|---|
| Round 8, sequential (22.53 m) | 4 of 24, all across the wrong join: berty at 97 s (14.2 and 2.8), f0rz1k at 46 s (10.2 and 2.1), DEVIL 110 at 10 s (6.3 and 2.6), logga- at 53 s (4.0 and 1.8) |
| Round 4, sequential (19.04 m) | Uvuvwevwe at 25 s (21.5 and 4.2); in a right map the same seam is at 0.39 and 0.34 |
| The good maps | 1 of 80, next to a piece of berty that is folded itself (4.04 m alone) |

## One good result can be luck: 40 repeats

We repeated each merge 40 times, each time without a random tenth of the possible joins and without refinement. The ATE is that of the largest map. A merge counts as good if it is less than 3 m off.

| Map | Pieces | Rule | ATE, 10 / 50 / 90 % | Good merges |
|---|---|---|---:|---:|
| Round 4 | neighbours only | no check | 0.2 / 18.6 / 19.0 m | 25 % |
| Round 4 | neighbours only | **no-jump check** | **0.1 / 0.2 / 1.8 m** | **90 %** |
| Round 4 | neighbours only | longer rule | 0.3 / 4.6 / 24.2 m | 45 % |
| Round 4 | neighbours only, cut | no-jump check | 0.1 / 0.2 / 0.2 m | 100 % |
| Round 4 | all matches | with or without the check | 2.2 / 8.1 / 20.9 m | 12 % |
| Round 8 | neighbours only | no check | 4.2 / 8.2 / 24.0 m | 5 % |
| Round 8 | neighbours only | **no-jump check** | **1.1 / 1.4 / 8.3 m** | **70 %** |
| Round 8 | neighbours only | longer rule | 2.3 / 4.0 / 5.4 m | 18 % |
| Round 8 | neighbours only, cut | no-jump check | 1.1 / 8.8 / 10.2 m | 30 % |
| Round 8 | all matches | with or without the check | 1.5 / 2.7 / 2.7 m | 98–100 % |
| Both rounds in one map | neighbours only | no check | 8.1 / 10.3 / 13.0 m | 0 % |
| Both rounds in one map | neighbours only | no-jump check | 5.0 / 24.6 / 24.7 m | 8 % |

"Neighbours only" are solo maps from matches at most about 2 s apart, "all matches" are solo maps with night 3's settings. Both kinds were made again for the repeats. The files of the first two rows of round 4 and of round 8 are in [`results/repeats_2026-12-25/`](../results/repeats_2026-12-25). The files of the other rows were lost with a temporary folder, only this summary is left. The final run made these variants again, with new solo maps ([results_final.md](results_final.md#the-same-merge-with-colmaps-pieces)).

- **Round 8 is the fair test.** The check was designed on three clips of round 4.
- **1.86 m for both rounds was a lucky run.** For both rounds together the check is not enough.
- **The reliable map of round 4 is small:** 5 of the 10 players and 29 % of the frames.
- **Cutting has two sides.** `--cut` splits a piece where the player inside it would have to jump. That repairs broken pieces: those more than 1 m off go from 3 of 43 to 0 of 45 on round 4 and from 10 of 55 to 5 of 59 on round 8. But it also makes more and shorter pieces with fewer links each, and on round 8 fewer merges were good.
- **What longer pieces could bring:** if every player's pieces are first put together with the true poses, the repeats end at 2.8 / 3.3 / 4.1 m on round 4, 1.6 / 1.8 / 1.9 m on round 8 and 1.7 / 1.9 / 2.1 m on both. This uses the ground truth, so it is a best case and not a result.

## Broken pieces are the bigger problem

All joins of 12 merges of the fourth run against the ground truth:

| | Wrong joins |
|---|---:|
| Both pieces are accurate on their own | 6 of 257 (2 %) |
| At least one piece is not | 88 of 157 (56 %) |

## SLAM against global methods, on the same windows

The LoopMap part cut the ten clips of round 4 into 37 windows of at most 20 s. The same windows for our runs (`map_checks.py loopmap`; files in [`checks/loopmap_windows.txt`](../results/night4_2026-12-20/checks/loopmap_windows.txt), for the final run in [`eval/loopmap_windows.txt`](../results/final_2026-12-29/eval/loopmap_windows.txt)):

| Method | What it sees | Frames placed | Median ATE | 1 s error | Windows over 1 m |
|---|---|---:|---:|---:|---:|
| LoopMap | one window | 100 % | 0.074 m | 0.089 m | **0 of 37** |
| COLMAP | one window | 87.5 % | 0.089 m | 0.107 m | 11 of 37 |
| Ours, both rounds, refined (fourth run) | whole clips, 20 players | 92.0 % | **0.064 m** | 0.082 m | 1 of 37 |
| **Ours, final run, round 4** (29 December) | whole clips, 10 players | 99.0 % | 0.086 m | 0.089 m | **0 of 37** |
| **Ours, final run, both rounds** (29 December) | whole clips, 20 players | 99.0 % | **0.064 m** | 0.083 m | **0 of 37** |
| LoopMap, final run (29 December) | all ten clips of the round at once | 99.6 % | 0.086 m | 0.105 m | 6 of 37 |
| DPV-SLAM, three runs | one clip | 100 % | 0.688–1.181 m | 0.724–1.002 m | 17–20 of 37 |
| ORB-SLAM3 | the round's clips in a row | 11.2 % | 0.174 m | 0.241 m | 0 of 6 |

The errors are over the frames each method places, so ours and COLMAP leave out some hard ones. LoopMap never breaks, which is why the final run used it for the solo maps.

## What this meant for the final run

These were the plans of 29 December, before the run. What they brought is in [results_final.md](results_final.md).

1. **LoopMap maps each player's whole clip.** One long piece per player means nine joins per round instead of 30 to 40, and more frame pairs for each join. These maps are cut where a player would have to jump: without a cut there is no seam at which the check could see a jump. Because cutting did not help on round 8, the run also tried cutting and refusing one at a time.
2. **All joins are adjusted together** (`merge --settle`). Until now the joins were made one after the other, so small errors added up. Every piece is cut into parts of about 20 s, each part gets its own Sim(3), and all links are used at once. This is pose graph optimization, as in [VGGT-Long](https://arxiv.org/abs/2507.16443).
3. **The joins vote** (`merge --vote`). If clearly more of the other links fit without a join, it is taken out. The idea is close to [PCM](https://par.nsf.gov/biblio/10354834) (pairwise consistency maximization) from multi-robot SLAM. It also sees wrong joins that make nobody jump.
4. **The last refinement holds every camera only loosely** (`refine --prior 0.1`). After the merge a player can still be a metre or two off. With a tight hold (0.01) the matches pull the path to the right place and the hold pulls it back, so it becomes wavy. Without any hold, frames with few matches fly away.

### Tests with made-up data

These tests were made before the final run. They showed that the programs work and which settings make sense, not how good the real maps would be. For the real clips see [results_final.md](results_final.md).

**The merge alone:** pieces cut from the true paths, bent a little, with made-up links and wrong joins. Adjusting all joins together brought the ATE from 2.64 m to 0.79 m on round 4 and from 2.79 m to 0.99 m on round 8. In five cases with several wrong joins each, the vote brought it from 23–30 m to 0.4–0.5 m four times, and from 30 m to 21 m once.

**The whole run:** made-up pictures along the true paths, 1.3 per second, with a stand-in for LoopMap whose maps bend by about 0.5 m. In brackets: the median ATE of the 20 s windows.

| Step | Round 8 | Round 4 | Both rounds in one map |
|---|---:|---:|---:|
| Joined one after the other | 1.57 m (0.035) | 1.72 m (0.037) | 2.07 m (0.035) |
| All joins together | 1.50 m (0.035) | 1.81 m (0.037) | 0.95 m (0.038) |
| **Refined, loose hold (0.1)** | **0.49 m (0.011)** | **1.35 m (0.016)** | **0.06 m (0.008)** |
| Refined, tight hold (0.01) | 1.33 m (0.160) | 1.58 m (0.090) | 0.41 m (0.031) |
| Harder matches, loose hold | 0.75 m (0.022) | 1.41 m (0.019) | 0.10 m |
| Harder matches, tight hold | 1.37 m (0.135) | 1.58 m (0.101) | 0.46 m |
| Harder matches, no hold | 2.06 m (0.031) | 1.90 m (0.018) | not run |

"Harder matches" means that 17 % of the pictures keep only 15 to 23 matches per pair, as in smoke or close to a wall, and that a tenth of all matches is wrong.

- Adjusting all joins together helped where the maps are tied in many places, as with both rounds. For a single round it changed little.
- The refinement brought the most, if the hold was loose.

The final run made the merge with and without each step, 40 times each. On the real clips, adjusting all joins together brought the most ([results_final.md](results_final.md#what-each-step-brings)).
