[Front page](../../../README.md) · [All parts](../../README.md) · [This part](../README.md) · [Wiki](../../../wiki/Home.md)

| Figure | Data | Type | Source | Script | Outputs |
|---|---|---|---|---|---|
| GT boundary selection | results/boundary_regression.json | Actual repository GT with a software-only frame-boundary fixture | HUD commit 7edc1559b528a878fb519a936b7791479eecdbd7; D/D2 GT and existing cuts.py | figures/plot_boundary.py | boundary_selection.png, boundary_selection.svg |

This figure concerns data preparation. No decoded CS2 images, cut-detection accuracy, or new SLAM trajectories are represented. The fixture has 900 frames at 15 fps and an explicit split before frame 451; that split frame has not been checked against the missing video.
