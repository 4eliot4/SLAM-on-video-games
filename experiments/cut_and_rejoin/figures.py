"""Figures of the report, from the saved maps, merges, frames and matches. Writes figures/fig*.png
Figure 1 needs only results/poses; the others need the frames, maps and matches, which are not in the repository."""
import os
import sqlite3
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pycolmap
from matplotlib.patches import ConnectionPatch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cs2_slam", "scripts"))
import break_check as bc
import mpov
from plot_merge import COLOR, NAME, gt, load

BG, INK, MUTE, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#d3d2cc"
BLUE, RED = "#2a78d6", "#b3420f"
plt.rcParams.update({"font.size": 11, "text.color": INK, "axes.labelcolor": MUTE, "xtick.color": MUTE, "ytick.color": MUTE})
img = lambda n: plt.imread(f"frames/r03_{n}.jpg")
clock = lambda t: f"{int(t) // 60}:{t % 60:04.1f}"


def clean(a):
    a.set_facecolor(BG)
    for s in a.spines.values():
        s.set_visible(False)


def save(f, name):
    f.savefig(f"figures/{name}.png", dpi=170, bbox_inches="tight", facecolor=BG)
    plt.close(f)


# 1 the three merges, scored and aligned on the frames that all three place
R = []
for title, n in (("1. Merge the maps as they are", "models_plain"), ("2. Cut at the breaks, then merge", "cut_plain"),
                 ("3. Cut, and refuse joins that\n    make a player jump", "cut_check")):
    P, T, C, Y = max(load(f"results/poses/{n}_esco+allganja+vovchik.csv").values(), key=lambda q: len(q[0]))
    R.append((title, np.array(P), T, C, Y))
K = set.intersection(*({(p, round(x, 3)) for p, x in zip(r[1], r[2])} for r in R))
f, ax = plt.subplots(1, 3, figsize=(12.5, 6.1), facecolor=BG, sharex=True, sharey=True)
for a, (title, P, T, C, Y) in zip(ax, R):
    m = np.array([(p, round(x, 3)) in K for p, x in zip(P, T)])
    s, Rm, tr = mpov.umeyama(C[m], Y[m])
    E = (s * (Rm @ C.T)).T + tr
    e = np.sqrt((np.linalg.norm(E[m] - Y[m], axis=1) ** 2).mean())
    clean(a)
    for p in COLOR:
        a.plot(gt[p][:, 1], gt[p][:, 2], color=GRID, lw=6, solid_capstyle="round", zorder=1)
    for p in COLOR:
        q = P == p
        o = np.argsort(T[q])
        hole = np.where(np.diff(T[q][o]) > 1.3)[0] + 1          # no line where the map has no frames for a while
        a.plot(*np.insert(E[q][o, :2], hole, np.nan, axis=0).T, color=COLOR[p], lw=1.8, marker="o", ms=2.4, zorder=2, label=NAME[p])
    a.set_title(title + ("\n" if "\n" not in title else ""), loc="left", fontsize=12.5)
    a.text(.0, .985, f"{e:.2f} m error", transform=a.transAxes, fontsize=17, fontweight="bold", va="top", color=BLUE if e < 1 else RED)
    a.set_aspect("equal")
    a.set_xlabel("x (m)")
    print(title.replace("\n", ""), f"{e:.2f} m on {m.sum()} frames")
ax[0].set_ylabel("y (m)")
ax[0].set_ylim(-88, 42)
ax[0].set_yticks(range(-80, 21, 20))
h, l = ax[0].get_legend_handles_labels()
h.insert(0, plt.Line2D([], [], color=GRID, lw=6)), l.insert(0, "true paths")
f.legend(h, l, frameon=False, ncol=4, loc="lower center", fontsize=11.5)
f.subplots_adjust(bottom=.15, wspace=.04)
save(f, "fig1_result")

if not (os.path.isdir("models") and os.path.isdir("frames") and os.path.exists("sift.db")):
    sys.exit("figures 2 to 5 need frames/, models/ and sift.db (run_all.sh)")

# 2 the break: four frames through the door, and the speed of ESCO's estimated path
f = plt.figure(figsize=(12, 5.4), facecolor=BG)
g = f.add_gridspec(2, 4, height_ratios=[1, 1.2], hspace=.08, wspace=.03)
for k, ms in enumerate((22067, 22817, 23317, 23567)):
    a = f.add_subplot(g[0, k])
    a.imshow(img(f"CT_esco/t{ms:06d}"))
    a.set_axis_off()
    a.set_title(clock(ms / 1000) + ("   inside: a new scene" if k == 3 else ""), loc="left", fontsize=11)
rec = pycolmap.Reconstruction("models/solo_sift_r03_CT_esco/0")
I = sorted((i for i in rec.images.values() if i.has_pose), key=lambda i: i.name)
t = np.array([int(i.name.split("/t")[1][:6]) / 1000 for i in I])
v, p90 = bc.speeds(t, np.array([i.projection_center() for i in I]))
v = v / p90
a = f.add_subplot(g[1, :])
clean(a)
a.plot(t[1:], v, color=BLUE, lw=1.8)
a.axhline(2, color=RED, lw=1.5, ls=(0, (5, 3)))
a.text(93.6, 2.7, "limit: 2 times the player's usual top speed", color=RED, ha="right", fontsize=11)
k = int(np.argmax(v))
a.annotate(f"0:23, walking through the door:\nthe path jumps at {v[k]:.0f} times the usual top speed", (t[k + 1], v[k]), xytext=(14, -22),
           textcoords="offset points", fontsize=11)
j = int(np.where(v > 2)[0][-1])
a.annotate(f"1:07, close to a wall: {v[j]:.1f} times\n(a false alarm)", (t[j + 1], v[j]), xytext=(0, 40), textcoords="offset points",
           fontsize=11, ha="center", arrowprops=dict(arrowstyle="-", color=MUTE, lw=1))
a.set_xlim(19, 94)
a.set_ylim(0, 26)
a.set_xticks(range(20, 95, 10), [f"{s // 60}:{s % 60:02d}" for s in range(20, 95, 10)])
a.set_ylabel("speed of the estimated path")
a.set_xlabel("time in the recording")
a.grid(axis="y", color="#ececea", lw=1)
a.set_axisbelow(True)
save(f, "fig2_break")
print("breaks above the limit at", [clock(x) for x in t[1:][v > 2]])

# 3 and 4 matched frame pairs
con = sqlite3.connect("file:sift.db?mode=ro", uri=True)
ids = {n: i for i, n in con.execute("SELECT image_id, name FROM images")}


def keypoints(i):
    r, c, d = con.execute("SELECT rows, cols, data FROM keypoints WHERE image_id = ?", (i,)).fetchone()
    return np.frombuffer(d, np.float32).reshape(r, c)[:, :2]


def pair(f, a, b, x, y, color, n=45):
    i, j = ids[f"r03_{x}.jpg"], ids[f"r03_{y}.jpg"]
    lo, hi = min(i, j), max(i, j)
    r, d = con.execute("SELECT rows, data FROM two_view_geometries WHERE pair_id = ?", (int(pycolmap.image_pair_to_pair_id(lo, hi)),)).fetchone()
    M = np.frombuffer(d, np.uint32).reshape(r, 2)
    if i != lo:
        M = M[:, ::-1]
    u, w = keypoints(i)[M[:, 0]], keypoints(j)[M[:, 1]]
    for q, z in ((a, x), (b, y)):
        q.imshow(img(z))
        q.set_axis_off()
    for k in np.random.default_rng(0).choice(r, min(n, r), replace=False):
        c = ConnectionPatch(u[k], w[k], "data", "data", axesA=a, axesB=b, color=color, lw=.9, alpha=.75)
        f.add_artist(c)
        a.plot(*u[k], "o", ms=2.5, color=color)
        b.plot(*w[k], "o", ms=2.5, color=color)
    sec = lambda z: int(z.split("/t")[1]) / 1000
    pos = lambda z: np.array([np.interp(sec(z), gt[z.split("/")[0]][:, 0], gt[z.split("/")[0]][:, k]) for k in (1, 2, 3)])
    D = np.linalg.norm(pos(x) - pos(y))
    for q, z in ((a, x), (b, y)):
        q.set_title(f"{NAME[z.split('/')[0]]}, {clock(sec(z))}", loc="left", fontsize=11.5)
    print(x, y, r, "matches,", round(D, 1), "m apart")
    return r, D


f, ax = plt.subplots(2, 2, figsize=(12, 7.4), facecolor=BG)
for row, (x, y, s) in enumerate((("CT_esco/t021067", "CT_vovchik/t095067", "Before the door"),
                                 ("CT_esco/t024067", "CT_vovchik/t099067", "After the door"))):
    r, D = pair(f, *ax[row], x, y, "#35d07f")
    ax[row, 1].set_title(f"{r} matches, really {D:.1f} m apart", loc="right", fontsize=11.5, color="#157a4d")
    ax[row, 0].set_title(s, loc="right", fontsize=11.5, color=MUTE)
f.subplots_adjust(hspace=.12, wspace=.02)
save(f, "fig3_bridge")

f, ax = plt.subplots(1, 2, figsize=(12, 3.9), facecolor=BG)
r, D = pair(f, *ax, "CT_allganja/t029567", "CT_vovchik/t070067", "#ff5a36", 60)
ax[1].set_title(f"{r} matches, but really {D:.0f} m apart", loc="right", fontsize=11.5, color=RED)
f.subplots_adjust(wspace=.02)
save(f, "fig4_lookalike")

# 5 what the player sees at a break
f, ax = plt.subplots(1, 3, figsize=(12, 2.75), facecolor=BG)
for a, (z, s) in zip(ax, (("CT_esco/t023317", "Doorway: ESCO, 0:23"), ("CT_esco/t067067", "Close to a wall: ESCO, 1:07"),
                          ("CT_vovchik/t089817", "Close to a wall: Vovchik, 1:30"))):
    a.imshow(img(z))
    a.set_axis_off()
    a.set_title(s, loc="left", fontsize=11.5)
f.subplots_adjust(wspace=.03)
save(f, "fig5_views")
