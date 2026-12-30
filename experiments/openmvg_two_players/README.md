[Front page](../../README.md) · [All parts](../README.md) · [Wiki](../../wiki/Home.md)

# OpenMVG: two players in one offline reconstruction

- **Question:** Is it enough to give all pictures of two players to one classical reconstruction?
- **Result (17 December):** No. Each player alone is only 0.07 to 0.12 m off, but a quarter of the pictures is missing. Both together get 96 % of the pictures into one map, and that map is 5.23 m off.
- **In the project:** A second method that shows the same as our COLMAP runs with all players at once: map each player alone first, then join the maps. On the same pictures, our merge of single maps is 0.11 m off.

An offline baseline that runs on the CPU only: global structure from motion (OpenMVG) on the pictures of several players, scored against the camera positions from the game replay.

## Data

- **Players:** DEVIL 110 and berty in round 4. They are within 15 m of each other for 80 % of the 74 s in which both play, the most of the pairs we compared.
- **Pictures:** 297 per player, 4 per second, from 19.07 to 93.27 s (frames 1140 to 5592), 960 × 540, without HUD and weapon.
- **Camera:** pinhole without distortion, focal length 360 pixels, given to the method.
- **Run:** SIFT features (preset HIGH), all 176,121 pairs of pictures matched and filtered with the essential matrix, then OpenMVG's global pipeline. Matching took 91 s and the reconstruction 270 s.

## Results

The error is the RMSE of the camera positions after one alignment of the whole map.

| Run | Pictures placed | Error | Largest error |
|---|---:|---:|---:|
| DEVIL 110 alone | 213 of 297 (72 %) | 0.12 m (0.07 % of the path) | 0.3 m |
| berty alone | 230 of 297 (77 %) | 0.07 m (0.04 %) | 0.2 m |
| **Both in one reconstruction** | 571 of 594 (96 %) | **5.23 m** (2.67 % and 2.13 %) | 15 m |
| The same map, each player aligned alone | the same | 5.45 m and 3.82 m | 14.8 m |

The map of both players, split by what happens in the game:

| Pictures | Share | Error |
|---|---:|---:|
| Clean | 66 % | 3.47 m |
| Smoke, fire, flash or hit | 34 % | 7.54 m |

**The same two players and the same seconds in our merged maps** (one alignment for both players):

| Map | Pictures placed | Error | Largest error |
|---|---:|---:|---:|
| Our merge of 16 December (COLMAP player maps, joined by SIFT matches) | 567 of 594 (95 %) | 0.11 m | 0.44 m |
| Our final map of round 4, 29 December | 594 of 594 (100 %) | 0.13 m | 0.37 m |

## What we learned

- **Each path is wrong in itself, not only its place in the common map.** Giving each player an own alignment does not help (5.45 and 3.82 m).
- **A small reprojection error proves nothing.** It is about 0.6 pixels here, so the map agrees with itself, even where it is metres off.
- **Smoke and flashes make it worse** (2.2 times), but clean pictures are 3.5 m off too. This is one pair of players, so it is a hint and not a general result.
- **Alone, a quarter of the pictures is lost.** Both together place more pictures, but the map is metres off.

## Pipeline

1. `extract_frames.py VIDEO OUTDIR FIRST LAST STEP`: take every STEP-th decoded frame (FIRST to LAST), resized to 960 × 540.
   Rename the pictures to `<player>_f<frame>.jpg` in one flat folder.
2. `run_openmvg.sh IMAGE_DIR WORK_DIR`: SIFT features, matches, geometric filter, global SfM, camera centres to CSV
   (`openmvg_to_csv.py`). Camera model: pinhole, fx = fy = 360, cx = 480, cy = 270 (106.26° horizontal field of view).
3. `score_colmap.py CENTRES.csv name:gt.tum ... [--separate]`: one Sim(3) fit for all players. It prints, per player,
   the pictures with a pose, the RMSE in metres and in % of the path, and the worst error, and writes `aligned_paths.csv` and plots.
   `--separate` also fits each player alone. Use the percentages per player, not the line ALL
   (it divides by the sum of both paths).
4. `rte.py aligned_paths.csv 5 10`: relative translation error over 5 s and 10 s.
5. `stratify.py aligned_paths.csv name:flags.csv ...`: the error split by the flags of the dataset (clean, hazard, flashed, hit).

## Notes

- **True path:** positions from the replay only, made with [`gt_round.py`](../cs2_slam/scripts/gt_round.py). The rotation is not scored.
- **Time:** frame i (counted from 0) is at t = (i + 4) / 60 s on the clock of the round. Do not use ffmpeg's fps filter, it labels frames late.
- **Needed:** Python 3 with numpy, scipy, matplotlib and opencv-python-headless, and the OpenMVG programs on the PATH.
- **Limits:** one pair of players, one round, one run. The raw output of the run is not in this repository, only this summary.
