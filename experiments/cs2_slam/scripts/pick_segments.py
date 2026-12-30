# pick_segments.py: find every clean stretch of play in a CS2 replay, for any player in any round, and choose a set
# of stretches that together cover as much of the map as possible while each one overlaps another, so that their
# views can be merged into one map. Prints a ranking of the rounds, the clean walks that cover the most ground and
# the chosen set, and draws the chosen paths over a top-down picture of where players walked.
# Clean means: alive and past the freeze time, not scoped in, not flashed, not hit in the last second, and no smoke,
# fire, HE grenade or bomb explosion close by. Walls, and smoke seen from far away, are not modelled: watch each clip
# once before using it.
# Usage: python pick_segments.py <demo.dem> [--min 15] [--count 10] [--round N] [--have 8,4] [--out segments]
#   --min    shortest clean stretch to keep, in seconds (default 15)
#   --count  how many stretches to choose (default 10)
#   --round  choose only from this round (the game's round number, counted from 1)
#   --have   rounds that are (or will be) recorded whole for all players, e.g. 8: their clean stretches count as
#            already chosen, and the others are chosen to add to them
#   --out    prefix of the files written: <out>_all.csv, <out>_chosen.csv and <out>.png (default: segments)
# Needs demoparser2 (pip install demoparser2); the picture also needs matplotlib.
import argparse
import numpy as np
import pandas as pd
from demoparser2 import DemoParser

TPS, STEP = 64, 8           # replay ticks per second; one sample every 8 ticks
HZ = TPS / STEP             # samples per second
R_SMOKE, R_FIRE, R_HE, R_BOMB = 700, 500, 500, 2500  # game units (one unit is about 2.5 cm)
HIT_S, HE_S, BOMB_S = 1.0, 1.0, 5.0                  # seconds a hit, an HE grenade or the bomb spoils the view
MOVING = 50                 # units per second; slower counts as standing
CELL, CELL_Z = 150, 128     # map grid for coverage and overlap, in game units
SEEN = 2                    # a path is taken to show the map within 2 cells (300 units) of it
LINK_S = 3.0                # two stretches overlap if one walks 3 s where the other walked, facing about the same way
MIN_NEW = 5                 # stop choosing when the best stretch would add fewer new cells than this
TEAM = {2: "T", 3: "CT"}

ap = argparse.ArgumentParser()
ap.add_argument("demo")
ap.add_argument("--min", type=float, default=15)
ap.add_argument("--count", type=int, default=10)
ap.add_argument("--round", type=int, default=0)
ap.add_argument("--have", default="")
ap.add_argument("--out", default="segments")
a = ap.parse_args()
p = DemoParser(a.demo)


def event(name, player=("team_num",)):
    try:
        d = p.parse_event(name, player=list(player))
    except Exception:
        d = pd.DataFrame()
    return d if len(d) else pd.DataFrame(columns=["tick", "user_name", "entityid", "x", "y", "z"])


freeze_end = sorted(set(event("round_freeze_end")["tick"].astype(int)))
prestart = sorted(set(event("round_prestart")["tick"].astype(int)))
ends = event("cs_win_panel_match")["tick"]
match_end = int(ends.max()) if len(ends) else max(prestart + freeze_end) + 120 * TPS
play = []  # (round, first tick of play, first tick after it)
for i, fe in enumerate(freeze_end):
    nxt = [t for t in prestart if t > fe]
    play.append((i + 1, fe, min(nxt[0], match_end) if nxt else match_end))


def lifetimes(start_name, end_name, default_s, max_s):
    # Smokes and fires, matched to their end by entity id. Ids are reused and a new round removes smokes without
    # an end event, so an end more than max_s later is ignored and nothing outlives its round.
    s, e = event(start_name), event(end_name)
    out = []
    for _, r in s.iterrows():
        t0 = int(r["tick"])
        later = e[(e["entityid"] == r["entityid"]) & (e["tick"] >= t0) & (e["tick"] <= t0 + max_s * TPS)]["tick"]
        t1 = int(later.min()) if len(later) else t0 + int(default_s * TPS)
        t1 = min([t1] + [t for t in prestart if t > t0])
        out.append((t0, t1, float(r["x"]), float(r["y"])))
    return out


hazards = [(lifetimes("smokegrenade_detonate", "smokegrenade_expired", 22, 30), R_SMOKE),
           (lifetimes("inferno_startburn", "inferno_expire", 7, 12), R_FIRE),
           ([(int(r["tick"]), int(r["tick"] + HE_S * TPS), float(r["x"]), float(r["y"]))
             for _, r in event("hegrenade_detonate").iterrows()], R_HE)]
plants = event("bomb_planted", player=("X", "Y"))
booms = []
for _, r in event("bomb_exploded").iterrows():
    before = plants[plants["tick"] <= r["tick"]].sort_values("tick")
    if len(before) and "user_X" in before:
        b = before.iloc[-1]
        booms.append((int(r["tick"]), int(r["tick"] + BOMB_S * TPS), float(b["user_X"]), float(b["user_Y"])))
hazards.append((booms, R_BOMB))
blinds = event("player_blind")
hurts = event("player_hurt")

ticks = sorted({t for _, fe, end in play for t in range(fe, end, STEP)})
pos = p.parse_ticks(["X", "Y", "Z", "yaw", "team_num", "is_alive", "is_scoped", "ducking", "last_place_name"],
                    ticks=ticks)
pos = pos[pos["team_num"].isin([2, 3])]


def grid(x, y, z=None, yaw=None):
    cx = np.floor(np.asarray(x, float) / CELL).astype(np.int64) + 1000
    cy = np.floor(np.asarray(y, float) / CELL).astype(np.int64) + 1000
    cz = np.full_like(cx, 100) if z is None else np.floor(np.asarray(z, float) / CELL_Z).astype(np.int64) + 100
    yb = np.zeros_like(cx) if yaw is None else np.floor((np.mod(yaw, 360) + 22.5) / 45).astype(np.int64) % 8
    return cx, cy, cz, yb


def keys(cx, cy, cz, yb):
    return ((cx * 4096 + cy) * 256 + cz) * 8 + yb


def spread(cx, cy, cz, yb, dxy, dz, dyaw):
    # every key within dxy cells, dz floors and dyaw steps of 45 degrees of the given ones
    u = np.unique(np.stack([cx, cy, cz, yb], 1), axis=0)
    out = [keys(u[:, 0] + dx, u[:, 1] + dy, u[:, 2] + d3, (u[:, 3] + dw) % 8)
           for dx in range(-dxy, dxy + 1) for dy in range(-dxy, dxy + 1)
           for d3 in range(-dz, dz + 1) for dw in range(-dyaw, dyaw + 1)]
    return np.unique(np.concatenate(out))


def cover(x, y):
    cx, cy, cz, yb = grid(x, y)
    return spread(cx, cy, cz, yb, SEEN, 0, 0)


alive = pos[pos["is_alive"].astype(bool)]
universe = cover(alive["X"], alive["Y"])
all_places = {pl for pl in alive["last_place_name"].dropna() if pl}


def segment(rnd, name, g):
    x, y, z, yaw = (g[c].to_numpy(float) for c in ("X", "Y", "Z", "yaw"))
    step = np.hypot(np.diff(x), np.diff(y))
    cx, cy, cz, yb = grid(x, y, z, yaw)
    places = []
    for pl in g["last_place_name"]:
        if pl and (not places or places[-1] != pl):
            places.append(pl)
    return dict(round=rnd, player=name, steamid=str(g["steamid"].iloc[0]), team=TEAM[int(g["team_num"].iloc[0])],
                start=int(g["tick"].iloc[0]), end=int(g["tick"].iloc[-1]),
                secs=(int(g["tick"].iloc[-1]) - int(g["tick"].iloc[0])) / TPS, path=float(step.sum()),
                moving=float((step * HZ > MOVING).mean() * 100) if len(step) else 0.0,
                crouch=float(g["ducking"].astype(bool).mean() * 100), places=places, x=x, y=y,
                k=keys(cx, cy, cz, yb), near=spread(cx, cy, cz, yb, 1, 1, 1), cover=cover(x, y))


segs = []
for rnd, fe, end in play:
    for name, g in pos[(pos["tick"] >= fe) & (pos["tick"] < end)].groupby("name"):
        g = g.sort_values("tick")
        tt = g["tick"].to_numpy()
        x, y = g["X"].to_numpy(float), g["Y"].to_numpy(float)
        bad = ~g["is_alive"].to_numpy(bool) | g["is_scoped"].to_numpy(bool)
        if len(blinds):
            for _, r in blinds[(blinds["user_name"] == name) & (blinds["tick"] >= fe) & (blinds["tick"] < end)].iterrows():
                bad |= (tt >= r["tick"]) & (tt <= r["tick"] + r["blind_duration"] * TPS)
        if len(hurts):
            for t in hurts[(hurts["user_name"] == name) & (hurts["tick"] >= fe) & (hurts["tick"] < end)]["tick"]:
                bad |= (tt >= t - TPS // 4) & (tt <= t + HIT_S * TPS)
        for items, rad in hazards:
            for t0, t1, hx, hy in items:
                m = (tt >= t0) & (tt <= t1)
                if m.any():
                    bad[m] |= np.hypot(x[m] - hx, y[m] - hy) < rad
        i, n = 0, len(tt)
        while i < n:  # every run of clean samples without a gap
            if bad[i]:
                i += 1
                continue
            j = i
            while j + 1 < n and not bad[j + 1] and tt[j + 1] - tt[j] == STEP:
                j += 1
            if (tt[j] - tt[i]) / TPS >= a.min:
                segs.append(segment(rnd, name, g.iloc[i:j + 1]))
            i = j + 1


def overlap_s(c, s):
    # seconds that c walks where s walked, facing within about 45 degrees of the same way
    return np.isin(c["k"], s["near"]).sum() / HZ


def label(c):
    return f"R{c['round']} {c['team']} {c['player'][:12]}"


def choose(cands, count, have=()):
    # Greedy: each step takes the stretch that adds the most new map and overlaps one already taken (or in have)
    chosen = [dict(c, new=0, link_s=0.0, link="-") for c in have]
    covered = np.unique(np.concatenate([c["cover"] for c in have])) if have else np.array([], dtype=np.int64)
    taken = {(c["player"], c["start"]) for c in have}
    pool = [c for c in cands if c["moving"] >= 40 and (c["player"], c["start"]) not in taken]
    while pool and len(chosen) - len(have) < count:
        best = None
        for c in pool:
            new = np.setdiff1d(c["cover"], covered, assume_unique=True).size
            link_s, link = 0.0, "-"
            if chosen:
                link_s, link = max((max(overlap_s(c, s), overlap_s(s, c)), label(s)) for s in chosen)
                if link_s < LINK_S:
                    continue
            if best is None or (new, link_s) > (best["new"], best["link_s"]):
                best = dict(c, new=new, link_s=link_s, link=link)
        if best is None or best["new"] < MIN_NEW:
            break
        chosen.append(best)
        covered = np.union1d(covered, best["cover"])
        pool = [c for c in pool if not (c["player"] == best["player"] and c["start"] == best["start"])]
    return chosen[len(have):], covered


def pct(cells):
    return 100.0 * np.isin(cells, universe).sum() / len(universe)


def place_count(chosen):
    return len({pl for c in chosen for pl in c["places"]})


print(f"{len(segs)} clean stretches of {a.min:.0f} s or more in {len(play)} rounds. The map here is everything within "
      f"{SEEN * CELL} units of where any player walked: {len(universe)} cells of {CELL} units, {len(all_places)} named places.")
print(f"All clean stretches together cover {pct(np.unique(np.concatenate([s['cover'] for s in segs]))):.0f} % of it.")

print(f"\n== Rounds: the best set of up to {a.count} overlapping clean stretches from one round ==")
print("round  freeze end  clean stretches  chosen  covers  places  longest  players chosen")
for rnd, fe, _ in play:
    cands = [s for s in segs if s["round"] == rnd]
    if not cands:
        print(f"{rnd:5d}  {fe:10d}  {0:15d}")
        continue
    ch, cov = choose(cands, a.count)
    print(f"{rnd:5d}  {fe:10d}  {len(cands):15d}  {len(ch):6d}  {pct(cov):4.0f} %  {place_count(ch):6d}  "
          f"{max(s['secs'] for s in cands):5.0f} s  " + ", ".join(f"{c['team']} {c['player'][:12]}" for c in ch))

print("\n== The 10 clean stretches that cover the most ground ==")
for s in sorted(segs, key=lambda s: -len(s["cover"]))[:10]:
    print(f"round {s['round']:2d} {s['team']:2s} {s['player'][:22]:22s} ticks {s['start']}-{s['end']} ({s['secs']:.0f} s), "
          f"covers {pct(s['cover']):.1f} %, moving {s['moving']:.0f} %, crouched {s['crouch']:.0f} %: "
          + " > ".join(s["places"][:8]))

have_rounds = {int(r) for r in a.have.split(",") if r.strip()}
have = [s for s in segs if s["round"] in have_rounds and s["moving"] >= 40]
pool = [s for s in segs if (not a.round or s["round"] == a.round) and s["round"] not in have_rounds]
chosen, covered = choose(pool, a.count, have)
where = f"round {a.round}" if a.round else "any round"
if have:
    have_cov = np.unique(np.concatenate([c["cover"] for c in have]))
    print(f"\n== Recorded whole: round(s) {a.have}, with {len(have)} clean stretches covering {pct(have_cov):.0f} % "
          f"of the map and {place_count(have)} named places ==")
    where += f" besides round(s) {a.have}"
print(f"\n== Chosen from {where}: {len(chosen)} stretches; together {pct(covered):.0f} % of the map and "
      f"{place_count(list(have) + chosen)} of {len(all_places)} named places ==")
print("  #  round  team  player                  start   end     length  new area  linked to (overlap)       moving  "
      "crouched  route")
for i, c in enumerate(chosen):
    link = f"{c['link']} ({c['link_s']:.0f} s)" if c["link"] != "-" else "-"
    print(f"{i + 1:3d}  {c['round']:5d}  {c['team']:4s}  {c['player'][:22]:22s}  {c['start']:6d}  {c['end']:6d}  "
          f"{c['secs']:5.0f} s  {100.0 * c['new'] / len(universe):6.1f} %  {link:24s}  {c['moving']:4.0f} %  "
          f"{c['crouch']:6.0f} %  " + " > ".join(c["places"][:7]))

cols = ["round", "team", "player", "steamid", "start", "end", "secs", "path", "moving", "crouch"]
table = pd.DataFrame([{**{k: s[k] for k in cols}, "places": " > ".join(s["places"])} for s in segs])
table.round(1).to_csv(f"{a.out}_all.csv", index=False)
pd.DataFrame([{"order": i + 1, **{k: c[k] for k in cols}, "linked_to": c["link"], "overlap_s": c["link_s"],
               "places": " > ".join(c["places"])} for i, c in enumerate(chosen)]).round(1).to_csv(
    f"{a.out}_chosen.csv", index=False)
print(f"\nWrote {a.out}_all.csv ({len(segs)} stretches) and {a.out}_chosen.csv")

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(11, 11))
    ax.scatter(alive["X"], alive["Y"], s=0.3, c="0.82", lw=0)
    round_colour = dict(zip(sorted(have_rounds), ["#1f4e9c", "#d9730d", "#2b8a3e", "#7048e8", "#c2255c"]))
    shown = set()
    for c in have:  # rounds recorded whole: one colour per round
        r = c["round"]
        ax.plot(c["x"], c["y"], lw=1.8, color=round_colour.get(r, "0.3"),
                label=None if r in shown else f"round {r}, all clean stretches (recorded whole)")
        shown.add(r)
    for i, c in enumerate(chosen):
        col = plt.cm.tab10((i + 3) % 10) if have else plt.cm.tab10(i % 10)
        ax.plot(c["x"], c["y"], lw=2.2, color=col, ls="--" if have else "-",
                label=f"{i + 1}: round {c['round']}, {c['team']} {c['player'][:16]}, {c['secs']:.0f} s")
        ax.annotate(str(i + 1), (c["x"][0], c["y"][0]), fontsize=12, weight="bold", color=col)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=2, fontsize=9, frameon=False)
    ax.set_title(f"Chosen clean stretches ({where}): {pct(covered):.0f} % of the map. Grey: everywhere players walked. "
                 "Numbers mark where each starts.", fontsize=10)
    fig.savefig(f"{a.out}.png", dpi=120, bbox_inches="tight")
    print(f"Wrote {a.out}.png")
except ImportError:
    print("Picture skipped: matplotlib is not installed")
