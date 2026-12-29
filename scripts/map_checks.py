"""map_checks.py: five checks of mpov.py's maps against the ground truth, from the files in an eval folder (results in
docs/results_night3.md, analysis of 17 December 2026, docs/results_night4.md and docs/results_joins.md).

folds <eval> <gt> <out.csv> [--prefix solo_]
    For the biggest piece of every solo map (<prefix>*_paths.csv: camera centres after the piece's own Sim(3) fit):
    - 3 s windows: a Sim(3) fit per window gives the local scale and turn; a correct piece keeps scale 1 and no turn;
    - folded pairs: two frames the piece puts within 3 m (120 units) of each other although they were truly more
      than 10 m (400 units) apart, the trace of a false loop closure between look-alike places, with their time gaps
      (retrieval's loop pairs are at least 5 s apart, time neighbours at most 2 s).
same_frames <eval> <gt> [--merge merge_sift_{round}] [--solo solo_sift_{clip}] [--other dpvslam_{clip}] [--table table.csv]
    For each clip: on exactly the frames the merge's main map places, its error (the map's one alignment) against the
    other run's (interpolated at those times and aligned alone on them); then where the clip's frames are: in no solo
    piece, in solo pieces the merge left out, or in the main map. --other takes several runs, comma-separated
    (dpvslam_{clip},dpvslam_{clip}_r2,dpvslam_{clip}_r3): then the other error is their median on each clip.
joins <eval> [--prefix merge_] [--out joins.csv]
    Every join the merges made (<prefix>*_edges.csv), by how it was accepted and whether its two pieces are accurate.
    Witnessed: at least one other pair of pieces agreed with it (rows "witness <n>"); strong alone: none did. A piece is
    accurate if its own ATE, aligned alone, is under 40 units (1 m). A join is wrong if it turns one piece against the
    other by more than 10 degrees, or shifts it by more than half the piece's size. Lists the wrong joins between two
    accurate pieces. The merges never see the ground truth; these columns are only for the report.
windows <eval> <gt> <run> [<run> ...] [--seconds 20] [--out windows.csv]
    The relative error next to the ATE. One wrong join ruins the ATE of a whole map even where the rest is right, so
    each clip is cut into equal windows of at most 20 s, and each window of the run's path is aligned alone. Printed
    per run: the share of the clips' frames placed, the ATE of the whole map, the median ATE of the windows, how many
    windows are over 1 m, and the 1 s error (the median over the windows of the RMSE of the displacement over 1 s, in
    the window's alignment). A run is an eval name, where {clip} and {round} stand for each clip and its round
    (dpvslam_{clip}); a window counts if the run places at least 10 of its frames, spread over at least 5 s.
loopmap <eval> <gt> <part> <run> [<run> ...] [--out loopmap_windows.csv]
    SLAM against global methods: the same two errors on the 37 windows (at most 20 s, round 4) of the team's LoopMap
    part, for its LoopMap and COLMAP, which see one window at a time, and for our runs, which see whole clips. <part>
    is a folder with its plan.json and scores/positions.csv (from that part's branch of the team repo). A
    method counts in a window if it places at least 4 of its frames.
Ground truth: <gt>/m01_<clip>_gt.tum from gt_round.py. Units are game units (1 unit = 2.54 cm)."""
import argparse
import csv
import glob
import json
import os

import numpy as np

NEAR, FAR, W = 120.0, 400.0, 12          # units, units, frames per window (3 s at 4 fps)
ACC, ROT, POS = 40.0, 10.0, 0.5          # accurate piece (units), wrong join (degrees, share of the piece's size)
M = 0.0254                               # metres per unit


def umeyama(src, dst):
    ms, md = src.mean(0), dst.mean(0)
    xs, xd = src - ms, dst - md
    U, S, Vt = np.linalg.svd(xd.T @ xs / len(src))
    D = np.eye(3)
    if np.linalg.det(U) * np.linalg.det(Vt) < 0:
        D[2, 2] = -1
    R = U @ D @ Vt
    var = (xs ** 2).sum() / len(src)
    s = np.trace(np.diag(S) @ D) / var if var > 0 else 1.0
    return s, R, md - s * R @ ms


def rows(path):
    return list(csv.DictReader(open(path)))


def path_xyz(path, clip=None):
    """times and positions of a _paths.csv, sorted by time, optionally only one clip's frames"""
    r = [x for x in rows(path) if clip is None or x["name"].startswith(clip + "/")]
    t = np.array([float(x["t"]) for x in r])
    X = np.array([[float(x[k]) for k in "xyz"] for x in r]).reshape(-1, 3)
    o = np.argsort(t)
    return t[o], X[o]


def gt_at(gt, clip, t):
    g = np.loadtxt(f"{gt}/m01_{clip}_gt.tum")
    return np.stack([np.interp(t, g[:, 0], g[:, k]) for k in (1, 2, 3)], 1)


def cmd_folds(a):
    out = []
    for p in sorted(glob.glob(f"{a.eval}/{a.prefix}*_paths.csv")):
        run = os.path.basename(p)[:-len("_paths.csv")]
        clip = "_".join(run.split("_")[-3:])                # solo_seq_sift_r03_T_berty -> r03_T_berty
        t, X = path_xyz(p)
        if len(t) < W:
            continue
        Y = gt_at(a.gt, clip, t)
        scales, turns = [], []
        for k in range(0, len(t) - W + 1, W // 3):
            if np.linalg.norm(Y[k:k + W] - Y[k:k + W].mean(0), axis=1).max() < 30:    # standing still
                continue
            s, R, _ = umeyama(X[k:k + W], Y[k:k + W])
            scales.append(s)
            turns.append(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))))
        dX = np.linalg.norm(X[:, None] - X[None], axis=2)
        dY = np.linalg.norm(Y[:, None] - Y[None], axis=2)
        bad = np.argwhere((dX < NEAR) & (dY > FAR))
        bad = bad[bad[:, 0] < bad[:, 1]]
        gap = np.abs(t[bad[:, 1]] - t[bad[:, 0]]) if len(bad) else np.array([])
        worst = ""
        if len(bad):
            i, j = bad[np.argmax(dY[bad[:, 0], bad[:, 1]])]
            worst = f"{t[i]:.1f} s and {t[j]:.1f} s: placed {dX[i, j]:.0f}, truly {dY[i, j]:.0f} units apart"
        out.append(dict(run=run, clip=clip, frames=len(t), ate=round(float(np.sqrt(((X - Y) ** 2).sum(1).mean())), 1),
                        scale_min=round(min(scales), 2) if scales else "", scale_max=round(max(scales), 2) if scales else "",
                        turn_max_deg=round(max(turns), 1) if turns else "", folded_pairs=len(bad),
                        gap_median_s=round(float(np.median(gap)), 1) if len(gap) else "",
                        share_over_5s=round(float((gap > 5).mean()), 2) if len(gap) else "", worst=worst))
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    for r in out:
        print(f"{r['run']:34s} {r['frames']:4d} frames  ATE {r['ate']:7.1f}  scale {r['scale_min']}-{r['scale_max']}  "
              f"turn {r['turn_max_deg']}  folded pairs {r['folded_pairs']:4d}  {r['worst']}")
    print(f"{sum(r['folded_pairs'] > 0 for r in out)} of {len(out)} pieces have folded pairs -> {a.out}")


def cmd_same_frames(a):
    table = {r["clip"]: int(float(r["frames"])) for r in rows(f"{a.eval}/{a.table}")}
    print(f"{'clip':18s} {'frames':>6s} {'ours':>7s} {'other':>7s} {'ratio':>6s} | {'total':>5s} {'no_piece':>8s} "
          f"{'left_out':>8s} {'main':>5s}")
    ratios, tot = [], np.zeros(4)
    for clip in sorted(table):
        merge = f"{a.eval}/{a.merge.format(round=clip[:3], clip=clip)}_paths.csv"
        others = [f"{a.eval}/{o.format(round=clip[:3], clip=clip)}_paths.csv" for o in a.other.split(",")]
        solo = f"{a.eval}/{a.solo.format(round=clip[:3], clip=clip)}_frames.csv"
        if not (os.path.exists(merge) and os.path.exists(solo)):
            print(f"{clip:18s} missing {merge if not os.path.exists(merge) else solo}")
            continue
        t, X = path_xyz(merge, clip)
        n_solo = len({r["name"] for r in rows(solo)})
        c = np.array([table[clip], table[clip] - n_solo, n_solo - len(t), len(t)])
        tot += c
        ours = other_err = float("nan")
        if len(t) >= 3:
            Y = gt_at(a.gt, clip, t)
            ours = float(np.sqrt(((X - Y) ** 2).sum(1).mean()))
            errs = []
            for other in others:
                if not os.path.exists(other):
                    continue
                td, Xd = path_xyz(other)
                inside = (t >= td.min()) & (t <= td.max())
                if inside.sum() >= 3:
                    Xi = np.stack([np.interp(t[inside], td, Xd[:, k]) for k in range(3)], 1)
                    s, R, tr = umeyama(Xi, Y[inside])
                    errs.append(float(np.sqrt(((s * Xi @ R.T + tr - Y[inside]) ** 2).sum(1).mean())))
            if errs:
                other_err = float(np.median(errs))
                ratios.append(other_err / ours)
        print(f"{clip:18s} {len(t):6d} {ours:7.1f} {other_err:7.1f} {other_err / ours:6.1f} | {c[0]:5d} {c[1]:8d} "
              f"{c[2]:8d} {c[3]:5d}")
    r = np.array(ratios)
    if len(r):
        print(f"other / ours on the same frames: median {np.median(r):.1f}x, ours better on {(r > 1).sum()} of {len(r)}")
    print(f"all clips: {int(tot[0])} frames; in no solo piece {tot[1] / tot[0]:.1%}; in pieces left out of the main "
          f"map {tot[2] / tot[0]:.1%}; in the main maps {tot[3] / tot[0]:.1%}")


def cmd_joins(a):
    out = []
    for p in sorted(glob.glob(f"{a.eval}/{a.prefix}*_edges.csv")):
        run = os.path.basename(p)[:-len("_edges.csv")]
        r = rows(p)
        witnessed = {x["decision"].split()[1] for x in r if x["decision"].startswith("witness ")}
        for x in r:
            if not x["decision"].startswith("join ") or x["true_rot_err_deg"] in ("", "nan"):
                continue
            n = x["decision"].split()[1]
            own = (x["piece_a_own_ate"], x["piece_b_own_ate"])
            accurate = all(v not in ("", "nan") and float(v) < ACC for v in own)
            rot, pos = float(x["true_rot_err_deg"]), float(x["true_pos_err_rel"])
            out.append(dict(run=run, join=int(n), kind="witnessed" if n in witnessed else "strong alone",
                            pieces="accurate" if accurate else "distorted", wrong=int(rot > ROT or pos > POS),
                            rot_deg=rot, pos_rel=pos, support=x["support"], frame_pairs=x["frame_pairs"],
                            moments=x["moments"], piece_a=x["piece_a"], piece_b=x["piece_b"],
                            piece_a_own_ate=own[0], piece_b_own_ate=own[1]))
    if not out:
        print(f"no joins in {a.eval}/{a.prefix}*_edges.csv")
        return
    for run in sorted({o["run"] for o in out}):
        j = [o for o in out if o["run"] == run]
        acc = [o for o in j if o["pieces"] == "accurate"]
        print(f"{run:24s} {len(j):3d} joins, {sum(o['wrong'] for o in j):2d} wrong; between accurate pieces "
              f"{len(acc):3d}, {sum(o['wrong'] for o in acc):2d} wrong")
    print(f"\n{len({o['run'] for o in out})} merges, {len(out)} joins: wrong of made")
    print(f"{'':14s} {'two accurate pieces':>20s} {'a distorted piece':>18s}")
    for kind in ("witnessed", "strong alone"):
        cells = []
        for pieces in ("accurate", "distorted"):
            c = [o for o in out if o["kind"] == kind and o["pieces"] == pieces]
            cells.append(f"{sum(o['wrong'] for o in c)} of {len(c)}")
        print(f"{kind:14s} {cells[0]:>20s} {cells[1]:>18s}")
    bad = sorted((o for o in out if o["wrong"] and o["pieces"] == "accurate"), key=lambda o: -o["rot_deg"])
    print(f"\nwrong joins between two accurate pieces: {len(bad)}")
    for o in bad:
        print(f"  {o['run']} join {o['join']} ({o['kind']}): turned {o['rot_deg']:.1f} deg, shifted {o['pos_rel']:.2f} "
              f"of the piece's size; {o['support']} of {o['frame_pairs']} frame pairs, {o['moments']} moments; "
              f"{o['piece_a']} + {o['piece_b']}")
    if a.out:
        with open(a.out, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(out[0]))
            w.writeheader()
            w.writerows(out)
        print(f"-> {a.out}")


def window_errors(t, X, Y):
    """ATE of the path X at times t against the true one Y after one Sim(3), and the RMSE of the displacement over 1 s
    in that alignment (nan with fewer than 5 pairs of frames 1 s apart)."""
    s, R, tr = umeyama(X, Y)
    Z = s * X @ R.T + tr
    j = np.array([np.argmin(np.abs(t - x - 1)) for x in t])
    ok = np.abs(t[j] - t - 1) < 0.02
    d = (Z[j] - Z - Y[j] + Y)[ok]
    return (float(np.sqrt(((Z - Y) ** 2).sum(1).mean())),
            float(np.sqrt((d ** 2).sum(1).mean())) if ok.sum() >= 5 else float("nan"))


def cmd_windows(a):
    clips = sorted(os.path.basename(p)[4:-7] for p in glob.glob(f"{a.gt}/m01_*_gt.tum"))
    G = {c: np.loadtxt(f"{a.gt}/m01_{c}_gt.tum")[:, :4] for c in clips}
    span = {}                                             # first and last time of our frames of each clip
    for p in glob.glob(f"{a.eval}/*_frames.csv"):
        for r in rows(p):
            c, t = r["name"].split("/")[0], float(r["t"])
            lo, hi = span.get(c, (t, t))
            span[c] = (min(lo, t), max(hi, t))
    at = lambda c, t: np.stack([np.interp(t, G[c][:, 0], G[c][:, k]) for k in (1, 2, 3)], 1)
    out = []
    print(f"{'run':30s} {'placed':>7s} {'ATE':>8s} {'window ATE':>11s} {'over 1 m':>10s} {'1 s error':>10s}")
    for run in a.runs:
        placed = total = 0
        per_map, ates, steps = {}, [], []
        for c in clips:
            name = run.format(clip=c, round=c[:3])
            p = f"{a.eval}/{name}_paths.csv"
            if c not in span or not os.path.exists(p):
                continue
            kept = json.load(open(f"{a.eval}/{name}.json"))["kept"]
            if c not in kept:
                continue
            total += kept[c]
            t, X = path_xyz(p, c)
            if not len(t):
                continue
            placed += len(t)
            Y = at(c, t)
            per_map.setdefault(name, []).append((X, Y))
            lo, hi = span[c]
            edges = np.linspace(lo, hi + 1e-6, int(np.ceil((hi - lo) / a.seconds)) + 1)
            for k in range(len(edges) - 1):
                sel = (t >= edges[k]) & (t < edges[k + 1])
                if sel.sum() < 10 or np.ptp(t[sel]) < 5:
                    continue
                ate, step = window_errors(t[sel], X[sel], Y[sel])
                ates.append(ate)
                steps.append(step)
                out.append([run, c, k, f"{edges[k]:.2f}", f"{edges[k + 1]:.2f}", int(sel.sum()), f"{ate * M:.4f}",
                            f"{step * M:.4f}"])
        if not ates:
            print(f"{run:30s} nothing to score")
            continue
        err = []                                          # the paths are already in the map's one alignment
        for v in per_map.values():
            X, Y = np.concatenate([x for x, _ in v]), np.concatenate([y for _, y in v])
            err.append((float(np.sqrt(((X - Y) ** 2).sum(1).mean())) * M, len(X)))
        ate = f"{err[0][0]:.2f} m" if len(err) == 1 else f"{np.median([e for e, _ in err]):.2f} m*"
        print(f"{run:30s} {placed / total:7.1%} {ate:>8s} {np.median(ates) * M:9.3f} m {sum(x * M > 1 for x in ates):4d} "
              f"of {len(ates):3d} {np.nanmedian(steps) * M:8.3f} m")
    print("* one map per clip or round: the median of their ATEs")
    if a.out:
        with open(a.out, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["run", "clip", "window", "t0", "t1", "frames", "ate_m", "error_1s_m"])
            w.writerows(out)


def cmd_loopmap(a):
    part = {}                                            # the LoopMap part's own poses, with the true positions (m)
    for r in rows(f"{a.part}/scores/positions.csv"):
        part.setdefault((r["window"], r["method"]), []).append(
            [float(r[k]) for k in ("time_s", "local_x", "local_y", "local_z", "ref_x_m", "ref_y_m", "ref_z_m")])
    out, table = [], {}

    def add(method, window, n, frames, t, X, Y):
        ate, step = window_errors(t, X, Y) if n >= 4 else (float("nan"), float("nan"))
        table.setdefault(method, []).append((min(1, n / frames), ate, step))
        out.append([method, window, f"{min(1, n / frames):.4f}", f"{ate:.4f}", f"{step:.4f}"])

    for k, clip, video in json.load(open(f"{a.part}/plan.json")):
        window, c = f"{clip}_{k:02d}", f"r03_{clip}"
        t0, t1 = (video[0] + 4) / 60, (video[-1] + 4) / 60          # a clip's first frame is stamped 4/60 s
        for method in ("loopmap", "colmap"):
            v = np.array(sorted(part.get((window, method), []))).reshape(-1, 7)
            add(method, window, len(v), len(video), v[:, 0], v[:, 1:4], v[:, 4:])
        G = np.loadtxt(f"{a.gt}/m01_{c}_gt.tum")[:, :4]
        for run in a.runs:
            p = f"{a.eval}/{run.format(clip=c, round=c[:3])}_paths.csv"
            t, X = path_xyz(p, c) if os.path.exists(p) else (np.zeros(0), np.zeros((0, 3)))
            sel = (t > t0 - 0.13) & (t < t1 + 0.13)      # our frames are stamped 1/15 s earlier than theirs
            t, X = t[sel], X[sel]
            add(run, window, len(t), len(video), t, X * M,
                np.stack([np.interp(t, G[:, 0], G[:, i]) for i in (1, 2, 3)], 1) * M)
    print(f"{'method':24s} {'windows':>8s} {'placed':>7s} {'median ATE':>11s} {'1 s error':>10s} {'over 1 m':>9s}")
    for method, v in table.items():
        v = np.array(v)
        ok = np.isfinite(v[:, 1])
        if not ok.any():
            print(f"{method:24s} {0:5d}/{len(v)}")
            continue
        print(f"{method:24s} {ok.sum():5d}/{len(v)} {v[:, 0].mean():7.1%} {np.median(v[ok, 1]):9.3f} m "
              f"{np.nanmedian(v[ok, 2]):8.3f} m {(v[ok, 1] > 1).sum():9d}")
    if a.out:
        with open(a.out, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["method", "window", "placed", "ate_m", "error_1s_m"])
            w.writerows(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("folds")
    p.add_argument("eval"), p.add_argument("gt"), p.add_argument("out")
    p.add_argument("--prefix", default="solo_", help="solo maps to check, e.g. solo_seq_ for night 4's")
    p = sub.add_parser("same_frames")
    p.add_argument("eval"), p.add_argument("gt")
    p.add_argument("--merge", default="merge_sift_{round}")
    p.add_argument("--solo", default="solo_sift_{clip}")
    p.add_argument("--other", default="dpvslam_{clip}", help="one run, or several comma-separated (their median)")
    p.add_argument("--table", default="table.csv", help="the main table's CSV, for the clips and their frame counts")
    p = sub.add_parser("joins")
    p.add_argument("eval")
    p.add_argument("--prefix", default="merge_", help="merges to check, e.g. merge_seqsift_")
    p.add_argument("--out", help="CSV with one row per join")
    p = sub.add_parser("windows")
    p.add_argument("eval"), p.add_argument("gt"), p.add_argument("runs", nargs="+")
    p.add_argument("--seconds", type=float, default=20)
    p.add_argument("--out", help="CSV with one row per window")
    p = sub.add_parser("loopmap")
    p.add_argument("eval"), p.add_argument("gt"), p.add_argument("part"), p.add_argument("runs", nargs="+")
    p.add_argument("--out", help="CSV with one row per method and window")
    a = ap.parse_args()
    globals()["cmd_" + a.cmd](a)


if __name__ == "__main__":
    main()
