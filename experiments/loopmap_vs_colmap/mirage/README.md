[Front page](../../../README.md) · [All parts](../../README.md) · [This part](../README.md)

# Mirage • Joint visual reconstruction

Run in the existing r03 benchmark workspace with the same LoopMap checkpoint and installed dependencies. No model training. The scripts assume /workspace/vamr/bench/gt contains gt_round.py outputs in game units, and preload.py has populated /tmp/vamrfast from the r03 video frame plan. Restore the LoopMap checkpoint to /tmp/vamrfast/model.safetensors if needed. Never commit the weights.

From /workspace/vamr/mirage, use a fresh long directory and run in order.

    mkdir long && cd long
    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
    py=../../.venv/bin/python
    $py ../long.py
    $py ../match_long.py
    $py ../fit.py
    $py ../merge.py
    $py ../evaluate.py
    $py ../preview.py visual
    $py ../compact.py visual
    $py ../build.py   # optional replay-assisted baseline

The bundled matcher obtains player names from the long clips in the current folder. Use it only after all ten .npz files exist. It checks all 45 player pairs. Earlier pilot runs discovered the same names from the ten first-window caches. The pose-graph nodes are the ten complete sequences. No cross-player temporal synchronization or start position is supplied to the visual matcher.

long.py samples the 4 fps source cache at 2 fps during the first 12 seconds then 1 fps plus the last cached frame. It runs one adaptive LoopMap reconstruction per player. Scene points are sampled every third pixel in each direction and retained if at least two neighboring frames agree in depth within 2.8%. Features are SIFT descriptors with L1 normalization and a square root (RootSIFT). Their 3D locations are sampled from predicted point maps.

match_long.py selects a subset of views within each route, matches descriptors on GPU, and filters via reciprocal matching, similarity and ratio tests. fit.py estimates pairwise 3D similarities from random three-point samples and robust inlier refinement. merge.py keeps links with matches across multiple views and 3D cells, initializes a spanning tree and jointly minimizes 3D disagreement with a soft L1 loss. This follows the map-merging idea of [`mpov.py`](../../cs2_slam/scripts/mpov.py) with LoopMap point correspondences. It does not use that script's COLMAP track database.

visual_raw.npy contains ten row-vector local-to-root transforms before replay fitting. Node order is alphabetical by player ID. Points use [x,y,z,1] @ T. For visual/transforms.npy a SINGLE further similarity on all estimated camera positions converts to the replay coordinate frame. This shared transform gives metric scale, orientation and location and cannot move one player independently. The reference is interpolated at the sampled recording times. Reported camera errors are in-sample after alignment, not tests against ground-truth surfaces. The optional replay_assisted directory instead fits ten separate transforms and is not evidence of merging.

Display filters crop height to (-12,10) m in replay coordinates and retain points within 22 m of an estimated camera. A 5.5 cm voxel grid and a neighborhood test reduce duplicates and isolated speckles. Long route links above 9 m are omitted from the drawing only. The CSV and accuracy scores retain all poses. Static geometry may still contain ghost players, holes or duplicated walls.


## Refined ten-player version

We saw a distorted route on T_urugvay and a large isolated pose error on T_logga. The following second experiment targets those two players on the same data. Run from the mirage folder after the original ten-player run. Use fresh pieces and refined folders.

    mkdir pieces refined
    cd pieces
    $py ../split.py
    cd ../refined
    $py ../stitch.py
    mkdir -p matches
    for f in ../long/matches/[0-7]_[0-7].npy; do ln -s "../../long/matches/${f##*/}" matches/; done
    $py ../match_long.py
    $py ../fit.py
    $py ../joint.py
    $py ../evaluate.py
    $py ../compare.py
    $py ../preview2.py visual
    $py ../compact.py visual

Use the same py=../../.venv/bin/python as above. The links reuse the unchanged 28 pairs. split.py runs three overlapping, approximately 37 s sections sampled at 2 fps plus a final cached frame. stitch.py aligns neighboring sections using initial camera-centre similarity fits and robust refinement from 3D points corresponding to the same image pixels on 19 overlapping images. It keeps one pose per time. joint.py adds a Cauchy refinement to the original soft-L1 graph fit. The evaluation compares on shared timestamps, refitting a single global similarity for each version. This is exploratory on one round. The results cannot isolate the contribution of each change.

The compact.bin transport is for the optional downloadable derivative. Copy compact.bin and paths.csv alongside unpack.py and run python3 unpack.py. The compact export samples 12 cm cells and rounds positions to 1 cm. The full PLYs on RunPod use 5.5 cm cells.
