"""One row per merge: the biggest map, scored with one alignment. "right" = frames within 1 m of the true position, as a
share of ALL frames of those players; for it the map is aligned so that most frames fit (kind to maps with outliers)."""
import numpy as np
import break_check as bc
from plot_merge import load, NAME

N = {"CT_esco": 299, "CT_allganja": 107, "CT_vovchik": 363}


def robust(C, Y, rng, it=3000):
    best = np.zeros(len(C), bool)
    for _ in range(it):
        k = rng.choice(len(C), 4, replace=False)
        ok = np.linalg.norm(C @ (M := fit(C[k], Y[k]))[0].T + M[1] - Y, axis=1) < 1
        if ok.sum() > best.sum():
            best = ok
    for _ in range(5):
        M = fit(C[best], Y[best])
        ok = np.linalg.norm(C @ M[0].T + M[1] - Y, axis=1) < 1
        if ok.sum() <= best.sum():
            break
        best = ok
    return best


def fit(x, y):
    mx, my = x.mean(0), y.mean(0)
    U, D, Vt = np.linalg.svd((y - my).T @ (x - mx))
    S = np.diag([1, 1, np.sign(np.linalg.det(U) * np.linalg.det(Vt)) or 1])
    R = U @ S @ Vt
    s = np.trace(np.diag(D) @ S) / max(((x - mx) ** 2).sum(), 1e-12)
    return s * R, my - s * R @ mx


def row(f, who):
    P, t, C, Y = max(load(f).values(), key=lambda g: len(g[0]))
    P, rng = np.array(P), np.random.default_rng(0)
    e = np.linalg.norm(bc.align(C, Y) - Y, axis=1)
    ok = robust(C, Y, rng)
    n = sum(N["CT_" + w] for w in who)
    start = (P == "CT_esco") & (t < 22.5)
    return dict(placed=len(P), n=n, ate=np.sqrt((e ** 2).mean()), med=np.median(e), right=ok.sum() / n,
                esco=(ok & (P == "CT_esco")).sum() / 299, start=f"{(ok & start).sum()}/14",
                keys={(p, round(x, 3)): (c, y) for p, x, c, y in zip(P, t, C, Y)})


if __name__ == "__main__":
    print(f"{'merge':38s} placed      ATE   median  right(all)  right(ESCO)  ESCO's first 14 frames right")
    R = {}
    for who in (["esco"], ["esco", "allganja"], ["esco", "vovchik"], ["esco", "allganja", "vovchik"]):
        for tag in ("models_plain", "models_check", "cut_plain", "cut_check"):
            k = f"{tag}_{'+'.join(who)}"
            r = R[k] = row(f"results/poses/{k}.csv", who)
            print(f"{k:38s} {r['placed']:3d}/{r['n']:3d} {r['ate']:7.2f} m {r['med']:6.2f} m {100 * r['right']:7.0f} % {100 * r['esco']:10.0f} %    {r['start']}")
        print()
    a = "_esco+allganja+vovchik"
    L = [t + a for t in ("models_plain", "cut_plain", "cut_check")]
    K = sorted(set.intersection(*(set(R[k]["keys"]) for k in L)))
    for k in L:
        C, Y = (np.array([R[k]["keys"][q][i] for q in K]) for i in (0, 1))
        e = np.linalg.norm(bc.align(C, Y) - Y, axis=1)
        print(f"on the {len(K)} frames all three place: {k:38s} {np.sqrt((e ** 2).mean()):6.2f} m")
