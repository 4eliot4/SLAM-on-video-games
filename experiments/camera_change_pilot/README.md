[Front page](../../README.md) · [All parts](../README.md) · [Wiki](../../wiki/Home.md)

# When the video switches to another player: camera-change preparation and GT boundary regression

- **Question:** After a death, the video can jump to another player. Is a clip cut cleanly at that moment, with the right true path on each side?
- **Result (6 December):** Not at first. One row of the wrong player made the true path of the second half 31.6 % too long. The cut script is fixed, and six checks on the real files pass.
- **In the project:** Every percentage of a path length needs the right path. The final maps avoid the switch altogether: every clip ends just before the player's death.

## About this part

6 December 2026. Built on the [HUD-mask part](../cs2_slam/docs/results_hud_orbslam3.md) at commit `7edc1559b528a878fb519a936b7791479eecdbd7`, including the main part's `cuts.py`. This fixes GT-boundary selection in that splitter and adds a safe preparation tool; it does **not** claim improved SLAM or real-video cut detection.

## What ran

`check_boundary.py` executes the pinned original and the patched `cuts.py split` against the actual D/D2 GT files. It supplies 900 placeholder frame paths and stubs image decoding, using explicit fixture split frames 450, 451 and 452 at 15 fps. These are software regression fixtures, not verified video annotations. D and D2 have identical GT; their results are not independent measurements. The regression verifies the source GT and original code hashes before comparing outputs.

The GT contains two different player positions at the same corrected timestamp, **30.033333 s**, at source rows 1921 and 1922. The old splitter uses `time >= boundary` for the second segment, which can include both rows. The small fix in `experiments/cs2_slam/scripts/cuts.py` keeps the row index of the identified jump and selects rows on each side. The new preparation tool also splits by player row identity before applying the image interval. It preserves coordinates and records how to restore the original clock.

For the fixture split before frame 451:

| Check, second segment | Original split | Player-preserving split |
|---|---:|---:|
| Wrong-player GT rows | 1 | 0 |
| Duplicate timestamps | 1 | 0 |
| GT path length, game units | 4,785.09 | 3,635.31 |

The extra 1,149.78 units are the distance between different players. Counting this gap inflates this segment's path-length denominator by **31.63%**. This is a denominator error in the tested preparation, not a measured improvement in tracking. The earlier whole-clip audit's 18.63% refers to a different denominator: the sum of both players' entire paths.

Frame-450 fixtures also expose the issue. At frame 452, the shared endpoint is outside the retained time window and both methods agree. All six real-GT cases pass after preserving player identity. Checks also cover output reuse, invalid inputs, original-clock restoration, position preservation, and synthetic image fixtures for detector plumbing. The latter are not evidence of real-video detection accuracy.

![GT boundary regression](figures/boundary_selection.png)

This does not establish that the published longest-map scores of the [HUD-mask part](../cs2_slam/docs/results_hud_orbslam3.md) are wrong: those maps may not cross the switch or use these split GT files. No actual trajectory was rescored here.

## Reproduce

Python with NumPy, OpenCV and Matplotlib is required; the exact environment used is listed in `requirements-lock.txt`.

```bash
python experiments/camera_change_pilot/check_boundary.py
python experiments/camera_change_pilot/figures/plot_boundary.py
```

Outputs: `results/boundary_regression.json`, plus PNG and SVG figures. The check creates temporary files and removes only its own temporary directory. It does not modify GT or source code while running. The original splitter is loaded read-only from the pinned Git object, so the check needs a full clone, not a ZIP download. The fixed splitter is [`cuts.py`](../cs2_slam/scripts/cuts.py).

## Prepare actual frames when available

Frame filenames must sort chronologically, with one PNG per frame at the stated constant fps. The tool writes absolute symlinks, two TUM-style sequence folders (`before` and `after`), `rgb.txt`, source-frame/GT-row manifests, and `split_metadata.json`. Inputs are read-only; an existing output directory is refused. Symlinks require the source frames to remain available on the same machine.

First inspect the video and set `CUT_FRAME` to the **1-based first frame after the cut**. Do not assume 451 from the regression fixture. Set `FRAMES_DIR` to the actual extracted D2 directory and choose a fresh `OUT_DIR`.

```bash
python experiments/camera_change_pilot/prepare_cut.py \
  --frames "$FRAMES_DIR" --output "$OUT_DIR" --fps 15 \
  --first-after-frame "$CUT_FRAME" \
  --gt experiments/cs2_slam/truepaths/clipD2_gt.tum \
  --gt-first-after-row 1922
```

For automatic detection, omit `--first-after-frame` and use a fresh output directory. The detector uses images only and keeps the grayscale-change/local-median threshold of 4 of `cuts.py` and handling of nearby strong changes. No GT is read until after the image cut has been chosen. It selects the strongest cut and assumes one player switch; multiple switches require an extension. `--gt-first-after-row 1922` is an evaluation label for these pinned GT files, not detector input. Wrong image splits can leave some image frames without same-player GT; retain and report that loss rather than assigning them another player's trajectory.

Each output subfolder is a TUM-style image sequence that can be supplied to the existing `mono_tum` runner. Keep the correct 960x540 camera configuration, save each run under a new name, and restore `original_clock_offset_s` when comparing to the full-clip run. This preparation tool does not launch or patch ORB-SLAM3.

## Next experiment

Compare full D2, manually split D2, and automatically split D2, first once for smoke checks and then three repeats. Measure per-frame pose coverage (requires per-frame tracking logs), recovery time, map fragmentation, per-player common-window error, and wall time. Only exported keyframes cannot establish per-frame coverage. Run no-cut controls to expose false detections from flicks and smoke. Then repeat on masked D. See [protocol](plan/experiment-protocol.md).

Status: the pictures of D2 are not in this repository, videos are shared separately ([dataset notes](../cs2_slam/docs/dataset.md)). Detection on the real D2 and the SLAM comparison were not run.

## What it builds on

- [HUD-mask part](../cs2_slam/docs/results_hud_orbslam3.md): the corrected true paths from the replay, and the masks.
- [Main part](../cs2_slam/README.md): the original cut detector, the split utility and the benchmark. The visual detector here adapts its `changes()`; it is not a new detector.
- [Zoom test](../zoom_pose_pilot/README.md): the earlier experiment on changes of the camera.
- New here: the regression test of the boundary, the preparation that keeps each player's rows together, the manifests, and the protocol for the camera switch. Prepared with Codex assistance.
