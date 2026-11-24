# hud_mask.py: where the HUD is, found by comparing a clip with the clean render of the same moments.
# A pixel counts as HUD if, in more than --share of the compared frames, it differs from the clean frame by more
# than --diff grey levels. Writes <out>.png (white = HUD, grown by --grow pixels) and <out>_preview.jpg (a frame of
# the HUD clip with the mask in red), and prints the frame offset between the two renders and the masked regions.
# Usage, from ~/cs2: python hud_mask.py clipA_frames clip1_frames masks/clipA_hud
import argparse
import glob
import os
import sys

import cv2
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("hud", help="frames of the clip with the HUD")
ap.add_argument("clean", help="frames of the clean clip of the same moments")
ap.add_argument("out", help="output path without extension")
ap.add_argument("--step", type=int, default=3, help="compare every n-th frame")
ap.add_argument("--diff", type=int, default=40, help="grey levels that count as different")
ap.add_argument("--share", type=float, default=0.05, help="share of the frames a HUD pixel must differ in")
ap.add_argument("--grow", type=int, default=6, help="pixels added around the mask")
a = ap.parse_args()

hud = sorted(glob.glob(os.path.join(a.hud, "*.png")))
clean = sorted(glob.glob(os.path.join(a.clean, "*.png")))
if len(hud) < 50 or len(clean) < 50:
    sys.exit(f"Too few frames: {len(hud)} in {a.hud}, {len(clean)} in {a.clean}")
n = min(len(hud), len(clean))


def small(path):
    g = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    return cv2.resize(g, (g.shape[1] // 4, g.shape[0] // 4), interpolation=cv2.INTER_AREA).astype(np.float32)


# 1. The frame offset between the two renders: the shift with the smallest mean difference
idx = np.linspace(10, n - 11, 40).astype(int)
ref = {i: small(hud[i]) for i in idx}
score = {}
for off in range(-5, 6):
    d = [np.abs(ref[i] - small(clean[i + off])).mean() for i in idx if 0 <= i + off < len(clean)]
    score[off] = float(np.mean(d))
off = min(score, key=score.get)
others = sorted(v for k, v in score.items() if k != off)

# 2. Per pixel, the share of the compared frames in which the two renders differ
h, w = cv2.imread(hud[0]).shape[:2]
count = np.zeros((h, w), np.uint16)
used = 0
for i in range(0, n, a.step):
    j = i + off
    if not 0 <= j < len(clean):
        continue
    fa, fb = cv2.imread(hud[i]), cv2.imread(clean[j])
    if fa is None or fb is None or fa.shape != fb.shape:
        continue
    count += (cv2.absdiff(fa, fb).max(axis=2) > a.diff).astype(np.uint16)
    used += 1
if used == 0:
    sys.exit("No frame pairs to compare: are the two clips the same size?")
mask = ((count / used) > a.share).astype(np.uint8) * 255
mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))   # drop single noisy pixels
mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))  # fill gaps inside HUD elements
if a.grow > 0:
    mask = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * a.grow + 1, 2 * a.grow + 1)))

os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
cv2.imwrite(a.out + ".png", mask)
frame = cv2.imread(hud[n // 2])
red = frame.copy()
red[mask > 0] = (0, 0, 255)
cv2.imwrite(a.out + "_preview.jpg", cv2.addWeighted(frame, 0.5, red, 0.5, 0), [cv2.IMWRITE_JPEG_QUALITY, 85])

name = os.path.basename(a.out)
print(f"{name}: frame offset {off:+d} (mean difference {score[off]:.1f}, next best {others[0]:.1f}), "
      f"{used} frame pairs compared, the mask covers {100 * (mask > 0).mean():.1f} % of the image")
num, _, stats, _ = cv2.connectedComponentsWithStats((mask > 0).astype(np.uint8))
for k in sorted(range(1, num), key=lambda k: -stats[k, cv2.CC_STAT_AREA])[:8]:
    x, y, bw, bh, area = stats[k]
    print(f"  {name} region x {x}-{x + bw}, y {y}-{y + bh}: {100 * area / (h * w):.1f} % of the image")
if (mask > 0).mean() > 0.5:
    print(f"  {name} WARNING: the mask covers more than half the image; check {a.out}_preview.jpg")
print(f"Wrote {a.out}.png and {a.out}_preview.jpg")
