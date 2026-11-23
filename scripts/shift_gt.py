# shift_gt.py: correct a constant delay between the video frames and the ground truth.
# Keeps the original as <clip>_gt_raw.tum (the first time only) and rewrites <clip>_gt.tum with every
# timestamp moved later by <seconds>. Running it twice is safe: it always starts from the raw file.
# On our recordings each frame shows the game 2/60 s before its timestamp, hence the default.
# Usage, from ~/cs2: python shift_gt.py clip1 [seconds]
import os, shutil, sys
import numpy as np

clip = sys.argv[1]
shift = float(sys.argv[2]) if len(sys.argv) > 2 else 2 / 60
raw, out = f"{clip}_gt_raw.tum", f"{clip}_gt.tum"
if not os.path.exists(raw):
    shutil.copyfile(out, raw)
g = np.loadtxt(raw)
g[:, 0] += shift
np.savetxt(out, g, fmt="%.6f")
print(f"Wrote {out}: the timestamps of {raw} plus {shift:.6f} s, now from {g[0, 0]:.6f} to {g[-1, 0]:.6f} s")
