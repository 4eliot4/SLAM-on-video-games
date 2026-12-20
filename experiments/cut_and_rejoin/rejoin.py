"""Shivamm's merge (mpov.py merge) plus one check that needs no ground truth: after a join, no player may jump.

The same running-speed rule that finds the breaks also judges the joins. For two pieces of one player that follow each
other within GAP s, the step from one to the other in the joined map must not be more than 2x faster than the player's
90th-percentile step in that map. The last frames before a break are often a few metres off themselves, so the step is
measured twice: at the seam, and from INSIDE frames (0.5 s) inside both pieces.
  - too fast both times: the player jumps, the join is refused;
  - fine both times: the player walks on smoothly, which counts as a second witness, like a second agreeing piece pair;
  - otherwise the seam says nothing, and the join needs the same support as in Shivamm's merge;
  - if undoing an earlier join lets more players walk on smoothly (then: more support), it is undone.
speed=False is Shivamm's merge, step by step.

The three-way rule was chosen on 20 Dec 2026 after looking at the right and wrong joins of these three clips, so these
clips cannot show that it works in general: test it unchanged on other maps.

    python rejoin.py <cache folder>        reads models/, models_cut/, frames/ and sift.db, writes results/poses/*.csv
The fitted joins are kept in the cache folder. Empty it after the maps change."""
import os
import pickle
import sys
from collections import namedtuple

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cs2_slam", "scripts"))
import break_check as bc
import mpov as m

GAP = 5.0
INSIDE = 2
A = namedtuple("A", "min_links min_moments strong_links strong_moments agree_deg agree_frac")(3, 2, 20, 4, 5.0, .15)
SEQS = ["r03_CT_allganja", "r03_CT_esco", "r03_CT_vovchik"]


def load(models, cache):
    """Pieces and the fitted joins between them; same calls, order and random seed as mpov.py merge."""
    if os.path.exists(cache):
        return pickle.load(open(cache, "rb"))
    info = {n: (t, c) for n, t, c in m.read_frames("frames", set(SEQS))}
    subs = m.merge_pieces(models, "solo_sift_", SEQS, info, 10)
    links = m.merge_links("sift.db", subs, 30)
    rng = np.random.default_rng(0)
    edges = []
    for (pa, pb), L in sorted(links.items()):
        if len(L) < A.min_links:
            continue
        got = m.merge_fit([l + (pa, pb) for l in L], subs, rng, 2000, 10.0, 6)
        if got is None:
            continue
        S, sup, pts = got
        mom = {(round(info[L[k][0]][0] / 2), round(info[L[k][1]][0] / 2)) for k in sup}
        edges.append({"a": pa, "b": pb, "S": S, "support": len(sup), "moments": len(mom), "links": len(L)})
    subs = [{k: P[k] for k in ("seq", "names", "C", "time", "R", "t")} for P in subs]
    pickle.dump((subs, edges), open(cache, "wb"))
    return subs, edges


def label(x):
    return f"{x['seq'][7:]} {x['time'][0]:.0f}-{x['time'][-1]:.0f} s"


def merge(subs, edges, speed, banned=frozenset()):
    """Greedy merge. Returns each piece's group and Sim(3) into it, the joins made, and (smooth follow-ons, support)."""
    n = len(subs)
    root, T = list(range(n)), [(1.0, np.eye(3), np.zeros(3)) for _ in subs]
    follow = []                                    # pieces of one player that follow each other in time
    for s in {x["seq"] for x in subs}:
        o = sorted((p for p in range(n) if subs[p]["seq"] == s), key=lambda p: subs[p]["time"][0])
        follow += [(p, q) for p, q in zip(o[:-1], o[1:]) if 0 < subs[q]["time"][0] - subs[p]["time"][-1] <= GAP]

    def seam(p, q, Tp, Tq):
        """1 smooth, -1 jump, 0 unclear"""
        a, b = m.sim3_apply(Tp, subs[p]["C"]), m.sim3_apply(Tq, subs[q]["C"])
        v = np.concatenate([np.linalg.norm(np.diff(c, axis=0), axis=1) / np.diff(subs[k]["time"]) for c, k in ((a, p), (b, q))])
        dt = np.concatenate([np.diff(subs[k]["time"]) for k in (p, q)])
        top = bc.THRESHOLD * np.percentile(v[dt < .3], 90)
        fast = [np.linalg.norm(b[i] - a[-1 - i]) / (subs[q]["time"][i] - subs[p]["time"][-1 - i]) > top for i in (0, INSIDE)]
        return -1 if all(fast) else 0 if any(fast) else 1

    def moves(e, g):
        if root[e["b"]] == g:
            return m.sim3_compose(T[e["a"]], m.sim3_compose(m.sim3_inverse(e["S"]), m.sim3_inverse(T[e["b"]])))
        return m.sim3_compose(T[e["b"]], m.sim3_compose(e["S"], m.sim3_inverse(T[e["a"]])))

    def agree(M1, M2, cams):
        d1, d2 = m.sim3_apply(M1, cams), m.sim3_apply(M2, cams)
        spread = np.linalg.norm(d1 - d1.mean(0), axis=1).mean() + 1e-9
        return m.sim3_angle(M1, M2) < A.agree_deg and np.linalg.norm(d1 - d2, axis=1).mean() < A.agree_frac * spread

    joins = []
    while True:
        by = {}
        for k, e in enumerate(edges):
            ga, gb = root[e["a"]], root[e["b"]]
            if k not in banned and e["support"] >= A.min_links and e["moments"] >= A.min_moments and ga != gb:
                by.setdefault((min(ga, gb), max(ga, gb)), []).append(k)
        best = None
        for (to, frm), ks in by.items():
            cams = np.concatenate([m.sim3_apply(T[p], subs[p]["C"]) for p in range(n) if root[p] == frm])
            Ms = [moves(edges[k], frm) for k in ks]
            for i, k in enumerate(ks):
                e, smooth = edges[k], 0
                if speed:
                    new = lambda p: m.sim3_compose(Ms[i], T[p]) if root[p] == frm else T[p]
                    J = [seam(p, q, new(p), new(q)) for p, q in follow if {root[p], root[q]} == {to, frm}]
                    if -1 in J:
                        continue
                    smooth = J.count(1)
                wit = [ks[j] for j in range(len(ks)) if j == i or agree(Ms[i], Ms[j], cams)]
                strong = e["support"] >= A.strong_links and e["moments"] >= A.strong_moments
                score = sum(edges[w]["support"] for w in wit)
                ok = len(wit) + smooth >= 2 or strong
                if best is None or (ok, score) > best[:2]:
                    best = (ok, score, to, frm, k, Ms[i], wit, smooth)
        if best is None or not best[0]:
            break
        _, score, to, frm, k, M, wit, smooth = best
        for p in range(n):
            if root[p] == frm:
                T[p], root[p] = m.sim3_compose(M, T[p]), to
        joins.append((k, wit, smooth, score))
    good = sum(root[p] == root[q] and seam(p, q, T[p], T[q]) == 1 for p, q in follow)
    return root, T, joins, (good, sum(j[3] for j in joins))


def solve(subs, edges, speed):
    banned = frozenset()
    best = merge(subs, edges, speed, banned)
    while speed:
        tries = [(merge(subs, edges, True, banned | set(w)), banned | set(w)) for _, w, _, _ in best[2]]
        top = max(tries, key=lambda x: x[0][3], default=None)
        if top is None or top[0][3] <= best[3]:
            break
        new = top[1] - banned
        print("  undone: " + "; ".join(f"{label(subs[edges[k]['a']])} + {label(subs[edges[k]['b']])}" for k in sorted(new)))
        best, banned = top
    return best


def save(f, subs, root, T):
    import csv
    with open(f, "w", newline="") as h:
        w = csv.writer(h)
        w.writerow(["group", "name"] + [f"r{i}{j}" for i in range(3) for j in range(3)] + ["tx", "ty", "tz"])
        seen = set()
        for p in sorted(range(len(subs)), key=lambda p: -len(subs[p]["names"])):
            for n in subs[p]["names"]:
                if (root[p], n) in seen:
                    continue
                seen.add((root[p], n))
                c = m.sim3_apply(T[p], (-subs[p]["R"][n].T @ subs[p]["t"][n])[None])[0]
                R = (T[p][1] @ subs[p]["R"][n].T).T
                w.writerow([root[p], n] + [f"{v:.9f}" for v in R.ravel()] + [f"{v:.6f}" for v in -R @ c])


if __name__ == "__main__":
    cache = sys.argv[1]
    os.makedirs(cache, exist_ok=True)
    os.makedirs("results/poses", exist_ok=True)
    for tag, models in (("models", "models"), ("cut", "models_cut")):
        subs, edges = load(models, f"{cache}/edges_{tag}.pkl")
        for who in (["esco"], ["esco", "allganja"], ["esco", "vovchik"], ["esco", "allganja", "vovchik"]):
            keep = [p for p, x in enumerate(subs) if x["seq"][7:] in who]
            S = [subs[p] for p in keep]
            E = [{**e, "a": keep.index(e["a"]), "b": keep.index(e["b"])} for e in edges if e["a"] in keep and e["b"] in keep]
            for speed in (False, True):
                name = f"{tag}_{'check' if speed else 'plain'}_{'+'.join(who)}"
                print(name)
                root, T, joins, score = solve(S, E, speed)
                for k, wit, smooth, _ in joins:
                    print("  join " + " | ".join(f"{label(S[E[w]['a']])} + {label(S[E[w]['b']])} ({E[w]['support']})" for w in wit)
                          + (f" | {smooth} smooth follow-on" if smooth else ""))
                save(f"results/poses/{name}.csv", S, root, T)
