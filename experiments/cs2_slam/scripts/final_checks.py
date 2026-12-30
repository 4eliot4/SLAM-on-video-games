"""final_checks.py: the main numbers of the final run (docs/results_final.md), calculated again from the camera poses.

It shares no code with mpov.py and map_checks.py, which scored the maps during the run, so it is an independent check.
It needs only numpy and files of this repository. <gt> is final_run/ground_truth.tar.gz or a folder with its files.

maps <gt> <poses.csv> [...]
    One line per map: players, share of the pictures placed, ATE, and the median, 90 %, 99 % and largest error of a
    picture. The map is laid on the true paths once, with one Sim(3) for all its players.
same <gt> <a.csv> <b.csv>
    Two maps on exactly the pictures that both place, each laid on the true paths once, on these pictures.
players <gt> <poses.csv> [...] --other '<eval>/dpvslam_{clip}.txt' [...]
    The error of each player in our maps (one Sim(3) for the whole map) against other runs of the single clips (their
    scores as text, one Sim(3) per clip); with several runs, their median.

Example, from the main folder of the repository:
    python scripts/final_checks.py maps final_run/ground_truth.tar.gz results/final_2026-12-29/poses/refined_*.csv"""
import argparse
import collections
import csv
import os
import re
import tarfile

import numpy as np

M = 0.0254                               # metres per game unit
FRAMES = {"r03": 2607, "r07": 2901}      # our pictures of round 4 and round 8


def load_gt(path):
    """clip -> times (s) and eye positions (m), 64 per second."""
    if os.path.isdir(path):
        files = {f: open(f"{path}/{f}", "rb") for f in os.listdir(path) if f.endswith("_gt.tum")}
    else:
        tar = tarfile.open(path)
        files = {os.path.basename(m.name): tar.extractfile(m) for m in tar if m.name.endswith("_gt.tum")}
    out = {}
    for name, f in files.items():
        a = np.loadtxt(f)
        out[name[4:-7]] = a[:, 0], a[:, 1:4] * M
    return out


def load_map(path):
    """The camera centres of the largest map in a pose file (world to camera: x_cam = R x + t)."""
    maps = collections.defaultdict(dict)
    for r in csv.DictReader(open(path)):
        R = np.array([[float(r[f"r{i}{j}"]) for j in range(3)] for i in range(3)])
        maps[r["group"]][r["name"]] = -R.T @ [float(r[k]) for k in ("tx", "ty", "tz")]
    return max(maps.values(), key=len)


def errors(gt, cams, names):
    """Distance of each camera from its true place (m), after one Sim(3) for all of them together."""
    X = np.array([cams[n] for n in names])
    Y = []
    for n in names:                      # r07_T_berty/t002250.jpg is the picture at 2.250 s of that clip
        clip, t = n.split("/")[0], int(n.split("/t")[1][:6]) / 1000
        Y.append([np.interp(t, gt[clip][0], gt[clip][1][:, k]) for k in range(3)])
    a, b = X - X.mean(0), np.array(Y) - np.mean(Y, 0)
    U, S, Vt = np.linalg.svd(b.T @ a)
    D = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))])
    return np.linalg.norm(np.trace(np.diag(S) @ D) / (a ** 2).sum() * a @ (U @ D @ Vt).T - b, axis=1)


def rms(e):
    return float(np.sqrt(np.mean(np.square(e))))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=("maps", "same", "players"))
    p.add_argument("gt")
    p.add_argument("poses", nargs="+")
    p.add_argument("--other", nargs="+", default=[])
    a = p.parse_args()
    gt = load_gt(a.gt)
    maps = {os.path.basename(f)[:-4]: load_map(f) for f in a.poses}
    if a.what == "maps":
        for name, cams in maps.items():
            e = errors(gt, cams, list(cams))
            total = sum(FRAMES[r] for r in {n[:3] for n in cams})
            print(f"{name:16s} {len({n.split('/')[0] for n in cams})} players, {len(cams)} of {total} pictures "
                  f"({len(cams) / total:.1%}), ATE {rms(e):.3f} m; one picture: median {np.median(e):.3f}, "
                  f"90 % {np.percentile(e, 90):.3f}, 99 % {np.percentile(e, 99):.3f}, largest {e.max():.2f} m; "
                  f"{(e > 1).sum()} over 1 m, {(e > 2).sum()} over 2 m")
    elif a.what == "same":
        (n1, m1), (n2, m2) = maps.items()
        both = sorted(set(m1) & set(m2))
        e1, e2 = errors(gt, m1, both), errors(gt, m2, both)
        print(f"{len(both)} pictures are in both maps")
        for n, e in ((n1, e1), (n2, e2)):
            print(f"{n:16s} ATE {rms(e):.3f} m, median {np.median(e):.3f} m, {(e > 2).sum()} over 2 m, largest {e.max():.1f} m")
        keep = [n for n, x, y in zip(both, e1, e2) if max(x, y) <= 2]
        if len(keep) < len(both):
            print(f"without the {len(both) - len(keep)} pictures that are over 2 m off in one of them: "
                  + ", ".join(f"{n} {rms(errors(gt, m, keep)):.3f} m" for n, m in maps.items()))
    else:
        times = []
        for cams in maps.values():
            names = list(cams)
            e = errors(gt, cams, names)
            clip = np.array([n.split("/")[0] for n in names])
            for c in sorted(set(clip)):
                ours, other = rms(e[clip == c]), []
                for f in a.other:
                    m = re.search(rf"{c}: .*?ATE ([\d.]+) units", open(f.format(clip=c)).read())
                    other.append(float(m[1]) * M)
                times.append(np.median(other) / ours if other else np.nan)
                print(f"{c:18s} ours {ours:.2f} m" + (f", other {np.median(other):6.2f} m ({min(other):.2f} to {max(other):.2f}), "
                                                      f"{times[-1]:.1f} times ours" if other else ""))
        if a.other:
            print(f"ours is lower on {sum(t > 1 for t in times)} of {len(times)} clips; the median is {np.median(times):.0f} times lower")


if __name__ == "__main__":
    main()
