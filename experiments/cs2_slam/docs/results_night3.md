[Front page](../../../README.md) · [All parts](../../README.md) · [This part](../README.md) · [Wiki](../../../wiki/Home.md)

# Third overnight run, 15–16 December 2026: every player of a round in one map

The third run mapped all 20 clips of December offline: rounds 4 and 8 of match m01, ten players each (their file and run names contain `r03` and `r07`, which count the rounds already played). Our method maps each player alone, then merges the solo maps where two pairs of pieces agree on the join. With SIFT features it puts all ten players of round 8 in one map with an ATE of 0.80 m. Over the 20 clips its median error per player is 0.64 % of the path, against 4.70 % for DPV-SLAM run on each clip alone. Every join between two accurate pieces was right; all the wrong joins involve a solo piece that was already distorted. Putting all players of a round in one SfM fails: the global SfM is 33 m off, with the cameras turned by 130–175°.

Two results are still missing: ORB-SLAM3, because of a scoring bug (now fixed, see [What went wrong](#what-went-wrong)), and our SIFT merge of both rounds, which the night did not include. Both follow after runbook L5, about 20 minutes on the laptop.

**Update, 21 December:** the fourth run did both and tested the fixes below ([results_night4.md](results_night4.md)). ORB-SLAM3 keeps 2–4 % of the frames in its biggest map. Our SIFT merge of both rounds is 11.98 m off with these solo maps; with sequential solo maps and one refinement, it holds all 20 players at 1.86 m. It also found that a join between two accurate pieces can be wrong: 6 of 257 over its 12 merges, two of them turned by 180°.

**The clips and the jobs** (runbook [Part L](runbook.md#part-l-in-wsl-the-third-overnight-run-players-maps-merged-into-one-offline); the clips are described in [dataset_multi_pov.md](dataset_multi_pov.md)). Frames at 4 fps run from the end of the freeze time to 0.1 s before each player's death, 5,508 in all, without frames seen through a scope. DINOv2 picks which frames of other players to match. Every mapping method was run with ALIKED features and LightGlue; ours also with COLMAP's SIFT.
- **Ours:** each player mapped alone (incremental SfM), then the pieces merged, per round and for both rounds.
- **Naive merge:** the same pieces, joined on any pair of pieces with at least 3 frame pairs from 2 moments.
- **All in one SfM:** all ten players of a round in one reconstruction: incremental, incremental with a stricter match filter, and global (GLOMAP).
- **Online baselines:** DPV-SLAM on each clip at 15 fps, and ORB-SLAM3 on each round's ten clips played one after the other, 3 runs per round.

**How to read the numbers.**
- **One alignment per map.** ATE is measured after one Sim(3) alignment per map. In a merged map every player is scored with the same alignment, so the score also counts how well the players are placed relative to each other. DPV-SLAM's and the solo maps hold one player each, so each is aligned alone.
- **Units.** Per player, ATE is given as % of that player's true path; for a whole map, in metres (1 game unit = 2.54 cm).
- **Placed.** The share of the clip's 4 fps frames that a method gives a pose. Each method is scored only on the frames it places. For a merge, a clip is scored in the map of at least two players that holds most of its frames.
- **Clean.** The share of frames with no flash, smoke, fire or hit. A clip is easy at 60 % clean or more, medium from 30 %, hard below 30 %.

The jobs are in [`overnight/run_night3.sh`](../overnight/run_night3.sh), and every number below is in [`results/night3_2026-12-16/`](../results/night3_2026-12-16).

## One map per round

| Map | Features | Players in the main map | Frames placed | ATE of the map | Median player ATE (% of path) | Maps in the result |
|---|---|---|---:|---:|---:|---:|
| **Ours, round 8** | SIFT | 10 of 10 | 80 % | **0.80 m** | **0.23** | 10 |
| **Ours, round 4** | SIFT | 10 of 10 | 84 % | 6.57 m | 1.30 | 4 |
| Ours, round 8 | ALIKED | 10 of 10 | 100 % | 17.53 m | 5.40 | 1 |
| Ours, round 4 | ALIKED | 10 of 10 | 99 % | 14.12 m | 3.35 | 2 |
| Ours, both rounds | ALIKED | 20 of 20 | 99 % | 19.60 m | 5.89 | 2 |
| Naive merge, round 8 | ALIKED | 10 of 10 | 100 % | 17.53 m | 5.40 | 1 |
| Naive merge, round 4 | ALIKED | 10 of 10 | 99 % | 14.11 m | 3.35 | 1 |
| All in one global SfM, round 8 | ALIKED | 10 of 10 | 100 % | 32.85 m | 11.12 | 1 |
| All in one global SfM, round 4 | ALIKED | 10 of 10 | 99 % | 32.68 m | 15.30 | 1 |
| All in one SfM, strict filter, round 4 | ALIKED | 10 of 10 | 69 % | 24.35 m | 11.19 | 1 |

Not in the table: incremental SfM with all players (both rounds) and the strict filter on round 8 timed out after 170 min. ORB-SLAM3 and our SIFT merge of both rounds come after L5.

<p>
<img src="../results/night3_2026-12-16/eval/merge_sift_r07_paths.png" width="49%" alt="Ours with SIFT, round 8">
<img src="../results/night3_2026-12-16/eval/merge_sift_r03_paths.png" width="49%" alt="Ours with SIFT, round 4">
</p>
<p>
<img src="../results/night3_2026-12-16/eval/merge_aliked_r07_paths.png" width="49%" alt="Ours with ALIKED, round 8">
<img src="../results/night3_2026-12-16/eval/glob_aliked_r07_paths.png" width="49%" alt="All in one global SfM, round 8">
</p>

*True paths (lines) and the cameras of the main map (dots), after the map's alignment, in game units. Top: ours with SIFT on rounds 8 and 4. Bottom: ours with ALIKED on round 8, and all players in one global SfM on round 8.*

- **Ours with SIFT on round 8 is right across the whole map.** Every player is within 0.06–0.82 % of their path. The main map leaves out 20 % of the frames: 9 pieces joined nothing, the biggest being 150 frames of Uvuvwevwe and 94 of Vovchik.
- **Ours with SIFT on round 4 is 6.57 m off, because of distorted solo pieces.** ESCO's map is wrong in itself (7.76 % of the path in the merged map, and 496 units when aligned alone), and so is a piece of logga-. Seven players' paths have the right shape (4–13 units when each is aligned alone), but they sit 54–76 units (1.4–1.9 m) off in the map's one alignment. The misplaced pieces probably pull that alignment. Уругвай's biggest piece (235 frames, accurate) joined nothing, which leaves 33 % of that clip in the map.
- **With ALIKED the layout is right, but the players are metres off:** 14–20 m per map, with the players' cameras turned by 8–14° on round 8.
- **All in one SfM fails.** The global SfM places every frame but turns the cameras by 130–175°; on round 8 they collapse into a blob. The incremental SfM did not finish in 170 min. With the strict filter, round 8 timed out too, and round 4 stopped at its 150 min mapping limit with 69 % of the frames, turned by about 179°.
- **The naive merge equals ours with ALIKED:** the same map on round 8, and 14.11 against 14.12 m on round 4. With ALIKED, all 8 wrong joins of the two rounds had strong support on their own (43 to 1,051 frame pairs), so asking for a second pair of pieces that agrees stopped none of them.

## Per player: the main table

Median ATE (% of path), and in brackets the mean share of the clip's frames placed (%), by level:

| Method | Easy (15 clips) | Medium (3) | Hard (2) | All 20 |
|---|---:|---:|---:|---:|
| **Ours (SIFT)** | 0.40 (89) | 0.69 (53) | 1.30 (84) | 0.64 (83) |
| Ours with ALIKED | 3.93 (100) | 5.99 (99) | 2.46 (99) | 4.16 (99) |
| Naive merge, ALIKED | 3.92 (100) | 5.99 (99) | 2.45 (99) | 4.06 (100) |
| All in one global SfM | 12.61 (100) | 10.34 (99) | 14.96 (100) | 12.25 (100) |
| DPV-SLAM, each clip alone | 4.84 (100) | 4.26 (100) | 5.04 (100) | 4.70 (100) |
| ORB-SLAM3 | after L5 | | | |
| *Solo SIFT, biggest piece* | *0.08 (65)* | *0.08 (76)* | *0.14 (54)* | *0.09 (66)* |
| *Solo ALIKED, biggest piece* | *1.24 (97)* | *3.07 (88)* | *0.10 (99)* | *1.19 (96)* |

The two solo rows are not maps of the round. Each is one player's biggest piece, aligned alone, and shows how good the pieces are before the merge.

Every clip, easiest first; each cell is ATE (% of path) and, in brackets, the share of the clip's frames placed (%):

| Clip | Level | Clean | Ours (SIFT) | Ours with ALIKED | Naive merge, ALIKED | Solo SIFT, biggest piece | Solo ALIKED, biggest piece | All in one global SfM | DPV-SLAM |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `r07_T_f0rz1k` | easy | 99 % | 0.22 (100) | 5.49 (100) | 5.49 (100) | 0.08 (90) | 0.32 (100) | 22.94 (100) | 3.29 (100) |
| `r07_T_urugvay` | easy | 99 % | 0.11 (85) | 1.41 (100) | 1.41 (100) | 0.03 (50) | 0.88 (100) | 8.74 (100) | 4.88 (100) |
| `r03_CT_esco` | easy | 99 % | 7.76 (100) | 3.93 (100) | 3.92 (100) | 4.30 (49) | 2.72 (100) | 20.27 (100) | 3.83 (100) |
| `r03_T_f0rz1k` | easy | 91 % | 2.27 (100) | 7.59 (100) | 7.50 (100) | 0.17 (100) | 0.23 (100) | 70.09 (100) | 0.17 (100) |
| `r07_CT_uvuvwevwe` | easy | 85 % | 0.06 (51) | 11.02 (100) | 11.02 (100) | 0.02 (47) | 8.04 (100) | 11.89 (100) | 6.63 (100) |
| `r07_CT_allganja` | easy | 82 % | 0.39 (83) | 7.14 (100) | 7.14 (100) | 0.10 (70) | 1.14 (100) | 28.05 (100) | 4.55 (100) |
| `r07_T_berty` | easy | 77 % | 0.27 (96) | 1.93 (100) | 1.93 (100) | 0.32 (70) | 1.35 (100) | 7.03 (100) | 4.84 (100) |
| `r07_T_logga` | easy | 77 % | 0.24 (77) | 2.28 (100) | 2.28 (100) | 0.10 (28) | 1.31 (100) | 8.90 (100) | 5.22 (100) |
| `r07_CT_escq` | easy | 76 % | 0.12 (89) | 5.31 (100) | 5.31 (100) | 0.05 (89) | 3.35 (100) | 13.79 (100) | 6.99 (100) |
| `r03_CT_vovchik` | easy | 76 % | 0.82 (100) | 1.69 (100) | 1.68 (100) | 0.05 (76) | 0.08 (100) | 19.43 (100) | 1.01 (100) |
| `r03_T_devil110` | easy | 70 % | 0.65 (94) | 4.39 (98) | 4.21 (100) | 0.04 (51) | 3.86 (98) | 10.69 (100) | 4.40 (100) |
| `r03_T_logga` | easy | 67 % | 1.82 (80) | 7.87 (96) | 7.87 (96) | 0.05 (53) | 6.52 (96) | 9.12 (96) | 5.07 (100) |
| `r03_CT_allganja` | easy | 66 % | 1.81 (88) | 2.77 (100) | 2.77 (100) | 0.15 (69) | 0.16 (69) | 17.98 (100) | 4.49 (100) |
| `r03_T_berty` | easy | 66 % | 0.62 (98) | 1.92 (100) | 1.91 (100) | 0.04 (78) | 0.06 (100) | 12.61 (100) | 5.83 (100) |
| `r07_T_devil110` | easy | 61 % | 0.40 (90) | 3.30 (100) | 3.30 (100) | 0.71 (61) | 1.24 (88) | 9.84 (100) | 6.55 (100) |
| `r07_CT_esco` | medium | 49 % | 0.08 (99) | 5.52 (100) | 5.52 (100) | 0.04 (99) | 3.07 (100) | 10.34 (100) | 2.59 (100) |
| `r03_T_urugvay` | medium | 48 % | 0.69 (33) | 5.99 (98) | 5.99 (98) | 0.08 (64) | 0.46 (65) | 8.25 (98) | 7.21 (100) |
| `r07_CT_vovchik` | medium | 32 % | 0.82 (27) | 32.25 (100) | 32.25 (100) | 0.18 (66) | 11.65 (100) | 43.11 (100) | 4.26 (100) |
| `r03_CT_uvuvwevwe` | hard | 30 % | 0.91 (90) | 2.15 (99) | 2.15 (99) | 0.18 (30) | 0.09 (99) | 9.07 (100) | 5.76 (100) |
| `r03_CT_escq` | hard | 30 % | 1.69 (78) | 2.78 (99) | 2.76 (99) | 0.10 (78) | 0.11 (99) | 20.86 (100) | 4.31 (100) |

- **Ours beats DPV-SLAM on 18 of 20 clips,** although each DPV-SLAM run is aligned alone and ours shares one alignment with nine other players. The two exceptions are both in round 4. On `r03_CT_esco` (7.76 against 3.83 %) the solo SIFT map itself is distorted. On `r03_T_f0rz1k` (2.27 against 0.17 %), its own path is right (4 units aligned alone), but the 11 s clip sits 1.4 m off in round 4's alignment.
- **Coverage is the price.** Ours places 83 % of the frames on average, DPV-SLAM all of them. Ours places less than 60 % on three clips, where SIFT pieces stayed unjoined: `r07_CT_vovchik` (27 %), `r03_T_urugvay` (33 %) and `r07_CT_uvuvwevwe` (51 %).
- **Only 5 clips are medium or hard,** so the medians in those columns rest on 2 or 3 clips each.
- **The clean shares count the 4 fps frames.** [dataset_multi_pov.md](dataset_multi_pov.md) counts all 60 fps frames and finds `r03_CT_uvuvwevwe` 30.1 % clean, which is medium there; here it is 29.7 % and hard.

## Why: the joins and the solo pieces

**A join is right when both its pieces are right.** Each merge checks every candidate join against the ground truth, for the report only (the merge never sees it): `*_edges.csv` in the results. We count a join as wrong if it turns one piece against the other by more than 10°, or shifts it by more than half the piece's size, with each piece aligned alone. A piece counts as accurate if its own ATE, aligned alone, is under 40 units (1 m).

| Merge | Joins of two accurate pieces that are wrong | Joins with a distorted piece that are wrong |
|---|---:|---:|
| Ours, SIFT, round 4 | 0 of 20 | 6 of 6 |
| Ours, SIFT, round 8 | 0 of 21 | 1 of 6 |
| Ours, ALIKED, round 4 | 0 of 5 | 5 of 6 |
| Ours, ALIKED, round 8 | none made | 3 of 10 |
| Ours, ALIKED, both rounds | 0 of 6 | 7 of 16 |
| **All five merges** | **0 of 52** | **22 of 44** |

- **The join rule works; the errors come in with the pieces.** In round 4 with SIFT, the 6 wrong joins involve three distorted pieces: ESCO 26–94 s (280 units, 7.1 m, aligned alone), logga- 86–111 s (137 units, 3.5 m) and ALL GANJA MAN 19–24 s (86 units, 2.2 m).

**SIFT gives small accurate pieces; ALIKED gives big distorted ones.**
- **SIFT:** 1 to 7 pieces per clip, the biggest holding 28–100 % of the clip's frames. 17 of the 20 biggest pieces are within 0.13 m. The exceptions are DEVIL 110 (1.4 m) and berty (1.0 m) in round 8, and ESCO in round 4 (7.1 m).
- **ALIKED:** 1 or 2 pieces per clip, the biggest holding 65–100 % of the frames. But only 9 of the 20 biggest pieces are within 1 m; 11 are 3.3–28 m off. 7 are off by more than 2.5 % of the path: ESCO, DEVIL 110 and logga- in round 4; ESCO, {ESC}?, Uvuvwevwe and Vovchik in round 8.
- So a SIFT merge starts from accurate pieces and has more joins to make; an ALIKED merge has fewer joins, but builds on distorted pieces.

**ALIKED matches across wide baselines; SIFT does not.** Each feature type was tested on the same 69,706 pairs of frames from two different players. The table gives the share of pairs with at least 30 verified matches, by the true distance between the cameras and the angle between their viewing directions:

| Distance | Angle | ALIKED + LightGlue | SIFT |
|---|---|---:|---:|
| under 3.8 m | under 30° | 100 % | 99 % |
| under 3.8 m | over 90° | 60 % | 17 % |
| 3.8–7.6 m | 60–90° | 89 % | 24 % |
| 15–25 m | under 30° | 68 % | 13 % |
| over 25 m | any | 16–32 % | 0.5–1.7 % |

ALIKED matches views that SIFT cannot, which should help join players. But beyond 25 m it still matches 16–32 % of the pairs, against about 1 % for SIFT. Some of these are long views of the same place, but probably many are look-alike places: CS2 reuses buildings and textures. Our guess was that such matches are what distort the ALIKED pieces; the next section supports it.

## A closer look, 17 December: folded pieces, the same frames, the frames left out

We checked night 3's maps again against the ground truth, without running anything new, with [`map_checks.py`](../scripts/map_checks.py) (`folds` and `same_frames`).

**Most distorted solo pieces are folded.** In 11 of the 14 distorted pieces (9 of 11 with ALIKED, 2 of 3 with SIFT), the piece puts two of its frames within 3 m (120 units) of each other although they were truly more than 10 m (400 units) apart. Fitted on 3 s windows, the folded pieces shrink locally to 5–40 % of the true scale and turn by up to 180°. The 17 accurate SIFT pieces keep a scale of 0.95–1.05 throughout. In 10 of these 11 pieces, 79–100 % of such pairs are more than 5 s apart. That is the gap of the far pairs of one player's frames that retrieval proposes for loop closure, which night 3 kept with at least 80 verified matches. So a match between two look-alike places that the player passed at different times probably folded the map there. ALIKED with LightGlue lets such matches through far more often than SIFT. The worst pair of each folded piece:

| Features | Piece | Folded pairs | Worst pair: times, placed apart, truly apart |
|---|---|---:|---|
| ALIKED | round 8, Uvuvwevwe | 781 | 18.0 and 89.5 s: 2.9 m, 72.0 m |
| SIFT | round 4, ESCO | 564 | 26.0 and 64.0 s: 2.4 m, 28.3 m |
| ALIKED | round 4, ESCO | 353 | 27.8 and 66.5 s: 2.5 m, 16.6 m |
| ALIKED | round 8, logga- | 209 | 37.0 and 48.2 s: 2.3 m, 47.6 m |
| ALIKED | round 4, DEVIL 110 | 162 | 90.2 and 110.0 s: 2.8 m, 42.7 m |
| ALIKED | round 8, DEVIL 110 | 97 | 9.2 and 48.5 s: 2.7 m, 33.3 m |
| ALIKED | round 4, logga- | 96 | 25.0 and 92.8 s: 2.5 m, 71.3 m |
| ALIKED | round 8, {ESC}? | 17 | 3.8 and 35.0 s: 2.9 m, 32.7 m |
| ALIKED | round 8, berty | 14 | 3.2 and 100.5 s: 3.0 m, 32.7 m |
| ALIKED | round 8, Уругвай | 13 | 10.5 and 61.2 s: 2.5 m, 62.3 m |
| SIFT | round 8, DEVIL 110 | 11 | 55.8 and 58.5 s: 2.9 m, 12.0 m |

SIFT's round-8 DEVIL 110 piece is the exception: its pairs are only 2–4 s apart, where the piece's scale collapses to 0.09, which looks like a squeeze, not a loop. The three distorted pieces without such pairs bend without folding: ALIKED's ESCO and Vovchik in round 8 (local scale down to 0.38 and 0.2), and SIFT's berty in round 8 (scale drifting between 0.82 and 1.31). The fourth overnight run tests the fix: solo maps from frame pairs at most 2.1 s apart (runbook Part M).

**On the same frames, ours is about 10 times more accurate than DPV-SLAM.** The main table scores each method on the frames it places, and ours places 83 % of them. On exactly the frames our SIFT merge places, with DPV-SLAM aligned alone on those frames and ours with its map's one alignment, ours has the lower error on 16 of 20 clips, with a median 10.3 times lower. The four exceptions are ESCO (a folded piece), {ESC}? and f0rz1k in round 4, and Vovchik in round 8.

**Where the frames we do not place are.** Of the 5,508 frames, 4.7 % are in no solo piece at all, 13.3 % are in solo pieces the merge left out, and 82.1 % are in the main maps. The pieces left out include an accurate 235-frame piece of Уругвай in round 4, and 179 frames of Uvuvwevwe, 94 of Vovchik and 81 of logga- in round 8. A looser join rule could add them; the fourth overnight run measures what that costs in wrong joins.

**Strong support alone does not make a join right.** Even between two accurate pieces, a wrong join can have strong support. In round 8, DEVIL 110 at 84–97 s and f0rz1k at 2–51 s share 113 frame pairs from 29 moments, yet that join would turn one against the other by 179°. ESCO and f0rz1k share 54 frame pairs, wrong by 180°. Our merge did not make these joins only because both pieces were already in one map through better-supported joins.

## Speed

On the laptop (RTX 4060 Laptop GPU), for all 20 clips (5,508 frames, 23 minutes of play):

| Step | Time |
|---|---|
| Frames, DINOv2 retrieval, frame pairs | 2 min |
| ALIKED features and LightGlue matches (116,521 pairs) | 48 min |
| SIFT features and matches | 15 min |
| Solo maps, ALIKED | 54 min (0–9 min per clip) |
| Solo maps, SIFT | 27 min (0–3 min per clip) |
| Our merge | 1–2 min per round; both rounds (ALIKED) 7 min |
| All in one SfM, global | 9 min per round |
| All in one SfM, incremental | stopped after 170 min per round |
| DPV-SLAM, 15 fps | 0–3 min per clip |
| ORB-SLAM3, 15 fps | 11–13 min per round |

Ours with SIFT takes about 45 minutes for both rounds, twice the length of the play.

## What went wrong

- **55 jobs were skipped on 15 December.** At 12:52 D: had less than 6 GB free, so the runner skipped every job left (`skipped-disk` in `status.tsv`) instead of failing. Started again on 16 December at 04:14, it ran those jobs and finished at 17:47 with 18 GB free. We do not know what filled D: in between.
- **Incremental SfM with all players timed out:** on both rounds, and on round 8 with the strict filter, after 170 min in COLMAP's global bundle adjustment. Round 4 with the strict filter stopped at its 150 min mapping limit, with 69 % of the frames placed.
- **ORB-SLAM3 was not scored.** It ran 6 times (3 per round) and started 63–84 maps per run: a new one each time it loses track, which includes the 9 jumps from one player's view to the next. But every run scored "no model with ground truth". Our ORB-SLAM3 patch saves the biggest map with `SaveKeyFrameTrajectoryEuRoC`, which writes its times in nanoseconds, and the scoring read them as seconds. [`overnight/lib3.sh`](../overnight/lib3.sh) now passes `--divisor 1e9`. The runs are fine and need only scoring again (L5). The setup test missed this: it passed once ORB-SLAM3 had started a map, and now it requires a scored map.

## Next

- The fourth overnight run (runbook Part M) scores ORB-SLAM3 again and merges both rounds with SIFT (what L5 would do). It also tests the fixes above: solo maps without far pairs, one bundle adjustment of each merged map, the join rule from strict to naive, and fairer baselines (SIFT for the joint SfM, DPV-SLAM three times per clip). It ran on 20 December: see [results_night4.md](results_night4.md).
- Write the report.
