[Front page](../../README.md) · [All parts](../README.md) · [Wiki](../../wiki/Home.md)

# Can zoom be mistaken for forward motion?

- **Question:** When a player looks through a scope, the picture zooms. Does the method then think that the player walks forward?
- **Result (5 December):** Yes, if the method does not know about the zoom: at 1.2× the camera is placed wrong by 6.8 % of the scene depth. With the right focal length the error is gone. A zoom that is wrong by 1 % still costs 0.5 %.
- **In the project:** It shows why pictures seen through a scope are left out of all our maps.

## In short

A short CPU experiment on the reconstruction of the [first COLMAP map](../colmap_first_map/README.md).

**Result:** ignoring an injected zoom changes the fitted camera position. Correcting the known focal-length change recovers the original pose numerically. A fronto-parallel plane can explain zoom as forward motion with almost zero reprojection error. A mixed-depth scene generally exposes the mismatch through a larger residual.

**Scope:** this is a controlled **2D–3D pose-estimation (PnP) pilot**, using stored COLMAP correspondences. It does not run ORB-SLAM3, track transformed video, estimate an unknown zoom, or measure game-ground-truth trajectory error. Exact compensation is an oracle sanity check, not a new method.

![Zoom pose pilot](results/zoom_pilot.png)

Lines show medians and shaded regions show interquartile ranges over valid pose fits. Frames come from one clip and are correlated; the bands are not confidence intervals. Invalid fits are counted separately below. Panel C is descriptive: it does not establish a causal depth-diversity relationship. Panel D is an independent synthetic control.

## What was reused

- The [first COLMAP map](../colmap_first_map/README.md), commit `86d706957425309d239a1e115bb59faba288ae8c`.
- [`selected_sparse`](../colmap_first_map/selected_sparse): 89 registered images and 21,930 landmarks, from a 17.75-second CS2 clip sampled at 5 fps.
- The saved camera is `SIMPLE_PINHOLE`, 960 × 540, `f = 359.96075375564266`, `cx = 480`, `cy = 270`. We use the refined value from `cameras.txt`, not a guessed 90-degree field of view.
- Only `cameras.txt`, `images.txt`, and `points3D.txt` are needed. Their SHA-256 hashes are in [`metadata.json`](results/metadata.json). No video, image dataset, dense reconstruction, GPU, or new model download is required.

The script reads the model from that folder, so nothing is copied.

## Experiment 1: frozen view, injected zoom

For each of the 89 camera views independently, keep the 3D landmarks and physical camera pose fixed. Transform its observed feature coordinates about the principal point:

`u_zoom = c + zoom * (u - c)`

This corresponds to a centered crop-and-resize zoom at the coordinate level. Test zoom factors 1.00, 1.05, 1.10, 1.20, and 1.50 with:

1. **Fixed K:** keep the original focal length.
2. **Known zoom K:** multiply `fx` and `fy` by the injected factor; keep the principal point unchanged.
3. **Zoom underestimated by 1%:** use `0.99 * zoom` for the focal scaling at non-unit zooms. All modes share the correct 1× control.

Retain mapped observations with positive depth, original reprojection error ≤2 pixels, and coordinates still inside the image at the largest zoom. Sample at most 600 deterministically per view, and reuse the identical subset for every condition. This holds visibility and correspondences constant; it does not model loss of features after image resampling. No explicit semantic HUD mask is applied.

Fit a no-zoom baseline pose on that subset. Use it to initialize each iterative PnP fit, followed by LM refinement. This favorable initialization isolates calibration sensitivity and is not a real tracking pipeline. No RANSAC or outlier rejection is performed after injecting zoom: high-residual fits remain visible in the report. Fits with nonfinite projections or any selected point behind the camera are invalid.

The principal metric is `100 * ||C_zoom - C_baseline|| / median landmark depth`, where `C = -R.T @ t`. It is scale invariant. It is **not ATE, not a percentage of path length, and not meters**. The no-zoom fit differs slightly from the original COLMAP pose because of feature filtering/subsampling; its median center difference is 0.0089% of scene depth. The paired metric removes that baseline discrepancy.

| Zoom | Valid fixed-K fits | Fixed-K median false displacement (% depth) | Fixed-K median residual (px) | Known-zoom median residual (px) |
|---|---:|---:|---:|---:|
| 1.00× | 89/89 | ≈0 | 0.543 | 0.543 |
| 1.05× | 88/89 | 2.316 | 5.046 | 0.570 |
| 1.10× | 88/89 | 4.249 | 10.632 | 0.598 |
| 1.20× | 87/89 | 6.774 | 22.834 | 0.652 |
| 1.50× | 83/89 | 10.969 | 59.399 | 0.815 |

All 445 known-zoom fits and all 445 imperfect-compensation fits are valid. Known-zoom compensation changes the camera center by less than 0.00001% of median depth in every case. This is expected algebraically: it preserves the original camera rays. Residuals scale with zoom because the measured feature noise is enlarged too.

With a 1% underestimate of the zoom, median false displacement is about **0.504% of scene depth** at every non-unit zoom; at 1.2× the median residual is **1.338 pixels**. Thus calibration precision matters even after approximate compensation.

At 1.2× with fixed K, the median fraction of correspondences within 2 pixels is only **1%**. A robust SLAM tracker may reject such a fit or lose tracking rather than accept the displayed displacement. The numbers above are optimizer behavior, not proof that a particular SLAM system would output these poses.

## Experiment 2: independent controls with known geometry

Generate 600 points on a fronto-parallel plane at depth 8, then a second set with depths uniformly distributed from 4 to 12. Test a stationary camera and a camera translated forward by one unit, at 1×, 1.2×, and 1.5× zoom, with fixed or compensated K: **24 cases**.

For a plane at depth `Z`, true forward translation `d`, and zoom `s`, the wrong-intrinsics solution is exactly:

`estimated_forward = Z - (Z - d) / s`

| Scene and motion, 1.2× zoom | True forward | Fixed-K estimate | Fixed-K residual (px) | Corrected estimate |
|---|---:|---:|---:|---:|
| Plane, stationary | 0 | 1.333 | <0.00001 | ≈0 |
| Plane, moving | 1 | 2.167 | <0.00001 | 1.000 |
| Mixed depths, stationary | 0 | 1.014 | 8.864 | ≈0 |
| Mixed depths, moving | 1 | 1.778 | 11.788 | 1.000 |

These units are synthetic, unrelated to the arbitrary scale of the COLMAP map. Exact plane predictions and corrected motion recovery are checked with assertions. The corrected model preserves genuine forward motion in this synthetic control; it does not simply force every estimate to zero.

## Reproduce

From the repository root:

```bash
python3 -m venv .venv-zoom
.venv-zoom/bin/python -m pip install -r experiments/zoom_pose_pilot/requirements-lock.txt
.venv-zoom/bin/python experiments/zoom_pose_pilot/run_pilot.py
```

The measured local run took about **5 seconds including Python imports**, with a warm font cache, on macOS arm64; Python 3.14.3, NumPy 2.5.5, OpenCV 5.1.0, Matplotlib 3.11.2. Initial dependency installation and first-use font-cache generation are excluded from that runtime. `run.log` contains the timed run; metadata records analysis time excluding imports. Hardware and install times vary.

Outputs include all 1,335 per-view cases (including 10 invalid fits), aggregate CSV, synthetic-control CSV, source hashes, environment versions, PNG/PDF figure, and the run log. Failures are not silently replaced with zeros. The analytical and ray-invariance checks run automatically.

## What to do next

For the next real-video test, take a short clean clip already supported by the [main part's pipeline](../cs2_slam/docs/runbook.md). Initialize the map on an unchanged prefix, then compare: frozen image without zoom; the same frozen image with zoom; genuine motion without zoom; genuine motion with zoom. Use a gradual zoom ramp and report false displacement, tracking losses, map resets, and relative pose error separately. Use replay ground truth only for evaluation.

Start with known zoom factors as an oracle ablation. For a tracker with fixed intrinsics, inverse-warp the zoomed image into its original coordinate system and supply an explicit valid-pixel mask; do not treat missing border pixels as real scene texture. For per-frame-intrinsics tracking, update both the projection and feature-normalization paths consistently. Only after these controls work should we try estimating zoom from images.

This is a small complement to the team's HUD, cut detection, and map-merging work. It should not expand the project into a new dataset or replace the shared-map deliverable. One clip, reused landmarks, oracle correspondence, and oracle initialization do not establish generalization or a benchmark improvement. The reconstruction is not independent ground truth, and no real weapon-scoping event has been evaluated.

## References

- [Source commit of the reconstruction](https://github.com/4eliot4/SLAM-on-video-games/tree/86d706957425309d239a1e115bb59faba288ae8c).
- [Benchmark and scripts of the main part](https://github.com/4eliot4/SLAM-on-video-games/tree/bf6f8a6ba1e57d9bf6cc200123e5fc5c4bfdd3c9/experiments/cs2_slam), as they were then.
- [COLMAP pose and text-file conventions](https://colmap.github.io/format.html).
- [OpenCV camera model and pose estimation](https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html).

Implementation and report prepared with AI coding assistance; empirical values were generated by the included script.
