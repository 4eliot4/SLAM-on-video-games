# Usage: python3 score_colmap.py images.txt NAME:gt.tum [NAME:gt.tum ...]
# images.txt: COLMAP text model, or a .csv of name,x,y,z camera centres (see openmvg_to_csv.py). NAME is the folder name used in the image names (for example devil/f001140.jpg).
# gt.tum: the player's ground truth from gt_round.py (time in s on the recording's clock, position in game units).
# Fits ONE similarity transform (scale, rotation, shift) to all players together, then prints, per player and for
# all together: RMSE in metres, RMSE as % of the true path length, and the share of frames that got a pose.
# Also saves paths_topdown.png (view from above) and aligned_paths.csv.
import sys, re, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.spatial.transform import Rotation as Rot

UNIT = 0.0254
SEP = "--separate" in sys.argv          # also score each player with its OWN fit
sys.argv = [a for a in sys.argv if a != "--separate"]
EXPECT = 297   # frames per player: decoded frames 1140..5592, every 15th
def umeyama(src, dst):
    mu_s, mu_d = src.mean(0), dst.mean(0)
    S, D = src - mu_s, dst - mu_d
    U, sig, Vt = np.linalg.svd(D.T @ S / len(src))
    E = np.eye(3)
    if np.linalg.det(U) * np.linalg.det(Vt) < 0: E[2, 2] = -1
    R = U @ E @ Vt
    s = (sig * np.diag(E)).sum() / ((S ** 2).sum() / len(src))
    return s, R, mu_d - s * R @ mu_s

gts = {}
for a in sys.argv[2:]:
    name, path = a.split(":", 1)
    g = np.loadtxt(path); g[:, 1:4] *= UNIT; gts[name] = g
est = {n: [] for n in gts}
def add(name, centre):
    m = re.match(r"(.+)/f(\d+)\.jpg", name)
    if m and m.group(1) in est:
        est[m.group(1)].append(((int(m.group(2)) + 4) / 60, np.array(centre)))
if sys.argv[1].endswith(".csv"):           # name,x,y,z  (camera centres, any scale), for example from openmvg_to_csv.py
    for l in open(sys.argv[1]):
        p = l.strip().split(",")
        if len(p) == 4 and not l.startswith("#"):
            add(p[0], list(map(float, p[1:])))
else:                                      # COLMAP text model, images.txt
    lines = [l for l in open(sys.argv[1]) if not l.startswith("#")]
    for l in lines[::2]:                   # every first line of an image pair of lines
        p = l.split()
        qw, qx, qy, qz = map(float, p[1:5]); tvec = np.array(list(map(float, p[5:8])))
        Rwc = Rot.from_quat([qx, qy, qz, qw]).as_matrix()
        add(p[9], -Rwc.T @ tvec)
E, G, who, TT = [], [], [], []
for n in gts:
    est[n].sort(key=lambda x: x[0])
    for t, c in est[n]:
        TT.append(t); E.append(c); G.append([np.interp(t, gts[n][:, 0], gts[n][:, k]) for k in (1, 2, 3)]); who.append(n)
E, G, who, TT = np.array(E), np.array(G), np.array(who), np.array(TT)
if len(E) < 4: sys.exit("Too few registered frames to align")
s, R, tr = umeyama(E, G)
A = (s * (R @ E.T)).T + tr
err = np.linalg.norm(A - G, axis=1)
def plen(x): return np.linalg.norm(np.diff(x, axis=0), axis=1).sum()
print(f"scale {s:.4f} (COLMAP units to metres)")
for n in list(gts) + ["ALL"]:
    m = np.ones(len(who), bool) if n == "ALL" else who == n
    if not m.any(): print(n, "no frames registered"); continue
    L = sum(plen(G[who == k]) for k in gts) if n == "ALL" else plen(G[m]); r = np.sqrt((err[m] ** 2).mean())
    exp = EXPECT * (len(gts) if n == "ALL" else 1)
    print(f"{n}: {m.sum()} of {exp} frames got a pose ({100 * m.sum() / exp:.0f} %), RMSE {r:.2f} m = {100 * r / L:.2f} % of the {L:.0f} m true path (registered frames), "
          f"worst {err[m].max():.1f} m")
with open("aligned_paths.csv", "w") as f:
    f.write("player,t_s,est_x,est_y,est_z,gt_x,gt_y,gt_z,error_m\n")
    for i in range(len(who)):
        f.write(f"{who[i]},{TT[i]:.6f}," + ",".join(f"{v:.4f}" for v in (*A[i], *G[i], err[i])) + "\n")
plt.figure(figsize=(8, 8))
for n, c in zip(gts, ["tab:blue", "tab:orange", "tab:green", "tab:red"]):
    m = who == n
    plt.plot(G[m, 0], G[m, 1], "-", color=c, lw=1, alpha=.5, label=f"{n}: true")
    plt.plot(A[m, 0], A[m, 1], ".", color=c, ms=3, label=f"{n}: estimated")
plt.axis("equal"); plt.xlabel("x (m)"); plt.ylabel("y (m)"); plt.legend(); plt.title("View from above, one shared fit")
plt.savefig("paths_topdown.png", dpi=130)
print("saved paths_topdown.png and aligned_paths.csv")

plt.figure(figsize=(9, 4))
for n, c in zip(gts, ["tab:blue", "tab:orange", "tab:green", "tab:red"]):
    m = who == n
    plt.plot(TT[m], err[m], ".-", color=c, lw=.6, ms=3, label=n)
plt.xlabel("time in the round (s)"); plt.ylabel("error (m)"); plt.legend(); plt.grid(alpha=.3)
plt.title("Error of each estimated camera position over time")
plt.savefig("error_over_time.png", dpi=130)
print("saved error_over_time.png")

if SEP:
    print("\nEach player with its own fit (same estimates, the join between players is ignored):")
    for n in gts:
        m = who == n
        if m.sum() < 4: continue
        s1, R1, t1 = umeyama(E[m], G[m])
        e1 = np.linalg.norm((s1 * (R1 @ E[m].T)).T + t1 - G[m], axis=1)
        L = plen(G[m]); r = np.sqrt((e1 ** 2).mean())
        print(f"{n}: RMSE {r:.2f} m = {100 * r / L:.2f} % of the {L:.0f} m true path, worst {e1.max():.1f} m (scale {s1:.3f})")
