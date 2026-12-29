# final_map.py: the 3D map of Mirage and the pictures for the report, from a finished merge and LoopMap's depth.
#   fuse    every frame's depth put into the merged map: a coloured point cloud (PLY for MeshLab or CloudCompare, NPZ for
#           the other commands). LoopMap gives each pixel a depth in the scale of its own map of that player; the merge says
#           where the frame stands in the common map and how large that player's map is there. Left out: the sky, edges
#           where the depth jumps, points fewer than three frames saw, and points that more frames look through than see
#           (players walking by, smoke). Walls that two players' maps put in slightly different places stay double.
#   draw    the map from above and as a 3D view, ceilings taken off, with every player's path
#   steps   the same round after each step of the method, from the first joins to the final map, against the true paths
#   viewer  one HTML file with the map to turn and zoom in a browser, without internet
#   movie   the round replayed: ten dots walking through the map (MP4; needs ffmpeg or the package imageio-ffmpeg)
# The true paths only turn and scale the finished map onto the game's axes (one Sim(3), as for the score) and are drawn
# grey where a picture shows them. Everything runs on the CPU in minutes, so the pictures can be made again anywhere from
# the poses and the depth files.
# Usage:
#   python final_map.py fuse frames gt loopmap_clips poses/final_r07.csv figures/map_r07.npz [--voxel 0.05]
#   python final_map.py draw figures/map_r07.npz figures/map_r07 [--dark]
#   python final_map.py steps frames gt figures/steps_r07.png "Joined without checks=poses/a.csv" "Final=poses/b.csv"
#   python final_map.py viewer figures/map_r07.npz figures/map_r07.html
#   python final_map.py movie figures/map_r07.npz figures/map_r07.mp4
import argparse
import base64
import collections
import csv
import glob
import json
import os
import shutil
import subprocess
import sys

import numpy as np

import mpov

F, CX, CY = mpov.CAM[0], mpov.CAM[2], mpov.CAM[3]
TEAMS = {"T": "attackers", "CT": "defenders"}
NAMES = {"T_devil110": "DEVIL 110", "T_berty": "berty", "T_f0rz1k": "f0rz1k", "T_logga": "logga-", "T_urugvay": "Уругвай",
         "CT_allganja": "ALL GANJA MAN", "CT_esco": "ESCO", "CT_uvuvwevwe": "Uvuvwevwe", "CT_escq": "{ESC}?",
         "CT_vovchik": "Vovchik"}
# attackers warm, defenders cold; the numbers on the picture tell the players of a team apart
COLOURS = {"T_devil110": "#d62728", "T_berty": "#ff7f0e", "T_f0rz1k": "#f2b705", "T_logga": "#e7549b", "T_urugvay": "#8c3b12",
           "CT_allganja": "#1257c4", "CT_esco": "#17a2d8", "CT_uvuvwevwe": "#6a3fc8", "CT_escq": "#0b8f7a", "CT_vovchik": "#3d4f66"}
INK, GREY, GOOD, BAD = "#191919", "#666666", "#257de0", "#f47230"
ROUNDS = ("#f47230", "#257de0", "#17a866", "#6a3fc8")                         # colours when a map holds several rounds
STYLE = {"bg": "#ffffff", "ink": INK, "light": 0.18, "off": "#bbbbbb"}        # for paper
DARK = {"bg": "#10161f", "ink": "#f2f2f2", "light": 0.0, "off": "#5a6370"}    # for slides


def rgb(h):
    return tuple(int(h[k:k + 2], 16) for k in (1, 3, 5))


def font(size, bold=False):
    """A font that has Cyrillic letters (one player's name needs them)."""
    from PIL import ImageFont
    import matplotlib
    f = f"{os.path.dirname(matplotlib.__file__)}/mpl-data/fonts/ttf/DejaVuSans{'-Bold' if bold else ''}.ttf"
    return ImageFont.truetype(f, int(size))


# ------------------------------------------------------------------------------------------------------------ poses
def read_map(path, frames, gt_dir, match="m01"):
    """The largest map of a poses file (merge or refine --save_poses), laid on the true paths by one Sim(3), in metres:
    names, camera centres, camera-to-world rotations, true positions, and the ATE."""
    info = {n: (t, c) for n, t, c in mpov.read_frames(frames)}
    groups = collections.defaultdict(list)
    for r in csv.DictReader(open(path)):
        if r["name"] in info:
            groups[r["group"]].append(r)
    rows = sorted(max(groups.values(), key=len), key=lambda r: (mpov.seq_of(r["name"]), info[r["name"]][0]))
    names, C, R = [], [], []
    for r in rows:
        Rcw, t = mpov.row_pose(r)
        names.append(r["name"]), C.append(-Rcw.T @ t), R.append(Rcw.T)
    C, R, t = np.array(C), np.array(R), np.array([info[n][0] for n in names])
    seq, Y = np.array([mpov.seq_of(n) for n in names]), np.zeros((len(names), 3))
    for s in np.unique(seq):
        Y[seq == s] = mpov.gt_at(mpov.load_gt(gt_dir, match, s), t[seq == s])[0] * mpov.UNIT_M
    S = mpov.umeyama(C, Y)
    X = mpov.sim3_apply(S, C)
    return {"names": names, "seq": seq, "t": t, "C": X, "R": np.einsum("ij,njk->nik", S[1], R), "true": Y,
            "clean": np.array([info[n][1] for n in names]), "ate": float(np.sqrt(((X - Y) ** 2).sum(1).mean())),
            "frames": {s: sum(mpov.seq_of(n) == s for n in info) for s in {mpov.seq_of(n) for n in info}}}


def local_scale(A, B, t):
    """Metres per unit of LoopMap's own map around every frame: how far the camera moved in the merged map (B) against in
    LoopMap's (A), over the pairs of frames within 10 s that are far enough apart. Standing still says nothing about
    scale, so such frames take the scale of the whole clip."""
    da, db = (np.linalg.norm(X[:, None] - X[None], axis=2) for X in (A, B))
    far = da > 0.25 * da.max()
    whole = np.median(db[far] / da[far])
    near = (np.abs(t[:, None] - t[None]) < 10) & (db > 2.0) & (da > 1e-9)
    out = np.full(len(A), whole)
    for k in range(len(A)):
        if near[k].sum() >= 10:
            out[k] = np.median(db[k, near[k]] / da[k, near[k]])
    return np.where(np.abs(np.log(out / whole)) < 0.5, out, whole)


# ------------------------------------------------------------------------------------------------------------- fuse
def reduce_voxels(key, val):
    """One row per voxel: the sums of all rows with the same key."""
    u, inv = np.unique(key, return_inverse=True)
    return u, np.stack([np.bincount(inv, val[:, k], len(u)) for k in range(val.shape[1])], 1)


class Voxels:
    """Weighted mean position and colour per voxel, and in how many frames it was seen."""
    def __init__(self, size):
        self.size, self.key, self.val, self.wait = size, np.zeros(0, np.int64), np.zeros((0, 8)), []

    def add(self, X, col, w):
        k = np.floor(X / self.size).astype(np.int64) + (1 << 20)
        key, val = reduce_voxels((k[:, 0] << 42) | (k[:, 1] << 21) | k[:, 2],
                                 np.concatenate([w[:, None], w[:, None] * X, w[:, None] * col], 1))
        self.wait.append((key, np.concatenate([val, np.ones((len(key), 1))], 1)))
        if sum(len(x[0]) for x in self.wait) > 6e6:
            self.pack()

    def pack(self):
        self.key, self.val = reduce_voxels(np.concatenate([self.key] + [x[0] for x in self.wait]),
                                           np.concatenate([self.val] + [x[1] for x in self.wait]))
        self.wait = []

    def points(self, min_frames):
        self.pack()
        ok = self.val[:, 7] >= min_frames
        v = self.val[ok]
        return self.key[ok], v[:, 1:4] / v[:, :1], np.clip(v[:, 4:7] / v[:, :1], 0, 255)


def is_sky(img, up):
    """The sky's pixels: light blue and above the horizon (`up`: which way each pixel looks). Two pixels around them count
    too, because there the colour or the depth is a mix of wall and sky."""
    from scipy.ndimage import binary_dilation
    return binary_dilation((img[..., 2] > 180) & (img[..., 2] - img[..., 0] > 35) & (up > 0), iterations=2)


def clip_depth(M, a, every=1):
    """Goes through the frames of the map that have a depth: index, depth in metres on the sampled pixels, the pixels'
    colours, and their viewing directions (camera axes, z = 1)."""
    from PIL import Image
    for s in np.unique(M["seq"]):
        idx = np.where(M["seq"] == s)[0]
        for f in sorted(glob.glob(f"{a.depth}/{s}/*_depth.npz")):
            z = np.load(f)
            own = {r["name"]: mpov.row_pose(r) for r in csv.DictReader(open(f[:-10] + ".csv"))}
            at = {n: k for k, n in enumerate(z["names"])}
            mine = np.array([i for i in idx if M["names"][i] in at])
            if len(mine) < 5:
                continue
            A = np.array([-own[M["names"][i]][0].T @ own[M["names"][i]][1] for i in mine])
            scale = local_scale(A, M["C"][mine], M["t"][mine])
            H, W = (int(v) for v in z["size"])
            step, depth = int(z["step"]), z["depth"]
            u = (np.arange(step // 2, W, step) + 0.5) * mpov.W / W           # pixel centres in our 960 x 540 frames
            v = (np.arange(step // 2, H, step) + 0.5) * mpov.H / H
            ray = np.stack([*np.meshgrid((u - CX) / F, (v - CY) / F), np.ones((len(v), len(u)))], 2).astype(np.float32)
            for i, sc in list(zip(mine, scale))[::every]:
                if not M["clean"][i] and not a.all_frames:                   # smoke, flash or fire in the picture
                    continue
                img = Image.open(f"{a.frames}/{M['names'][i]}").convert("RGB").resize((W, H), Image.BOX)
                yield i, depth[at[M["names"][i]]].astype(np.float32) * np.float32(sc), \
                    np.asarray(img)[step // 2::step, step // 2::step].astype(np.float32), ray, float(np.log(sc / np.median(scale)))


def carve(X, M, a):
    """Which points to keep: those that at least as many frames see as look through (a frame looks through a point when
    everything around that pixel is at least 10 % and 0.4 m further away). Every second frame votes."""
    from scipy.ndimage import minimum_filter
    cell = np.floor(X[:, :2] / 4).astype(np.int64)
    order = np.lexsort((cell[:, 1], cell[:, 0]))
    P, cell = X[order], cell[order]
    start = np.r_[0, np.where((np.diff(cell, axis=0) != 0).any(1))[0] + 1, len(P)]
    mid = (cell[start[:-1]] + 0.5) * 4
    hit, through = np.zeros(len(P), np.int32), np.zeros(len(P), np.int32)
    for i, d, img, ray, _ in clip_depth(M, a, 2):
        R, c = M["R"][i].astype(np.float32), M["C"][i].astype(np.float32)
        d = np.where(is_sky(img, ray @ R[2]), 1e3, d)
        low = minimum_filter(d, 3)
        off = mid - c[:2]
        look = R[:2, 2] / (np.linalg.norm(R[:2, 2]) + 1e-9)
        for k in np.where((np.linalg.norm(off, axis=1) < 15) & (off @ look > -3))[0]:
            q = slice(start[k], start[k + 1])
            Y = (P[q] - c) @ R                                               # camera coordinates
            z = np.where(Y[:, 2] > 0.3, Y[:, 2], np.nan)
            with np.errstate(invalid="ignore"):
                x = (Y[:, 0] / z - ray[0, 0, 0]) / (ray[0, 1, 0] - ray[0, 0, 0])
                y = (Y[:, 1] / z - ray[0, 0, 1]) / (ray[1, 0, 1] - ray[0, 0, 1])
                ok = np.where((x > -0.5) & (x < d.shape[1] - 0.5) & (y > -0.5) & (y < d.shape[0] - 0.5))[0]
            if len(ok):
                xi, yi, z = np.round(x[ok]).astype(int), np.round(y[ok]).astype(int), z[ok]
                hit[start[k] + ok] += np.abs(d[yi, xi] - z) < 0.05 * z + 0.1
                through[start[k] + ok] += low[yi, xi] > 1.1 * z + 0.4
    keep = np.zeros(len(X), bool)
    keep[order] = through <= hit
    return keep


def cmd_fuse(a):
    M = read_map(a.poses, a.frames, a.gt)
    fine, rough = Voxels(a.voxel), Voxels(4 * a.voxel)
    used, bend, have = 0, [], set()
    for i, d, img, ray, change in clip_depth(M, a):
        R = M["R"][i].astype(np.float32)
        q = 1 / np.maximum(d, 1e-3)                              # on a flat wall or floor, 1 / depth changes evenly
        jump = np.zeros_like(q)
        jump[:, 1:-1] = np.abs(q[:, 2:] - 2 * q[:, 1:-1] + q[:, :-2])
        jump[1:-1] = np.maximum(jump[1:-1], np.abs(q[2:] - 2 * q[1:-1] + q[:-2]))
        ok = (d > 0.3) & (d < a.far) & (jump < a.edge * q) & ~is_sky(img, ray @ R[2])
        if ok.sum() < 50:
            continue
        X = (ray[ok] * d[ok][:, None]) @ R.T + M["C"][i]
        w = 1 / d[ok].astype(float) ** 2                         # near views are sharper and more exact
        fine.add(X, img[ok], w)
        rough.add(X, img[ok], w)
        used += 1
        bend.append(abs(change))
        have.add(M["seq"][i])
    if not used:
        sys.exit("no frame had both a place in the map and a depth")
    for s in sorted(set(M["seq"]) - have):
        print(f"{s}: no depth in {a.depth}/{s}, left out of the 3D map")
    _, X1, c1 = fine.points(a.min_frames)
    k2, X2, c2 = rough.points(a.min_frames)                      # fills in where only far views exist
    grid = (np.floor(X1 / rough.size).astype(np.int64) + (1 << 20)) * np.array([1 << 42, 1 << 21, 1])
    new = ~np.isin(k2, np.unique(grid.sum(1)))
    X = np.concatenate([X1, X2[new]]).astype(np.float32)
    col = np.concatenate([c1, c2[new]]).round().astype(np.uint8)
    size = np.concatenate([np.full(len(X1), fine.size), np.full(int(new.sum()), rough.size)]).astype(np.float32)
    n0 = len(X)
    if not a.no_carve:
        keep = carve(X, M, a)
        X, col, size = X[keep], col[keep], size[keep]
    rounds = {q.split("_")[0] for q in M["seq"]}
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    np.savez_compressed(a.out, X=X, col=col, size=size, seq=M["seq"], t=M["t"], C=M["C"], R=M["R"], true=M["true"],
                        names=np.array(M["names"]), ate=M["ate"],
                        total=sum(v for s, v in M["frames"].items() if s.split("_")[0] in rounds))
    with open(a.out[:-4] + ".ply", "wb") as f:
        f.write((f"ply\nformat binary_little_endian 1.0\nelement vertex {len(X)}\nproperty float x\nproperty float y\n"
                 "property float z\nproperty uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n").encode())
        out = np.zeros(len(X), np.dtype([("x", "<f4", 3), ("c", "u1", 3)]))
        out["x"], out["c"] = X, col
        f.write(out.tobytes())
    print(f"3D map: {len(X)} points from {used} frames of {len(have)} clips ({n0 - len(X)} taken out because more frames "
          f"look through them than see them), {a.voxel * 100:.0f} cm apart; map ATE {M['ate']:.2f} m; the size of a player's "
          f"own map differs along the clip by {100 * (np.exp(np.median(bend)) - 1):.1f} % (median) -> {a.out}, {a.out[:-4]}.ply")


# ------------------------------------------------------------------------------------------------------------- draw
def open_roof(X, C, above=0.9, reach=14.0):
    """Which points to keep so that one can look into the rooms: nothing higher than `above` metres over the eyes of the
    nearest player position, and nothing that no player came near."""
    from scipy.spatial import cKDTree
    d, k = cKDTree(C[:, :2]).query(X[:, :2], k=8, distance_upper_bound=reach)
    k = np.where(np.isfinite(d), k, 0)
    top = np.where(np.isfinite(d), C[k, 2], -np.inf).max(1)       # two floors: the higher player counts
    near = np.where(np.isfinite(d) & (d < d[:, :1] + 1.5), C[k, 2], -np.inf).max(1)
    return np.isfinite(d[:, 0]) & (X[:, 2] < np.where(np.isfinite(near), near, top) + above)


def splat(px, depth, col, radius, W, H, tol):
    """Points as small discs with a depth buffer: the colours of all points at most `tol` behind the nearest one are
    averaged. Returns the picture (nan where empty) and the depth."""
    x, y = np.round(px[:, 0]).astype(np.int64), np.round(px[:, 1]).astype(np.int64)
    depth, col = depth.astype(np.float32), col.astype(np.float32)
    groups = [(r, np.where(radius == r)[0]) for r in np.unique(radius)]

    def discs():
        for r, g in groups:
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    if dx * dx + dy * dy <= r * r + 0.5:
                        i = g[(x[g] + dx >= 0) & (x[g] + dx < W) & (y[g] + dy >= 0) & (y[g] + dy < H)]
                        yield i, (y[i] + dy) * W + x[i] + dx, 1.0 / (1 + dx * dx + dy * dy)

    z = np.full(W * H, np.inf, np.float32)
    for i, at, _ in discs():
        np.minimum.at(z, at, depth[i])
    s, n = np.zeros((3, W * H), np.float32), np.zeros(W * H, np.float32)
    for i, at, w in discs():
        ok = depth[i] < z[at] + tol
        i, at = i[ok], at[ok]
        n += (np.bincount(at, minlength=W * H) * w).astype(np.float32)
        for k in range(3):
            s[k] += (np.bincount(at, col[i, k], W * H) * w).astype(np.float32)
    with np.errstate(invalid="ignore", divide="ignore"):
        return (s / n).T.reshape(H, W, 3), z.reshape(H, W)


def shade(img, z, strength, reach):
    """Eye-dome lighting: a pixel gets darker the more its neighbours stand in front of it, which draws edges and depth."""
    s = np.zeros_like(z)
    zz = np.where(np.isfinite(z), z, np.nanmax(np.where(np.isfinite(z), z, np.nan)))
    for r in (reach, 3 * reach):
        for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r), (r, r), (-r, -r), (r, -r), (-r, r)):
            n = np.roll(zz, (dy, dx), (0, 1))
            s += np.clip(zz - n, 0, 1.5)
    return img * np.exp(-strength * s / 16)[..., None]


def fill(img, z, rounds=2):
    """Closes pin holes: an empty pixel with at least five filled neighbours takes their mean."""
    for _ in range(rounds):
        ok = np.isfinite(z)
        n, s, d = np.zeros(z.shape), np.zeros(img.shape), np.zeros(z.shape)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                o = np.roll(ok, (dy, dx), (0, 1))
                n += o
                s += np.where(o[..., None], np.roll(img, (dy, dx), (0, 1)), 0)
                d += np.where(o, np.roll(z, (dy, dx), (0, 1)), 0)
        new = ~ok & (n >= 5)
        img[new], z[new] = s[new] / n[new, None], d[new] / n[new]
    return img, z


def runs(t, i, gap=1.0):
    """Index runs without a hole of more than `gap` seconds."""
    return np.split(i, np.where(np.diff(t[i]) > gap)[0] + 1) if len(i) else []


def look(M, turn, tilt, W, H=None, fov=35.0):
    """A camera that looks at the map from `tilt` degrees above the ground, `turn` degrees around, moved and zoomed so
    that the map fills the picture. Returns the function that gives pixels and depth of 3D points, the pixels per metre
    at 1 m, and the picture's height (chosen to fit if not given)."""
    lo, hi = np.percentile(M["X"], [1, 99], axis=0)
    centre, radius = (lo + hi) / 2, 0.5 * np.linalg.norm((hi - lo)[:2])
    a, e = np.radians(turn), np.radians(tilt)
    back = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    right = np.array([-np.sin(a), np.cos(a), 0.0])
    down = np.cross(-back, right)
    eye = centre + radius / np.tan(np.radians(fov) / 2) * back

    def raw(X):
        Y = X - eye
        z = Y @ -back
        return np.stack([(Y @ right) / z, (Y @ down) / z], 1), z
    p = np.concatenate([raw(M["X"])[0], raw(M["C"])[0]])
    lo, hi = np.percentile(p, [0.3, 99.7], axis=0)
    lo, hi = np.minimum(lo, raw(M["C"])[0].min(0)), np.maximum(hi, raw(M["C"])[0].max(0))
    edge = 0.02 * (hi - lo)[0]
    lo, hi = lo - edge, hi + edge
    f = W / (hi - lo)[0] if H is None else min(W / (hi - lo)[0], H / (hi - lo)[1])
    H = H or round((hi - lo)[1] * f)
    shift = np.array([W, H]) / 2 - f * (lo + hi) / 2

    def to(X):
        q, z = raw(X)
        return f * q + shift, z
    return to, f, H


def look_of(M):
    """How to draw each clip: colour, the number at its start, and the legend's rows. In a map of one round the players
    are told apart, in a map of several rounds the rounds."""
    rounds = sorted({s.split("_")[0] for s in M["seq"]})
    clips = np.unique(M["seq"])
    if len(rounds) > 1:
        colour = {r: ROUNDS[k % len(ROUNDS)] for k, r in enumerate(rounds)}
        return ({s: (colour[s.split("_")[0]], "") for s in clips},
                [("", [(colour[r], "", f"round {int(r[1:]) + 1}, ten players", True) for r in rounds])])
    have = {s.split("_", 1)[1] for s in clips}
    order = list(NAMES)
    how = {s: (COLOURS.get(s.split("_", 1)[1], "#333333"),
               str(order.index(s.split("_", 1)[1]) + 1) if s.split("_", 1)[1] in NAMES else "?") for s in clips}
    return how, [(name.capitalize(), [(COLOURS[n], str(order.index(n) + 1), NAMES[n], n in have)
                                      for n in order if n.startswith(team + "_")]) for team, name in TEAMS.items()]


def paint_paths(im, M, to, width, truth=False):
    """Every player's path on the picture, with a number at its start; the true path as a thin black line."""
    from PIL import ImageDraw
    dr = ImageDraw.Draw(im, "RGBA")
    how, _ = look_of(M)
    clips = sorted(how, key=lambda s: (how[s][1].zfill(3), s))
    start = []
    for s in clips:
        i = np.where(M["seq"] == s)[0]
        c = rgb(how[s][0])
        p = to(M["C"][i])[0]
        for col, w in (((255, 255, 255, 235), width * 1.9), (c + (255,), width)):
            for r in runs(M["t"][i], np.arange(len(i))):
                q = [tuple(v) for v in p[r]]
                if len(q) > 1:
                    dr.line(q, fill=col, width=max(1, round(w)), joint="curve")
                for x, y in (q[0], q[-1]):
                    dr.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=col)
        if truth:
            q = to(M["true"][i])[0]
            for r in runs(M["t"][i], np.arange(len(i))):
                if len(r) > 1:
                    dr.line([tuple(v) for v in q[r]], fill=(0, 0, 0, 230), width=max(1, round(width * 0.3)), joint="curve")
        start.append((how[s][1], c, p[0]))
    taken = []
    for no, c, (x, y) in start:                                  # numbers, moved apart where players start together
        r = width * 2.6
        if not no:
            r = width * 1.1
            dr.ellipse([x - r, y - r, x + r, y + r], fill=c + (255,), outline=(255, 255, 255, 255), width=max(1, round(width * 0.4)))
            continue
        for a in np.arange(0, 60) * 2.4:
            xx, yy = x + r * 0.16 * a * np.cos(a), y + r * 0.16 * a * np.sin(a)
            if all((xx - u) ** 2 + (yy - v) ** 2 > (2.15 * r) ** 2 for u, v in taken):
                break
        taken.append((xx, yy))
        dr.line([(x, y), (xx, yy)], fill=(25, 25, 25, 255), width=max(1, round(width * 0.35)))
        dr.ellipse([xx - r, yy - r, xx + r, yy + r], fill=c + (255,), outline=(255, 255, 255, 255), width=max(1, round(width * 0.5)))
        dr.text((xx, yy), no, font=font(r * 1.15, True), fill=(255, 255, 255, 255), anchor="mm")


def legend(im, M, truth=False):
    """The players' names below the picture, attackers in the first row, defenders in the second."""
    from PIL import Image, ImageDraw
    rows = [r for r in look_of(M)[1]]
    s = im.width / 100
    tail = [("true paths, from the replay",)] if truth else []
    out = Image.new("RGB", (im.width, im.height + round((0.9 + 3.9 * len(rows) + 3.2 * len(tail)) * s)), STYLE["bg"])
    out.paste(im, (0, 0))
    dr = ImageDraw.Draw(out)
    for row, (title, entries) in enumerate(rows):
        y = im.height + (2.5 + 3.9 * row) * s
        dr.text((1.2 * s, y), title, font=font(1.75 * s, True), fill=STYLE["ink"], anchor="lm")
        for k, (c, no, name, here) in enumerate(entries):
            x = ((15.5 if title else 2.6) + (17.0 if title else 26.0) * k) * s
            dr.ellipse([x - 1.25 * s, y - 1.25 * s, x + 1.25 * s, y + 1.25 * s], fill=c if here else STYLE["off"])
            dr.text((x, y), no, font=font(1.45 * s, True), fill="white", anchor="mm")
            dr.text((x + 1.9 * s, y), name, font=font(1.6 * s), fill=STYLE["ink"] if here else STYLE["off"], anchor="lm")
    for name, in tail:
        y = im.height + (2.2 + 3.9 * len(rows)) * s
        dr.line([(1.4 * s, y), (5.0 * s, y)], fill=STYLE["ink"], width=max(1, round(0.12 * s)))
        dr.text((5.8 * s, y), name, font=font(1.6 * s), fill=STYLE["ink"], anchor="lm")
    return out


def load_map(path):
    z = np.load(path, allow_pickle=False)
    return {k: z[k] for k in z.files}


def picture(M, to, f, W, H, ortho=None, strength=1.6):
    """The point cloud as a picture, 2 x 2 oversampled. `ortho`: pixels per metre of a view from straight above."""
    from PIL import Image
    X, col, size = M["X"], M["col"].astype(np.float32), M["size"]
    p, z = to(X)
    ok = (z > 0.5) & (p[:, 0] > -0.05) & (p[:, 0] < W + 0.05) & (p[:, 1] > -0.05) & (p[:, 1] < H + 0.05)
    p, z, col, size = p[ok] * 2, z[ok], col[ok], size[ok]
    per = 2 * (ortho if ortho else f / z)                         # pixels per metre
    r = np.clip(np.ceil(size * per * 0.62), 1, 6).astype(int)
    img, depth = splat(p, z, col, r, 2 * W, 2 * H, 0.12)
    img, depth = fill(img, depth)
    img = shade(img, depth, strength, 2)
    light = STYLE["light"]
    img = np.where(np.isfinite(depth)[..., None] & np.isfinite(img), 255 * light + (1 - light) * img, np.array(rgb(STYLE["bg"]), np.float32))
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)


def cmd_draw(a):
    from PIL import ImageDraw
    if a.dark:
        STYLE.update(DARK)
    M = load_map(a.map)
    keep = open_roof(M["X"], M["C"], a.above)
    for k in ("X", "col", "size"):
        M[k] = M[k][keep]
    lo, hi = np.percentile(M["X"][:, :2], [0.3, 99.7], axis=0)
    lo, hi = np.minimum(lo, M["C"][:, :2].min(0) - 2) - 1, np.maximum(hi, M["C"][:, :2].max(0) + 2) + 1
    # 1. from above, game axes (north up), without and with the paths
    W = a.width
    s = W / (hi[0] - lo[0])
    H = round((hi[1] - lo[1]) * s)
    top = M["X"][:, 2].max() + 1
    above = lambda X: (np.stack([(X[:, 0] - lo[0]) * s, (hi[1] - X[:, 1]) * s], 1), top - X[:, 2] + 1)
    plain = picture(M, above, None, W, H, ortho=s)

    def bar(im):
        dr, u = ImageDraw.Draw(im), W / 100
        x1, y1 = W - 2 * u, H - 2 * u
        dr.rectangle([x1 - 20 * s - 1.2 * u, y1 - 3.6 * u, x1 + 1.2 * u, y1 + 1.0 * u], fill=STYLE["bg"])
        dr.rectangle([x1 - 20 * s, y1 - 0.45 * u, x1, y1], fill=STYLE["ink"])
        dr.text((x1 - 10 * s, y1 - 0.9 * u), "20 m", font=font(1.7 * u), fill=STYLE["ink"], anchor="mb")
        return im
    bar(plain.copy()).save(a.out + "_above_empty.jpg", quality=95, subsampling=0)
    for name, truth in (("above", False), ("above_truth", True)):
        im = plain.copy()
        paint_paths(im, M, above, W * 0.0034, truth)
        legend(bar(im), M, truth).save(f"{a.out}_{name}.jpg", quality=95, subsampling=0)
    # 2. as a model on a table, from the four corners
    W3 = a.width
    for k, turn in enumerate(a.turns):
        to, f, H3 = look(M, turn, a.tilt, W3)
        im = picture(M, to, f, W3, H3)
        im.save(f"{a.out}_3d_{k + 1}_empty.jpg", quality=95, subsampling=0)
        paint_paths(im, M, to, W3 * 0.0030)
        legend(im, M).save(f"{a.out}_3d_{k + 1}.jpg", quality=95, subsampling=0)
    print(f"drew {a.out}_above.jpg, _above_truth.jpg, _above_empty.jpg and {len(a.turns)} 3D views; ATE {float(M['ate']):.2f} m, "
          f"{len(M['C'])} of {int(M['total'])} frames")


# ------------------------------------------------------------------------------------------------------------ steps
def cmd_steps(a):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5, "text.color": INK})
    maps = [(s.split("=", 1)[0], read_map(s.split("=", 1)[1], a.frames, a.gt)) for s in a.maps if os.path.exists(s.split("=", 1)[1])]
    if not maps:
        sys.exit("none of the poses files exists")
    rounds = {q.split("_")[0] for _, M in maps for q in M["seq"]}
    info = [(n, t) for n, t, _ in mpov.read_frames(a.frames) if n.split("_")[0] in rounds]
    seq, t = np.array([mpov.seq_of(n) for n, _ in info]), np.array([t for _, t in info])
    Y = np.zeros((len(info), 3))
    for s in np.unique(seq):
        Y[seq == s] = mpov.gt_at(mpov.load_gt(a.gt, "m01", s), t[seq == s])[0] * mpov.UNIT_M
    lo, hi = Y[:, :2].min(0) - 6, Y[:, :2].max(0) + 6
    cols = min(a.columns, len(maps))
    lines = int(np.ceil(len(maps) / cols))
    w = 7.1 / cols
    h = (w - 0.1) * (hi[1] - lo[1]) / (hi[0] - lo[0])
    fig, axes = plt.subplots(lines, cols, figsize=(7.1, lines * (h + 0.50) + 0.28), squeeze=False)
    for ax in axes.ravel():
        ax.axis("off")
    for k, ((title, M), ax) in enumerate(zip(maps, axes.ravel())):
        for s in np.unique(seq):
            for r in runs(t, np.where(seq == s)[0]):
                ax.plot(Y[r, 0], Y[r, 1], color="#d4d4d4", lw=2.2, solid_capstyle="round", zorder=1)
        # laid on the truth by its largest consistent part, so that one block in the wrong place does not blur the rest
        S = consistent(M["C"], M["true"])
        X = mpov.sim3_apply(S, M["C"])
        e = np.linalg.norm(X - M["true"], axis=1)
        for s in np.unique(M["seq"]):
            for r in runs(M["t"], np.where(M["seq"] == s)[0]):
                for q in np.split(r, np.where(np.diff(e[r] > 2))[0] + 1):
                    far, q = e[q[0]] > 2, np.r_[max(q[0] - 1, r[0]), q]       # from the point before, so the line is whole
                    ax.plot(X[q, 0], X[q, 1], color=BAD if far else GOOD, lw=0.9, zorder=3 if far else 2)
        ax.set_xlim(lo[0], hi[0]), ax.set_ylim(lo[1], hi[1]), ax.set_aspect("equal")
        ax.set_title(f"{'abcdefgh'[k]}  {title}\n", loc="left", fontsize=8, weight="bold", pad=0)
        ax.text(0, 1.012, f"ATE {M['ate']:.2f} m, {100 * len(M['C']) / len(info):.0f} % {'of the pictures ' * (cols < 4)}placed",
                transform=ax.transAxes, fontsize=7, color=GREY, va="bottom")
    ax = axes[0, 0]
    ax.plot([hi[0] - 22, hi[0] - 2], [lo[1] + 1] * 2, color=INK, lw=1.2)
    ax.text(hi[0] - 12, lo[1] + 2, "20 m", ha="center", fontsize=7, color=GREY)
    fig.legend(handles=[plt.Line2D([], [], color=c, lw=2.5, label=n) for c, n in ((GOOD, "within 2 m of the truth"), (BAD, "more than 2 m off"),
                                                                                  ("#d4d4d4", "true paths"))],
               loc="lower center", ncol=3, frameon=False, fontsize=7.5, handlelength=1.2)
    fig.subplots_adjust(0.005, 0.28 / fig.get_figheight(), 0.995, 1 - 0.36 / fig.get_figheight(), 0.03, 0.42 / h)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    fig.savefig(a.out, dpi=300, facecolor="white")
    fig.savefig(os.path.splitext(a.out)[0] + ".pdf", facecolor="white")
    print(f"drew {a.out}: " + "; ".join(f"{n} {M['ate']:.2f} m" for n, M in maps))


def consistent(X, Y, near=1.0, tries=1500):
    """The Sim(3) that lays most points of X within `near` metres of Y (RANSAC), as mpov.placed does."""
    rng, best, most = np.random.default_rng(0), mpov.umeyama(X, Y), -1
    for _ in range(tries):
        k = rng.choice(len(X), 3, replace=False)
        try:
            S = mpov.umeyama(X[k], Y[k])
        except np.linalg.LinAlgError:
            continue
        if np.isfinite(S[0]) and S[0] > 0:
            n = int((np.linalg.norm(mpov.sim3_apply(S, X) - Y, axis=1) < near).sum())
            if n > most:
                best, most = S, n
    for _ in range(3):
        ok = np.linalg.norm(mpov.sim3_apply(best, X) - Y, axis=1) < near
        if ok.sum() >= 3:
            best = mpov.umeyama(X[ok], Y[ok])
    return best


# ----------------------------------------------------------------------------------------------------------- viewer
def cmd_viewer(a):
    M = load_map(a.map)
    keep = np.where(open_roof(M["X"], M["C"], a.above))[0]
    if len(keep) > a.points:                                      # large points stand for more area, so they stay
        w = M["size"][keep].astype(float) ** 2
        keep = np.random.default_rng(0).choice(keep, a.points, replace=False, p=w / w.sum())
    lo = M["C"].min(0) - 14
    span = float((M["C"].max(0) + 14 - lo).max())
    q = (M["X"][keep] - lo) / span
    keep, q = keep[(np.abs(q - 0.5) < 0.5).all(1)], q[(np.abs(q - 0.5) < 0.5).all(1)]
    b64 = lambda v: base64.b64encode(v.tobytes()).decode()
    how, _ = look_of(M)
    many = len({s.split("_")[0] for s in M["seq"]}) > 1
    paths = []
    for s in sorted(how, key=lambda s: (s.split("_")[0], how[s][1].zfill(3), s)):
        i = np.where(M["seq"] == s)[0]
        n = s.split("_", 1)[1]
        short = lambda v, k: [[round(float(x), k) for x in r] for r in v]
        paths.append({"name": NAMES.get(n, n), "no": str(list(NAMES).index(n) + 1) if n in NAMES else "?",
                      "round": f"round {int(s[1:3]) + 1}", "colour": how[s][0], "t": [round(float(v), 2) for v in M["t"][i]],
                      "p": short(M["C"][i], 3), "look": short(M["R"][i][:, :, 2], 4), "down": short(M["R"][i][:, :, 1], 4)})
    data = {"points": b64((q * 65535).astype("<u2")), "colours": b64(M["col"][keep]), "lo": lo.tolist(), "span": span,
            "sizes": b64(np.clip(M["size"][keep] * 1000, 1, 255).astype(np.uint8)), "paths": paths, "title": a.title,
            "many": many, "turn": a.turn}
    page = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "final_map_viewer.html"), encoding="utf-8").read()
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(page.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False)))
    print(f"viewer with {len(keep)} points and {len(paths)} paths, {os.path.getsize(a.out) / 1e6:.0f} MB -> {a.out}")


# ------------------------------------------------------------------------------------------------------------ movie
def cmd_movie(a):
    from PIL import Image, ImageDraw
    ff = shutil.which("ffmpeg")
    if not ff:
        import imageio_ffmpeg
        ff = imageio_ffmpeg.get_ffmpeg_exe()
    M = load_map(a.map)
    keep = open_roof(M["X"], M["C"], a.above)
    for k in ("X", "col", "size"):
        M[k] = M[k][keep]
    W, H = a.width, round(a.width * 9 / 16)
    to, f, _ = look(M, a.turn, a.tilt, W, H)
    back = picture(M, to, f, W, H)
    p = subprocess.Popen([ff, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-c:v",
                          "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    clips = []
    for s in np.unique(M["seq"]):
        i = np.where(M["seq"] == s)[0]
        n = s.split("_", 1)[1]
        clips.append((n, M["t"][i], to(M["C"][i])[0], rgb(COLOURS.get(n, "#333333"))))
    t0, t1 = float(M["t"].min()), float(M["t"].max())
    for t in np.arange(t0, t1, a.speed / 30):
        im = back.copy()
        dr = ImageDraw.Draw(im, "RGBA")
        u = W / 100
        for n, tt, xy, c in clips:                                # the last eight seconds as a tail
            i = np.where((tt <= t) & (tt > t - 8))[0]
            for r in runs(tt, i):
                if len(r) > 1:
                    dr.line([tuple(v) for v in xy[r]], fill=c + (170,), width=max(2, round(0.28 * u)), joint="curve")
        for n, tt, xy, c in clips:
            if t < tt[0] - 0.3 or t > tt[-1] + 0.3:
                continue
            x, y = np.interp(t, tt, xy[:, 0]), np.interp(t, tt, xy[:, 1])
            r = 0.95 * u
            dr.ellipse([x - r, y - r, x + r, y + r], fill=c + (255,), outline=(255, 255, 255, 255), width=max(1, round(0.18 * u)))
            dr.text((x, y), str(list(NAMES).index(n) + 1 if n in NAMES else "?"), font=font(1.05 * u, True), fill="white", anchor="mm")
        dr.text((2 * u, 2 * u), f"{t - t0:5.1f} s", font=font(1.8 * u, True), fill=INK)
        p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait():
        sys.exit("ffmpeg failed")
    print(f"movie of {t1 - t0:.0f} s at {a.speed:g} x speed -> {a.out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("fuse")
    p.add_argument("frames"), p.add_argument("gt"), p.add_argument("depth"), p.add_argument("poses"), p.add_argument("out")
    p.add_argument("--voxel", type=float, default=0.05, help="distance between points (m)")
    p.add_argument("--far", type=float, default=20.0, help="ignore depths above this (m): far points and the sky are not exact")
    p.add_argument("--edge", type=float, default=0.04, help="ignore pixels where the depth jumps by more than this share")
    p.add_argument("--min_frames", type=int, default=3, help="keep a point only if this many frames saw it")
    p.add_argument("--all_frames", action="store_true", help="also use frames with smoke, flash or fire")
    p.add_argument("--no_carve", action="store_true", help="keep points that more frames look through than see")
    p = sub.add_parser("draw")
    p.add_argument("map"), p.add_argument("out")
    p.add_argument("--width", type=int, default=2600)
    p.add_argument("--dark", action="store_true", help="dark background, for slides")
    p.add_argument("--above", type=float, default=0.9, help="cut everything this far (m) above the players' eyes")
    p.add_argument("--turns", type=float, nargs="+", default=[-60, 30, 120, 210])
    p.add_argument("--tilt", type=float, default=48)
    p = sub.add_parser("steps")
    p.add_argument("frames"), p.add_argument("gt"), p.add_argument("out")
    p.add_argument("maps", nargs="+", help='"title=poses.csv", in the order of the steps')
    p.add_argument("--columns", type=int, default=3)
    p = sub.add_parser("viewer")
    p.add_argument("map"), p.add_argument("out")
    p.add_argument("--points", type=int, default=1200000)
    p.add_argument("--above", type=float, default=0.9)
    p.add_argument("--title", default="Mirage, mapped from the players' own videos")
    p.add_argument("--turn", type=float, default=-60)
    p = sub.add_parser("movie")
    p.add_argument("map"), p.add_argument("out")
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--speed", type=float, default=2.0)
    p.add_argument("--above", type=float, default=0.9)
    p.add_argument("--turn", type=float, default=-60)
    p.add_argument("--tilt", type=float, default=52)
    a = ap.parse_args()
    globals()["cmd_" + a.cmd](a)
