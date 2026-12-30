[Front page](../../../README.md) · [All parts](../../README.md) · [This part](../README.md) · [Wiki](../../../wiki/Home.md)

# Fourth overnight run, 20 December 2026: fixes for the merge, and both rounds in one map

The fourth run tested fixes for what night 3 found ([results_night3.md](results_night3.md)). It used night 3's frames, match databases and solo maps, so no features were computed again. The clips are the same 20: rounds 4 and 8 of match m01, ten players each (`r03` and `r07` in file and run names). The final run of 29 December has better maps: [results_final.md](results_final.md).

**The best map of this run holds both rounds.** It uses new sequential solo maps, each player mapped from frame pairs at most 2.1 s apart, and one bundle adjustment. All 20 players of both rounds are in one map with an ATE of 1.86 m, and 90 % of the frames are placed. Its median error per player is 0.29 % of the path, against 4.40–4.70 % for DPV-SLAM's three runs. It is lower than DPV-SLAM's median run on 19 of 20 clips.

**The same pieces merged one round at a time fail:** 22.5 m on round 8 and 19.0 m on round 4. In each round, one join turned a player by 180° between two places that look alike. Both of its pieces were accurate, and the join was accepted on strong support alone. Over all 12 merges, joins between two accurate pieces were wrong 6 times in 257. Those confirmed by a second pair of pieces turned a piece by 6.4° at most.

**Night 3's merges stay the best per round:** 0.80 m on round 8, and 6.22 m on round 4 with a looser join rule. One incremental SfM of all players of a round, with SIFT and a strict filter, gives the most accurate map of round 8 (0.34 m) but fails on round 4 (17.98 m). Refinement helps little. ORB-SLAM3, now scored, keeps only 2–4 % of the frames in its biggest map.

**The jobs** (runbook [Part M](runbook.md#part-m-in-wsl-the-fourth-overnight-run-why-some-players-maps-fold-and-fixes)): 128 jobs from 05:06 on 20 December to 00:11 on 21 December. 126 finished; one hit its time limit and one failed (see [What went wrong](#what-went-wrong)).
- **Sequential solo maps** (`solo_seq_sift_*`, `solo_seq_aliked_*`): each player mapped again from frame pairs at most 2.1 s apart. No loop pair between look-alike places can then fold the map; revisits are left to the merge.
- **Merges of four sets of solo maps:** night 3's SIFT and ALIKED maps, and the sequential SIFT and ALIKED maps. Each set is merged per round and for both rounds: `merge_<set>_<round>`, with set `sift`, `aliked`, `seqsift` or `seqaliked`, and round `r03`, `r07` or `all`.
- **Refinement** (`ba_*`): every verified match is triangulated with the merged poses, then one bundle adjustment moves all players together, with the camera fixed and a robust loss. Once more on night 3's maps without the loop pairs (`ba_sift_noloop_*`).
- **The join rule, from strict to naive:**
  - a second agreeing pair of pieces always needed (`wit_*`);
  - one pair alone with 10 frame pairs from 3 moments (`loose_*`);
  - one pair alone with 3 frame pairs from 2 moments (`naive_*`).

  Ours needs 20 frame pairs from 4 moments.
- **Fairer baselines:**
  - all players of a round in one SfM with SIFT, both global (`glob_sift_*`) and incremental with night 3's strict filter (`strict_sift_*`);
  - ORB-SLAM3 scored again;
  - DPV-SLAM twice more per clip (`_r2`, `_r3`).
- **Two players alone** (`check4`): berty and DEVIL 110 of round 4, for a teammate's comparison with OpenMVG.

The numbers are read as in night 3 ([How to read the numbers](results_night3.md)): one Sim(3) alignment per map; ATE in % of the path per player and in metres per map; and the share of the frames placed. Every number below is in [`results/night4_2026-12-20/`](../results/night4_2026-12-20). The checks were run with [`map_checks.py`](../scripts/map_checks.py).

## The maps

| Map | Features and solo maps | Players in the main map | Frames placed | ATE of the map | Median player ATE (% of path) | Maps in the result |
|---|---|---|---:|---:|---:|---:|
| **Ours, both rounds, refined** | SIFT, sequential | 20 of 20 | 90 % | **1.86 m** | **0.29** | 2 |
| Ours, both rounds | SIFT, sequential | 20 of 20 | 90 % | 2.08 m | 0.41 | 7 |
| Ours, both rounds | SIFT, night 3's | 20 of 20 | 92 % | 11.98 m | 2.68 | 6 |
| Ours, round 8 (night 3) | SIFT, night 3's | 10 of 10 | 80 % | 0.80 m | 0.23 | 10 |
| Ours, round 4 (night 3) | SIFT, night 3's | 10 of 10 | 84 % | 6.57 m | 1.30 | 4 |
| Ours with the looser rule, round 4 | SIFT, night 3's | 10 of 10 | 94 % | 6.22 m | 1.00 | 2 |
| Ours, round 8 | SIFT, sequential | 10 of 10 | 78 % | 22.53 m | 7.20 | 12 |
| Ours, round 4 | SIFT, sequential | 8 of 10 | 36 % | 19.04 m | 21.98 | 8 |
| Ours, per round and both rounds | ALIKED, both kinds | all | 96–100 % | 14.12–30.16 m | 3.35–10.70 | 1–3 |
| All in one SfM, strict filter, round 8 | SIFT | 10 of 10 | 72 % | **0.34 m** | 0.05 | 1 |
| All in one SfM, strict filter, round 4 | SIFT | 9 of 10 | 68 % | 17.98 m | 6.83 | 6 |
| All in one global SfM, round 8 | SIFT | 10 of 10 | 100 % | 20.26 m | 4.52 | 1 |
| All in one global SfM, round 4 | SIFT | 10 of 10 | 99 % | 32.70 m | 15.16 | 1 |
| ORB-SLAM3, biggest map, 3 runs, round 8 | ORB | 1–2 of 10 | 2 % | 0.11–0.16 m | 0.11–0.19 | 1 |
| ORB-SLAM3, biggest map, 3 runs, round 4 | ORB | 2–4 of 10 | 3–4 % | 0.14–0.76 m | 0.08–0.41 | 1 |

<p>
<img src="../results/night4_2026-12-20/eval/ba_seqsift_all_paths.png" width="49%" alt="Ours, both rounds in one map, refined">
<img src="../results/night4_2026-12-20/eval/merge_seqsift_r07_paths.png" width="49%" alt="Ours with the sequential SIFT pieces, round 8 alone">
</p>
<p>
<img src="../results/night4_2026-12-20/eval/strict_sift_r07_paths.png" width="49%" alt="All in one SfM with the strict filter, round 8">
<img src="../results/night4_2026-12-20/eval/strict_sift_r03_paths.png" width="49%" alt="All in one SfM with the strict filter, round 4">
</p>

*True paths (lines) and the cameras of the main map (dots), after the map's alignment, in game units. Top: ours with the sequential SIFT pieces, on both rounds (refined) and on round 8 alone. Bottom: all players in one incremental SfM with SIFT and the strict filter, on rounds 8 and 4.*

- **Both rounds in one map is the best map up to this run.** Every player is within 0.11–1.13 % of their path, all in one alignment. The round-4 players that night 3's merge misplaced are now right: ESCO goes from 7.76 to 0.34 %, ALL GANJA MAN from 1.81 to 0.57 %. The worst are logga- in round 4 (1.13 %) and berty in round 8 (1.11 %).
- **One round at a time, the same pieces fail,** each because of one wrong join (see [The joins](#the-joins)).
  - In round 8, DEVIL 110 at 84–97 s and f0rz1k at 2–46 s share 111 verified frame pairs from 29 moments, and the join turns f0rz1k by 180°. Night 3's analysis had found this candidate; night 3's merge did not need it.
  - In round 4, ESCO at 23–30 s joins DEVIL 110 at 98–111 s on 36 frame pairs from 5 moments, turned by 180°. That main map then holds 8 of the 10 players and 36 % of the frames.
  - In the merge of both rounds, both candidates went unused. Each of these pieces had already joined the map through witnessed joins, which players of the other round helped confirm (joins 39, 55 and 68 in `merge_seqsift_all_joins.txt`).
- **All players in one SfM is right on round 8 and wrong on round 4.** With SIFT and the strict filter, round 8 is the most accurate map of a whole round: 0.34 m, with players 0.03–0.47 % of their path. But it places only 72 % of the frames. Round 4 breaks into 6 maps, the main one 17.98 m off. Global SfM with SIFT fails on both rounds (20.26 and 32.70 m), as it did with ALIKED in night 3.
- **ALIKED stays far behind:** its merges are 14–30 m off, with the sequential pieces too.

## Per player: the main table

Median ATE (% of path), and in brackets the mean share of the clip's frames placed (%), by level:

| Method | Easy (15 clips) | Medium (3) | Hard (2) | All 20 |
|---|---:|---:|---:|---:|
| **Ours, both rounds, sequential SIFT, refined** | 0.34 (92) | 0.56 (74) | 0.14 (84) | **0.29 (88)** |
| Ours, both rounds, sequential SIFT | 0.45 (92) | 0.68 (74) | 0.24 (84) | 0.41 (88) |
| Ours, both rounds, night 3's SIFT, refined | 2.59 (93) | 1.40 (74) | 4.44 (94) | 2.17 (90) |
| Ours, per round, SIFT (night 3) | 0.40 (89) | 0.69 (53) | 1.30 (84) | 0.64 (83) |
| Ours, per round, SIFT, refined | 0.40 (89) | 0.67 (53) | 1.31 (84) | 0.63 (83) |
| Ours, per round, SIFT, looser rule | 0.40 (89) | 0.58 (74) | 1.00 (94) | 0.56 (87) |
| Ours, per round, sequential SIFT | 6.31 (80) | 31.67 (48) | 5.09 (74) | 6.57 (75) |
| All in one SfM, strict filter, SIFT | 0.12 (83) | 0.13 (73) | 3.47 (79) | 0.13 (81) |
| All in one global SfM, SIFT | 10.65 (99) | 8.26 (99) | 15.18 (98) | 9.95 (99) |
| ORB-SLAM3, 3 runs (4–5 clips each) | 0.08–0.29 (8–12) | – | 0.22 (18) | 0.08–0.25 (8–13) |
| DPV-SLAM, each clip alone, 3 runs | 4.38–4.84 (100) | 3.33–4.73 (100) | 5.04–5.32 (100) | 4.40–4.70 (100) |
| *Solo SIFT, biggest piece (night 3)* | *0.08 (65)* | *0.08 (76)* | *0.14 (54)* | *0.09 (66)* |
| *Solo sequential SIFT, biggest piece* | *0.12 (51)* | *0.48 (56)* | *0.42 (38)* | *0.15 (50)* |
| *Solo sequential ALIKED, biggest piece* | *0.42 (72)* | *2.85 (77)* | *0.60 (58)* | *0.62 (72)* |

The solo rows are not maps of the round: each is one player's biggest piece, aligned alone.

Every clip, easiest first. Each cell is ATE (% of path) and, in brackets, the share of the clip's frames placed (%). For DPV-SLAM, which places every frame, the cell is the median of its three runs, with their range in brackets:

| Clip | Level | Clean | Ours, both rounds, refined | Ours, per round (night 3) | All in one SfM, strict | DPV-SLAM, 3 runs | Solo sequential SIFT, biggest piece |
|---|---|---:|---:|---:|---:|---:|---:|
| `r07_T_f0rz1k` | easy | 99 % | 0.41 (100) | 0.22 (100) | 0.09 (90) | 3.60 (3.29–5.65) | 0.08 (80) |
| `r07_T_urugvay` | easy | 99 % | 0.15 (84) | 0.11 (85) | 0.03 (79) | 4.81 (3.98–4.88) | 0.05 (49) |
| `r03_CT_esco` | easy | 99 % | 0.34 (98) | 7.76 (100) | 10.19 (100) | 4.17 (3.83–4.29) | 0.08 (47) |
| `r03_T_f0rz1k` | easy | 91 % | 0.84 (100) | 2.27 (100) | 14.87 (100) | 0.17 (0.14–0.17) | 0.17 (100) |
| `r07_CT_uvuvwevwe` | easy | 85 % | 0.19 (94) | 0.06 (51) | 0.03 (46) | 6.68 (6.63–7.39) | 0.12 (27) |
| `r07_CT_allganja` | easy | 82 % | 0.18 (83) | 0.39 (83) | 0.12 (80) | 4.44 (3.85–4.55) | 0.37 (40) |
| `r07_T_berty` | easy | 77 % | 1.11 (99) | 0.27 (96) | 0.03 (75) | 4.84 (4.51–5.78) | 0.15 (23) |
| `r07_T_logga` | easy | 77 % | 0.34 (85) | 0.23 (77) | 0.03 (69) | 4.66 (4.38–5.22) | 0.17 (26) |
| `r07_CT_escq` | easy | 76 % | 0.11 (76) | 0.12 (89) | 0.06 (97) | 6.99 (6.95–7.07) | 0.15 (32) |
| `r03_CT_vovchik` | easy | 76 % | 0.12 (100) | 0.82 (100) | 0.05 (76) | 1.01 (0.99–1.12) | 0.05 (76) |
| `r03_T_devil110` | easy | 70 % | 0.17 (92) | 0.65 (94) | 4.73 (99) | 4.36 (3.81–4.40) | 0.11 (41) |
| `r03_T_logga` | easy | 67 % | 1.13 (90) | 1.82 (80) | 5.50 (81) | 4.97 (4.87–5.07) | 0.06 (40) |
| `r03_CT_allganja` | easy | 66 % | 0.57 (88) | 1.81 (88) | 6.65 (97) | 4.49 (1.66–4.92) | 0.15 (69) |
| `r03_T_berty` | easy | 66 % | 0.19 (97) | 0.62 (98) | 9.22 (100) | 5.83 (5.79–6.27) | 0.04 (78) |
| `r07_T_devil110` | easy | 61 % | 0.70 (90) | 0.40 (90) | 0.47 (53) | 7.14 (6.55–7.18) | 1.37 (36) |
| `r07_CT_esco` | medium | 49 % | 0.75 (100) | 0.08 (100) | 0.04 (99) | 2.39 (2.02–2.59) | 0.87 (78) |
| `r03_T_urugvay` | medium | 48 % | 0.23 (95) | 0.69 (33) | 3.75 (24) | 7.21 (6.53–7.31) | 0.48 (25) |
| `r07_CT_vovchik` | medium | 32 % | 0.56 (27) | 0.82 (27) | 0.13 (95) | 4.26 (3.33–4.73) | 0.18 (66) |
| `r03_CT_escq` | hard | 30 % | 0.16 (97) | 1.69 (78) | 0.11 (78) | 4.31 (4.22–4.42) | 0.66 (47) |
| `r03_CT_uvuvwevwe` | hard | 30 % | 0.12 (71) | 0.91 (90) | 6.83 (80) | 6.16 (5.76–6.23) | 0.18 (30) |

- **Ours (both rounds, refined) is lower than DPV-SLAM's median run on 19 of 20 clips,** with one alignment for all 20 players against one per DPV-SLAM run. The exception is `r03_T_f0rz1k` (0.84 against 0.17 %), an 11 s clip that DPV-SLAM tracks well.
- **On exactly the same frames, ours is about 13 times more accurate.** Here DPV-SLAM is aligned alone on the frames our map places, and we take the median of its three runs. Ours is lower on 18 of 20 clips, with a median 12.9 times lower (`checks/same_frames_ba_seqsift_all.txt`). The exceptions are `r03_T_f0rz1k` (0.53 against 0.10 m) and `r07_CT_vovchik` (0.26 against 0.12 m, on the 39 frames we place). Night 3's per-round merges, against the same three runs, are lower on 16 of 20 clips, 10.0 times in the median.
- **Coverage:** 90.1 % of the frames are in the main maps, 4.2 % in pieces the merge left out and 5.7 % in no solo piece. For night 3's per-round merges these shares were 82.1, 13.3 and 4.7 %. The sequential maps leave a few more frames out of every piece, but the merge of both rounds joins far more of the pieces. `r07_CT_vovchik` is still the clip with the fewest frames placed (27 %).
- **DPV-SLAM varies from run to run.** On each clip, its worst run is 1.14 times its best in the median, and up to 3 times on `r03_CT_allganja` (1.66 to 4.92 %). One run per clip, as in night 3, was enough for the medians (4.40–4.70 % for the three runs), but not for single clips.
- **The strict joint SfM is the most accurate where it works.** It gets 0.03–0.47 % on the round-8 clips, but 3.75–14.87 % on 8 of the 10 round-4 clips.

## Sequential solo maps: no folds with SIFT, but smaller pieces

From `checks/folds_seq.txt` and the solo maps in `REPORT.txt`:
- **SIFT pieces no longer fold.** Only 1 of the 20 biggest sequential SIFT pieces has folded pairs: DEVIL 110 in round 8, with 6 pairs at 55.8 and 58.5 s. That is the squeeze night 3 had already found, with the local scale down to 0.34. ESCO's round-4 piece, night 3's worst (7.10 m, 564 folded pairs), is now 0.05 m off. berty's round-8 piece goes from 1.02 to 0.10 m.
- **But the pieces are smaller.** The biggest piece holds 50 % of a clip's frames on average, against 66 % with loop pairs. berty in round 8 has 10 pieces instead of 5, and Уругвай in round 4 has 10 instead of 4. So a merge has more joins to make: 33 and 42 per round, against 26 and 27.
- **Two of the 20 biggest SIFT pieces are still more than 1 m off,** against three in night 3: DEVIL 110 in round 8 (1.64 m) and ESCO in round 8 (1.09 m). ESCO's was 0.06 m with loop pairs.
- **ALIKED pieces stay distorted without loop pairs.**
  - 9 of the 20 biggest are more than 1 m off, against 11 in night 3.
  - 6 still have folded pairs, although no matched pair is more than 2.1 s apart.
  - Five of the distorted pieces shrink locally to 0.11–0.47 of the true scale and turn by 174–180°: Vovchik and Уругвай in round 4; Uvuvwevwe, DEVIL 110 and Уругвай in round 8.
  - Some pieces got much better (logga- in round 4: 25.41 → 0.31 m), others much worse (Vovchik in round 4: 0.18 → 15.28 m; DEVIL 110 in round 8: 3.63 → 17.41 m).

  So ALIKED's errors also come from frames close in time. On CS2, ALIKED with LightGlue is itself a problem, not only the loop pairs.

## The joins

`checks/joins.txt` has every join of the 12 merges: four sets of solo maps, each on round 4, round 8 and both rounds. A piece counts as accurate if its own ATE, aligned alone, is under 1 m. A join counts as wrong if it turns one piece against the other by more than 10°, or shifts it by more than half the piece's size, as in night 3.

| Join | Between two accurate pieces: wrong of made | With a distorted piece: wrong of made |
|---|---:|---:|
| Witnessed: a second pair of pieces agrees | 3 of 178 | 52 of 96 |
| Strong alone: one pair, at least 20 frame pairs from 4 moments | 3 of 79 | 36 of 61 |
| **All** | **6 of 257** | **88 of 157** |

- **Between accurate pieces, only two joins were badly wrong, and both were strong alone.** They are the two 180° turns above:
  - `merge_seqsift_r07` join 28: 111 of 113 frame pairs, 29 moments;
  - `merge_seqsift_r03` join 31: 36 of 38 frame pairs, 5 moments.

  The other four are small. Each joins a piece of Уругвай's own round-4 path (15–28 frames) to the same player's 93-frame piece. They turn it by 1.6–3.3°, but shift it by 1.4–1.9 times the small piece's size. In the map of both rounds those stretches are about 0.8 m off at the median.
- **Witnessed joins between accurate pieces stay close:** they turned a piece by 6.4° at most. Strong joins alone between accurate pieces reached 180°.
- **A join with a distorted piece is wrong about half the time,** whatever the rule (52 of 96 witnessed, 36 of 61 strong alone). No join rule can repair a piece that is wrong in itself.
- **So support alone is not enough, and a witness is a better guard.** The sequential pieces are smaller, so a merge needs more joins, and each join is a new chance to match two look-alike places. Next, every strong join needs a consistency check: no player may jump, and joins around a cycle must agree, as in PCM for multi-robot SLAM.

## The join rule, from strict to naive

Each cell gives the map's ATE and its frames placed, per round. The per-player columns give the median player ATE over the 20 clips (% of path), with the mean share placed in brackets:

| Rule | Night 3's SIFT pieces, round 8 | Round 4 | Per player | Sequential SIFT, round 8 | Round 4 | Per player |
|---|---:|---:|---:|---:|---:|---:|
| Witnesses only | no two players joined | no two players joined | – | no two players joined | no two players joined | – |
| **Ours**: witnessed, or strong alone with 20 frame pairs from 4 moments | 0.80 m, 80 % | 6.57 m, 84 % | 0.64 (83) | 22.53 m, 78 % | 19.04 m, 36 % | 6.57 (75) |
| Looser: strong alone with 10 from 3 | 0.80 m, 80 % | 6.22 m, 94 % | 0.56 (87) | 22.42 m, 80 % | 19.04 m, 36 % | 6.29 (76) |
| Naive: 3 from 2 | 9.91 m, 88 % | 9.58 m, 95 % | 1.33 (90) | 22.49 m, 87 % | 26.50 m, 93 % | 10.39 (88) |

- **Witnesses only joins nothing.** A witness confirms a join, so the first join of every map needs strong support on its own.
- **The looser rule costs nothing on night 3's pieces.** It gives the same round-8 map. On round 4 it places more frames (84 → 94 %; Уругвай from 33 to 97 % of the clip), with a slightly lower error (6.57 → 6.22 m). It is a candidate for the final rule.
- **The naive rule breaks round 8** (0.80 → 9.91 m), as night 3 found with ALIKED.
- **No rule saves the sequential pieces one round at a time.** The 180° joins have strong support, so every rule that accepts strong support makes them.

## Refinement

| Map | Merged | Refined |
|---|---:|---:|
| Ours, round 8, SIFT | 0.80 m | 0.77 m |
| Ours, round 8, SIFT, refined without loop pairs | 0.80 m | 0.78 m |
| Ours, round 4, SIFT | 6.57 m | 6.56 m |
| Ours, both rounds, SIFT | 11.98 m | 10.70 m |
| Ours, both rounds, sequential SIFT | 2.08 m | 1.86 m |
| Ours, round 8, sequential SIFT | 22.53 m | 22.73 m |
| Ours, round 4, sequential SIFT | 19.04 m | 19.05 m |
| Ours, round 4, ALIKED | 14.12 m | 14.12 m |
| Ours, round 8, ALIKED | 17.53 m | 17.54 m |
| Ours, round 4, sequential ALIKED | 16.44 m | 16.43 m |

- **Refinement helps a little and cannot undo a wrong join.** It adjusts every frame of a map, but a piece turned by 180° stays turned. Per player, it lowers the median of the merge of both rounds from 0.41 to 0.29 % of the path, and leaves night 3's per-round maps where they were (0.64 → 0.63 %).
- **Every bundle adjustment stopped at its iteration limit,** so more iterations might gain a little more.
- **It costs far more than the merge:** 5–114 min per map, against 1–8 min.
- **The test without loop pairs ran only on round 8,** where there is no fold to undo (0.78 m). Round 4 failed on a bug, now fixed.

## Two players alone

`check4` merges only berty and DEVIL 110 of round 4, from night 3's SIFT pieces. The main map holds 466 of their 665 frames (berty 19.2–77.2 s, DEVIL 110 30.5–90.0 s), with an ATE of 0.07 m, also after refinement. Three pieces stayed apart (88, 50 and 31 frames): with only two players, few pieces have a third view to bridge them.

A teammate mapped the same two players with OpenMVG's global SfM, on the window 19.07–93.27 s (594 frames):
- **OpenMVG:** both together, 571 frames at 5.23 m; each alone, 0.12 and 0.07 m with 72–77 % of the frames.
- **Ours on the same window:** the two players alone, 466 frames at 0.07 m; inside the ten-player merge, 567 frames at 0.11 m (night 3's analysis).

## Speed

On the laptop (RTX 4060 Laptop GPU), with night 3's features and matches:

| Step | Time |
|---|---|
| Sequential solo maps, SIFT | 23 min for the 20 clips (0–2 min per clip) |
| Sequential solo maps, ALIKED | 42 min (0–4 min per clip) |
| Our merge | Per round: 1–2 min with SIFT, 2–4 min with ALIKED. Both rounds: 6–8 min with SIFT, 13 min with ALIKED |
| Refinement | 5–114 min per map |
| All in one SfM, incremental, strict filter, SIFT | 102 min (round 8), 73 min (round 4) |
| All in one SfM, global, SIFT | 16 min per round |
| DPV-SLAM, 15 fps, two more runs | 0–3 min per clip |

The whole run took 19 hours, against the 7 to 13 planned, mostly because of the refinement.

## What went wrong

- **`ba_sift_noloop_r03` failed at once.**
  - `refine4` first switches off the loop pairs in the database (`mpov.py filter --loop_min 1000000000`).
  - Some frames of night 3's round-4 map then had no verified pair left, so COLMAP's database cache did not load them.
  - `cmd_refine` stopped on the first of them: `AttributeError: 'NoneType' object has no attribute 'frame_id'`.

  [`mpov.py`](../scripts/mpov.py) now skips such frames and counts them. Runbook M4 runs the job again.
- **`ba_seqaliked_r07` hit its 90 min limit** in the bundle adjustment. So the refined sequential ALIKED maps cover only round 4.
- **Witnesses only cannot start a map** (see above). This is not a bug, but the rule cannot be used alone.
- **Every bundle adjustment stopped at its iteration limit.**

## Next

- **One pipeline for the report, from the team's results:**
  - sequential SIFT solo maps;
  - each player's map cut where it breaks, with a teammate's speed check (a step more than twice the player's top speed cannot be real);
  - joins checked for consistency, not only for support: witnesses, no player jumping, and agreement around cycles as in PCM;
  - one refinement;
  - scored on all 20 clips.
- **A held-out test:** the checks were designed on these clips, so tune on one round and test on the other.
- **Rerun `ba_sift_noloop_r03`** with the fix (runbook M4).
- **Write the report.**
