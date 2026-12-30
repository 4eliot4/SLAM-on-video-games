"""For every break: which other players walked the same stretch in the same direction at any time in the round?
Uses the true positions only, so it says who COULD have seen both sides of a break, not whether images match.
A helper must pass within NEAR m of the path shortly before AND shortly after the break, in one go, heading within
ANGLE degrees of the broken player (people mostly look where they walk; the view direction is not in this data)."""
import contextlib
import io

import numpy as np

import break_check as bc

with contextlib.redirect_stdout(io.StringIO()):
    import same_places as sp

NEAR, ANGLE, SIDE, GO = 4.0, 60, 3.0, 12.0
gt = {k[0]: np.array(v) for k, v in bc.read("replay.csv", ("player",), ("time_s", "x_m", "y_m", "z_m")).items()}


def state(p):
    g = gt[p]
    t = np.arange(g[0, 0] + .5, g[-1, 0] - .5, .25)
    f = lambda s: np.column_stack([np.interp(s, g[:, 0], g[:, k]) for k in (1, 2, 3)])
    return t, f(t), (f(t + .5) - f(t - .5))[:, :2]


S = {p: state(p) for p in gt}


def passes(p, q, o):
    """Times at which o is near p's path before and after q, with a matching heading."""
    t, x, v = S[p]
    T, X, V = S[o]
    out = []
    for a, b in ((q - SIDE, q - .25), (q + .25, q + SIDE)):
        m = (t >= a) & (t <= b)
        d = np.linalg.norm(X[:, None] - x[m][None], axis=2)
        c = np.einsum("ik,jk->ij", V, v[m]) / (np.linalg.norm(V, axis=1)[:, None] * np.linalg.norm(v[m], axis=1)[None] + 1e-9)
        out.append(T[((d < NEAR) & (c > np.cos(np.radians(ANGLE)))).any(1)])
    return out


def helpers(p, q):
    H = []
    for o in gt:
        if o != p:
            a, b = passes(p, q, o)
            if len(a) and len(b) and ((b[:, None] - a[None] >= 0) & (b[:, None] - a[None] <= GO)).any():
                H.append(o)
    return H


if __name__ == "__main__":
    n = []
    for p, q in sp.events:
        h = helpers(p, q)
        n.append(len(h))
        print(f"{p:11s} {int(q + .125) // 60}:{int(q + .125) % 60:02d}  {len(h)} helpers: {', '.join(h) or '-'}")
    print(f"breaks with at least one helper: {sum(k > 0 for k in n)} of {len(n)}; at least two: {sum(k > 1 for k in n)}")
