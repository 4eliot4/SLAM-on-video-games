# concat_clips.py: two players' clips played one after the other as one sequence, to test whether a SLAM system
# puts both players into one map. Writes <out>_frames/ (links, numbered from 000001), <out>_gt.tum (both players'
# ground truth in the game's coordinates, the second clip's times moved after the first) and <out>_parts.txt
# (each part's clip, number of frames and start time), which merge_eval.py reads.
# Usage, from ~/cs2: python concat_clips.py clipBC clip1 clipC2 [fps]
import glob
import os
import sys

import numpy as np

out, first, second = sys.argv[1:4]
fps = float(sys.argv[4]) if len(sys.argv) > 4 else 15.0
frames = [sorted(glob.glob(f"{c}_frames/*.png")) for c in (first, second)]
if min(len(f) for f in frames) < 20:
    sys.exit(f"Too few frames: {len(frames[0])} in {first}_frames, {len(frames[1])} in {second}_frames")

folder = f"{out}_frames"
os.makedirs(folder, exist_ok=True)
for f in glob.glob(f"{folder}/*"):
    os.remove(f)
for k, p in enumerate(frames[0] + frames[1]):
    os.symlink(os.path.abspath(p), f"{folder}/{k + 1:06d}.png")

start2 = len(frames[0]) / fps
g1, g2 = np.loadtxt(f"{first}_gt.tum"), np.loadtxt(f"{second}_gt.tum")
g1 = g1[g1[:, 0] < start2 - 0.5 / fps]
g2[:, 0] += start2
np.savetxt(f"{out}_gt.tum", np.vstack([g1, g2]), fmt="%.6f")
with open(f"{out}_parts.txt", "w") as f:
    f.write(f"{first} {len(frames[0])} 0.000000\n{second} {len(frames[1])} {start2:.6f}\n")
print(f"{out}: {first} ({len(frames[0])} frames) then {second} ({len(frames[1])} frames, from {start2:.2f} s), "
      f"{len(frames[0]) + len(frames[1])} links in {folder}/, ground truth {out}_gt.tum, parts in {out}_parts.txt")
