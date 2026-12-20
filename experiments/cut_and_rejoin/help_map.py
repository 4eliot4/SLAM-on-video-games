"""Top view of round 4: where COLMAP's paths break, and whether another player walked the same stretch."""
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import who_can_help as w

for near in (3, 4, 6):
    for ang in (45, 60, 90):
        w.NEAR, w.ANGLE = near, ang
        print(f"within {near} m, heading within {ang} deg: {sum(bool(w.helpers(p, q)) for p, q in w.sp.events)} of "
              f"{len(w.sp.events)} breaks; ESCO 0:23 -> {w.helpers(*w.sp.events[0])}")
w.NEAR, w.ANGLE = 4.0, 60
NAME = {"CT_esco": "ESCO", "CT_vovchik": "Vovchik", "T_devil110": "DEVIL 110", "T_logga": "logga-", "T_urugvay": "Уругвай"}
SHEET = [(r["player"], r["video_time"]) for r in csv.DictReader(open("watch_sheet.csv")) if r["kind"] == "break"]
sec = lambda c: int(c.split(":")[0]) * 60 + int(c.split(":")[1])
OFF = {("T_logga", "0:22"): (-10, 4, "right"), ("T_logga", "0:27"): (10, -5, "left"), ("T_logga", "0:29"): (10, -5, "left"),
       ("T_logga", "1:36"): (9, 5, "left"), ("CT_esco", "1:06"): (-9, 5, "right"), ("T_devil110", "1:22"): (-9, -4, "right")}
fig, ax = plt.subplots(figsize=(9, 7.2), facecolor="#fcfcfb")
ax.set_facecolor("#fcfcfb")
for g in w.gt.values():
    ax.plot(g[:, 1], g[:, 2], color="#d3d2cc", lw=1.6, zorder=1)
k = [0, 0]
for p, q in w.sp.events:
    g = w.gt[p]; s = q + .125
    x, y = (np.interp(s, g[:, 0], g[:, c]) for c in (1, 2))
    yes = bool(w.helpers(p, q)); k[yes] += 1
    ax.scatter(x, y, s=95, marker="o" if yes else "s", zorder=3, lw=2, color="#2a78d6" if yes else "#fcfcfb", edgecolor="#fcfcfb" if yes else "#b3420f")
    clock = min((c for o, c in SHEET if o == p), key=lambda c: abs(sec(c) - q))
    dx, dy, ha = OFF.get((p, clock), (9, 4, "left"))
    ax.annotate(f"{NAME[p]} {clock}", (x, y), xytext=(dx, dy), textcoords="offset points", ha=ha, fontsize=9.5, color="#0b0b0b", zorder=4)
ax.scatter([], [], s=95, color="#2a78d6", label=f"another player walked the same stretch ({k[1]})")
ax.scatter([], [], s=95, marker="s", color="#fcfcfb", edgecolor="#b3420f", lw=2, label=f"nobody else did ({k[0]})")
ax.plot([], [], color="#d3d2cc", lw=1.6, label="true paths of all ten players")
ax.legend(frameon=False, fontsize=9.5, loc="upper center", bbox_to_anchor=(.5, -.07), ncol=3, labelcolor="#52514e")
ax.set_title("Where COLMAP's paths break in round 4, and where another player could help", loc="left", fontsize=12, color="#0b0b0b")
ax.set_aspect("equal"); ax.set_xlabel("x (m)", color="#52514e"); ax.set_ylabel("y (m)", color="#52514e")
ax.tick_params(colors="#898781", labelsize=9)
for a in ax.spines.values(): a.set_visible(False)
fig.savefig("figures/help_map.png", dpi=170, bbox_inches="tight", facecolor=fig.get_facecolor())
