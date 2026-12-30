# pick_round.py: find the rounds of a CS2 replay that are best for recording several players' views of the same
# moments, for the multi-player map test. For every round it reports how long play stays free of smokes, fires,
# flashes, explosions and deaths after the freeze time, and for every player how long their own view stays clean,
# how much they move, where they go and how much their path overlaps with each other player's.
# Usage: python pick_round.py <demo.dem> [--rounds 4,7] [--max 60] [--csv out.csv]
#   --rounds  show the per-player detail only for these rounds (the game's round numbers, starting at 1)
#   --max     longest window to consider after the freeze time, in seconds (default 60)
#   --csv     also write one row per round and player
# Needs demoparser2 (pip install demoparser2), which also brings pandas, numpy, polars and pyarrow.
import argparse
import numpy as np
import pandas as pd
from demoparser2 import DemoParser

TPS = 64        # replay ticks per second
STEP = 8        # sample player positions every 8 ticks (8 per second)
R_SMOKE = 700   # a player closer than this many game units (about 18 m) to a smoke is taken to look into it
R_FIRE = 500    # the same for a fire (molotov or incendiary)
R_HE = 500      # and for an HE explosion
R_SEEN = 1500   # smokes and fires closer than this (about 38 m) are counted as possibly in the distance
NEAR = 300      # two paths overlap where they pass within 300 units (about 7.6 m) of each other, at any time
SAME_FLOOR = 100

ap = argparse.ArgumentParser()
ap.add_argument("demo")
ap.add_argument("--rounds", default="")
ap.add_argument("--max", type=float, default=60.0)
ap.add_argument("--csv", default="")
a = ap.parse_args()
p = DemoParser(a.demo)


def event(name):
    try:
        d = p.parse_event(name, player=["team_num"])
    except Exception:
        d = pd.DataFrame()
    return d if len(d) else pd.DataFrame(columns=["tick", "user_name", "entityid", "x", "y", "z"])


freeze_end = sorted(set(event("round_freeze_end")["tick"].astype(int)))
prestart = sorted(set(event("round_prestart")["tick"].astype(int)))
last_tick = int(p.parse_header().get("playback_ticks", 0) or 0) or max(prestart + freeze_end) + 120 * TPS

# Utility with a start and an end: smokes and fires, matched by entity id. Entity ids are reused, and a round
# restart removes smokes without an "expired" event, so a match more than max_s later is ignored.
def lifetimes(start_name, end_name, default_s, max_s):
    s, e = event(start_name), event(end_name)
    out = []
    for _, r in s.iterrows():
        t0 = int(r["tick"])
        later = e[(e["entityid"] == r["entityid"]) & (e["tick"] >= t0) & (e["tick"] <= t0 + max_s * TPS)]["tick"]
        end = int(later.min()) if len(later) else t0 + int(default_s * TPS)
        end = min([end] + [t for t in prestart if t > t0])
        out.append((t0, end, float(r["x"]), float(r["y"]), float(r["z"]), str(r["user_name"])))
    return out


smokes = lifetimes("smokegrenade_detonate", "smokegrenade_expired", 22, 30)
fires = lifetimes("inferno_startburn", "inferno_expire", 7, 12)
flashes = event("flashbang_detonate")
hes = event("hegrenade_detonate")
decoys = event("decoy_started")
deaths = event("player_death")
blinds = event("player_blind")
blinds = blinds[blinds.get("blind_duration", pd.Series(dtype=float)) > 0.3] if len(blinds) else blinds
zooms = event("weapon_zoom")
hurts = event("player_hurt")
shots = event("weapon_fire")
if len(shots):  # gunshots only: weapon_fire also fires for knife swings and grenade throws
    not_gun = "knife|bayonet|grenade|flashbang|molotov|decoy|c4|taser|healthshot"
    shots = shots[~shots["weapon"].astype(str).str.contains(not_gun, case=False)]

rounds = []
for i, fe in enumerate(freeze_end):
    nxt = [t for t in prestart if t > fe]
    start = max([t for t in prestart if t <= fe] or [fe - 20 * TPS])
    end = min(nxt[0] if nxt else last_tick, fe + int(a.max * TPS))
    rounds.append((i + 1, start, fe, end, nxt[0] if nxt else last_tick))

# Player positions in every round's window, 8 per second
ticks = sorted({t for _, _, fe, end, _ in rounds for t in range(fe, end + 1, STEP)})
pos = p.parse_ticks(["X", "Y", "Z", "yaw", "team_num", "is_alive", "last_place_name"], ticks=ticks)
pos = pos[pos["team_num"].isin([2, 3])]
TEAM = {2: "T", 3: "CT"}


def first_after(df, fe, end, who=None):
    if not len(df):
        return None
    d = df[(df["tick"] >= fe) & (df["tick"] <= end)]
    if who is not None:
        d = d[d["user_name"] == who]
    return int(d["tick"].min()) if len(d) else None


def fmt_s(t, fe):
    return "-" if t is None else f"{(t - fe) / TPS:.1f} s"


want = {int(x) for x in a.rounds.split(",") if x.strip()}
rows, summary = [], []
for rnd, start, fe, end, rend in rounds:
    # The first event anywhere on the map that ends a fully clean window
    cands = []
    for t0, _, _, _, _, who in smokes:
        if fe <= t0 <= end:
            cands.append((t0, f"smoke by {who}"))
    for t0, _, _, _, _, who in fires:
        if fe <= t0 <= end:
            cands.append((t0, f"fire by {who}"))
    for df, what in [(flashes, "flash"), (hes, "HE grenade"), (decoys, "decoy"), (deaths, "kill")]:
        if len(df):
            d = df[(df["tick"] >= fe) & (df["tick"] <= end)]
            for _, r in d.iterrows():
                label = f"{r['user_name']} killed" if what == "kill" else f"{what} ({r['user_name']})"
                cands.append((int(r["tick"]), label))
    cands.sort()
    clean_end = cands[0][0] if cands else end
    first_kill = first_after(deaths, fe, rend)
    first_shot = first_after(shots, fe, rend)
    n_util30 = sum(1 for t0, *_ in smokes + fires if fe <= t0 <= fe + 30 * TPS) + sum(
        int(((df["tick"] >= fe) & (df["tick"] <= fe + 30 * TPS)).sum()) if len(df) else 0 for df in (flashes, hes))

    # Each player's own clean window
    pr = pos[(pos["tick"] >= fe) & (pos["tick"] <= end)]
    players = {}
    for name, g in pr.groupby("name"):
        g = g.sort_values("tick")
        g = g[g["is_alive"]]
        if g.empty:
            continue
        team = TEAM.get(int(g["team_num"].iloc[0]), "?")
        stops = []
        for df, why in [(deaths, "died"), (blinds, "flashed"), (zooms, "scoped in"), (hurts, "hit")]:
            t = first_after(df, fe, end, name)
            if t is not None:
                stops.append((t, why))
        xyz = g[["X", "Y", "Z"]].to_numpy(float)
        tt = g["tick"].to_numpy()
        for kind, items, rad in [("smoke", smokes, R_SMOKE), ("fire", fires, R_FIRE)]:
            for t0, t1, x, y, z, _ in items:
                m = (tt >= t0) & (tt <= t1)
                if m.any():
                    d = np.hypot(xyz[m, 0] - x, xyz[m, 1] - y)
                    near = np.nonzero(d < rad)[0]
                    if len(near):
                        stops.append((int(tt[m][near[0]]), f"{kind} nearby"))
        if len(hes):
            for _, r in hes[(hes["tick"] >= fe) & (hes["tick"] <= end)].iterrows():
                k = np.argmin(np.abs(tt - r["tick"]))
                if np.hypot(xyz[k, 0] - r["x"], xyz[k, 1] - r["y"]) < R_HE:
                    stops.append((int(r["tick"]), "HE nearby"))
        stops.sort()
        stop_t, why = stops[0] if stops else (int(tt[-1]), "window end")
        seen = 0  # smokes and fires within R_SEEN while the view is still clean
        for t0, t1, x, y, z, _ in smokes + fires:
            m = (tt >= t0) & (tt <= min(t1, stop_t))
            if m.any() and (np.hypot(xyz[m, 0] - x, xyz[m, 1] - y) < R_SEEN).any():
                seen += 1
        w = tt <= stop_t
        sx, st, syaw = xyz[w], tt[w], g["yaw"].to_numpy(float)[w]
        step_len = np.hypot(np.diff(sx[:, 0]), np.diff(sx[:, 1]))
        speed = step_len / (np.diff(st) / TPS) if len(st) > 1 else np.zeros(0)
        places = []
        for pl in g["last_place_name"][w]:
            if pl and (not places or places[-1] != pl):
                places.append(pl)
        players[name] = dict(team=team, secs=(stop_t - fe) / TPS, why=why, path=float(step_len.sum()),
                             moving=float((speed > 50).mean() * 100) if len(speed) else 0.0, xyz=sx, yaw=syaw,
                             places=places, seen=seen)

    # Path overlap between every two players: share of each one's clean path that passes near the other's
    names = sorted(players, key=lambda n: (players[n]["team"], n))
    ov = {}
    for i, n1 in enumerate(names):
        for n2 in names[i + 1:]:
            A, B = players[n1]["xyz"], players[n2]["xyz"]
            if len(A) == 0 or len(B) == 0:
                ov[(n1, n2)] = 0.0
                continue
            dxy = np.hypot(A[:, None, 0] - B[None, :, 0], A[:, None, 1] - B[None, :, 1])
            close = (dxy < NEAR) & (np.abs(A[:, None, 2] - B[None, :, 2]) < SAME_FLOOR)
            ov[(n1, n2)] = 100 * 0.5 * (close.any(1).mean() + close.any(0).mean())
    usable = [n for n in names if players[n]["secs"] >= 20 and players[n]["moving"] >= 40]
    team_ov = {}
    for tm in ("T", "CT"):
        mem = [n for n in names if players[n]["team"] == tm]
        vals = [ov[(x, y)] if (x, y) in ov else ov[(y, x)] for i, x in enumerate(mem) for y in mem[i + 1:]]
        team_ov[tm] = np.mean(vals) if vals else 0.0
    summary.append((rnd, start, fe, rend, (clean_end - fe) / TPS, cands[0][1] if cands else "none in window",
                    fmt_s(first_kill, fe), fmt_s(first_shot, fe), n_util30,
                    sum(players[n]["team"] == "T" for n in usable), sum(players[n]["team"] == "CT" for n in usable),
                    team_ov["T"], team_ov["CT"]))
    for n in names:
        q = players[n]
        rows.append(dict(round=rnd, round_start_tick=start, freeze_end_tick=fe, player=n, team=q["team"],
                         clean_s=round(q["secs"], 1), clean_ends_with=q["why"], path_units=round(q["path"]),
                         moving_pct=round(q["moving"]), far_smokes_fires=q["seen"], places=" > ".join(q["places"])))
    if rnd in want:
        print(f"\n== Round {rnd}: starts at tick {start}, freeze time ends at tick {fe}, next round at tick {rend} ==")
        print(f"Clean for everyone until {(clean_end - fe) / TPS:.1f} s after the freeze time "
              f"({cands[0][1] if cands else 'nothing happens'}); first shot {fmt_s(first_shot, fe)}, "
              f"first kill {fmt_s(first_kill, fe)}")
        print("Each player's own clean window (counted from the end of the freeze time):")
        for n in names:
            q = players[n]
            print(f"  {q['team']:2s} {n[:22]:22s} {q['secs']:5.1f} s, ends: {q['why']:13s} path {q['path']:5.0f} units, "
                  f"moving {q['moving']:3.0f} %, {q['seen']} smoke(s)/fire(s) in the distance  {' > '.join(q['places'][:6])}")
        print(f"Path overlap in % (share of the two clean paths that pass within {NEAR} units of each other):")
        short = {n: n[:10] for n in names}
        print("  " + " " * 13 + " ".join(f"{short[n]:>10s}" for n in names))
        for n1 in names:
            cells = []
            for n2 in names:
                if n1 == n2:
                    cells.append(f"{'-':>10s}")
                else:
                    v = ov[(n1, n2)] if (n1, n2) in ov else ov[(n2, n1)]
                    cells.append(f"{v:10.0f}")
            print(f"  {players[n1]['team']:2s} {short[n1]:10s} " + " ".join(cells))

print("\n== Every round: how long it stays clean after the freeze time ==")
print("round  ticks (start, freeze end, next)   clean for all  ended by                         first shot  first kill"
      "  utility in 30 s  players clean 20 s+ and moving (T/CT)  overlap T/CT %")
for r in summary:
    rnd, start, fe, rend, cl, what, fk, fs, nu, ut, uct, ot, oct_ = r
    print(f"{rnd:5d}  {start:6d} {fe:6d} {rend:6d}           {cl:6.1f} s       {what[:32]:32s} {fs:>10s} {fk:>10s}"
          f"  {nu:15d}  {ut:d}/{uct:d}{'':35s}{ot:4.0f}/{oct_:3.0f}")
if a.csv:
    pd.DataFrame(rows).to_csv(a.csv, index=False)
    print(f"\nWrote {a.csv}: {len(rows)} rows")
