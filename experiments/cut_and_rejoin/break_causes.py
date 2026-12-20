"""What is the player doing when COLMAP's path breaks? Lists every break of the bad round 4 windows with the true speed
and turn at that moment, next to all other frames, and writes watch_sheet.csv: every break, and as many moments of the
same players without one (also while running, at least 5 s from any break and from each other), to look up in the videos.
An existing watch_sheet.csv is never overwritten, because it holds notes made by hand."""
import csv
import os

import numpy as np

import break_check as bc

gt = {k[0]: v for k, v in bc.read("replay.csv", ("player",), ("time_s", "x_m", "y_m", "z_m")).items()}
clock = lambda s: "%d:%02d" % (int(s) // 60, int(s) % 60)


def motion(p, t):
    """True speed (m/s) and change of walking direction (degrees) within one second around t."""
    g = gt[p]
    a, b, c = (np.array([np.interp(s, g[:, 0], g[:, k]) for k in (1, 2, 3)]) for s in (t - .5, t, t + .5))
    u, v = (b - a)[:2], (c - b)[:2]
    nu, nv = np.linalg.norm(u), np.linalg.norm(v)
    turn = np.degrees(np.arccos(np.clip(u @ v / (nu * nv + 1e-9), -1, 1))) if min(nu, nv) > .5 else np.nan
    return np.linalg.norm(c - a), turn


W = bc.windows("colmap")
breaks, others = [], []
for w, (t, x, y) in W.items():
    p = w.rsplit("_", 1)[0]
    events = []
    for i in bc.find_breaks(t, x) if bc.piecewise_ate(x, y, [])[0] > bc.BAD else []:
        if events and t[i] - events[-1][-1] <= 1.01:
            events[-1].append(t[i])
        else:
            events.append([t[i]])
    for e in events:
        m = np.mean(e) + .125
        breaks.append((w, m, *motion(p, m)))
    near = [q for e in events for q in e]
    others += [motion(p, q) for q in t[2:-2] if all(abs(q - z) > 2 for z in near)]
for w, m, s, a in breaks:
    print(f"{w:16s} {m:6.1f} s  true speed {s:.1f} m/s  walking direction turns "
          f"{'%.0f' % a if np.isfinite(a) else '-'} deg within 1 s")
B, O = np.array([b[2:] for b in breaks]), np.array(others)
ok = lambda A: A[np.isfinite(A[:, 1]), 1]
print(f"breaks {len(B)}, other frames {len(O)}")
print(f"running (> 4 m/s): breaks {(B[:, 0] > 4).sum()}/{len(B)}, other frames {100 * (O[:, 0] > 4).mean():.0f} %")
print(f"path turns > 30 deg within 1 s: breaks {(ok(B) > 30).sum()}/{len(ok(B))}, "
      f"other frames {100 * (ok(O) > 30).mean():.0f} % of the moving ones")

rng = np.random.default_rng(1)
sheet = [(w.rsplit("_", 1)[0], m, "break") for w, m, _, _ in breaks]
for p in sorted({r[0] for r in sheet}):
    br, used = [m for q, m, _ in sheet if q == p], []
    for q in rng.permutation(np.concatenate([t for w, (t, _, _) in W.items() if w.rsplit("_", 1)[0] == p])):
        if len(used) == len(br):
            break
        if motion(p, q)[0] > 4 and all(abs(q - z) > 5 for z in br + used):
            used.append(q)
    sheet += [(p, q, "no break") for q in used]
for p, m, k in sorted(sheet):
    print(p, clock(m), k)
if os.path.exists("watch_sheet.csv"):
    print("watch_sheet.csv exists and may hold notes: not overwritten")
else:
    with open("watch_sheet.csv", "w", newline="") as f:
        c = csv.writer(f)
        c.writerow(["player", "video_time", "kind", "seen_in_the_video", "cause"])
        c.writerows([p, clock(m), k, "", ""] for p, m, k in sorted(sheet))
