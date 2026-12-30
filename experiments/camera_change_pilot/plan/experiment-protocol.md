[Front page](../../../README.md) · [All parts](../../README.md) · [This part](../README.md) · [Wiki](../../../wiki/Home.md)

# Camera changes: protocol

Status: preparation and ground-truth regression check. D2 image-based detection and SLAM comparisons have not run.

## Data and split

Use the team's D2 clean clip first (960x540, 15 fps), then D with one fixed HUD mask. Check the visual switch frame manually; the GT boundary at 30.033333 s includes the team's +2/60 s timing correction and is not an image annotation. Keep player identity by source row: rows 1–1921 and 1922–3842 in the pinned D/D2 GT. Both endpoint rows have the same timestamp. Do not interpolate between players.

## Comparisons

1. Full clip, default tracker behaviour.
2. Manual image-annotated cut, separate runs of the two halves.
3. Automatic cut, using the existing frame-change detector of `cuts.py`; separate runs of its output halves.

Keep image preparation, tracker settings and masks identical. First do a smoke run, then three repeats per condition, with unique output names. A split condition has two tracker invocations per repeat. Restore original timestamps before comparing conditions. Ground truth labels are used for scoring only; automatic visual detection must not read GT. Splitting GT by player and splitting images by detected cut are separate operations.

## Metrics

- Pose-output coverage across the full sequence, also checking whether poses are correct. Saved keyframes alone cannot measure frame-level coverage: record per-frame tracking state or explicitly report keyframe coverage instead.
- Missing-pose duration, number of maps, and delay from switch to successful reinitialization. Report failure to reinitialize.
- Sim3-aligned trajectory RMSE per player, plus the error/path ratio excluding cross-player jumps. Compare the same time windows and also report how much of each window was covered.
- Cut timing error in frames and false cuts on no-cut clips (B2/C2), including flicks, smoke and low-texture views. Report misses and false positives separately; one switch is not a general detection benchmark.
- Wall-clock time including detector and both tracker runs; report hardware, versions and settings. No efficiency claim yet.

## Ablations and boundaries

Manual vs automatic isolates detector errors; full vs manual tests explicit restarts. Clean D2 then masked D tests interaction with HUD handling. This does not establish map merging, relocalization in a previous map, or cross-game robustness. Separate Sim3 alignment of each segment is deliberately not a shared-map test. No XAI contribution is claimed.

## Completed regression check

Execute the original `cuts.py split` on temporary placeholder file links with a stubbed image-change function, using the real pinned D/D2 GT and an explicit fixture boundary before frame 451 of 900 at 15 fps. This tests GT selection, not visual detection. Compare with row-preserving selection; check zero wrong-player rows, strictly increasing timestamps within each segment, exact position preservation, and timestamp restoration. Vary the explicit fixture frame by ±1 as a boundary robustness check. Include a uniquely timestamped GT case and invalid-input/output-reuse checks.

The fixture image boundary is a reproducible software test setting, not a verified video cut annotation. Do not infer SLAM gains from this regression.
