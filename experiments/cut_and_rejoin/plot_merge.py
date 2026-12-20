"""plot_merge.py <out.png> <title>=<poses.csv> ...   (poses from mpov.py merge --save_poses)
One panel per merge: true paths in grey, and the biggest map that holds ESCO after ONE alignment to the true positions."""
import csv
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import break_check as bc

COLOR = {"CT_esco": "#2a78d6", "CT_allganja": "#eb6834", "CT_vovchik": "#1baf7a"}
NAME = {"CT_esco": "ESCO", "CT_allganja": "ALL GANJA MAN", "CT_vovchik": "Vovchik"}
gt = {}
for r in csv.DictReader(open("data/replay.csv")):
    gt.setdefault(r["player"], []).append([float(r[k]) for k in ("time_s", "x_m", "y_m", "z_m")])
gt = {p: np.array(v) for p, v in gt.items()}


def load(f):
    """group -> (players, times, camera centres, true positions)"""
    G = {}
    for r in csv.DictReader(open(f)):
        R = np.array([[float(r[f"r{i}{j}"]) for j in range(3)] for i in range(3)])
        c = -R.T @ np.array([float(r[k]) for k in ("tx", "ty", "tz")])
        p, t = r["name"].split("/t")
        p, t = p[4:], int(t[:6]) / 1000
        G.setdefault(r["group"], []).append((p, t, c, [np.interp(t, gt[p][:, 0], gt[p][:, k]) for k in (1, 2, 3)]))
    return {g: ([x[0] for x in v], np.array([x[1] for x in v]), np.array([x[2] for x in v]), np.array([x[3] for x in v]))
            for g, v in G.items()}


if __name__ == "__main__":
    specs = [s.split("=", 1) for s in sys.argv[2:]]
    fig, ax = plt.subplots(1, len(specs), figsize=(5.2 * len(specs), 6), facecolor="#fcfcfb", sharex=True, sharey=True, squeeze=False)
    for x, (title, f) in zip(ax[0], specs):
        P, t, C, Y = max((g for g in load(f).values() if "CT_esco" in g[0]), key=lambda g: g[0].count("CT_esco"))
        P = np.array(P)
        E = bc.align(C, Y)
        err = np.linalg.norm(E - Y, axis=1)
        x.set_facecolor("#fcfcfb")
        for p in COLOR:
            if any(p in s for s in P):
                g = gt[p]
                x.plot(g[:, 1], g[:, 2], color="#d3d2cc", lw=5, solid_capstyle="round", zorder=1)
        for p in COLOR:
            m = P == p
            if m.any():
                o = np.argsort(t[m])
                x.plot(E[m][o, 0], E[m][o, 1], color=COLOR[p], lw=1.8, marker="o", ms=2.6, zorder=2, label=NAME[p])
        rm = np.sqrt((err ** 2).mean())
        x.set_title(f"{title}\n{rm:.2f} m error, {len(P)} frames", loc="left", fontsize=11, color="#0b0b0b")
        print(f"{title}: {rm:.3f} m over {len(P)} frames; " + ", ".join(
            f"{NAME[p]} {np.sqrt((err[P == p] ** 2).mean()):.2f} m ({(P == p).sum()})" for p in COLOR if (P == p).any()))
        x.set_aspect("equal")
        x.tick_params(colors="#898781", labelsize=9)
        x.set_xlabel("x (m)", color="#52514e")
        for s in x.spines.values():
            s.set_visible(False)
    ax[0][0].set_ylabel("y (m)", color="#52514e")
    ax[0][0].plot([], [], color="#d3d2cc", lw=5, label="true path")
    h, l = {}, None
    for x in ax[0]:
        for a, b in zip(*x.get_legend_handles_labels()):
            h.setdefault(b, a)
    fig.legend(h.values(), h.keys(), frameon=False, ncol=len(h), loc="lower center", fontsize=10, labelcolor="#52514e")
    fig.subplots_adjust(bottom=.16, wspace=.08)
    fig.savefig(sys.argv[1], dpi=170, bbox_inches="tight", facecolor=fig.get_facecolor())
