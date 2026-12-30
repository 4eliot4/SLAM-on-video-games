# tum_to_colmap.py: camera poses as a COLMAP text model (cameras.txt, images.txt and an empty points3D.txt), so that
# a dense reconstruction or Gaussian-splatting tool can use them with our frames.
# Usage, from ~/cs2:
#   python tum_to_colmap.py clip1_gt.tum clip1_frames colmap/clip1_gt
#   python tum_to_colmap.py results/clip1_dpvslam_sec.txt clip1_frames colmap/clip1_dpvslam --align clip1_gt.tum
# The poses are camera-to-world in seconds on the clip clock (a *_gt.tum file or results/<run>_sec.txt); frame i,
# counted from 0, is at i / fps s. --align first moves the poses into the game's coordinates with the Sim(3) that best
# fits them to the ground truth. Frames more than --gap s from the nearest pose are left out. Image names are the
# frame file names, so the frames go in the images folder of the COLMAP project.
import argparse
import glob
import os

import numpy as np
from scipy.spatial.transform import Rotation, Slerp

ap = argparse.ArgumentParser()
ap.add_argument("poses")
ap.add_argument("frames")
ap.add_argument("out")
ap.add_argument("--fps", type=float, default=15.0)
ap.add_argument("--align", help="ground truth to align the poses to")
ap.add_argument("--every", type=int, default=1, help="use every n-th frame")
ap.add_argument("--gap", type=float, default=0.2)
ap.add_argument("--camera", default="PINHOLE 960 540 360 360 480 270")
a = ap.parse_args()

P = np.loadtxt(a.poses, ndmin=2)
P = P[np.argsort(P[:, 0], kind="stable")]
P = P[np.concatenate([[True], np.diff(P[:, 0]) > 1e-9])]
t, pos, rot = P[:, 0], P[:, 1:4], Rotation.from_quat(P[:, 4:8])  # TUM: tx ty tz qx qy qz qw, camera-to-world

note = ""
if a.align:
    g = np.loadtxt(a.align)
    j = np.clip(np.searchsorted(g[:, 0], t), 1, len(g) - 1)
    j = np.where(np.abs(g[j - 1, 0] - t) <= np.abs(g[j, 0] - t), j - 1, j)
    ok = np.abs(g[j, 0] - t) <= 0.02
    src, dst = pos[ok], g[j[ok], 1:4]
    ms, md = src.mean(0), dst.mean(0)
    U, D, Vt = np.linalg.svd((dst - md).T @ (src - ms) / len(src))
    S = np.eye(3)
    if np.linalg.det(U) * np.linalg.det(Vt) < 0:
        S[2, 2] = -1
    R = U @ S @ Vt
    s = np.trace(np.diag(D) @ S) / (((src - ms) ** 2).sum() / len(src))
    pos = (s * (R @ pos.T)).T + (md - s * R @ ms)
    rot = Rotation.from_matrix(R) * rot
    rmse = np.sqrt(np.mean(np.sum((pos[ok] - dst) ** 2, axis=1)))
    note = f", aligned to {a.align} (scale {s:.3f}, RMSE {rmse:.1f} units over {ok.sum()} poses)"

files = sorted(glob.glob(os.path.join(a.frames, "*.png")))
slerp = Slerp(t, rot)
rows = []
for i in range(0, len(files), a.every):
    ti = i / a.fps
    if ti < t[0] or ti > t[-1]:
        continue
    k = np.searchsorted(t, ti)
    if min(abs(t[min(k, len(t) - 1)] - ti), abs(t[max(k - 1, 0)] - ti)) > a.gap:
        continue
    centre = np.array([np.interp(ti, t, pos[:, d]) for d in range(3)])
    w2c = slerp([ti])[0].inv()
    tvec = -w2c.apply(centre)
    qx, qy, qz, qw = w2c.as_quat()
    rows.append(f"{len(rows) + 1} {qw:.9f} {qx:.9f} {qy:.9f} {qz:.9f} {tvec[0]:.6f} {tvec[1]:.6f} {tvec[2]:.6f} 1 "
                f"{os.path.basename(files[i])}\n\n")

os.makedirs(a.out, exist_ok=True)
with open(os.path.join(a.out, "cameras.txt"), "w") as f:
    f.write("# Camera list with one line of data per camera:\n#   CAMERA_ID, MODEL, WIDTH, HEIGHT, PARAMS[]\n"
            f"1 {a.camera}\n")
with open(os.path.join(a.out, "images.txt"), "w") as f:
    f.write("# Image list with two lines of data per image:\n#   IMAGE_ID, QW, QX, QY, QZ, TX, TY, TZ, CAMERA_ID, NAME\n"
            "#   POINTS2D[] as (X, Y, POINT3D_ID)\n" + "".join(rows))
with open(os.path.join(a.out, "points3D.txt"), "w") as f:
    f.write("# 3D point list: empty; triangulate points with COLMAP's point_triangulator if a tool needs them\n")
print(f"Wrote {a.out}: {len(rows)} of {len(files)} frames from {a.poses}{note}")
