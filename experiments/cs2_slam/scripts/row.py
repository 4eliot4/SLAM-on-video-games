# row.py: the results-table numbers for one run. Usage, from ~/cs2: python row.py clip1_dpvslam
# Reads <clip>_gt.tum, <clip>_frames/ and results/<run>_sec.txt, .zip, _seconds.txt, _gpu.log
# Then lists every stretch of more than 2 s with no pose, and how far the player moved and turned in it.
import sys, glob, json, zipfile
import numpy as np

run = sys.argv[1]
clip = run.split("_")[0]
gt = np.loadtxt(f"{clip}_gt.tum")
est = np.loadtxt(f"results/{run}_sec.txt", ndmin=2)
frames = len(glob.glob(f"{clip}_frames/*.png"))
with zipfile.ZipFile(f"results/{run}.zip") as z:
    rmse = json.loads(z.read("stats.json"))["rmse"]


def motion(a, b):
    # Ground-truth path length (game units) and total change of view direction (degrees) from a to b seconds.
    seg = gt[(gt[:, 0] >= a) & (gt[:, 0] <= b)]
    moved = np.linalg.norm(np.diff(seg[:, 1:4], axis=0), axis=1).sum()
    x, y, z, w = (seg[:, 4:8] / np.linalg.norm(seg[:, 4:8], axis=1, keepdims=True)).T
    f = np.stack([2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x * x + y * y)], axis=1)  # camera z axis
    turned = np.arctan2(np.linalg.norm(np.cross(f[:-1], f[1:]), axis=1), np.sum(f[:-1] * f[1:], axis=1))
    return moved, np.degrees(turned).sum()


length = motion(est[0, 0], est[-1, 0])[0]
tracked = 100 * (est[-1, 0] - est[0, 0]) / (gt[-1, 0] - gt[0, 0])
out = [f"Tracked {tracked:.0f} %", f"ATE {100 * rmse / length:.2f} % of path (rmse {rmse:.1f} of {length:.0f} units)"]
try:
    seconds = float(open(f"results/{run}_seconds.txt").read())
    out.append(f"Speed {frames / seconds:.1f} fps ({frames} frames in {seconds:.0f} s)")
except (OSError, ValueError, ZeroDivisionError):
    out.append("Speed: no timing file")
try:
    mib = [float(v) for v in open(f"results/{run}_gpu.log").read().split() if v.replace(".", "", 1).isdigit()]
    out.append(f"Peak GPU {max(mib) / 1024:.1f} GB")
except (OSError, ValueError):
    out.append("Peak GPU: no log")
print(f"{run}: " + " | ".join(out))
print(f"  {len(est)} poses from {est[0, 0]:.1f} to {est[-1, 0]:.1f} s (the clip is {gt[-1, 0]:.1f} s)")
times = np.concatenate([[gt[0, 0]], est[:, 0], [gt[-1, 0]]])
for a, b in zip(times[:-1], times[1:]):
    if b - a > 2:
        moved, turned = motion(a, b)
        print(f"  no pose from {a:.1f} to {b:.1f} s, while the player moved {moved:.0f} units and turned {turned:.0f} degrees")
