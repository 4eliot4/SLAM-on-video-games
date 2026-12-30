# score.py: error of ORB-SLAM3's biggest map against the true path, as the README does it:
# the run is fitted to the true path with one rotation, one shift and one scale (Sim(3)), then
# ATE = root-mean-square distance of the camera positions, shown in game units and as a % of the
# true path length over the stretch the map covers.
# Usage, from ~/cs2:  python3 score.py clipA clipA_plain_r1 clipA_plain_r2 ...
#   (reads <clip>_gt.tum and results/<run>_big.txt; ORB-SLAM3 times in nanoseconds)
import sys, os
import numpy as np

def umeyama(src, dst):
    ms, md = src.mean(0), dst.mean(0)
    S, D = src - ms, dst - md
    U, sig, Vt = np.linalg.svd(D.T @ S / len(src))
    E = np.eye(3)
    E[2, 2] = np.sign(np.linalg.det(U @ Vt))
    R = U @ E @ Vt
    s = (sig * np.diag(E)).sum() / S.var(0).sum()
    return s, R, md - s * R @ ms

def score(clip, run, tol=0.02, res=os.path.expanduser("~/cs2/results")):
    gt = np.loadtxt(f"{clip}_gt.tum")
    f = f"{res}/{run}_big.txt"
    try:
        r = np.loadtxt(f, comments="#", ndmin=2)
    except Exception:
        return None
    if len(r) < 3:
        return None
    t = r[:, 0] / 1e9
    P = r[:, 1:4]
    idx = np.searchsorted(gt[:, 0], t)
    idx = np.clip(idx, 1, len(gt) - 1)
    idx = np.where(abs(gt[idx - 1, 0] - t) < abs(gt[idx, 0] - t), idx - 1, idx)
    ok = abs(gt[idx, 0] - t) <= tol
    if ok.sum() < 3:
        return None
    P, Q, t = P[ok], gt[idx[ok], 1:4], t[ok]
    s, R, tr = umeyama(P, Q)
    err = np.linalg.norm((s * (R @ P.T)).T + tr - Q, axis=1)
    rmse = float(np.sqrt((err ** 2).mean()))
    lo, hi = t.min(), t.max()
    seg = gt[(gt[:, 0] >= lo) & (gt[:, 0] <= hi), 1:4]
    length = float(np.linalg.norm(np.diff(seg, axis=0), axis=1).sum())
    return len(P), hi - lo, rmse, length, 100 * rmse / max(length, 1e-9)

if __name__ == "__main__":
    clip = sys.argv[1]
    print(f"{'run':26} poses  covers   rmse(units)  path(units)  ATE(% of path)")
    for run in sys.argv[2:]:
        x = score(clip, run)
        if x is None:
            print(f"{run:26} fewer than 3 usable poses")
        else:
            print(f"{run:26} {x[0]:5d}  {x[1]:5.1f} s  {x[2]:10.1f}  {x[3]:11.0f}  {x[4]:12.2f}")
