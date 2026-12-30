"""Find where an estimated camera path breaks, without ground truth, and test cutting it there.

Idea: a CS2 player runs at a nearly constant top speed, so in a correct path the fastest step is only a little
faster than the 90th-percentile step. Where the map is joined wrongly, the camera "teleports" and one step is
many times faster. Scale does not matter, because both speeds come from the same path.

Ground truth is used only to score: to measure ATE and to say which windows are bad (ATE > 1 m).

Data: the archived results of the LoopMap part (../loopmap_vs_colmap/scores), round 4, ten players; get_data.sh copies them.
Run:  python break_check.py            prints the tables and writes figures/break_check.png
"""
import collections
import csv
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
THRESHOLD = 2.0      # a step is a break if it is this many times faster than the path's 90th-percentile step
MIN_SEGMENT = 8      # pieces shorter than this many frames (2 s at 4 Hz) are dropped and count as lost coverage
BAD = 1.0            # metres


def read(name, key, cols):
    out = collections.defaultdict(list)
    with open(f"{HERE}/data/{name}") as f:
        for r in csv.DictReader(f):
            out[tuple(r[k] for k in key)].append([float(r[c]) for c in cols])
    return {k: np.array(sorted(v)) for k, v in out.items()}


def speeds(t, x):
    """Speed of every step and the path's 90th-percentile speed (steps over a gap do not set the percentile)."""
    dt = np.diff(t)
    v = np.linalg.norm(np.diff(x, axis=0), axis=1) / dt
    return v, np.percentile(v[dt <= 1.05 * np.median(dt)], 90)


def find_breaks(t, x, threshold=THRESHOLD):
    """Indices i where the path breaks between frame i and frame i + 1. Uses the estimate only."""
    v, p90 = speeds(t, x)
    return np.where(v > threshold * p90)[0]


def umeyama(x, y):
    a, b = x.mean(0), y.mean(0)
    X, Y = x - a, y - b
    U, D, Vt = np.linalg.svd(Y.T @ X / len(x))
    S = np.eye(3)
    if np.linalg.det(U @ Vt) < 0:
        S[2, 2] = -1
    R = U @ S @ Vt
    s = np.trace(np.diag(D) @ S) / max(X.var(0).sum(), 1e-12)
    return s, R, b - s * R @ a


def align(x, y):
    s, R, t = umeyama(x, y)
    return s * (R @ x.T).T + t


def pieces(n, cuts):
    e = [0] + [int(c) + 1 for c in sorted(cuts)] + [n]
    return [(a, b) for a, b in zip(e[:-1], e[1:]) if b - a >= MIN_SEGMENT]


def piecewise_ate(x, y, cuts):
    """RMSE with every piece aligned alone, and the share of frames kept. This says how good the pieces are, not
    how good a map is: the pieces still have to be joined again."""
    P = pieces(len(x), cuts)
    if not P:
        return float("nan"), 0.0
    e = np.concatenate([((align(x[a:b], y[a:b]) - y[a:b]) ** 2).sum(1) for a, b in P])
    return float(np.sqrt(e.mean())), len(e) / len(x)


def windows(method):
    W = read("positions.csv", ("window", "method"),
             ("time_s", "local_x", "local_y", "local_z", "ref_x_m", "ref_y_m", "ref_z_m"))
    return {w: (v[:, 0], v[:, 1:4], v[:, 4:]) for (w, m), v in sorted(W.items()) if m == method}


def evaluate(method, threshold=THRESHOLD, random_runs=300):
    rng = np.random.default_rng(0)
    rows = []
    for w, (t, x, y) in windows(method).items():
        cuts = find_breaks(t, x, threshold)
        before = piecewise_ate(x, y, [])[0]
        after, kept = piecewise_ate(x, y, cuts)
        rand = np.nanmedian([piecewise_ate(x, y, rng.choice(len(x) - 1, len(cuts), replace=False))[0]
                             for _ in range(random_runs)]) if len(cuts) else before
        rows.append(dict(window=w, before=before, after=after, random=rand, kept=kept, cuts=len(cuts)))
    return rows


def main():
    print(f"1. {'method':8s} windows  bad  bad found  good cut needlessly  median ATE of the bad: before, cut at breaks, "
          "cut at random")
    for m in ("colmap", "vggt", "hybrid", "loopmap"):
        R = evaluate(m)
        b = [r for r in R if r["before"] > BAD]
        g = [r for r in R if r["before"] <= BAD]
        med = [f"{np.nanmedian([r[k] for r in b]):.2f} m" for k in ("before", "after", "random")] if b else ["-"] * 3
        print(f"   {m:8s} {len(R):4d} {len(b):6d} {sum(r['cuts'] > 0 for r in b):8d} "
              f"{sum(r['cuts'] > 0 for r in g):12d} of {len(g)}          {', '.join(med)}")
    print("\n2. COLMAP, other thresholds: bad found (of 11), good cut needlessly (of 26), bad windows under 0.5 m after")
    for th in (1.5, 2, 2.5, 3, 4, 5):
        R = evaluate("colmap", th, 1)
        b = [r for r in R if r["before"] > BAD]
        print(f"   {th:3.1f}: {sum(r['cuts'] > 0 for r in b):2d}, "
              f"{sum(r['cuts'] > 0 for r in R if r['before'] <= BAD)}, {sum(r['after'] < 0.5 for r in b)}")
    print("\n3. The LoopMap part's first ten-player merge: fastest step / 90th-percentile step per player")
    acc = {}
    with open(f"{HERE}/data/original_accuracy.csv") as f:
        for r in csv.DictReader(f):
            acc[r["player"]] = float(r["solo_ATE_m"])
    for (p,), v in sorted(read("original_paths.csv", ("player",), ("time_s", "x_m", "y_m", "z_m")).items(),
                          key=lambda kv: -acc[kv[0][0]]):
        s, p90 = speeds(v[:, 0], v[:, 1:])
        print(f"   {p:13s} {s.max() / p90:5.2f} {'BREAK at %.0f s' % v[s.argmax(), 0] if s.max() > THRESHOLD * p90 else '':14s}"
              f" (its own ATE, for checking only: {acc[p]:.2f} m)")
    plot()


def plot():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, mute, grid, truth = "#191919", "#666666", "#e4e3df", "#b9b8b2"
    blue, red = "#257de0", "#dc3c3d"
    plt.rcParams.update({"font.size": 9, "font.family": ["Helvetica", "Arial", "DejaVu Sans"], "text.color": ink,
                         "axes.edgecolor": grid, "axes.labelcolor": mute, "xtick.color": mute, "ytick.color": mute,
                         "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 10,
                         "axes.titleweight": "bold", "axes.titlelocation": "left"})
    t, x, y = windows("colmap")["CT_esco_00"]
    v, p90 = speeds(t, x)
    cut = find_breaks(t, x)
    fig, ax = plt.subplots(1, 4, figsize=(15, 4.3), gridspec_kw={"width_ratios": [1.15, 1, 1, 1.35]})

    a = ax[0]
    a.plot(t[:-1], v / p90, color=blue, lw=1.6)
    a.axhline(THRESHOLD, color=mute, lw=1, ls=(0, (4, 3)))
    a.text(t[-1], THRESHOLD + .5, "limit: 2x", ha="right", color=mute)
    i = cut[0]
    a.plot(t[i], v[i] / p90, "o", color=red, ms=8, mec="white", mew=1.5)
    a.annotate(f"break at {t[i]:.1f} s\n{v[i] / p90:.0f}x its normal speed", (t[i], v[i] / p90), xytext=(12, -14),
               textcoords="offset points")
    a.set(title="a  The break shows up as a teleport", xlabel="time (s)", ylabel="step speed / 90th-percentile speed")
    a.grid(axis="y", color=grid, lw=.6)

    whole = align(x, y)
    parts = [(align(x[p:q], y[p:q])) for p, q in pieces(len(x), cut)]
    for a, est, title in ((ax[1], [whole], "b  One COLMAP map: %.1f m off" % piecewise_ate(x, y, [])[0]),
                          (ax[2], parts, "c  Cut there, each piece alone: %.0f cm" % (100 * piecewise_ate(x, y, cut)[0]))):
        a.plot(y[:, 0], y[:, 1], color=truth, lw=6, solid_capstyle="round", label="true path")
        for k, e in enumerate(est):
            a.plot(e[:, 0], e[:, 1], color=blue, lw=1.6, label="estimate" if k == 0 else None)
        a.set_aspect("equal", "datalim")
        a.set(title=title, xlabel="x (m)", ylabel="y (m)")
        a.legend(frameon=False, loc="best", fontsize=8)

    a = ax[3]
    R = sorted((r for r in evaluate("colmap") if r["before"] > BAD), key=lambda r: r["before"])
    for k, r in enumerate(R):
        a.plot([r["after"], r["before"]], [k, k], color=grid, lw=2, zorder=1)
    k = np.arange(len(R))
    a.scatter([r["before"] for r in R], k, s=46, color=red, marker="s", label="before", zorder=3, ec="white", lw=1)
    a.scatter([r["random"] for r in R], k, s=40, color="white", ec=mute, marker="D", lw=1.2, label="same cuts, random places", zorder=2)
    a.scatter([r["after"] for r in R], k, s=52, color=blue, label="cut at the breaks", zorder=4, ec="white", lw=1)
    a.set_xscale("log")
    a.set_yticks(k, [r["window"] for r in R], fontsize=8)
    a.set_xticks([.03, .1, .3, 1, 3, 10], ["0.03", "0.1", "0.3", "1", "3", "10"])
    a.set(title="d  All 11 bad COLMAP windows", xlabel="position error (m, log scale; each piece aligned alone)")
    a.grid(axis="x", color=grid, lw=.6)
    a.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(.45, -.16), ncol=3, columnspacing=1, handletextpad=.3)
    fig.tight_layout()
    fig.savefig(f"{HERE}/figures/break_check.png", dpi=170, facecolor="white")


if __name__ == "__main__":
    main()
