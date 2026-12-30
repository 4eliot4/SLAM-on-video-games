# gt_from_demo.py: true camera path of one player over a tick range, in TUM format,
# plus a plot of that path on the map's radar image.
# Usage: python gt_from_demo.py <demo.dem> "<player name>" <map, e.g. de_mirage> <start tick> <end tick> <output prefix>
import sys
import numpy as np
from scipy.spatial.transform import Rotation
from demoparser2 import DemoParser

demo, player, map_name = sys.argv[1], sys.argv[2], sys.argv[3]
t0, t1, out = int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
TICKS_PER_SECOND = 64.0  # CS2 replays
EYE_HEIGHT = 64.0        # assumed standing eye height in game units; a constant offset drops out after Sim(3) alignment

rows = DemoParser(demo).parse_ticks(["X", "Y", "Z", "pitch", "yaw"], ticks=list(range(t0, t1 + 1)))
df = rows[rows["name"] == player].sort_values("tick")
if df.empty:
    sys.exit(f"No data for '{player}'. Players in this range: {sorted(rows['name'].unique())}")

t = (df["tick"].to_numpy() - t0) / TICKS_PER_SECOND
pos = df[["X", "Y", "Z"]].to_numpy(dtype=float, copy=True)
pos[:, 2] += EYE_HEIGHT

# Camera orientation in the OpenCV convention (x right, y down, z forward) from the game's angles.
# Game convention: Z up, yaw turns left around Z, positive pitch looks down.
p = np.radians(df["pitch"].to_numpy(dtype=float))
y = np.radians(df["yaw"].to_numpy(dtype=float))
forward = np.stack([np.cos(p) * np.cos(y), np.cos(p) * np.sin(y), -np.sin(p)], axis=1)
right = np.stack([np.sin(y), -np.cos(y), np.zeros_like(y)], axis=1)
down = np.cross(forward, right)
R = np.stack([right, down, forward], axis=2)  # camera-to-world rotation per tick
quat = Rotation.from_matrix(R).as_quat()      # qx qy qz qw

np.savetxt(f"{out}_gt.tum", np.column_stack([t, pos, quat]), fmt="%.6f")
length = np.linalg.norm(np.diff(pos, axis=0), axis=1).sum()
print(f"Wrote {out}_gt.tum: {len(t)} poses over {t[-1]:.1f} s, path length {length:.0f} game units")

try:
    from awpy import plot
    fig, ax = plot.radar(map_name)
    px = [plot.world_to_pixel(map_name, (a, b)) for a, b in pos[:, :2]]
    ax.plot([u for u, _ in px], [v for _, v in px], lw=2, color="red")
    fig.savefig(f"{out}_path.png", dpi=150)
    print(f"Wrote {out}_path.png")
except Exception as e:
    print("Radar plot skipped:", e)
