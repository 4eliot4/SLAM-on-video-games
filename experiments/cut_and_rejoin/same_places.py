"""Do two separate COLMAP runs fail at the same moments? Breaks in the short windows of the LoopMap part (break_check.py) against the
times where the main part's SIFT solo maps of round 4 (15-16 December) start or end a piece (from merge_sift_r03_edges.csv)."""
import csv
import re

import numpy as np

import break_check as bc

pieces = {}
with open(f"{bc.HERE}/../cs2_slam/results/night3_2026-12-16/eval/merge_sift_r03_edges.csv") as f:
    for r in csv.DictReader(f):
        for k in ("piece_a", "piece_b"):
            m = re.match(r"r03_(\S+) (\d+)-(\d+) s", r[k])
            pieces.setdefault(m[1], set()).add((int(m[2]), int(m[3])))
W = bc.windows("colmap")
events, span = [], {}
for w, (t, x, y) in W.items():
    p = w.rsplit("_", 1)[0]
    a, b = span.get(p, (1e9, -1e9))
    span[p] = (min(a, t[0]), max(b, t[-1]))
    if bc.piecewise_ate(x, y, [])[0] > bc.BAD:
        last = -9
        for i in bc.find_breaks(t, x):
            if t[i] - last > 1.01:
                events.append((p, t[i]))
            last = t[i]
edges = {p: sorted({q for s in pieces[p] for q in s if span[p][0] + 2 < q < span[p][1] - 2}) for p in pieces}
near = lambda p, q, tol: min((abs(q - e) for e in edges[p]), default=99) <= tol
for p, q in events:
    print(f"{p:12s} break {q:5.1f} s   nearest piece edge of the other run: "
          f"{min(edges[p], key=lambda e: abs(e - q)) if edges[p] else '-'}")
rng = np.random.default_rng(0)
for tol in (1, 2):
    hit = sum(near(p, q, tol) for p, q in events)
    sim = np.array([sum(near(p, rng.uniform(span[p][0] + 2, span[p][1] - 2), tol) for p, _ in events) for _ in range(20000)])
    print(f"within {tol} s: {hit} of {len(events)}; at random times {sim.mean():.1f} on average, "
          f"as many or more in {100 * (sim >= hit).mean():.2f} % of 20000 tries")
