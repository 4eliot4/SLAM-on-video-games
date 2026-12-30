[Front page](../../../README.md) · [All parts](../../README.md) · [This part](../README.md) · [Wiki](../../../wiki/Home.md)

# HUD problem for ORB-SLAM3 on CS2 gameplay: what was fixed and what the results are

Date: 2026-12-05. Written in simple words on purpose.

## Summary

The on-screen display (the HUD: health, ammo, kill feed, crosshair) made the tracking program
ORB-SLAM3 about 60 times less accurate on clips A and C. Hiding the HUD with a mask, applied
**before** the program picks the points it follows, brings the error back to about 0.1 % of the
distance travelled. That is the same accuracy as footage with no HUD.

On clip D the accuracy is restored too, but the maps stay short: 7 s for the masked clip against
15 s for the clean twin. The same two moments break the tracker in every setting we tried (bare
brown walls and smoke), so this looks like a limit of the footage, not of the HUD.

Only ORB-SLAM3 was tested, because it is the only one of the six systems that runs on a laptop
without an NVIDIA graphics card.

## The project in simple words

- **SLAM** is a program that watches a video and works out where the camera moves and what the
  surroundings look like, at the same time.
- The **HUD** is everything the game draws on top of the 3D world. It stays in the same place on
  the screen while the player moves, so it looks like part of the world that never moves. Our best
  guess is that this confuses the program. This guess has **not** been tested.
- Every test clip has a **clean twin**: the same moment recorded without the HUD.

| Clip | What it shows | Clean twin | Length |
| --- | --- | --- | --- |
| A | Player DEVIL 110, full HUD | clip1 | 111 s |
| C | Player logga-, full HUD | C2 | 111 s |
| D | Starts on an enemy's view, switches to DEVIL 110 at 30 s | D2 | 60 s |

## What the earlier teammates found

- 47 runs of six systems (ORB-SLAM3, DPVO, DPV-SLAM, MASt3R-SLAM, VGGT-SLAM 2.0, ViPE). None
  handles the footage well; the HUD is the biggest problem. DPVO and DPV-SLAM were 20 to 150 times
  worse with the HUD on. For ORB-SLAM3 the maps shrink or go wrong.
- They started a fix: `hud_mask.py` (finds the HUD by comparing a HUD clip with its clean twin) and
  `patch_orbslam3_mask.py` (ORB-SLAM3 ignores points inside the mask).
- Two weaknesses: the first patch throws HUD points away only **after** the program has chosen its
  1000 best points (many are HUD points, so few real points are left), and the default mask
  setting is too generous (43 % of clip A).

## What was done and fixed

1. ORB-SLAM3 running on a laptop with no GPU (Ubuntu 22.04 inside Windows WSL2).
2. A better mask patch, `scripts/orbslam3_hud/patch_orbslam3_mask_v2.py`: removes HUD points
   **before** the program picks its 1000 points.
3. Smaller masks with `--share 0.15` (about 35 % of clip A instead of 43 %).
4. True paths rebuilt from the replay file (`truepaths/`).
5. A scoring tool, `scripts/orbslam3_hud/score.py`, because map length alone is misleading.
6. Helper scripts (`helpers.sh`, `summary.py`, `table.py`, `gun_mask.py`) to run and collect many runs.
7. Tests of ideas for clip D (tight mask, gun mask, more points, masks borrowed from other clips).

## How accuracy was checked

- The replay records every player 64 times per second. Cutting each clip's time span gives the
  true camera route. It is shifted by 2/60 s because video frames show the game slightly earlier.
- A tracked path is slid, turned and stretched by one size factor to fit the true path; the error
  is the average gap. It is reported as a share of the distance travelled over the stretch
  covered. Example: 0.1 % means about 1 unit off on a 1000-unit walk.
- Results change between runs of the same video, so each condition was run 3 to 6 times. Only
  the longest map of each run is scored, and its length in seconds is always shown.

## Results

Median error (% of distance travelled) with the lowest and highest run, and the median length of
the longest map. Graphs: `results/orbslam3_hud/graphs/`.

| Clip | Clean twin | HUD on, no mask | Old mask | **New mask** |
| --- | --- | --- | --- | --- |
| A | 0.14 % (0.11 to 0.23), 15.8 s | 7.14 % (6.18 to 7.32), 34.3 s | 0.24 % (0.17 to 0.81), 15.5 s | **0.11 %** (0.10 to 0.11), 29.2 s |
| C | 0.18 % (0.14 to 0.28), 19.9 s | 6.56 % (1.71 to 6.97), 14.2 s | 0.12 % (0.09 to 0.15), 11.8 s | **0.12 %** (0.08 to 1.38), 16.1 s |
| D | 0.09 % (0.09 to 0.10), 14.7 s | 1.61 % (0.71 to 11.62), 3.9 s | 0.21 % (0.16 to 0.40), 4.3 s | **0.16 %** (0.14 to 0.21), 7.3 s |

Runs: clean twin 3; no mask 3; old mask 6; new mask 3 on A and 6 on C and D.

![Error by condition](../results/orbslam3_hud/graphs/error_by_condition.png)
![Map length by condition](../results/orbslam3_hud/graphs/map_length_by_condition.png)

- A and C: the new mask brings the error back to clean level (about 60 times better than no mask).
- The new mask keeps longer maps than the old mask on every clip (29.2 vs 15.5 s on A, 16.1 vs
  11.8 s on C, 7.3 vs 4.3 s on D).
- D: the error is low, but compare with care because the maps are short. A 3.9 s map without a mask is too short to compare fairly.
- Map length alone is misleading: clip A with the HUD on has the longest maps and the worst error.

## Other tests

| Test | Runs | Median error | Range | Median map |
| --- | --- | --- | --- | --- |
| A's mask on clip C | 3 | 0.19 % | 0.10 to 0.34 % | 14.3 s |
| C's mask on clip A | 3 | 0.19 % | 0.13 to 0.23 % | 28.9 s |
| A's mask on clip D | 3 | 0.16 % | 0.15 to 0.23 % | 14.6 s |
| D, tighter mask | 3 | 0.21 % | 0.20 to 0.21 % | 4.5 s |
| D, extra mask over the gun and hand | 6 | 0.36 % | 0.12 to 0.71 % | 5.2 s |
| D, twice the points per frame | 3 | 0.22 % | 0.12 to 11.44 % | 7.3 s |

Flaw: "A's mask on clip D" was run twice under the same run names, so the first set (all 7.6 s
maps) was overwritten. The row shows only the second set and probably looks better than it is.

None of the ideas for clip D clearly helped.

## Why clip D stays hard

The longest map starts at about 9 s and ends at about 16.5 s or 26.7 s in almost every run,
whatever the mask or setting. The frames at those moments show a close-up of a plain brown wall
(all three moments) and smoke (about 26.7 s). The gun and hand are always in the lower right and
are also in the clean twin, but hiding them did not help. At 30 s the picture switches to another
player, so a map has to restart. The tracker starts a fresh map about every 4 s (12 to 16 maps in
60 s). Even the clean twin only reaches 14.7 s.

## Limits and next steps

Limits: ORB-SLAM3 only; three clips; 3 to 6 runs per condition; only the longest map is scored;
bad runs happen (C new mask 1 of 6 at 1.38 %, D no mask 1 of 3 at 11.62 %, D more points 1 of 3 at
11.44 %); the cause (a fixed HUD fools the tracker) is a guess.

Next steps:

- A teammate with an NVIDIA GPU runs DPVO and DPV-SLAM with these masks (`--share 0.15`). With the
  older, larger masks this was already done on 24 November: [results](results_night2.md).
- Test the cause: paste a fixed HUD on a clean clip and see whether the error rises.
- Rerun A's mask on D with new run names; run clips B and B2 too.
- For D, cut the clip at the 30 s camera switch and treat the halves as separate clips.

## Files

- `scripts/orbslam3_hud/patch_orbslam3_mask_v2.py` the better mask patch
- `scripts/orbslam3_hud/score.py` error against the true path
- `scripts/orbslam3_hud/helpers.sh`, `summary.py`, `table.py`, `gun_mask.py` run and collect runs
- `masks/` the masks used (clipA, clipC, clipD, clipD gun)
- `truepaths/` true paths from the replay (timing corrected, `_raw` = not corrected)
- `results/orbslam3_hud/summary_by_condition.csv` all conditions; `per_run_ate_seen.csv` per run
- `results/orbslam3_hud/graphs/` the two graphs
- `configs/cs2_orb_more.yaml.NOTE` the settings change used for the "more points" test

## How to repeat one run

Run these from the working folder that holds the clip frames and the `*_gt.tum` files
(`~/cs2` on the author's machine). The ORB-SLAM3 folder is `~/ORB_SLAM3`.

```
source helpers.sh
python3 patch_orbslam3_mask_v2.py ~/ORB_SLAM3     # once; then rebuild with: cd ~/ORB_SLAM3/build && make -j4 mono_tum
export ORB_SLAM3_MASK=$HOME/cs2/masks/clipA_hud.png
run_orb clipA clipA_maskv2_r1
unset ORB_SLAM3_MASK
python3 score.py clipA clipA_maskv2_r1
```

Use a new run name each time (`_r1`, `_r2`, ...) so that earlier runs are never overwritten.
