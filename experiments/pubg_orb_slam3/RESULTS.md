[Front page](../../README.md) · [All parts](../README.md) · [This part](README.md) · [Wiki](../../wiki/Home.md)

# Results and limitations

See the [README comparison table](README.md#watch-the-results) and [machine-readable comparison](results/comparison.json).

## Measurement definitions

Tracking OK is upstream tracking state `2`, divided by all input frames, including initialization. It indicates the tracker's internal status, not trajectory accuracy. Observed map IDs are not equivalent to reset counts: initialization can reset within one map.

Run time includes vocabulary loading, image reads, processing, diagnostic writes, playback pacing where applicable, and shutdown. It excludes installation, compilation, source acquisition, and preview rendering. Per-call tracking latency excludes several end-to-end costs.

## Observations

- Initial clip: initialized at approximately 1.57 s, started losing tracking at 10.13 s, created a new map at 13.17 s, and did not initialize again.
- Walking with HUD: initialized at approximately 0.13 s and then continuously reported Tracking OK.
- Cropped walking: lost tracking again around 5.63 s; tracking in a new map began around 8.83 s and continued to the end.

The approximate minimap region is `x >= 810, y >= 390` in the 960 × 540 input. For the walking run, 33,882 of 63,959 map-associated feature observations in Tracking OK frames fall in this region (52.97%). After 3 s, 32,302 of 43,598 do so (74.09%). Repeated observations count repeatedly; the rectangle is not an exact semantic segmentation.

The cropped input retains `x=0:960, y=60:390`, producing 960 × 330 frames. The principal point changes from `cy=270` to `cy=210`; focal lengths and `cx` remain unchanged. The crop removes the minimap, bottom status bar, and much of the top overlay, but not every interface element. It also changes scene coverage and adds a JPEG re-encoding step.

## Limits

- One run per setting, from one source video.
- The initial and walking clips overlap by about six seconds and initialize at different points; they are not independent samples.
- Horizontal field of view is assumed to be 90 degrees, with centered principal point, square pixels, and zero distortion. A 103-degree configuration exists but was not tested.
- No ground-truth poses; no ATE or RPE evaluation.
- Arbitrary monocular scale and independent coordinate systems across maps.
- Diagnostic previews are rendered offline; they are not live viewer recordings.
- No claim of superiority over another method or of research novelty.

## Output guide

The recorded result directories include `summary.json`, `tracking.csv`, `features.jsonl`, `run.log`, `run_metadata.json`, `keyframes.csv`, `map_points.csv`, `trajectory_largest_map_euroc.txt`, and `diagnostics.png`. The diagnostic replay videos remain in the original repository and are linked from the [README](README.md#watch-the-results); they are not duplicated in this team copy. New local runs can generate their own `tracking_preview.mp4` using the reproduction commands.

The official largest-map trajectory export uses nanosecond timestamps. Frame-level tracking CSV uses the runner's relative timestamps. Check conventions before evaluation or comparison.
