[Front page](../../../README.md) · [All parts](../../README.md) · [This part](../README.md) · [Wiki](../../../wiki/Home.md)

# Final run, 29 December 2026: all ten players of a round in one map

The final run answers the project's main question: can the videos of all ten players of a CS2 round be put into one common map, from the pictures alone? For our two rounds, yes.

| Map | Players | Frames placed | ATE of the map | Error of one frame: median / 99 % / largest | 20 s windows over 1 m |
|---|---:|---:|---:|---:|---:|
| **Round 8** | 10 of 10 | 99.8 % | **0.16 m** | 0.12 / 0.37 / 0.95 m | 0 of 43 |
| **Round 4** | 10 of 10 | 99.4 % | **0.25 m** | 0.16 / 0.65 / 4.02 m | 0 of 37 |
| Both rounds in one map (extra) | 20 of 20 | 99.6 % | 0.17 m | 0.11 / 0.49 / 4.02 m | 0 of 80 |

The main result is one map per round. The map of both rounds is an extra. Every map is laid on the true paths once, with one Sim(3) for all its players. The area the players cover is about 100 × 90 m.

<p>
<img src="../results/final_2026-12-29/figures/map_r07.jpg" width="49%" alt="3D map of round 8 with the paths of its ten players">
<img src="../results/final_2026-12-29/figures/map_r03.jpg" width="49%" alt="3D map of round 4 with the paths of its ten players">
</p>

*The two maps, made only from the videos: round 8 (left) and round 4 (right). The surfaces are LoopMap's depth, placed with the final camera poses. The numbers mark where each player starts. Seen from above, with the true paths: [round 8](../results/final_2026-12-29/figures/map_r07_above_truth.jpg), [round 4](../results/final_2026-12-29/figures/map_r03_above_truth.jpg).*

- **The two new things that made it work:** LoopMap gives one long, accurate map per player instead of several short pieces, and all joins are adjusted together instead of one after the other.
- **Against the earlier runs:** our best maps of one round were 0.80 m off (round 8, with 80 % of the frames) and 6.22 m off (round 4, with 94 %), and our best map of both rounds 1.86 m (90 %). All players in one COLMAP run gave 0.34 m on round 8 (72 %), but 17.98 m on round 4.
- **Against SLAM on each clip:** our error is lower than DPV-SLAM's on 19 of 20 clips, about 60 times lower in the median.
- **LoopMap can also take all ten clips of a round at once.** That is as accurate as our map on round 8 when both are compared on the same frames, but on round 4 it is 2.71 m off, because a few single frames fly up to 76 m away. See [below](#loopmap-on-all-ten-players-at-once).

`r03` is round 4 and `r07` is round 8 in file and run names (they count the rounds already played). All numbers are in [`results/final_2026-12-29/`](../results/final_2026-12-29), and [`final_checks.py`](../scripts/final_checks.py) calculates the main ones again from the camera poses.

## How the maps are made

All settings were fixed and on GitHub before the run started. The true paths are used only for the scores. The replay also gives the time when each player is alive, and each clip is cut to it. Frames seen through a scope are left out, also by the replay.

1. **One map per player.** LoopMap turns the player's whole clip (4 frames per second) into camera poses and depth. Our SIFT matches inside the clip then refine the poses (`mpov.py posed`).
2. **Cut and join** (`merge --cut --no_jump`). A map is cut where its player would have to move impossibly fast. Two maps are joined where enough SIFT matches between them agree, and a join that would make a player jump is refused.
3. **All joins together** (`merge --settle`). Every map is divided into parts of about 20 s, and all joins move all parts at once.
4. **The vote** (`merge --vote`). A join is taken out if clearly more of the others fit without it.
5. **Last refinement** (`refine --prior 0.1`). One bundle adjustment of all players together, in which every camera is held loosely.

[final_run/README.md](../final_run/README.md) has the commands.

## What each step brings

<img src="../results/final_2026-12-29/figures/steps.jpg" width="80%" alt="The maps of both rounds after each step of the method">

ATE of the map. In brackets: the 10 and 90 % values of 40 repeats of the merge, each without a random tenth of the possible joins.

| Step | Round 8 | Round 4 | Both rounds |
|---|---:|---:|---:|
| Joined without checks (`v1`) | 1.06 m (0.86–1.21) | 0.97 m (0.83–1.24) | 1.16 m (1.05–1.39) |
| + cut and no-jump check (`v2`) | 0.75 m (0.70–0.88) | 1.08 m (1.04–1.32) | 1.04 m (0.84–1.09) |
| + all joins together (`v3`) | 0.26 m (0.26–0.35) | 0.46 m (0.41–1.35) | 0.24 m (0.24–0.26) |
| + vote (`v4`) | the same | the same | the same |
| **+ last refinement** | **0.16 m** | **0.25 m** | **0.17 m** |

- **Every join was right, even without checks:** 9 of 9 in each round and 19 of 19 for both. In the final maps it is 10, 11 and 22, because the cut maps have more pieces. So the first row is not wrong anywhere, it only collects small errors from join to join.
- **Adjusting all joins together brought the most.** Of the links inside the maps, 17 of 42 fitted within 15 pixels before it and 40 after it on round 8 (round 4: 20 and 29 of 33; both rounds: 67 and 130 of 137).
- **The cut helped on round 8 and not on round 4.** Refusing joins changed nothing: with only the cut (`v5`) the maps are the same.
- **The vote took out no join,** neither in the maps nor in the repeats.
- **The last refinement** made the maps 1.4 to 1.9 times more accurate. It ran once per map and was not repeated.
- **No repeat failed:** all 40 of every variant are under 3 m. The worst ones of the full method are 0.37 m on round 8, 1.50 m on round 4 and 0.63 m for both.

## Why it works now: one long map per player

Each player alone, all 20 clips:

| Solo maps | Pieces of 10 frames or more | Frames in the largest piece | Joins made on round 8 / round 4 / both, without checks |
|---|---:|---:|---:|
| **LoopMap, whole clip** | **20** (one per clip) | **100 %** | **9 / 9 / 19** |
| COLMAP, all matches (as in the third run) | 67 | 61 % | 31 / 26 / not run |
| COLMAP, neighbours only (as in the fourth run) | 99 | 46 % | 48 / 34 / 92 |

LoopMap's 20 maps are 0.18 m off in the median, and 0.17 m after the refinement with our matches. 19 of 20 are under 1 m; the worst is DEVIL 110 in round 8 with 1.19 m.

**The errors of LoopMap's maps sit in a few seconds of smoke or flash:**

<img src="../results/final_2026-12-29/figures/gaps.jpg" width="75%" alt="The frames that are left out of the final maps or more than 1 m off">

- DEVIL 110 in round 8, 57.75–58.75 s: after a flash, the game shows an old picture over the view. LoopMap puts these frames 7.6 to 8.6 m away.
- logga- in round 4, 82.0–85.75 s: inside smoke, up to 5.2 m.
- Уругвай in round 4, 84.0–84.25 s: inside smoke, up to 4.2 m.

The speed check of step 2, which does not know the true paths, cuts exactly these three maps and no other. Afterwards every kept part is at most 0.69 m off. 21 frames are left out of the final maps for it: the 5 of DEVIL 110 and 16 of logga-. The frame of Уругвай that is 4.02 m off is the largest error of both maps.

## The same merge with COLMAP's pieces

With short pieces a merge needs many joins, some of them are wrong, and then our checks decide. Good merges (under 3 m) of 40 repeats, before the last refinement; "neighbours only" pieces, made again in this run:

| Merge | Round 8 | Both rounds | Round 4 |
|---|---:|---:|---|
| Without checks (`v1`) | 50 % | 8 % | 98 %, but 8 of 10 players, 37 % of the frames, 2.81 m |
| + cut and no-jump check (`v2`) | 85 % | 20 % | 100 %, but 6 of 10 players, 23 % of the frames, 0.13 m |
| + all joins together (`v3`) | 85 % | 32 % | as above |
| + vote (`v4`, the full method) | **98 %** | **70 %** | as above |
| Only the cut (`v5`) | 0 % | 5 % | as `v2` |
| Only the no-jump check (`v6`) | 80 % | 18 % | as `v1` |

- **Here the checks and the vote matter,** and for both rounds the vote brings the most. Even so, the maps stay far behind those with LoopMap: with the full method, round 8 is 2.17 m off after the last refinement (86 % of the frames), and the map of both rounds 1.37 m before it (90 %).
- **The cut alone is harmful.** It makes more pieces, and nothing then refuses a wrong join.
- **The pieces themselves change from run to run,** and the repeats do not show that. On 25 December the same settings without checks gave 5 % good merges on round 8, now 50 %. So these rows say which step helps, not how often a new run would succeed.
- **With all matches,** the full method gets 0.32 m on round 8 (84 % of the frames) and 24.73 m on round 4, where solo maps are folded ([results_night3.md](results_night3.md)).

## LoopMap on all ten players at once

LoopMap can also take every frame of a round in one go, 2,901 frames for round 8 and 2,607 for round 4, without any merge of ours. The error is that of the whole map:

| | Round 8 | Round 4 | GPU memory |
|---|---:|---:|---:|
| **Our merge, final maps** | **0.16 m**, 99.8 % placed | **0.25 m**, 99.4 % placed | 16.9 GiB |
| LoopMap on all ten at once | 0.40 m, 100 % placed | 2.71 m, 100 % placed | 34.1–37.9 GiB |
| *On the same frames: ours* | *0.161 m* | *0.250 m* | |
| *On the same frames: LoopMap at once* | *0.166 m* | *2.125 m* | |

- **The typical frame is as good as ours:** 0.11 and 0.18 m in the median, against 0.12 and 0.16 m.
- **Its weak point is single frames:** 5 in round 8 and 29 in round 4 are more than 2 m off, up to 9.3 and 76 m, in smoke, after a flash or right in front of a wall. Without the 13 worst of the frames that both maps place, it would even be a little better than ours on round 4 (0.175 against 0.226 m).
- **So our merge does not make the poses finer. It makes the map safe:** it finds the bad moments with the speed check, ties the players together with matches that can be checked, and needs less than half of the GPU memory.

**LoopMap on windows of 20 s,** joined by our merge: 1.50 m on round 8 and 0.93 m on round 4 with the full method, 3.75 and 1.27 m without checks. Whole clips are clearly better.

## Every player, against DPV-SLAM and the fourth run

<img src="../results/final_2026-12-29/figures/players.jpg" width="75%" alt="The error of every player in the final maps and with DPV-SLAM">

ATE as % of the player's path, in brackets the share of the clip's frames if it is not 100 %. For DPV-SLAM, the median of its three runs and their range. Our maps have one alignment for all players, DPV-SLAM one per clip, which makes its task easier.

| Round | Player | Path | Final map of the round | in % of the path | Final map of both rounds (%) | Fourth run, both rounds (%) | DPV-SLAM (%) |
|---|---|---:|---:|---:|---:|---:|---:|
| 8 | logga- | 395 m | 0.13 m | 0.03 | 0.04 | 0.34 (85) | 4.66 (4.38–5.22) |
| 8 | berty | 372 m | 0.14 m | 0.04 | 0.04 | 1.11 (99) | 4.84 (4.51–5.78) |
| 8 | Уругвай | 370 m | 0.15 m | 0.04 | 0.05 | 0.15 (84) | 4.81 (3.98–4.88) |
| 8 | DEVIL 110 | 365 m | 0.25 m | 0.07 (99) | 0.06 (99) | 0.70 (90) | 7.14 (6.55–7.18) |
| 8 | Uvuvwevwe | 350 m | 0.17 m | 0.05 | 0.04 | 0.19 (94) | 6.68 (6.63–7.39) |
| 8 | {ESC}? | 189 m | 0.15 m | 0.08 | 0.06 | 0.11 (76) | 6.99 (6.95–7.07) |
| 8 | ESCO | 149 m | 0.11 m | 0.07 | 0.05 | 0.75 (100) | 2.39 (2.02–2.59) |
| 8 | f0rz1k | 144 m | 0.14 m | 0.10 | 0.09 | 0.41 (100) | 3.60 (3.29–5.65) |
| 8 | ALL GANJA MAN | 84 m | 0.13 m | 0.15 | 0.11 | 0.18 (83) | 4.44 (3.85–4.55) |
| 8 | Vovchik | 72 m | 0.15 m | 0.21 | 0.23 | 0.56 (27) | 4.26 (3.33–4.73) |
| 4 | logga- | 390 m | 0.28 m | 0.07 (96) | 0.05 (96) | 1.13 (90) | 4.97 (4.87–5.07) |
| 4 | DEVIL 110 | 299 m | 0.23 m | 0.08 | 0.06 | 0.17 (92) | 4.36 (3.81–4.40) |
| 4 | Уругвай | 257 m | 0.41 m | 0.16 | 0.12 | 0.23 (95) | 7.21 (6.53–7.31) |
| 4 | Vovchik | 221 m | 0.25 m | 0.11 | 0.07 | 0.12 (100) | 1.01 (0.99–1.12) |
| 4 | berty | 221 m | 0.16 m | 0.07 | 0.05 | 0.19 (97) | 5.83 (5.79–6.27) |
| 4 | Uvuvwevwe | 212 m | 0.17 m | 0.08 | 0.06 | 0.12 (71) | 6.16 (5.76–6.23) |
| 4 | ESCO | 209 m | 0.14 m | 0.07 | 0.07 | 0.34 (98) | 4.17 (3.83–4.29) |
| 4 | {ESC}? | 130 m | 0.20 m | 0.15 | 0.09 | 0.16 (97) | 4.31 (4.22–4.42) |
| 4 | ALL GANJA MAN | 125 m | 0.19 m | 0.15 | 0.13 | 0.57 (88) | 4.49 (1.66–4.92) |
| 4 | f0rz1k | 62 m | 0.29 m | 0.47 | 0.45 | 0.84 (100) | 0.17 (0.14–0.17) |
| | **Median of all 20** | | **0.16 m** | **0.08** | **0.06** | 0.29 | 4.40–4.70 |

The exception is f0rz1k in round 4, a clip of 11 s that DPV-SLAM tracks well (0.10 m, ours 0.29 m).

**On the 37 windows of the LoopMap part** (at most 20 s each, round 4; the other methods are in [results_joins.md](results_joins.md#slam-against-global-methods-on-the-same-windows)): the final map of round 4 places 99.0 % of the frames, with 0.086 m in the median and no window over 1 m. The final map of both rounds has 0.064 m, LoopMap on each window alone 0.074 m, and LoopMap on the whole round at once 0.086 m with 6 windows over 1 m.

## All runs in order

| Run | Solo maps | Round 8 | Round 4 | Both rounds |
|---|---|---:|---:|---:|
| [Third run](results_night3.md), 15–16 December | COLMAP, all matches | 0.80 m (80 %) | 6.57 m (84 %) | not run |
| [Fourth run](results_night4.md), 20 December | COLMAP, neighbours only | 22.53 m (78 %) | 19.04 m (36 %, 8 players) | 1.86 m (90 %) |
| [No-jump check](results_joins.md), 25 December, median of 40 repeats | the same, made again | 1.4 m (73 %) | 0.2 m (29 %, 5 players) | 24.6 m |
| **Final run, 29 December** | **LoopMap, whole clips** | **0.16 m (99.8 %)** | **0.25 m (99.4 %)** | **0.17 m (99.6 %)** |

In brackets: the share of the frames, and the players if not all are in the map.

## Time and memory

On a rented computer with an NVIDIA RTX A6000 (48 GB), 8 processor cores and 50 GB of memory:

| Step | Time |
|---|---:|
| SIFT on 5,508 frames and 116,503 frame pairs | 26 min |
| LoopMap on the 20 clips, one after the other (at most 16.9 GiB of GPU memory) | 31 min |
| Both maps of single rounds ready | 77 min after the start |
| Map of both rounds ready | 2 h 39 min after the start |
| Everything, with all comparisons and repeats | 6 h 51 min |

**One step had to be repaired.** LoopMap on all ten players at once was stopped twice because the computer's 50 GB of memory were full. The normal version also calculates the depth of every picture, which this comparison does not need. The step then ran in a version that calculates only the cameras, in 142 minutes for both rounds. The final maps do not depend on it.

- **Are the cameras the same?** They should be: LoopMap calculates the cameras without using the depth, and on a test with 16 pictures both versions gave the same numbers (`max abs diff 0.0`). A whole round could not be tested, because the normal version does not fit into the memory.
- **Do the pictures that fly away come from this change?** For most of them we know that they do not. Of the pictures that are more than 2 m off, all 5 of round 8 and 20 of the 29 of round 4 are also more than 1 m off in the normal version on that player alone. The other 9 we could not check.
- **The code** is in [`final_run/recovery/`](../final_run/recovery), and [`setup_camera.sh`](../final_run/setup_camera.sh) sets up the run with it ([how](../final_run/README.md#steps)).

## How sure are we?

- **One match, one map, two rounds.** We do not know how the method does on other maps, and it was developed on videos of the same two rounds.
- **The repeats change only the joins.** LoopMap, the SIFT matches and the last refinement ran once.
- **LoopMap's training data are not named** in [its paper](https://arxiv.org/abs/2612.10865), so it may have seen pictures of this map.
- **The start and the end of each clip** (after the freeze time, until the player's death) and the frames seen through a scope come from the replay.
- **21 of 5,508 frames are left out,** the hardest ones.
- **The 1 cm between two of our files:** the per-map files `eval/*.txt` compare each frame with the nearest of the 64 true positions per second, `RESULTS.txt` and `final_checks.py` with the position in between. So round 8 is 0.17 m in one and 0.16 m in the others.

## Checked again

`final_checks.py` shares no code with the programs that made and scored the maps. In the folder `experiments/cs2_slam`:

```bash
P=results/final_2026-12-29/poses
python scripts/final_checks.py maps final_run/ground_truth.tar.gz $P/*.csv
python scripts/final_checks.py same final_run/ground_truth.tar.gz $P/refined_r07.csv $P/loopround_r07.csv
python scripts/final_checks.py same final_run/ground_truth.tar.gz $P/refined_r03.csv $P/loopround_r03.csv
python scripts/final_checks.py players final_run/ground_truth.tar.gz $P/refined_r07.csv $P/refined_r03.csv --other 'results/night3_2026-12-16/eval/dpvslam_{clip}.txt' 'results/night4_2026-12-20/eval/dpvslam_{clip}_r2.txt' 'results/night4_2026-12-20/eval/dpvslam_{clip}_r3.txt'
```
