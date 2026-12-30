[Front page](../../../README.md) · [All parts](../../README.md) · [This part](../README.md) · [Wiki](../../../wiki/Home.md)

# Overnight run, 23 November 2026: more clips, the HUD test and repeats

The overnight run (05:13 to 19:38 on 23 November) finished 66 of its 68 jobs; ViPE on clip A and MASt3R-SLAM on clip C hit their time limits. Three results change the week 1 picture. The full HUD multiplies DPVO's and DPV-SLAM's error in steady motion by 20 to 50. The week 1 ranking does not hold on the other players' views. And VGGT-SLAM runs at 14 fps, not 1.1.

**The clips** (see [dataset.md](dataset.md)). A, B and B2 show DEVIL 110 at the same moments: A with the full HUD, B with only the kill feed, weapon and crosshair, B2 clean. C and C2 show logga-, a teammate of DEVIL 110, with and without the HUD. D and D2 show an enemy, then DEVIL 110 after the switch at 30 s.

**How to read the numbers.** Errors are ATE as % of the ground-truth path after a Sim(3) fit, on the timing-corrected ground truth, scored as in [week 1](results_week1.md). A dash means fewer than 3 poses in that stretch. Tracked means first to last pose, so it hides gaps: MASt3R-SLAM on A has no pose from 21 to 78 s, and VGGT-SLAM none from 82 to 97 s on C and none from 3 to 39 s on D.

The jobs are in [`overnight/run_overnight.sh`](../overnight/run_overnight.sh), and every number below is in [`results/overnight_2026-11-23/`](../results/overnight_2026-11-23).

## Repeatability on B2

VGGT-SLAM repeats exactly; DPVO and DPV-SLAM agree in steady motion but not on the whole clip. ATE (% of path) of runs 1 / 2 / 3, where run 1 is week 1's:

| System | Tracked (%) | Whole clip | Steady, 31.1–65.3 s | Flicks and dark corridor, 65–82 s | Firefight, 82–111 s | Speed (fps) |
|---|---|---|---|---|---|---|
| DPV-SLAM | 100 | 4.35 / 3.70 / 5.47 | 0.11 / 0.14 / 0.11 | 4.59 / 3.79 / 8.11 | 3.64 / 4.73 / 1.99 | 9.7 / 9.3 / 9.9 |
| DPVO | 100 | 6.10 / 3.94 / 4.65 | 0.23 / 0.11 / 0.11 | 8.36 / 5.25 / 4.92 | 4.58 / 4.21 / 4.84 | 10.5 / 10.7 / 10.7 |
| ORB-SLAM3, biggest map | 31 / 17 / 29 | – | 0.10 / 0.20 / 0.09 | – | – | 65.5 / 63.0 / 63.1 |
| VGGT-SLAM 2.0, runs 1 and 2 | 100 | 2.60 / 2.60 | 0.92 / 0.92 | 1.71 / 1.71 | 2.37 / 2.37 | 14.0 (run 2) |

- **VGGT-SLAM gave identical poses twice:** it is deterministic.
- **DPVO and DPV-SLAM agree to 0.11–0.23 % in steady motion.** But their whole-clip errors span 3.70–6.10 %, and their errors in the hard parts vary up to 2.4× between runs. So whole-clip gaps under about 2 points between single runs are noise. VGGT-SLAM's 2.60 % still beats all six runs.
- **ORB-SLAM3 started 12 to 15 maps per run.** Its biggest map always scores 0.09–0.20 %, but covers anywhere from 17 to 31 % of the clip.
- **VGGT-SLAM's real speed is 14.0 fps:** 1,666 frames in 119 s, loading included. Week 1's 1.1 fps included downloading the weights. The `Average FPS` line it prints counts only its keyframes (checked in its `main.py`), so it is not comparable either. The week 1 table now shows 14.0.

## The HUD test

The full HUD is the largest effect we have measured; the kill feed with the weapon matters mainly in the firefight. ATE (% of path) in steady motion (31.1–65.3 s) / in the firefight (82–111 s); for B2, the range over its 3 runs:

| System | A, full HUD | B, kill feed, weapon and crosshair | B2, clean |
|---|---|---|---|
| DPV-SLAM | 2.24 / 15.81 | 0.11 / 9.07 | 0.11–0.14 / 1.99–4.73 |
| DPVO | 5.95 / 12.95 | 0.11 / 13.63 | 0.11–0.23 / 4.21–4.84 |
| VGGT-SLAM 2.0 | 2.67 / 7.52 | 1.99 / 3.48 | 0.92 / 2.37 |
| ORB-SLAM3, biggest map | 0.33, a 9 s map / – | 0.11, a 29 s map / – | 0.09–0.20, 19–34 s maps / – |
| MASt3R-SLAM, no intrinsics | – / 17.03 | – / – | 1.91 / – |

The same comparison on the other two views, clean → with the HUD:

| System | C2 → C, 19.3–65 s | D2 → D, before the switch, 0–29.9 s | D2 → D, after the switch, 30.2–60 s |
|---|---|---|---|
| DPV-SLAM | 2.60 → 7.35 | 4.53 → 9.43 | 2.55 → 12.34 |
| DPVO | 2.97 → 7.41 | 5.23 → 10.62 | 3.81 → 16.81 |
| VGGT-SLAM 2.0 | 3.29 → 1.74 | 3.31 → – | 4.48 → 2.07, from 39 s |

- **Full HUD (A):** in steady motion, DPV-SLAM's error rises 20×, DPVO's up to 50× and VGGT-SLAM's 3×, and ORB-SLAM3's biggest map shrinks to 9 s. In the firefight every system is 3 to 8 times worse.
- **Kill feed, weapon and crosshair (B):** in steady motion DPVO, DPV-SLAM and ORB-SLAM3 lose nothing (0.11 % each). In the firefight, where the weapon animates and kill notices appear, DPV-SLAM reaches 9.07 % and DPVO 13.63 %, against 1.99–4.84 % clean. VGGT-SLAM doubles its steady error, and MASt3R-SLAM loses track at 30 s instead of 69 s.
- **The HUD on C and D:** DPVO and DPV-SLAM are 2 to 5 times worse than on the clean versions. VGGT-SLAM's error goes both ways, but it stops taking keyframes for long stretches: none from 82 to 97 s in C and none from 3 to 39 s in D. ORB-SLAM3's biggest map in C (80–111 s) is wrong, at 9.47 %, and in D no map lasts 2 s.
- **MASt3R-SLAM slows to 0.4–1.0 fps on the full-HUD clips** (3–5 fps otherwise) and hit the 1 h limit on C. Only there did it relocalize (A at 78 s, D at 30.5 s), with poor poses afterwards (17 and 21 %). The HUD, the same in every frame, probably makes frames look alike to its image retrieval.
- **Whole-clip scores hide all of this.** On A and B, DPVO and DPV-SLAM score 4.40–5.92 %, inside the 3.70–6.10 % of the clean repeats. VGGT-SLAM is worse with the HUD in each part of the clip, yet scores 2.46 % on A against 2.60 % on B2. Score game footage by stretch.

## The other views, clean: C2 and D2

No system wins on every view. ATE (% of path); D2 is scored on each side of the switch, because no system notices it. **Bold** marks the best of the systems that cover the whole stretch.

| System | B2, whole clip, runs 1–3 | C2, whole clip | D2, before the switch, 0–29.9 s | D2, after the switch, 30.2–60 s |
|---|---|---|---|---|
| DPV-SLAM | 3.70–5.47 | **3.00** | 4.53 | **2.55** |
| DPVO | 3.94–6.10 | 5.92 | 5.23 | 3.81 |
| VGGT-SLAM 2.0 | **2.60** | 6.31 | **3.31** | 4.48 |
| ViPE | 5.74 | 5.30 | not run | not run |
| ORB-SLAM3, biggest map | 0.09–0.20, 17–31 % tracked | 0.12, 18 % tracked | 0.09, 25 % tracked | – |
| MASt3R-SLAM, no intrinsics | 2.64, lost at 69 s | 2.89, lost at 27 s | 5.16, lost at 4 s | – |

- **No system wins everywhere.** VGGT-SLAM is best on B2 and on D2 before the switch, but worst on C2. DPV-SLAM is best on C2 and on D2 after the switch, and never worse than second: the most consistent of the four.
- **The pattern inside a clip repeats.** VGGT-SLAM holds up where the others fail (C2, 65–82 s: 1.59 % against 8.64–11.40 %). ORB-SLAM3 is the most precise wherever it holds a map (0.09–0.12 %), but covers only 18–25 % of C2 and D2.
- **The camera switch breaks everyone.** Each half of D2 scores 2.55–5.23 %, but the whole clip 8.51–10.56 %: the systems join the two players' paths as one continuous motion.
- **ViPE on C2 took 4.5 h (0.10 fps),** about 100 times slower than DPVO, for a similar error.

## Steady motion on C2 and D2

The precision ranking and the HUD effect both hold beyond B2. We scored every run of C2 and D2 on the stretch where ORB-SLAM3 held its biggest map, and the HUD versions C and D on the same stretches (24 November; [`extra.txt`](../results/overnight_2026-11-23/extra.txt)). ATE (% of path); **bold** is the best in each column:

| System | C2, 42–61.9 s (3,656 units) | C with the HUD, same stretch | D2, 11.9–26.7 s (1,072 units) | D with the HUD, same stretch |
|---|---|---|---|---|
| DPVO | **0.06** | 4.96 | 0.10 | 15.51 |
| DPV-SLAM | 0.07 | 4.54 | 0.11 | **10.73** |
| ORB-SLAM3, biggest map | 0.12 | – | **0.09** | – |
| ViPE | 0.18 | not run | not run | not run |
| VGGT-SLAM 2.0 | 2.09 | **1.58** | 4.18 | – |
| MASt3R-SLAM, no intrinsics | – | timed out | – | 15.95 |

- **The ranking holds on all three clean views.** DPVO, DPV-SLAM and ORB-SLAM3 stay at 0.06–0.12 %, about 1–4 game units. VGGT-SLAM scores 2.09 and 4.18 %, 17 to 46 times worse.
- **So does the HUD effect.** On these stretches the HUD makes DPVO and DPV-SLAM 65 to 155 times worse.
- **VGGT-SLAM keeps 2 to 4 times fewer keyframes with the HUD:** 121 against 266 on A and B2, 77 against 315 on C and C2, and 48 against 179 on D and D2. That leaves gaps of up to 36 s (D, 3–39 s).

## B2 at 30 fps

At 30 fps the firefight gets easier, but DPVO and DPV-SLAM break near the start, so the whole clip gets worse. ATE (% of path); for 15 fps, the range over 3 runs. There is one run at 30 fps, so treat its numbers as indicative.

| System | Frame rate | Whole clip | 19.3–65 s | Steady, 31.1–65.3 s | Flicks and dark corridor, 65–82 s | Firefight, 82–111 s | Speed (fps) |
|---|---|---|---|---|---|---|---|
| DPV-SLAM | 15 | 3.70–5.47 | 1.01–3.39 | 0.11–0.14 | 3.79–8.11 | 1.99–4.73 | 9.3–9.9 |
| DPV-SLAM | 30 | 9.35 | 7.73 | 0.13 | 8.27 | 1.34 | 8.9 |
| DPVO | 15 | 3.94–6.10 | 1.25–4.55 | 0.11–0.23 | 4.92–8.36 | 4.21–4.84 | 10.5–10.7 |
| DPVO | 30 | 7.36 | 9.35 | 0.12 | 4.27 | 1.45 | 11.1 |

- **The firefight gets easier:** 1.34–1.45 % against 1.99–4.84 % at 15 fps, because each turn between two frames is half as large.
- **But both break between 27 and 31 s** (fast turns next to walls, then the wall close-up): 7.73–9.35 % over 19.3–65 s, against 1.01–4.55 %. Before and after it (0–27.4 s and 31.1–65.3 s) they do as well as at 15 fps or better.
- **ORB-SLAM3 started 9 maps instead of 12 to 15,** but its biggest map (33.3–60.1 s, 0.17 %) is no longer than at 15 fps.
- **Twice the frames take twice the time:** DPVO and DPV-SLAM run at 9–11 fps, about a third of real time at 30 fps. Keep 15 fps as the main setting.

## What did not finish

- **ViPE on A** stopped at its 6 h limit. It finished tracking after 2.5 h and was still refining depth; on B2 and C2 the whole run took 4.0 and 4.5 h.
- **MASt3R-SLAM on C** stopped at its 1 h limit, running at about 0.4 fps.
- **DPVO on D ran oddly fast:** twice as fast as on D2 (46 against 93 s), with half the GPU memory (1.0 against 2.1 GB). But it tracked normally: its first 450 frames hold 432 different positions, against 436 on D2, and its error matches DPV-SLAM's on D. Its result stands; the short run time is unexplained.

The runner now allows 12 h for ViPE and 3 h for MASt3R-SLAM.

## Next

- Done on 24 November: C2, C, D2 and D scored on their steady stretches (above). The [second overnight run](results_night2.md) then tested the mask, the scene cut and the two players in one map.
- Choose the base system to adapt, add a HUD mask, and measure how much accuracy comes back on A, C and D. A and B2 are in sync frame for frame, so the pixels that differ between them mark the HUD and the weapon.
- Detect the scene cut in D2 and start a new map there.
- Merge the maps of two players (B2 and C2), and draw the estimated paths on the de_mirage map.
- Optional: ViPE on A and MASt3R-SLAM on C with the longer limits, only if the report needs them.
