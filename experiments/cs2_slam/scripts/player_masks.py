# player_masks.py: one mask per frame that marks the players (COCO class "person"), found with torchvision's
# Mask R-CNN. Writes <out>/<frame name>.png (white = player, grown by --grow pixels) for every frame, and prints how
# often players are visible and how much of the image they cover.
# --download only fetches the weights (about 170 MB, needs internet once); --limit N does only the first N frames.
# Usage, from ~/cs2: python player_masks.py clip1_frames masks/clip1_players
import argparse
import glob
import os
import sys
import time

import cv2
import numpy as np
import torch
from torchvision.models.detection import maskrcnn_resnet50_fpn


def load_model():
    try:
        from torchvision.models.detection import MaskRCNN_ResNet50_FPN_Weights
        return maskrcnn_resnet50_fpn(weights=MaskRCNN_ResNet50_FPN_Weights.DEFAULT).eval()
    except ImportError:  # torchvision older than 0.13
        return maskrcnn_resnet50_fpn(pretrained=True).eval()


ap = argparse.ArgumentParser()
ap.add_argument("frames", nargs="?", help="folder of PNG frames")
ap.add_argument("out", nargs="?", help="output folder")
ap.add_argument("--score", type=float, default=0.5, help="minimum detection score")
ap.add_argument("--grow", type=int, default=6, help="pixels added around each player")
ap.add_argument("--limit", type=int, default=0, help="only the first N frames")
ap.add_argument("--download", action="store_true", help="only fetch the weights")
a = ap.parse_args()

model = load_model()
if a.download:
    print(f"Mask R-CNN weights are ready in {torch.hub.get_dir()}/checkpoints")
    sys.exit(0)
if not a.frames or not a.out:
    sys.exit("Usage: python player_masks.py <frames folder> <output folder>")
files = sorted(glob.glob(os.path.join(a.frames, "*.png")))
if a.limit:
    files = files[: a.limit]
if not files:
    sys.exit(f"No PNG frames in {a.frames}")
dev = "cuda" if torch.cuda.is_available() else "cpu"
model = model.to(dev)
os.makedirs(a.out, exist_ok=True)
grow = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * a.grow + 1, 2 * a.grow + 1)) if a.grow > 0 else None

seen, cover, t0 = 0, [], time.time()
with torch.no_grad():
    for s in range(0, len(files), 2):
        batch = files[s:s + 2]
        images = [cv2.imread(p) for p in batch]
        x = [torch.from_numpy(im[:, :, ::-1].copy()).permute(2, 0, 1).float().div(255).to(dev) for im in images]
        for p, im, o in zip(batch, images, model(x)):
            keep = (o["labels"] == 1) & (o["scores"] >= a.score)
            m = np.zeros(im.shape[:2], np.uint8)
            if bool(keep.any()):
                m[(o["masks"][keep, 0] > 0.5).any(dim=0).cpu().numpy()] = 255
                if grow is not None:
                    m = cv2.dilate(m, grow)
            share = float((m > 0).mean())
            if share > 0:
                seen += 1
                cover.append(share)
            cv2.imwrite(os.path.join(a.out, os.path.basename(p)), m)

n = len(files)
mean_cover = 100 * float(np.mean(cover)) if cover else 0.0
max_cover = 100 * max(cover) if cover else 0.0
print(f"{os.path.basename(os.path.normpath(a.out))}: players in {seen} of {n} frames ({100 * seen / n:.0f} %), "
      f"covering on average {mean_cover:.1f} % of those frames (at most {max_cover:.1f} %); "
      f"{n / (time.time() - t0):.1f} frames per second")
