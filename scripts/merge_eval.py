# merge_eval.py: did one run put two players into one map, and how well do their paths fit together?
# For a sequence made by concat_clips.py. Fits one Sim(3) to all of the run's poses against both players' ground
# truth (one game coordinate frame), and also fits each player's part on its own. If the map joined the players
# well, the joint fit is about as good as the separate ones. Errors are RMSE as % of that player's path in the run.
# Usage, from ~/cs2: python merge_eval.py clipBC clipBC_orbslam3big
import sys

import numpy as np

clip, run = sys.argv[1], sys.argv[2]
gt = np.loadtxt(f"{clip}_gt.tum")
est = np.loadtxt(f"results/{run}_sec.txt", ndmin=2)
parts = [line.split() for line in open(f"{clip}_parts.txt") if line.strip()]
names = [p[0] for p in parts]
starts = np.array([float(p[2]) for p in parts])

# each pose with the nearest ground-truth time, within 0.02 s
j = np.clip(np.searchsorted(gt[:, 0], est[:, 0]), 1, len(gt) - 1)
j = np.where(np.abs(gt[j - 1, 0] - est[:, 0]) <= np.abs(gt[j, 0] - est[:, 0]), j - 1, j)
ok = np.abs(gt[j, 0] - est[:, 0]) <= 0.02
E, G, T = est[ok, 1:4], gt[j[ok], 1:4], est[ok, 0]
who = np.searchsorted(starts, T, side="right") - 1


def fit_errors(src, dst):
    """Distances after the Sim(3) (Umeyama) that best maps src onto dst."""
    ms, md = src.mean(0), dst.mean(0)
    a, b = src - ms, dst - md
    U, D, Vt = np.linalg.svd(b.T @ a / len(src))
    S = np.eye(3)
    if np.linalg.det(U) * np.linalg.det(Vt) < 0:
        S[2, 2] = -1
    R = U @ S @ Vt
    s = np.trace(np.diag(D) @ S) / ((a ** 2).sum() / len(src))
    return np.linalg.norm((s * (R @ a.T)).T + md - dst, axis=1)


def path(k, t0, t1):
    seg = gt[(gt[:, 0] >= t0) & (gt[:, 0] <= t1)]
    seg = seg[np.searchsorted(starts, seg[:, 0], side="right") - 1 == k]
    return np.linalg.norm(np.diff(seg[:, 1:4], axis=0), axis=1).sum()


counts = [int((who == k).sum()) for k in range(len(parts))]
inside = [k for k in range(len(parts)) if counts[k] >= 10]
if not inside:
    print(f"{run}: fewer than 10 poses from either player, nothing to compare")
    sys.exit(0)
joint = fit_errors(E[np.isin(who, inside)], G[np.isin(who, inside)])
jwho = who[np.isin(who, inside)]
lines, total_len, total_sq, total_n = [], 0.0, 0.0, 0
for k in range(len(parts)):
    sel = who == k
    if counts[k] < 10:
        lines.append(f"{names[k]}: {counts[k]} poses")
        continue
    length = path(k, T[sel].min(), T[sel].max())
    span = f"{T[sel].min() - starts[k]:.0f}-{T[sel].max() - starts[k]:.0f} s of its clip"
    if length < 1:
        lines.append(f"{names[k]}: {counts[k]} poses, {span}, the player did not move")
        continue
    rj = np.sqrt(np.mean(joint[jwho == k] ** 2))
    ra = np.sqrt(np.mean(fit_errors(E[sel], G[sel]) ** 2))
    total_len, total_sq, total_n = total_len + length, total_sq + (joint[jwho == k] ** 2).sum(), total_n + counts[k]
    lines.append(f"{names[k]}: {counts[k]} poses, {span}, ATE {100 * rj / length:.2f} % in the joint fit, "
                 f"{100 * ra / length:.2f} % on its own ({length:.0f} units)")
if len(inside) == len(parts) and total_n:
    head = f"both players in this map, joint fit ATE {100 * np.sqrt(total_sq / total_n) / total_len:.2f} % of their paths"
elif len(inside) == len(parts):
    head = "both players in this map"
else:
    head = f"only {names[inside[0]]} in this map (no merge)"
print(f"{run}: {head}. " + "; ".join(lines))
