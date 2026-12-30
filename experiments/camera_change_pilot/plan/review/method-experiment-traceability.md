[Front page](../../../../README.md) · [All parts](../../../README.md) · [This part](../../README.md) · [Wiki](../../../../wiki/Home.md)

| Contribution | Method | Experiment | Output | Allowed claim | Status |
|---|---|---|---|---|---|
| Preserve player identity at a shared timestamp | Row-based GT segmentation before time-window selection | Execute original splitter, patched splitter and safe preparer on real D/D2 GT with fixture frame boundaries | boundary_regression.json / boundary figure | Fixes the tested wrong-player endpoint selection | Passed six cases; D/D2 GT identical |
| Make camera-switch experiment reproducible | Explicit manual or existing visual cut detector; output manifests and original-clock offsets | Preparation smoke checks | manifests, tests | Preparation works on checked fixtures | Passed; real CS2 frames unavailable |
| Improve tracking after a camera switch | Compare full, manual-split, automatic-split SLAM | D2 first, masked D later; 3 repeats | future comparison CSV | No improvement claim until run | Not run: images unavailable |
| Diagnose zoom ambiguity | The PnP pilot on the first COLMAP map | The [zoom part](../../../zoom_pose_pilot/README.md) | prior figure and CSV | Controlled geometric effect; not end-to-end SLAM | Previously completed |
