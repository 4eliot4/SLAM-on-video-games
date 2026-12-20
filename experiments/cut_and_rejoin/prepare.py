"""Put the frames and the true positions where Shivamm's mpov.py expects them. The true positions are only used for scoring. They come without the view
direction, so every rotation error that mpov.py prints is meaningless here."""
import csv
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
P = ["esco", "allganja", "vovchik"]
names = {}
gt = {}
for r in csv.DictReader(open(f"{HERE}/data/replay.csv")):
    gt.setdefault(r["player"], []).append([float(r[k]) for k in ("time_s", "x_m", "y_m", "z_m")])
os.makedirs(f"{HERE}/gt", exist_ok=True)
for p in P:
    s = f"r03_CT_{p}"
    d = f"{HERE}/frames/{s}"
    if os.path.isdir(f"{HERE}/images/{p}"):
        os.makedirs(d, exist_ok=True)
        for f in sorted(os.listdir(f"{HERE}/images/{p}")):
            ms = round((int(f[:6]) + 4) / 60 * 1000)          # frame i of a recording shows time (i + 4) / 60 s
            os.rename(f"{HERE}/images/{p}/{f}", f"{d}/t{ms:06d}.jpg")
        os.rmdir(f"{HERE}/images/{p}")
    fs = sorted(f for f in os.listdir(d) if f.endswith(".jpg"))
    names[p] = [f"{s}/{f}" for f in fs]
    t = np.array([int(f[1:7]) / 1000 for f in fs])
    with open(f"{d}/frames.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["name", "t", "clean"])
        w.writerows([n, f"{x:.6f}", 1] for n, x in zip(names[p], t))
    g = np.array(gt[f"CT_{p}"])
    assert g[0, 0] <= t[0] + .01 and g[-1, 0] >= t[-1] - .01, (p, g[0, 0], t[0], g[-1, 0], t[-1])
    xyz = [np.interp(t, g[:, 0], g[:, k]) / 0.0254 for k in (1, 2, 3)]          # metres to game units
    np.savetxt(f"{HERE}/gt/m01_r03_CT_{p}_gt.tum", np.column_stack([t, *xyz, 0 * t, 0 * t, 0 * t, 0 * t + 1]), fmt="%.6f")
