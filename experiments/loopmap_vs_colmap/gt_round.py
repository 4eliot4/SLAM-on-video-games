# gt_round.py: ground truth of every player in one clip (a tick range of the replay), found by Steam ID, so that
# names with odd characters ({ESC}?, Уругвай) cause no trouble.
# For each player it writes <out>/<prefix>_<label>_gt.tum (seconds from the clip start; eye position in game units,
# lowered while crouching; camera-to-world quaternion qx qy qz qw in the OpenCV convention, as gt_from_demo.py), already
# shifted by +2/60 s because each frame shows the game 2/60 s early (runbook H6; checked again on the December clips),
# and <out>/<prefix>_<label>_flags.csv: per tick alive, scoped, flashed, hit, hazard and clean.
# Clean is pick_segments.py's rule per tick: alive, past the freeze time, not scoped, not flashed, not hit in the last
# second, and no smoke, fire or HE grenade close by. <out>/<prefix>_players.txt gives the freeze-time end and a summary.
# Usage: python gt_round.py <demo.dem> <start tick> <end tick> <out dir> <prefix> <steamid:label> [<steamid:label> ...]
# Needs numpy, pandas and demoparser2 only.
import os
import sys

import numpy as np
import pandas as pd
from demoparser2 import DemoParser

TPS = 64.0
SHIFT = 2 / 60
STAND, CROUCH = 64.0, 46.0      # CS2 eye heights in game units, standing and fully crouched
R_SMOKE, R_FIRE, R_HE = 700, 500, 500
HIT_S, HE_S = 1.0, 1.0

demo, t0, t1, out, prefix = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]
want = dict(a.split(":", 1) for a in sys.argv[6:])
os.makedirs(out, exist_ok=True)
p = DemoParser(demo)


def event(name, **kw):
    try:
        d = p.parse_event(name, **kw)
    except Exception:
        d = pd.DataFrame()
    return d if len(d) else pd.DataFrame(columns=["tick", "user_steamid", "entityid", "x", "y", "z", "blind_duration"])


def to_quat(R):
    # rotation matrices (n, 3, 3) to quaternions (n, 4) as x, y, z, w with w >= 0
    q = np.zeros((len(R), 4))
    for i, m in enumerate(R):
        tr = m[0, 0] + m[1, 1] + m[2, 2]
        if tr > 0:
            s = 2 * np.sqrt(tr + 1)
            q[i] = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4]
        elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
            s = 2 * np.sqrt(1 + m[0, 0] - m[1, 1] - m[2, 2])
            q[i] = [s / 4, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s, (m[2, 1] - m[1, 2]) / s]
        elif m[1, 1] > m[2, 2]:
            s = 2 * np.sqrt(1 + m[1, 1] - m[0, 0] - m[2, 2])
            q[i] = [(m[0, 1] + m[1, 0]) / s, s / 4, (m[1, 2] + m[2, 1]) / s, (m[0, 2] - m[2, 0]) / s]
        else:
            s = 2 * np.sqrt(1 + m[2, 2] - m[0, 0] - m[1, 1])
            q[i] = [(m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, s / 4, (m[1, 0] - m[0, 1]) / s]
    return q * np.where(q[:, 3:4] < 0, -1, 1)


fe = [int(t) for t in sorted(set(event("round_freeze_end")["tick"].astype(int))) if t0 - 64 * 30 <= t <= t1]
freeze_end = max([t for t in fe if t <= t1] or [t0])
cols = ["X", "Y", "Z", "pitch", "yaw", "duck_amount", "is_alive", "is_scoped", "team_num"]
rows = p.parse_ticks(cols, ticks=list(range(t0, t1 + 1)))
rows["steamid"] = rows["steamid"].astype(str)

haz = []  # (first tick, last tick, x, y, radius)
for start, end, rad, default in [("smokegrenade_detonate", "smokegrenade_expired", R_SMOKE, 22),
                                 ("inferno_startburn", "inferno_expire", R_FIRE, 7)]:
    s, e = event(start), event(end)
    for _, r in s.iterrows():
        a = int(r["tick"])
        later = e[(e["entityid"] == r["entityid"]) & (e["tick"] >= a) & (e["tick"] <= a + 30 * TPS)]["tick"]
        b = int(later.min()) if len(later) else a + int(default * TPS)
        if b >= t0 and a <= t1:
            haz.append((a, b, float(r["x"]), float(r["y"]), rad))
for _, r in event("hegrenade_detonate").iterrows():
    a = int(r["tick"])
    if t0 <= a <= t1:
        haz.append((a, a + int(HE_S * TPS), float(r["x"]), float(r["y"]), R_HE))
blind = event("player_blind")
hurt = event("player_hurt")

summary = []
for sid, label in want.items():
    g = rows[rows["steamid"] == sid].sort_values("tick")
    if g.empty:
        sys.exit(f"No player with Steam ID {sid} in ticks {t0}-{t1}")
    tick = g["tick"].to_numpy()
    pos = g[["X", "Y", "Z"]].to_numpy(float, copy=True)
    pos[:, 2] += STAND - (STAND - CROUCH) * g["duck_amount"].fillna(0).to_numpy(float)
    pi, ya = np.radians(g["pitch"].to_numpy(float)), np.radians(g["yaw"].to_numpy(float))
    fwd = np.stack([np.cos(pi) * np.cos(ya), np.cos(pi) * np.sin(ya), -np.sin(pi)], 1)
    right = np.stack([np.sin(ya), -np.cos(ya), np.zeros_like(ya)], 1)
    down = np.cross(fwd, right)
    q = to_quat(np.stack([right, down, fwd], 2))       # columns: the camera's x, y, z axes in world coordinates
    t = (tick - t0) / TPS + SHIFT
    base = f"{out}/{prefix}_{label}"
    np.savetxt(f"{base}_gt.tum", np.column_stack([t, pos, q]), fmt="%.6f")

    alive = g["is_alive"].fillna(False).to_numpy(bool)
    scoped = g["is_scoped"].fillna(False).to_numpy(bool)
    flashed = np.zeros(len(tick), bool)
    for _, r in blind[blind["user_steamid"].astype(str) == sid].iterrows():
        a = int(r["tick"])
        flashed |= (tick >= a) & (tick <= a + float(r["blind_duration"]) * TPS)
    hit = np.zeros(len(tick), bool)
    for a in hurt[hurt["user_steamid"].astype(str) == sid]["tick"].astype(int):
        hit |= (tick >= a) & (tick <= a + HIT_S * TPS)
    near = np.zeros(len(tick), bool)
    for a, b, x, y, rad in haz:
        near |= (tick >= a) & (tick <= b) & (np.hypot(pos[:, 0] - x, pos[:, 1] - y) < rad)
    clean = alive & (tick >= freeze_end) & ~scoped & ~flashed & ~hit & ~near
    pd.DataFrame({"t": np.round(t, 6), "tick": tick, "alive": alive.astype(int), "scoped": scoped.astype(int),
                  "flashed": flashed.astype(int), "hit": hit.astype(int), "hazard": near.astype(int),
                  "clean": clean.astype(int)}).to_csv(f"{base}_flags.csv", index=False)
    dead = tick[~alive]
    end = (dead.min() - t0) / TPS + SHIFT if len(dead) else t[-1]
    summary.append(f"{prefix}_{label}: {g['name'].iloc[0]}, alive {(freeze_end - t0) / TPS + SHIFT:.2f}-{end:.2f} s, "
                   f"clean {clean.mean() * 100:.0f} % of ticks, scoped {scoped[alive].mean() * 100:.0f} % while alive")
with open(f"{out}/{prefix}_players.txt", "w") as f:
    f.write(f"freeze_end_s {(freeze_end - t0) / TPS + SHIFT:.6f}\n" + "\n".join(summary) + "\n")
print("\n".join(summary))
