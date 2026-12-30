[Front page](../../../README.md) · [All parts](../../README.md) · [This part](../README.md) · [Wiki](../../../wiki/Home.md)

# Second overnight run, 24 November 2026: masks, and two players in one map

The run took from 05:02 to 09:24 and finished 101 of its 103 jobs. It asked whether we can undo the damage that the signs on the screen (HUD) do to SLAM, and whether a SLAM system can put two players into one map.

- **A mask over the HUD works for DPVO and DPV-SLAM too.** In steady motion their error falls from 2.24–15.51 % to 0.06–0.17 % of the path. That is as good as a recording without the HUD (0.06–0.23 %).
- **ORB-SLAM3 can put two players into one map.** It did so in all six runs, with an error of 0.05–0.13 %. But the map holds only 28 to 34 s of one player and 10 to 20 s of the other, of 111 s each.
- **Masks over the other players bring nothing** that we could measure.
- **Our detector for scene cuts failed.** It saw a cut in every clip.

![The mask, and the error in steady motion without and with it](../../../assets/wiki/mask.jpg)

*Left: the mask on a picture of clip A. (This is the smaller one of [5 December](results_hud_orbslam3.md), with 35 % of the picture. The one of this run covers 43 %.) Right: every dot is one run.*

**The clips** (see [dataset.md](dataset.md)). A, C and D have the full HUD, B only the kill feed, the weapon and the crosshair. B2, C2 and D2 show the same moments without all this: B2 belongs to A and B, C2 to C, D2 to D.

**How to read the numbers.** Errors are ATE in % of the true path after a Sim(3) fit, as in the [first overnight run](results_overnight.md). Numbers with a slash between them are repeats of the same run. "No mask" is one run of 23 November and one of this night. The jobs are in [`overnight/run_night2.sh`](../overnight/run_night2.sh), and every number is in [`results/night2_2026-11-24/`](../results/night2_2026-11-24).

## A mask over the HUD

**How the mask is made.** [`hud_mask.py`](../scripts/hud_mask.py) compares a clip with the HUD to the clean one of the same moments. A pixel that differs in more than 5 % of the compared pictures belongs to the HUD. The mask covers 43 % of the picture in A, 26 % in B, 40 % in C and 62 % in D. DPVO and DPV-SLAM then choose no patches there ([patch](../scripts/patch_dpvo_mask.py)), and ORB-SLAM3 drops its points there ([patch](../scripts/patch_orbslam3_mask.py)).

**In steady motion, the mask repairs everything.** These are the stretches where a clean recording is followed almost without error:

| Stretch | System | HUD, no mask | HUD, with the mask | Clean recording |
|---|---|---|---|---|
| A, 31.1–65.3 s | DPVO | 5.95 / 5.79 | **0.11 / 0.13** | 0.11–0.23 (3 runs) |
| | DPV-SLAM | 2.24 / 3.77 | **0.11 / 0.11** | 0.11–0.14 (3 runs) |
| C, 42–61.9 s | DPVO | 4.96 / 5.04 | **0.15 / 0.06** | 0.06 |
| | DPV-SLAM | 4.54 / 4.87 | **0.06 / 0.06** | 0.07 |
| D, 11.9–26.7 s | DPVO | 15.51 / 10.42 | **0.15 / 0.13** | 0.10 |
| | DPV-SLAM | 10.73 / 8.55 | **0.15 / 0.17** | 0.11 |

On B, nothing was broken in steady motion (0.11–0.12 % without the mask), and the mask changes nothing.

**In the hard parts, it helps on A and D, but not on C:**

| Stretch | System | HUD, no mask | HUD, with the mask | Clean recording |
|---|---|---|---|---|
| A, firefight, 82–111 s | DPVO | 12.95 / 14.22 | 2.12 / 2.39 | 4.21–4.84 (3 runs) |
| | DPV-SLAM | 15.81 / 9.65 | 3.87 / 10.83 | 1.99–4.73 (3 runs) |
| B, firefight, 82–111 s | DPVO | 13.63 / 9.15 | 2.92 / 10.17 | 4.21–4.84 (3 runs) |
| | DPV-SLAM | 9.07 / 8.63 | 3.72 / 10.19 | 1.99–4.73 (3 runs) |
| C, the end, 82–111 s | DPVO | 4.38 / 7.75 | 13.18 / 10.26 | 2.56 |
| | DPV-SLAM | 4.59 / 7.12 | 4.80 / 17.28 | 3.00 |
| D, after the switch, 30.2–60 s | DPVO | 16.81 / 12.13 | 4.46 / 5.15 | 3.81 |
| | DPV-SLAM | 12.34 / 11.53 | 8.87 / 4.38 | 2.55 |

**Over the whole clips,** the mean of two runs is lower with the mask in all eight cases (four clips, two systems): 3.4 to 7.5 % instead of 4.8 to 10.9 %. But the hard parts decide this number, and there two runs of the same thing can differ by more than the mask brings.

**ORB-SLAM3.** On C, its biggest map was wrong without the mask (9.47 %). With it, the map is right (0.12–0.13 %) but only 11 s long. On A, the biggest map covers 27 and 16 s instead of 9 s. On D, no map lasts longer than 2 s, with or without the mask. A better version of the mask for ORB-SLAM3 followed on [5 December](results_hud_orbslam3.md).

## Masks over the other players

Other players move, and that could mislead a SLAM system. So we marked them in the clean clips with Mask R-CNN ([`player_masks.py`](../scripts/player_masks.py)) and ran DPVO and DPV-SLAM without these areas. Errors over the whole clip:

| System | B2: as it is → masked | C2: as it is → masked | D2: as it is → masked |
|---|---|---|---|
| DPVO | 6.10 / 3.94 / 4.65 → 5.68 / 5.36 | 5.92 → 7.12 / 6.63 | 8.51 → 7.04 / 6.39 |
| DPV-SLAM | 4.35 / 3.70 / 5.47 → 6.86 / 5.11 | 3.00 → 4.22 / 3.34 | 10.33 → 10.75 / 11.98 |

In steady motion nothing changes either (0.07–0.12 % with the masks). The likely reason: other players are in view in only 14 to 46 % of the pictures, and there they cover 2 to 5 % of the picture.

## Scene cuts

The recordings D and D2 switch from one player to another after 30 s, and no SLAM system notices it. [`cuts.py`](../scripts/cuts.py) should find such a switch by the largest change between two pictures. It saw a cut in all seven clips, although only D and D2 have one, and there it chose 48.2 s. A fast turn changes the picture as much as a real switch.

So the test with D2 in two halves, cut at 48.2 s, says nothing about the switch. In December we solved this in another way: the replay knows when a player dies, and our clips end there ([more](../../camera_change_pilot/README.md)).

## Two players in one map

We played two clips one after the other as one video: B2 (DEVIL 110), then C2 (logga-, from the same team), and the other way round. [`merge_eval.py`](../scripts/merge_eval.py) lays the map on the true paths of both players with one single fit. If the two are joined in the wrong place, this error is large. ORB-SLAM3's biggest map:

| Order | Run | Error of both together | In the map: DEVIL 110 | In the map: logga- |
|---|---|---|---|---|
| B2, then C2 | 1 | 0.05 % | 31–65 s | 42–62 s |
| | 2 | 0.10 % | 31–65 s | 45–55 s |
| | 3 | 0.13 % | 31–59 s | 44–61 s |
| C2, then B2 | 1 | 0.06 % | 31–61 s | 43–62 s |
| | 2 | 0.07 % | 31–60 s | 42–62 s |
| | 3 | 0.12 % | 31–60 s | 42–61 s |

- **ORB-SLAM3 joins the two correctly each time.** It recognises a place that is already in one of its maps, and merges the maps. But it starts 25 to 31 maps per run, and the joined one holds only the calm stretch of each clip.
- **MASt3R-SLAM** puts both players into one map, but not in the right place: 3.78 % off together. Alone, DEVIL 110's part is 2.64 % off, in the joint map 9.69 %.
- **VGGT-SLAM** crashed on both videos while it saved its poses (`Non-positive determinant`). These are the two failed jobs.

## What it meant

- **We recorded without the HUD from then on.** The mask works, but a clean recording needs none.
- **Joining works where both maps are right.** But a SLAM map that holds half a minute of a round is too short for ten players. So the [next run](results_night3.md) mapped every player from all pictures at once, and then joined the maps.
