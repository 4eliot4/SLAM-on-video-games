#!/usr/bin/env python3
"""Relative translation error (RTE) from aligned_paths.csv (written by score_colmap.py).
usage: python3 rte.py aligned_paths.csv [WINDOW_S ...]      default windows: 5 10
For every pair of frames of one player that are WINDOW_S seconds apart and both have a pose,
compare the estimated displacement with the true displacement."""
import sys, csv, numpy as np
from collections import defaultdict
f = sys.argv[1]; wins = [float(a) for a in sys.argv[2:]] or [5.0, 10.0]
P = defaultdict(list)
for r in csv.DictReader(open(f)):
    P[r['player']].append([float(r[k]) for k in ('t_s','est_x','est_y','est_z','gt_x','gt_y','gt_z','error_m')])
for p in P: P[p] = np.array(sorted(P[p]))
# sanity: error_m must equal |est-gt| (then positions are in metres)
for p, a in P.items():
    d = np.linalg.norm(a[:,1:4]-a[:,4:7], axis=1)
    if np.abs(d-a[:,7]).max() > 0.05: print(f"WARNING {p}: error_m does not match positions, check units")
print(f"{'player':8s} {'window':>7s} {'pairs':>6s} {'RTE rmse m':>11s} {'median m':>9s} {'% of true move':>15s} {'worst m':>8s}")
tol = 0.13
for w in wins:
    allE, allD = [], []
    for p, a in P.items():
        t = a[:,0]; E = []; D = []
        for i in range(len(a)):
            j = np.searchsorted(t, t[i]+w)
            for k in (j-1, j):
                if 0 <= k < len(a) and abs(t[k]-t[i]-w) <= tol:
                    de = a[k,1:4]-a[i,1:4]; dg = a[k,4:7]-a[i,4:7]
                    E.append(np.linalg.norm(de-dg)); D.append(np.linalg.norm(dg)); break
        E = np.array(E); D = np.array(D)
        if len(E)==0: print(f"{p:8s} {w:6.0f}s  no pairs"); continue
        print(f"{p:8s} {w:6.0f}s {len(E):6d} {np.sqrt((E**2).mean()):11.2f} {np.median(E):9.2f} {100*E.sum()/max(D.sum(),1e-9):14.1f}% {E.max():8.2f}")
        allE += list(E); allD += list(D)
    if allE:
        E = np.array(allE); D = np.array(allD)
        print(f"{'ALL':8s} {w:6.0f}s {len(E):6d} {np.sqrt((E**2).mean()):11.2f} {np.median(E):9.2f} {100*E.sum()/max(D.sum(),1e-9):14.1f}% {E.max():8.2f}")
