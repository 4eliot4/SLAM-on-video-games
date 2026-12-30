# cuts.py: find scene cuts (a jump to another view) from how much each frame differs from the one before it,
# compared with the frames around it, and split a clip at its cut.
#   python cuts.py detect clipD2 clipA ...   the 3 strongest changes of each clip, and whether one looks like a cut
#   python cuts.py split clipD2 [frame]      split at the strongest change (or before the given 1-based frame number)
#                                            into clipD2a and clipD2b: frame folders of links numbered from 000001, and
#                                            their ground truth, each on its own clock starting at 0 s
# Run from ~/cs2. A change counts as a cut if it is more than 4 times the median change of the 14 frames around it.
# Frames next to a cut that change as strongly (such as death frames) are left out of both sides.
import glob
import os
import sys

import cv2
import numpy as np

FPS = 15.0
RATIO = 4.0


def changes(clip):
    files = sorted(glob.glob(f"{clip}_frames/*.png"))
    if len(files) < 20:
        sys.exit(f"{clip}: too few frames in {clip}_frames")
    d, prev = np.zeros(len(files)), None
    for i, p in enumerate(files):
        g = cv2.resize(cv2.imread(p, cv2.IMREAD_GRAYSCALE), (240, 135), interpolation=cv2.INTER_AREA)
        g = g.astype(np.float32)
        if prev is not None:
            d[i] = np.abs(g - prev).mean()
        prev = g
    ratio = np.zeros(len(files))
    for i in range(1, len(files)):
        around = np.concatenate([d[max(1, i - 7):i], d[i + 1:i + 8]])
        ratio[i] = d[i] / (np.median(around) + 1.0)
    return files, d, ratio


def detect(clip):
    files, d, ratio = changes(clip)
    top = np.argsort(-ratio)[:3]
    verdict = "looks like a cut" if ratio[top[0]] > RATIO else "no clear cut"
    print(f"{clip}: {verdict}. Strongest changes: " + "; ".join(
        f"before frame {i + 1} ({i / FPS:.2f} s), {d[i]:.1f} grey levels, {ratio[i]:.1f}x the frames around it"
        for i in top))


def split(clip, first_after=None):
    files, d, ratio = changes(clip)
    n = len(files)
    if first_after is None:
        best = int(np.argmax(ratio))
        if ratio[best] <= RATIO:
            sys.exit(f"{clip}: no clear cut (strongest change {ratio[best]:.1f}x the frames around it), nothing split")
        strong = [i for i in range(max(1, best - 4), min(n, best + 5)) if ratio[i] > RATIO]
        a_end, b_start = min(strong) - 1, max(strong)  # 0-based: side a is 0..a_end, side b is b_start..n-1
    else:
        b_start = int(first_after) - 1
        a_end = b_start - 1
    if a_end < 10 or b_start > n - 10:
        sys.exit(f"{clip}: the cut is too close to an end of the clip, nothing split")
    gt = np.loadtxt(f"{clip}_gt.tum")
    # The ground truth may jump at the cut (another player); split it at the largest jump near the cut.
    t_cut = (a_end + b_start) / 2 / FPS
    near = np.where(np.abs(gt[1:, 0] - t_cut) < 0.3)[0]
    jump_at = None
    jump_index = None
    if len(near):
        steps = np.linalg.norm(np.diff(gt[:, 1:4], axis=0), axis=1)
        k = near[np.argmax(steps[near])]
        if steps[k] > 50:
            jump_at = gt[k + 1, 0]  # first ground-truth time after the jump
            jump_index = k + 1  # distinct players can share the same timestamp
    for side, lo, hi in (("a", 0, a_end), ("b", b_start, n - 1)):
        name = f"{clip}{side}"
        folder = f"{name}_frames"
        os.makedirs(folder, exist_ok=True)
        for f in glob.glob(f"{folder}/*"):
            os.remove(f)
        for k, i in enumerate(range(lo, hi + 1)):
            os.symlink(os.path.abspath(files[i]), f"{folder}/{k + 1:06d}.png")
        t0, t1 = lo / FPS, hi / FPS
        keep = (gt[:, 0] >= t0 - 0.5 / FPS) & (gt[:, 0] <= t1 + 0.5 / FPS)
        if jump_index is not None:
            rows = np.arange(len(gt))
            keep &= (rows < jump_index) if side == "a" else (rows >= jump_index)
        g = gt[keep].copy()
        g[:, 0] -= t0
        np.savetxt(f"{name}_gt.tum", g, fmt="%.6f")
        print(f"{name}: frames {lo + 1}-{hi + 1} of {clip} ({t0:.2f}-{t1:.2f} s), {hi - lo + 1} frames in {folder}/, "
              f"ground truth {name}_gt.tum with {len(g)} poses from {g[0, 0]:.2f} to {g[-1, 0]:.2f} s")
    left_out = b_start - a_end - 1
    print(f"{clip}: cut between frames {a_end + 1} and {b_start + 1}; {left_out} frame(s) between them left out"
          + (f"; the ground truth jumps to another position at {jump_at:.3f} s" if jump_at is not None else ""))


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("detect", "split"):
        sys.exit("Usage: python cuts.py detect <clip>... | python cuts.py split <clip> [first frame after the cut]")
    if sys.argv[1] == "detect":
        for c in sys.argv[2:]:
            detect(c)
    else:
        split(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
