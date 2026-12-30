[Front page](../../../README.md) · [All parts](../../README.md) · [This part](../README.md) · [Wiki](../../../wiki/Home.md)

| Table | Purpose | Rows | Metrics | Data source |
|---|---|---|---|---|
| Boundary regression JSON | Verify GT preparation | D/D2 x fixture split frames 450,451,452 | wrong-player rows, duplicate times, second-segment path length | actual pinned GT, executed original and corrected code |
| Future SLAM comparison | Evaluate camera-switch handling | clip x full/manual/automatic x repeat | per-frame coverage, recovery delay, maps, per-player RMSE, matched-span path, wall time | actual runner logs only |

Regression is deterministic, so no mean/std over repeated identical data. D and D2 share exactly the same GT and are not independent replications. For future SLAM runs, report every repeat, median and min/max; common-window comparisons require comparable pose coverage. No placeholder metric values are fabricated.
