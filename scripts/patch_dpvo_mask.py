# patch_dpvo_mask.py: let DPVO and DPV-SLAM ignore masked pixels (the HUD, players) when they place their patches.
# Writes dpvo/cs2_mask.py and makes three small edits to dpvo/net.py, keeping the original as dpvo/net.py.orig_cs2.
# Masks are switched on with environment variables (see the top of cs2_mask.py); without them DPVO runs as before.
# Usage: python patch_dpvo_mask.py ~/DPVO    (running it twice is safe)
import os
import shutil
import sys

HELPER = '''# cs2_mask.py (VAMR CS2 project, written by patch_dpvo_mask.py): keep DPVO's patch centres off masked pixels.
#   DPVO_MASK=<png>         one mask for every frame, e.g. the HUD (white = do not use)
#   DPVO_MASK_DIR=<folder>  one PNG mask per frame, in the sorted order of the frames, e.g. moving players
#   DPVO_MASK_MARGIN=<n>    extra margin around masked pixels, in 4-pixel cells (default 1)
# Without these variables DPVO runs exactly as before.
import glob
import os

import numpy as np
import torch
import torch.nn.functional as F

_state = {"ready": False, "static_np": None, "static": None, "files": None, "frame": 0, "low": 0}


def _read(path):
    import cv2
    m = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if m is None:
        raise FileNotFoundError(f"cs2 mask: cannot read {path}")
    return m


def _cells(mask_np, H, W, h, w, device):
    """True for every h x w cell (4 x 4 pixels) that a patch centred there would take from the mask."""
    m = torch.from_numpy((mask_np > 127).astype(np.float32))[:H, :W]
    if m.shape[0] < H or m.shape[1] < W:
        m = F.pad(m, (0, W - m.shape[1], 0, H - m.shape[0]))
    c = F.max_pool2d(m.to(device)[None, None], 4, 4)[..., :h, :w]
    if c.shape[-2] < h or c.shape[-1] < w:
        c = F.pad(c, (0, w - c.shape[-1], 0, h - c.shape[-2]))
    r = int(os.environ.get("DPVO_MASK_MARGIN", "1"))
    if r > 0:
        c = F.max_pool2d(c, 2 * r + 1, stride=1, padding=r)
    return c[0, 0] > 0


def cs2_valid_cells(H, W, h, w, device):
    """Cells (h x w, a quarter of the image size) where a patch centre may go, or None when no mask is set."""
    s = _state
    if not s["ready"]:
        s["ready"] = True
        p, d = os.environ.get("DPVO_MASK"), os.environ.get("DPVO_MASK_DIR")
        if p:
            s["static_np"] = _read(p)
        if d:
            s["files"] = sorted(glob.glob(os.path.join(d, "*.png")))
            if not s["files"]:
                raise FileNotFoundError(f"cs2 mask: no PNG files in {d}")
        if p or d:
            extra = f" ({len(s['files'])} files)" if d else ""
            print(f"[cs2 mask] static mask: {p or 'none'}; per-frame masks: {d or 'none'}{extra}", flush=True)
    if s["static_np"] is None and s["files"] is None:
        return None
    excl = None
    if s["static_np"] is not None:
        if s["static"] is None:
            s["static"] = _cells(s["static_np"], H, W, h, w, device)
            print(f"[cs2 mask] static mask removes {100 * s['static'].float().mean().item():.1f} % of patch positions",
                  flush=True)
        excl = s["static"]
    if s["files"] is not None:
        i = s["frame"]
        if i < len(s["files"]):
            fm = _cells(_read(s["files"][i]), H, W, h, w, device)
            excl = fm if excl is None else (excl | fm)
        elif i == len(s["files"]):
            print(f"[cs2 mask] more frames than per-frame masks ({len(s['files'])}); the rest go without", flush=True)
    s["frame"] += 1
    if excl is None:
        return None
    valid = ~excl
    valid[0, :] = False
    valid[-1, :] = False
    valid[:, 0] = False
    valid[:, -1] = False
    if int(valid.sum()) < 500:
        s["low"] += 1
        if s["low"] <= 3:
            print(f"[cs2 mask] frame {s['frame'] - 1}: almost everything is masked, using the whole image", flush=True)
        return None
    return valid
'''

EDITS = [
    ("from .lietorch import SE3\n",
     "from .lietorch import SE3\nfrom .cs2_mask import cs2_valid_cells\n"),
    ("        P = self.patch_size\n",
     "        P = self.patch_size\n"
     "        valid = cs2_valid_cells(images.shape[-2], images.shape[-1], h, w, fmap.device)\n"),
    ("        elif centroid_sel_strat == 'RANDOM':\n",
     "        elif centroid_sel_strat == 'RANDOM' and valid is not None:\n"
     "            cells = torch.nonzero(valid.reshape(-1)).squeeze(1)\n"
     "            pick = cells[torch.randint(0, cells.numel(), size=[n, patches_per_image], device=cells.device)]\n"
     "            x, y = pick % w, torch.div(pick, w, rounding_mode='floor')\n"
     "\n"
     "        elif centroid_sel_strat == 'RANDOM':\n"),
]

root = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/DPVO")
net = os.path.join(root, "dpvo", "net.py")
if not os.path.isfile(net):
    sys.exit(f"No {net}: give the DPVO folder, e.g. python patch_dpvo_mask.py ~/DPVO")
src = open(net).read()
if "cs2_valid_cells" in src:
    print(f"{net} is already patched")
else:
    for old, _ in EDITS:
        if src.count(old) != 1:
            sys.exit(f"Cannot patch {net}: expected the line '{old.strip()}' once, found it {src.count(old)} times. "
                     "Nothing was changed.")
    for old, new in EDITS:
        src = src.replace(old, new)
    if not os.path.exists(net + ".orig_cs2"):
        shutil.copyfile(net, net + ".orig_cs2")
    open(net, "w").write(src)
    print(f"Patched {net} (the original is kept as net.py.orig_cs2)")
open(os.path.join(root, "dpvo", "cs2_mask.py"), "w").write(HELPER)
print(f"Wrote {os.path.join(root, 'dpvo', 'cs2_mask.py')}")
