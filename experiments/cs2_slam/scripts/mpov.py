# mpov.py: offline mapping of several players' views of one CS2 round into one map (nights 3 and 4). One subcommand per step:
#   frames        JPG frames of each clip from the end of the freeze time to 0.1 s before the player's death (after it
#                 a recording shows a death cam, then the killer's view), without scoped frames; each JPG is the frame
#                 stamped exactly at the time in its name
#   team_clips    the same cut of each clip as MP4 at full size, with ground truth per frame and a README, for the team
#   retrieval    one global descriptor per frame (DINOv2), to find frames of the same place in other players' clips
#   pairs         which frames to match: neighbours in time within each clip, plus retrieval across clips
#   sift          COLMAP SIFT features and matches (CPU) into a COLMAP database
#   learned       ALIKED or SuperPoint features with LightGlue matches (GPU) into a COLMAP database
#   filter        switch off weak long-range matches, which repeated wall textures produce between different places
#   map           global (GLOMAP) or incremental SfM on some of the clips (a round, both rounds, one player)
#   eval          every model against the ground truth: players merged, frames registered, ATE per player
#   merge         ours: the players' solo maps joined where two piece pairs agree on the join (look-alike places don't)
#   refine        ours, then one bundle adjustment of each merged map, all players together (night 4)
#   concat        clips one after the other as one sequence for a SLAM system; eval_traj scores its trajectory
#   matchability  for frame pairs from two different players: verified matches against the true change of viewpoint
#   table         the main table: one row per clip, from the easiest to the hardest, one column per run
#   summary       one line per eval output
# Frame names carry the clip time: r03_T_devil110/t045250.jpg is DEVIL 110 at 45.250 s of clip m01_r03.
# Ground truth comes from gt_round.py: <gt>/<match>_<round>_<label>_gt.tum, _flags.csv and <match>_<round>_players.txt.
import argparse
import csv
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

import numpy as np

W, H = 960, 540
CAM = (360.0, 360.0, 480.0, 270.0)   # pinhole fx fy cx cy of CS2's default view (106.26 degrees wide at 16:9)
UNIT_M = 0.0254                      # one game unit is about one inch


def seq_of(name):
    return name.split("/")[0]


def read_frames(frames, seqs=None):
    """Kept frames as (name, t, clean), sorted by clip, then time."""
    out = []
    for f in sorted(glob.glob(f"{frames}/*/frames.csv")):
        s = os.path.basename(os.path.dirname(f))
        if seqs is not None and s not in seqs:
            continue
        with open(f) as fh:
            out += [(r["name"], float(r["t"]), int(r["clean"])) for r in csv.DictReader(fh)]
    return out


def parse_seqs(spec, frames):
    """'all', a round ('r03'), a clip ('r03_T_devil110') or a comma list of those."""
    have = sorted(os.path.basename(os.path.dirname(f)) for f in glob.glob(f"{frames}/*/frames.csv"))
    if spec in (None, "", "all"):
        return have
    want = set()
    for part in spec.split(","):
        want |= {s for s in have if s == part or s.startswith(part + "_")}
    if not want:
        sys.exit(f"No clips match '{spec}' in {frames}")
    return sorted(want)


def load_gt(gt_dir, match, seq):
    r, label = seq.split("_", 1)
    return np.loadtxt(f"{gt_dir}/{match}_{r}_{label}_gt.tum")


def nearest(times, t):
    j = np.clip(np.searchsorted(times, t), 1, len(times) - 1)
    return np.where(np.abs(times[j - 1] - t) <= np.abs(times[j] - t), j - 1, j)


def quat_to_mat(q):
    x, y, z, w = np.asarray(q, float).T
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1),
                     np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1),
                     np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], -2)


def gt_at(gt, t):
    """Ground-truth eye positions and camera-to-world rotations at times t (nearest tick, within 0.02 s)."""
    j = nearest(gt[:, 0], np.asarray(t, float))
    ok = np.abs(gt[j, 0] - t) <= 0.02
    return gt[j, 1:4], quat_to_mat(gt[j, 4:8]), ok


def umeyama(src, dst):
    """Sim(3) (s, R, t) minimising |s R src + t - dst|."""
    ms, md = src.mean(0), dst.mean(0)
    a, b = src - ms, dst - md
    U, D, Vt = np.linalg.svd(b.T @ a / len(src))
    S = np.eye(3)
    if np.linalg.det(U) * np.linalg.det(Vt) < 0:
        S[2, 2] = -1
    R = U @ S @ Vt
    s = np.trace(np.diag(D) @ S) / max((a ** 2).sum() / len(src), 1e-12)
    return s, R, md - s * R @ ms


def two_view_options():
    import pycolmap
    o = pycolmap.TwoViewGeometryOptions()
    o.min_num_inliers = 15
    o.ransac.max_num_trials = 10000
    return o


def reader_options():
    import pycolmap
    o = pycolmap.ImageReaderOptions()
    o.camera_model = "PINHOLE"
    o.camera_params = ",".join(str(v) for v in CAM)
    return o


def forget_filter(db):
    """New matches were verified, so the next filter call must look at every pair again."""
    import sqlite3
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE IF NOT EXISTS mpov_state (key TEXT PRIMARY KEY, value TEXT)")
    con.execute("DELETE FROM mpov_state WHERE key = 'filter'")
    con.commit()
    con.close()


# ----------------------------------------------------------------------------------------------------------- frames
def cmd_frames(a):
    ff = os.environ.get("FFMPEG", "ffmpeg")
    if abs(60 / a.fps - round(60 / a.fps)) > 1e-6:
        sys.exit("--fps must divide 60, the recordings' frame rate (for example 4, 15 or 30)")
    for s in a.seqs.split(","):
        r, label = s.split("_", 1)
        clip = f"{a.clips}/{a.match}_{r}/{a.match}_{r}_{label}_clean.avi"
        out = f"{a.out}/{s}"
        if os.path.exists(f"{out}/frames.csv") and not a.force:
            print(f"{s}: frames already there")
            continue
        if not os.path.exists(clip):
            sys.exit(f"Missing clip {clip}")
        fl = np.genfromtxt(f"{a.gt}/{a.match}_{r}_{label}_flags.csv", delimiter=",", names=True)
        with open(f"{a.gt}/{a.match}_{r}_players.txt") as fh:
            freeze_end = float(fh.readline().split()[1])
        tmp = out + ".tmp"
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.rmtree(out, ignore_errors=True)
        os.makedirs(tmp)
        os.makedirs(out)
        # The frames stamped at multiples of 1 / fps s, each named by its own timestamp as showinfo logs it. (ffmpeg's
        # fps filter keeps the last frame of each interval around k / fps instead: 7/60 s late at 4 fps, 1/60 at 15.)
        vf = (f"select='lt(mod(t+0.002,{1 / a.fps:.9f}),0.004)',showinfo,setpts=N/({a.fps:g}*TB),"
              f"scale={W}:{H}:flags=area")
        res = subprocess.run([ff, "-nostdin", "-hide_banner", "-nostats", "-v", "info", "-i", clip, "-map", "0:v:0",
                              "-vf", vf, "-r", f"{a.fps:g}", "-q:v", str(a.quality), f"{tmp}/%06d.jpg"],
                             capture_output=True, text=True)
        stamps = [float(x) for x in re.findall(r"(?<![\w])pts_time:\s*([-+0-9.eE]+)", res.stderr)]
        files = sorted(os.listdir(tmp))
        if res.returncode or len(stamps) != len(files) or not files:
            sys.exit(f"{s}: ffmpeg gave {len(files)} frames and {len(stamps)} timestamps: {res.stderr.strip()[-400:]}")
        tf = fl["t"]
        alive, clean = fl["alive"].astype(bool), fl["clean"].astype(bool)
        scoped_t = tf[fl["scoped"].astype(bool)]
        rows, n_scoped = [], 0
        for k, f in enumerate(files):
            t = stamps[k]
            j = int(nearest(tf, t))
            # the picture cuts to the death cam up to 20 ms before the replay's death tick, hence the margin
            jd = int(nearest(tf, t + a.death_margin))
            if not (max(a.start, freeze_end) <= t <= a.end and abs(tf[j] - t) < 0.05 and alive[j] and alive[jd]):
                continue
            if len(scoped_t) and np.min(np.abs(scoped_t - t)) <= a.scope_margin:
                n_scoped += 1
                continue
            name = f"t{int(round(t * 1000)):06d}.jpg"
            os.replace(f"{tmp}/{f}", f"{out}/{name}")
            rows.append((f"{s}/{name}", f"{t:.3f}", int(clean[j])))
        shutil.rmtree(tmp)
        with open(f"{out}/frames.csv", "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["name", "t", "clean"])
            w.writerows(rows)
        span = f"{rows[0][1]}-{rows[-1][1]} s" if rows else "none"
        print(f"{s}: kept {len(rows)} of {len(files)} frames at {a.fps} fps ({span}), {sum(x[2] for x in rows)} clean, "
              f"{n_scoped} left out while scoped")


# ------------------------------------------------------------------------------------------------------- team_clips
TEAM_README = """\
CS2 clips for SLAM: match {match} on de_mirage, rounds r03 and r07, one clip per player

WHAT THESE CLIPS ARE
Each MP4 is one player's own first-person view during one round: no HUD, weapon or crosshair, {w}x{h}, 60 fps, no
sound. It is cut from that player's full recording in the Multiple_POVs folder. It starts when the freeze time ends
and the players can move, and it stops {margin:g} s before the player dies, or when the recording ends if they survive.
Use these clips, not the full recordings.

WHY THE FULL RECORDINGS ARE CUT
- When a player dies, the recording shows the death cam for about 4 s, then follows the killer's view (another live
  player's if the killer is dead too) until the end. We checked all 12 deaths against the replay: those frames are
  copies of the other player's own clip. They have no ground truth for the dead player, the camera jumps there, and
  they would let two clips share views they never shared, which makes merging players' maps look easier than it is.
- During the freeze time the players cannot move, only turn.
Nothing else is cut. Flashes, smoke, fire, hits and scoped views stay in: the TAs asked us not to cut hard parts out
of a sequence. The _frames.csv files mark them frame by frame.

FILES (one set per clip, for example m01_r07/m01_r07_T_logga.*)
  .mp4          H.264. Frame i (counting from 0) is at t = i / 60 s.
  _gt.txt       Ground truth in TUM format, one line per frame: t x y z qx qy qz qw
                  t            seconds from the first frame (the same t as above)
                  x y z        eye position in metres, in CS2's world axes (z up)
                  qx qy qz qw  camera-to-world rotation; camera axes as in OpenCV (x right, y down, z forward)
  _frames.csv   Per frame: t, the time in the full recording, and flags (1 = yes): clean, scoped, flashed (blinded),
                hit (hit in the last second), hazard (smoke, fire or an HE grenade within about 13 to 18 m)
  clips.csv     All clips: length, where each sits in its full recording, clean and scoped shares, difficulty.

CAMERA
Pinhole without distortion: fx = fy = {fx:g}, cx = {cx:g}, cy = {cy:g} at {w}x{h} (at 960x540: 360, 360, 480, 270).
This does not hold while scoped (scoped = 1): the AWP scope zooms in and covers most of the image. Our own runs leave
out the frames within {scope:g} s of a scoped view.

SCORING A TRAJECTORY
Save it in TUM format with each frame's t (i / 60), then, with evo (pip install evo):
  evo_ape tum m01_r07_T_logga_gt.txt my_trajectory.txt -as
-as fits a similarity transform first (scale too, since monocular scale is unknown). Report the RMSE in metres and the
share of the clip's frames that got a pose. Score positions only (evo_ape's default): the ground-truth rotation is
unreliable during very fast turns.

DIFFICULTY, as in our main table
clean = the share of frames without flash, smoke, fire or hit, among the frames more than {scope:g} s from a scoped view
(our runs leave scoped frames out; the scoped column shows how many there are). easy: clean at least 60 %, medium: 30
to 60 %, hard: below 30 %. Easiest first within each round:

{table}

Made by scripts/mpov.py team_clips from the full recordings and the replay (scripts/gt_round.py).
"""


def pick_ffmpeg():
    """An ffmpeg that can write H.264 (conda's ffmpeg builds may lack libx264): $FFMPEG, the system's, then PATH's."""
    for ff in [os.environ.get("FFMPEG"), "/usr/bin/ffmpeg", "ffmpeg"]:
        if not ff:
            continue
        try:
            enc = subprocess.run([ff, "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
        except OSError:
            continue
        if "libx264" in enc:
            return ff
    sys.exit("No ffmpeg with the libx264 encoder; in WSL: sudo apt install ffmpeg")


def pose_at(gt, tau):
    """Ground truth at times tau: positions linear and rotations slerped between the two ticks around each time."""
    t = gt[:, 0]
    j = np.clip(np.searchsorted(t, tau, side="right") - 1, 0, len(t) - 2)
    w = np.clip((tau - t[j]) / (t[j + 1] - t[j]), 0, 1)[:, None]
    pos = (1 - w) * gt[j, 1:4] + w * gt[j + 1, 1:4]
    q0, q1 = gt[j, 4:8], gt[j + 1, 4:8]
    dot = (q0 * q1).sum(1, keepdims=True)
    q1 = np.where(dot < 0, -q1, q1)
    ang = np.arccos(np.clip(np.abs(dot), 0, 1))
    lin = np.sin(ang) < 1e-6
    sn = np.where(lin, 1, np.sin(ang))
    q = np.where(lin, 1 - w, np.sin((1 - w) * ang) / sn) * q0 + np.where(lin, w, np.sin(w * ang) / sn) * q1
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    return pos, q * np.where(q[:, 3:4] < 0, -1, 1)


def cmd_team_clips(a):
    """Each clip cut to the player's own view, for the team: from the end of the freeze time to death_margin s before
    the death (after it a recording shows the death cam, then the killer's view), as MP4 with ground truth per frame.
    Frame k of a recording is the one stamped k / fps s, as for frames and the ground truth."""
    ff = pick_ffmpeg()
    rows = []
    for s in a.seqs.split(","):
        r, label = s.split("_", 1)
        name = f"{a.match}_{r}_{label}"
        src = f"{a.clips}/{a.match}_{r}/{name}_clean.avi"
        base = f"{a.out}/{a.match}_{r}/{name}"
        gt = np.loadtxt(f"{a.gt}/{name}_gt.tum")
        fl = np.genfromtxt(f"{a.gt}/{name}_flags.csv", delimiter=",", names=True)
        with open(f"{a.gt}/{a.match}_{r}_players.txt", encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        freeze_end = float(lines[0].split()[1])
        player = next(x.split(": ", 1)[1].rsplit(", alive", 1)[0] for x in lines[1:] if x.startswith(name + ":"))
        tf, alive = fl["t"], fl["alive"].astype(bool)
        died = not alive[-1]
        end = tf[np.argmin(alive)] - a.death_margin if died else min(tf[-1], gt[-1, 0])
        k0 = int(np.ceil(freeze_end * a.fps - 1e-6))
        n = int(np.floor(end * a.fps + 1e-6)) - k0 + 1
        ends = "death" if died else "survives"
        if a.limit_s and n > a.limit_s * a.fps:
            n, ends = int(a.limit_s * a.fps), "test cut"
        os.makedirs(os.path.dirname(base), exist_ok=True)
        fresh = a.force or not (os.path.exists(base + ".mp4") and os.path.exists(base + "_frames.csv"))
        if fresh:
            if not os.path.exists(src):
                sys.exit(f"Missing clip {src}")
            # by time, not by frame count: a recording's first frame is stamped 4/60 s after its start. Bounds a
            # quarter frame early, as trim rounds them to the nearest frame (half a frame early can round either way)
            vf = f"trim=start={(k0 - 0.25) / a.fps:.9f}:end={(k0 + n - 0.25) / a.fps:.9f},setpts=PTS-STARTPTS"
            if a.width:
                vf += f",scale={a.width}:-2:flags=area"
            res = subprocess.run([ff, "-nostdin", "-v", "error", "-y", "-i", src, "-map", "0:v:0", "-an", "-vf", vf,
                                  "-frames:v", str(n), "-c:v", "libx264", "-preset", a.preset, "-crf", str(a.crf),
                                  "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-progress", "pipe:1",
                                  base + ".part.mp4"], capture_output=True, text=True)
            got = [int(x.split("=")[1]) for x in res.stdout.splitlines() if x.startswith("frame=")]
            if res.returncode or not got or got[-1] == 0:
                sys.exit(f"{s}: ffmpeg failed: {res.stderr.strip()[-600:]}")
            if got[-1] != n:
                print(f"{s}: the recording ends after {got[-1]} of the {n} frames asked for")
                n = got[-1]
        else:
            with open(base + "_frames.csv") as fh:
                n = sum(1 for _ in fh) - 1
        i = np.arange(n)
        tau = (k0 + i) / a.fps
        j = nearest(tf, tau)
        flag = {k: fl[k].astype(int)[j] for k in ("clean", "scoped", "flashed", "hit", "hazard")}
        pos, q = pose_at(gt, tau)
        if fresh:
            np.savetxt(base + "_gt.txt", np.column_stack([i / a.fps, pos * UNIT_M, q]), fmt="%.6f",
                       header="t x y z qx qy qz qw (TUM): t in s from the first frame; eye position in m, CS2 world "
                              "axes (z up); camera-to-world rotation, OpenCV camera axes (x right, y down, z forward)")
            with open(base + "_frames.csv", "w", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["frame", "t", "t_full_recording", "clean", "scoped", "flashed", "hit", "hazard"])
                for k in range(n):
                    w.writerow([k, f"{k / a.fps:.6f}", f"{tau[k]:.6f}"] + [int(flag[c][k]) for c in flag])
            os.replace(base + ".part.mp4", base + ".mp4")
        st = tf[fl["scoped"].astype(bool)]
        if len(st) == 0:
            far = np.ones(n, bool)
        elif len(st) == 1:
            far = np.abs(tau - st[0]) > a.scope_margin
        else:
            far = np.abs(st[nearest(st, tau)] - tau) > a.scope_margin
        clean = 100 * flag["clean"][far].mean() if far.any() else 0.0
        level = "easy" if clean >= 60 else "medium" if clean >= 30 else "hard"
        path = float(np.linalg.norm(np.diff(pos, axis=0), axis=1).sum()) * UNIT_M
        rows.append({"clip": name, "round": r, "side": label.split("_")[0], "player": player, "frames": n,
                     "seconds": round(n / a.fps, 2), "full_recording": os.path.basename(src),
                     "from_s": round(k0 / a.fps, 3), "to_s": round((k0 + n - 1) / a.fps, 3), "ends_with": ends,
                     "clean_pct": round(clean, 1), "scoped_pct": round(100 * flag["scoped"].mean(), 1),
                     "level": level, "path_m": round(path, 1), "mb": round(os.path.getsize(base + ".mp4") / 1e6, 1)})
        x = rows[-1]
        print(f"{s}: {n} frames, {x['from_s']:.2f}-{x['to_s']:.2f} s of the full recording, ends with {ends}, "
              f"clean {x['clean_pct']:.0f} %, scoped {x['scoped_pct']:.0f} %, {x['mb']:.0f} MB"
              + ("" if fresh else " (already there)"))
    rows.sort(key=lambda x: (x["round"], -x["clean_pct"]))
    with open(f"{a.out}/clips.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    head = (f"{'clip':<24}{'player':<30}{'side':<5}{'seconds':>8}{'frames':>8}  {'in full recording':<18}"
            f"{'ends with':<10}{'clean':>6}{'scoped':>7}  level")
    table = [head, "-" * len(head)]
    for x in rows:
        span = "%.2f-%.2f s" % (x["from_s"], x["to_s"])
        table.append(f"{x['clip']:<24}{x['player'][:29]:<30}{x['side']:<5}{x['seconds']:>8.1f}{x['frames']:>8}  "
                     f"{span:<18}{x['ends_with']:<10}{x['clean_pct']:>5.0f}%{x['scoped_pct']:>6.0f}%  {x['level']}")
    wd = a.width or 1920
    k = wd / 1920
    with open(f"{a.out}/README.txt", "w", encoding="utf-8") as fh:
        fh.write(TEAM_README.format(match=a.match, w=wd, h=int(round(1080 * k / 2)) * 2, margin=a.death_margin,
                                    fx=720 * k, cx=960 * k, cy=540 * k, scope=a.scope_margin, table="\n".join(table)))
    print(f"Wrote {a.out}/README.txt and clips.csv: {len(rows)} clips, {sum(x['frames'] for x in rows)} frames, "
          f"{sum(x['seconds'] for x in rows) / 60:.1f} min, {sum(x['mb'] for x in rows):.0f} MB")


# -------------------------------------------------------------------------------------------------------- retrieval
def load_dinov2(name):
    import torch
    local = os.path.join(torch.hub.get_dir(), "facebookresearch_dinov2_main")
    if os.path.isdir(local):
        return torch.hub.load(local, name, source="local")
    return torch.hub.load("facebookresearch/dinov2", name)


def cmd_retrieval(a):
    from PIL import Image
    names = [n for n, _, _ in read_frames(a.frames)]
    if a.model == "thumb":   # crude stand-in without torch, for tests only: tiny grey thumbnails
        X = np.stack([np.asarray(Image.open(f"{a.frames}/{n}").convert("L").resize((32, 18)), np.float32).ravel()
                      for n in names])
        X -= X.mean(1, keepdims=True)
        X /= np.linalg.norm(X, axis=1, keepdims=True) + 1e-6
        np.savez(a.out, names=np.array(names), desc=X.astype(np.float16))
        print(f"Wrote {a.out}: {len(names)} thumbnail descriptors (test stand-in)")
        return
    import torch
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = load_dinov2(a.model).to(dev).eval()
    mean = torch.tensor([0.485, 0.456, 0.406], device=dev).view(1, 3, 1, 1)
    std = torch.tensor([0.229, 0.224, 0.225], device=dev).view(1, 3, 1, 1)
    out, t0 = [], time.time()
    with torch.no_grad():
        for i in range(0, len(names), a.batch):
            ims = [np.asarray(Image.open(f"{a.frames}/{n}").convert("RGB").resize((518, 294), Image.BILINEAR))
                   for n in names[i:i + a.batch]]
            x = (torch.from_numpy(np.stack(ims)).to(dev).permute(0, 3, 1, 2).float() / 255 - mean) / std
            with torch.autocast(device_type="cuda", dtype=torch.float16, enabled=dev == "cuda"):
                f = model.forward_features(x)
            cls = torch.nn.functional.normalize(f["x_norm_clstoken"].float(), dim=-1)
            pat = torch.nn.functional.normalize(f["x_norm_patchtokens"].float().mean(1), dim=-1)
            out.append(torch.nn.functional.normalize(torch.cat([cls, pat], -1), dim=-1).cpu().numpy().astype(np.float16))
    np.savez(a.out, names=np.array(names), desc=np.concatenate(out))
    print(f"Wrote {a.out}: {len(names)} descriptors from {a.model} on {dev} in {time.time() - t0:.0f} s")


# ------------------------------------------------------------------------------------------------------------ pairs
def cmd_pairs(a):
    fr = read_frames(a.frames)
    names = [n for n, _, _ in fr]
    seq = np.array([seq_of(n) for n in names])
    rnd = np.array([s.split("_")[0] for s in seq])
    tt = np.array([t for _, t, _ in fr])
    pairs = {}

    def add(i, j, kind):
        if i != j:
            pairs.setdefault((min(i, j), max(i, j)), kind)

    offs = sorted(set(range(1, a.window + 1)) | {2 ** k for k in range(a.quad + 1) if 2 ** k > a.window})
    for s in np.unique(seq):
        idx = np.where(seq == s)[0]
        idx = idx[np.argsort(tt[idx])]
        for k in range(len(idx)):
            for o in offs:
                if k + o < len(idx):
                    add(idx[k], idx[k + o], "time")
    if a.retrieval:
        D = np.load(a.retrieval)
        pos = {n: i for i, n in enumerate(D["names"])}
        missing = [n for n in names if n not in pos]
        if missing:
            sys.exit(f"{len(missing)} frames have no descriptor, e.g. {missing[0]}: run retrieval again")
        X = D["desc"][[pos[n] for n in names]].astype(np.float32)
        for i0 in range(0, len(names), 512):
            S = X[i0:i0 + 512] @ X.T
            for r in range(S.shape[0]):
                i = i0 + r
                groups = [((seq != seq[i]) & (rnd == rnd[i]), a.topk, "player"),
                          (rnd != rnd[i], a.topk_round, "round"),
                          ((seq == seq[i]) & (np.abs(tt - tt[i]) > a.loop_gap), a.loop_k, "loop")]
                for mask, k, kind in groups:
                    cand = np.where(mask)[0]
                    if k > 0 and len(cand):
                        for j in cand[np.argsort(-S[r, cand])[:k]]:
                            add(i, j, kind)
    with open(a.out, "w") as f:
        for (i, j) in sorted(pairs):
            f.write(f"{names[i]} {names[j]}\n")
    kinds = {k: sum(1 for v in pairs.values() if v == k) for k in ("time", "player", "round", "loop")}
    print(f"Wrote {a.out}: {len(pairs)} pairs of {len(names)} frames in {len(np.unique(seq))} clips: "
          f"{kinds['time']} neighbours in time, {kinds['player']} with other players of the same round, "
          f"{kinds['round']} with the other round, {kinds['loop']} with the same player later or earlier")


# ------------------------------------------------------------------------------------------------- features: SIFT
def cmd_sift(a):
    import pycolmap
    names = [n for n, _, _ in read_frames(a.frames)]
    t0 = time.time()
    ext = pycolmap.FeatureExtractionOptions()
    ext.sift.max_num_features = a.max_features
    ext.num_threads = a.threads
    pycolmap.extract_features(a.db, a.frames, image_names=names, camera_mode=pycolmap.CameraMode.SINGLE,
                              reader_options=reader_options(), extraction_options=ext)
    t1 = time.time()
    m = pycolmap.FeatureMatchingOptions()
    m.num_threads = a.threads
    p = pycolmap.ImportedPairingOptions()
    p.match_list_path = a.pairs
    pycolmap.match_image_pairs(a.db, matching_options=m, pairing_options=p, verification_options=two_view_options())
    db = pycolmap.Database.open(a.db)
    print(f"SIFT: {db.num_images()} frames, {db.num_keypoints()} keypoints, {db.num_matched_image_pairs()} pairs matched, "
          f"{db.num_verified_image_pairs()} verified; features {t1 - t0:.0f} s, matching {time.time() - t1:.0f} s")
    db.close()
    forget_filter(a.db)


# ------------------------------------------------------------------------------- features: ALIKED/SuperPoint + LightGlue
def cmd_learned(a):
    import pycolmap
    import torch
    from lightglue import ALIKED, LightGlue, SuperPoint
    from lightglue.utils import load_image
    names = [n for n, _, _ in read_frames(a.frames)]
    db = pycolmap.Database.open(a.db)       # creates the database if it is not there; import_images needs one
    have = {im.name for im in db.read_all_images()}
    db.close()
    if any(n not in have for n in names):
        pycolmap.import_images(a.db, a.frames, camera_mode=pycolmap.CameraMode.SINGLE, image_names=names,
                               options=reader_options())
    db = pycolmap.Database.open(a.db)
    ids = {im.name: im.image_id for im in db.read_all_images()}
    lost = [n for n in names if n not in ids]
    if lost:
        sys.exit(f"{len(lost)} frames are not in {a.db}, e.g. {lost[0]}; delete the database and run again")
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    if a.feature == "aliked":
        ext = ALIKED(model_name="aliked-n16", max_num_keypoints=a.max_kp, detection_threshold=0.01)
    else:
        ext = SuperPoint(max_num_keypoints=a.max_kp)
    ext = ext.eval().to(dev)
    lg = LightGlue(features=a.feature).eval().to(dev)
    dim = 128 if a.feature == "aliked" else 256
    os.makedirs(a.cache, exist_ok=True)
    n_img, K = len(names), a.max_kp
    mode = "r+" if os.path.exists(f"{a.cache}/count.npy") else "w+"
    kp = np.lib.format.open_memmap(f"{a.cache}/kpts.npy", mode=mode, dtype=np.float32, shape=(n_img, K, 2))
    de = np.lib.format.open_memmap(f"{a.cache}/desc.npy", mode=mode, dtype=np.float16, shape=(n_img, K, dim))
    count = np.load(f"{a.cache}/count.npy") if mode == "r+" else -np.ones(n_img, np.int32)
    if len(count) != n_img:
        sys.exit(f"{a.cache} holds features of another frame list; delete it and run again")

    t0, todo = time.time(), np.where(count < 0)[0]
    with torch.no_grad():
        for c, i in enumerate(todo):
            f = ext.extract(load_image(f"{a.frames}/{names[i]}").to(dev), resize=None)
            k = f["keypoints"][0].float().cpu().numpy()
            kp[i, :len(k)] = k
            de[i, :len(k)] = f["descriptors"][0].half().cpu().numpy()
            if not db.exists_keypoints(ids[names[i]]):
                db.write_keypoints(ids[names[i]], (k + 0.5).astype(np.float32))  # COLMAP puts pixel centres at +0.5
            count[i] = len(k)
            if c % 500 == 499 or c == len(todo) - 1:
                kp.flush()
                de.flush()
                np.save(f"{a.cache}/count.npy", count)
    t1 = time.time()
    print(f"{a.feature}: features of {len(todo)} frames in {t1 - t0:.0f} s, {count.mean():.0f} keypoints per frame")

    index = {n: i for i, n in enumerate(names)}
    pairs = [tuple(line.split()) for line in open(a.pairs) if line.strip()]
    todo = [(index[x], index[y]) for x, y in pairs if not db.exists_matches(ids[x], ids[y])]
    todo.sort()
    cache, order = {}, []

    def feats(i):
        if i not in cache:
            if len(order) >= a.gpu_cache:
                cache.pop(order.pop(0))
            n = int(count[i])
            cache[i] = {"keypoints": torch.from_numpy(np.array(kp[i, :n]))[None].to(dev),
                        "descriptors": torch.from_numpy(np.array(de[i, :n])).float()[None].to(dev),
                        "image_size": torch.tensor([[W, H]], dtype=torch.float32, device=dev)}
            order.append(i)
        return cache[i]

    n_done, matches_total, n_empty = 0, 0, 0
    none = np.zeros((0, 2), np.uint32)
    with torch.no_grad():
        for b in range(0, len(todo), 1000):
            with pycolmap.DatabaseTransaction(db):
                for i, j in todo[b:b + 1000]:
                    m = none
                    if count[i] >= 8 and count[j] >= 8:   # a white flash frame can have no keypoints at all
                        try:
                            with torch.autocast(device_type="cuda", dtype=torch.float16, enabled=dev == "cuda"):
                                out = lg({"image0": feats(i), "image1": feats(j)})
                            m = out["matches"][0].cpu().numpy().astype(np.uint32)
                        except RuntimeError as e:
                            print(f"  no matches for {names[i]} {names[j]}: {str(e)[:120]}")
                    n_empty += len(m) == 0
                    db.write_matches(ids[names[i]], ids[names[j]], m)
                    n_done += 1
                    matches_total += len(m)
            if b // 1000 % 20 == 0:
                print(f"  matched {n_done} of {len(todo)} pairs, {time.time() - t1:.0f} s", flush=True)
    db.close()
    t2 = time.time()
    pycolmap.verify_matches(a.db, a.pairs, options=two_view_options())
    db = pycolmap.Database.open(a.db)
    print(f"{a.feature}+LightGlue: {n_done} pairs matched in {t2 - t1:.0f} s ({matches_total / max(n_done, 1):.0f} matches "
          f"per pair, {n_empty} pairs with none), verified in {time.time() - t2:.0f} s; {db.num_verified_image_pairs()} "
          f"verified pairs in {a.db}")
    db.close()
    forget_filter(a.db)
    if not a.keep_cache:
        shutil.rmtree(a.cache, ignore_errors=True)


# ----------------------------------------------------------------------------------------------------------- filter
def cmd_filter(a):
    """Switch off weak long-range pairs: the map's textures repeat (the same sandstone bricks everywhere), so a pair of
    frames of different places can pass geometric verification with 15 to 75 matches. Pairs of one player within
    --near_s seconds keep COLMAP's own minimum; later or earlier frames of the same player need --loop_min verified
    matches, frames of two players --cross_min. With --no_planar, long-range pairs whose matches fit a plane (a homography,
    typical of one repeated wall texture) also need --planar_min matches. Switched-off pairs move to table tvg_off;
    --restore brings them back."""
    import sqlite3
    import pycolmap
    con = sqlite3.connect(a.db)
    cur = con.cursor()
    want = "restore" if a.restore else (f"near_s {a.near_s} loop_min {a.loop_min} cross_min {a.cross_min} "
                                        f"no_planar {a.no_planar} planar_min {a.planar_min}")
    cur.execute("CREATE TABLE IF NOT EXISTS mpov_state (key TEXT PRIMARY KEY, value TEXT)")
    have = cur.execute("SELECT value FROM mpov_state WHERE key = 'filter'").fetchone()
    if have and have[0] == want:
        con.close()
        print(f"{a.db}: filter already set ({want})")
        return
    cur.execute("CREATE TABLE IF NOT EXISTS tvg_off AS SELECT * FROM two_view_geometries WHERE 0")
    back = cur.execute("SELECT count(*) FROM tvg_off").fetchone()[0]
    cur.execute("INSERT OR REPLACE INTO two_view_geometries SELECT * FROM tvg_off")
    cur.execute("DELETE FROM tvg_off")
    off, kept = [], {"near": 0, "loop": 0, "cross": 0}
    if not a.restore:
        names = dict(cur.execute("SELECT image_id, name FROM images").fetchall())
        for pair_id, rows, config in cur.execute(
                "SELECT pair_id, rows, config FROM two_view_geometries WHERE rows > 0").fetchall():
            i, j = pycolmap.pair_id_to_image_pair(int(pair_id))
            x, y = names[i], names[j]
            if seq_of(x) == seq_of(y):
                gap = abs(int(x.rsplit("/t", 1)[1][:6]) - int(y.rsplit("/t", 1)[1][:6])) / 1000
                kind, need = ("near", 0) if gap <= a.near_s else ("loop", a.loop_min)
            else:
                kind, need = "cross", a.cross_min
            if rows < need or (kind != "near" and a.no_planar and config not in (2, 3) and rows < a.planar_min):
                off.append((pair_id,))
            else:
                kept[kind] += 1
        cur.executemany("INSERT INTO tvg_off SELECT * FROM two_view_geometries WHERE pair_id = ?", off)
        cur.executemany("DELETE FROM two_view_geometries WHERE pair_id = ?", off)
    cur.execute("INSERT OR REPLACE INTO mpov_state VALUES ('filter', ?)", (want,))
    con.commit()
    con.close()
    if a.restore:
        print(f"{a.db}: {back} pairs switched on again")
    else:
        print(f"{a.db}: {len(off)} weak long-range pairs switched off ({back} were off before); verified pairs kept: "
              f"{kept['near']} near in time, {kept['loop']} same player later or earlier (>= {a.loop_min} matches), "
              f"{kept['cross']} two players (>= {a.cross_min})")


# -------------------------------------------------------------------------------------------------------------- map
def cmd_map(a):
    import pycolmap
    seqs = parse_seqs(a.seqs, a.frames)
    names = [n for n, _, _ in read_frames(a.frames, set(seqs))]
    shutil.rmtree(a.out, ignore_errors=True)
    os.makedirs(a.out)
    t0 = time.time()
    if a.mapper == "global":
        o = pycolmap.GlobalPipelineOptions()
        o.image_names = names
        o.num_threads = a.threads
        ba = o.mapper.bundle_adjustment
        ba.refine_focal_length = False
        ba.refine_principal_point = False
        ba.refine_extra_params = False
        recs = pycolmap.global_mapping(a.db, a.frames, a.out, o)
    else:
        o = pycolmap.IncrementalPipelineOptions()
        o.image_names = names
        o.num_threads = a.threads
        o.ba_refine_focal_length = False
        o.ba_refine_principal_point = False
        o.ba_refine_extra_params = False
        if a.max_minutes > 0:
            o.max_runtime_seconds = int(a.max_minutes * 60)
        recs = pycolmap.incremental_mapping(a.db, a.frames, a.out, o)
    secs = time.time() - t0
    sizes = sorted((rec.num_reg_images() for rec in recs.values()), reverse=True)
    with open(f"{a.out}/run.json", "w") as f:
        json.dump({"mapper": a.mapper, "seqs": seqs, "frames": len(names), "seconds": secs, "models": sizes}, f)
    print(f"{a.mapper} mapping of {len(names)} frames from {len(seqs)} clips: {len(sizes)} models "
          f"{sizes[:8]}{' ...' if len(sizes) > 8 else ''}, {secs / 60:.1f} min")


# ------------------------------------------------------------------------------------------------------------- eval
def model_poses(rec, info):
    """Registered frames of a reconstruction: names, camera centres and camera-to-world rotations."""
    names, C, R = [], [], []
    for im in rec.images.values():
        if im.name not in info or not im.has_pose:
            continue
        T = im.cam_from_world()
        Rw = T.rotation.matrix()
        names.append(im.name)
        C.append(-Rw.T @ T.translation)
        R.append(Rw.T)
    return names, np.array(C).reshape(-1, 3), np.array(R).reshape(-1, 3, 3)


def path_length(gt, t0, t1):
    seg = gt[(gt[:, 0] >= t0) & (gt[:, 0] <= t1), 1:4]
    return float(np.linalg.norm(np.diff(seg, axis=0), axis=1).sum()) if len(seg) > 1 else 0.0


def evaluate_model(names, C, R, info, gts, min_frames):
    seq = np.array([seq_of(n) for n in names])
    t = np.array([info[n][0] for n in names])
    P, Rg, ok = np.zeros((len(names), 3)), np.zeros((len(names), 3, 3)), np.zeros(len(names), bool)
    for s in np.unique(seq):
        sel = seq == s
        P[sel], Rg[sel], ok[sel] = gt_at(gts[s], t[sel])
    if ok.sum() < 3:
        return None
    s_, R_, t_ = umeyama(C[ok], P[ok])
    err = np.full(len(names), np.nan)
    rot = np.full(len(names), np.nan)
    err[ok] = np.linalg.norm((s_ * (R_ @ C[ok].T)).T + t_ - P[ok], axis=1)
    Ra = np.einsum("ij,njk->nik", R_, R[ok])
    cosang = (np.einsum("nij,nij->n", Rg[ok], Ra) - 1) / 2
    rot[ok] = np.degrees(np.arccos(np.clip(cosang, -1, 1)))
    players = {}
    for s in np.unique(seq):
        sel = (seq == s) & ok
        if sel.sum() == 0:
            continue
        own = umeyama(C[sel], P[sel]) if sel.sum() >= 3 else None
        own_rmse = (float(np.sqrt(np.mean(np.sum(((own[0] * (own[1] @ C[sel].T)).T + own[2] - P[sel]) ** 2, 1))))
                    if own else float("nan"))
        length = path_length(gts[s], t[sel].min(), t[sel].max())
        rmse = float(np.sqrt(np.mean(err[sel] ** 2)))
        players[s] = {"frames": int(sel.sum()), "ate": rmse, "ate_median": float(np.median(err[sel])),
                      "ate_own": own_rmse, "path": length, "ate_pct": 100 * rmse / length if length > 1 else float("nan"),
                      "rot_median": float(np.median(rot[sel])), "t0": float(t[sel].min()), "t1": float(t[sel].max())}
    merged = [s for s, v in players.items() if v["frames"] >= min_frames]
    return {"frames": int(ok.sum()), "players": players, "merged": merged, "scale": float(s_),
            "ate": float(np.sqrt(np.nanmean(err ** 2))), "sim3": [float(s_), R_.tolist(), t_.tolist()],
            "err": err, "rot": rot, "names": names, "C": C}


def cmd_eval(a):
    import pycolmap
    seqs = parse_seqs(a.seqs, a.frames)
    info = {n: (t, c) for n, t, c in read_frames(a.frames, set(seqs))}
    gts = {s: load_gt(a.gt, a.match, s) for s in seqs}
    results = []
    for d in sorted(glob.glob(f"{a.model}/*/")):
        if not (os.path.exists(f"{d}/images.bin") or os.path.exists(f"{d}/images.txt")):
            continue
        rec = pycolmap.Reconstruction(d)
        names, C, R = model_poses(rec, info)
        if len(names) < 3:
            continue
        ev = evaluate_model(names, C, R, info, gts, a.min_frames)
        if ev:
            ev["dir"] = d
            ev["points"] = rec.num_points3D()
            pts = np.array([p.xyz for p in rec.points3D.values()]).reshape(-1, 3)
            col = np.array([p.color for p in rec.points3D.values()]).reshape(-1, 3)
            results.append((ev, pts, col))
    write_report(a, seqs, info, gts, results)


def cmd_eval_traj(a):
    """A SLAM trajectory (TUM, camera-to-world) of a sequence made by concat: index.csv maps its times to frames."""
    seqs = parse_seqs(a.seqs, a.frames)
    info = {n: (t, c) for n, t, c in read_frames(a.frames, set(seqs))}
    gts = {s: load_gt(a.gt, a.match, s) for s in seqs}
    idx = [line.strip().split(",") for line in open(f"{a.seq_dir}/index.csv") if line.strip()]
    ts = np.array([float(r[0]) for r in idx])
    T = np.loadtxt(a.traj, ndmin=2)
    results = []
    if len(T):
        T[:, 0] /= a.divisor
        j = nearest(ts, T[:, 0])
        ok = np.abs(ts[j] - T[:, 0]) < 1e-3
        names = [idx[k][1] for k in j[ok]]
        keep = [k for k, n in enumerate(names) if n in info]
        if len(keep) >= 3:
            names = [names[k] for k in keep]
            C = T[ok][keep, 1:4]
            R = quat_to_mat(T[ok][keep, 4:8])
            ev = evaluate_model(names, C, R, info, gts, a.min_frames)
            if ev:
                ev["dir"], ev["points"] = a.traj, 0
                results.append((ev, np.zeros((0, 3)), np.zeros((0, 3))))
    write_report(a, seqs, info, gts, results)


def write_report(a, seqs, info, gts, results):
    kept = {s: sum(1 for n in info if seq_of(n) == s) for s in seqs}
    results.sort(key=lambda x: (len(x[0]["merged"]), x[0]["frames"]), reverse=True)
    os.makedirs(a.out, exist_ok=True)
    lines = [f"== {a.name}: {len(seqs)} clips, {sum(kept.values())} frames, {len(results)} models"]
    if not results:
        lines.append("  no model with ground truth")
    else:
        main, pts, col = results[0]
        clean = {n: info[n][1] for n in info}
        n_clean = sum(clean.values())
        reg = set(main["names"])
        lines.append(f"  main model: {len(main['merged'])} of {len(seqs)} players merged (at least {a.min_frames} "
                     f"frames each), {main['frames']} of {sum(kept.values())} frames registered "
                     f"({100 * main['frames'] / max(sum(kept.values()), 1):.0f} %; clean frames "
                     f"{100 * sum(clean[n] for n in reg) / max(n_clean, 1):.0f} %, other frames "
                     f"{100 * sum(1 - clean[n] for n in reg) / max(len(info) - n_clean, 1):.0f} %), "
                     f"ATE {main['ate']:.1f} units = {main['ate'] * UNIT_M:.2f} m, {main['points']} points")
        for s in seqs:
            v = main["players"].get(s)
            if v is None:
                lines.append(f"    {s}: not in the main model ({kept[s]} frames)")
                continue
            lines.append(f"    {s}: {v['frames']} of {kept[s]} frames, {v['t0']:.1f}-{v['t1']:.1f} s, "
                         f"ATE {v['ate']:.1f} units ({v['ate_pct']:.2f} % of {v['path']:.0f}), median {v['ate_median']:.1f}, "
                         f"alone {v['ate_own']:.1f}, rotation {v['rot_median']:.1f} deg")
        for ev, _, _ in results[1:a.list_models]:
            lines.append(f"  other model: {ev['frames']} frames, players " + ", ".join(
                f"{s} {v['frames']}" for s, v in ev["players"].items()) + f", ATE {ev['ate']:.1f}")
        if len(results) > a.list_models:
            lines.append(f"  ... and {len(results) - a.list_models} smaller models")
        with open(f"{a.out}/{a.name}_frames.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["name", "t", "clean", "model", "err_units", "rot_deg"])
            for k, (ev, _, _) in enumerate(results):
                for n, e, r in zip(ev["names"], ev["err"], ev["rot"]):
                    w.writerow([n, info[n][0], info[n][1], k, f"{e:.2f}", f"{r:.2f}"])
        # the main model in game coordinates: every player's path, and the map's points
        s_, R_, t_ = main["sim3"]
        R_, t_ = np.array(R_), np.array(t_)
        g = (s_ * (R_ @ pts.T)).T + t_ if len(pts) else None
        if g is not None:
            with open(f"{a.out}/{a.name}_map.ply", "w") as f:
                f.write(f"ply\nformat ascii 1.0\nelement vertex {len(g)}\nproperty float x\nproperty float y\n"
                        "property float z\nproperty uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n")
                for (x, y, z), (r_, g_, b_) in zip(g, col):
                    f.write(f"{x:.1f} {y:.1f} {z:.1f} {int(r_)} {int(g_)} {int(b_)}\n")
        Cg = (s_ * (R_ @ main["C"].T)).T + t_
        with open(f"{a.out}/{a.name}_paths.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["name", "t", "x", "y", "z"])
            for n, c in zip(main["names"], Cg):
                w.writerow([n, info[n][0], f"{c[0]:.1f}", f"{c[1]:.1f}", f"{c[2]:.1f}"])
        plot_paths(a, main, Cg, gts, seqs, info, pts=g)
    keep = [{k: v for k, v in ev.items() if k not in ("err", "rot", "names", "C")} for ev, _, _ in results]
    with open(f"{a.out}/{a.name}.json", "w") as f:
        json.dump({"name": a.name, "kept": kept, "models": keep}, f)
    print("\n".join(lines))
    with open(f"{a.out}/{a.name}.txt", "w") as f:
        f.write("\n".join(lines) + "\n")


def plot_paths(a, main, Cg, gts, seqs, info, pts=None):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception as e:
        print(f"  (no plot: {e})")
        return
    fig, ax = plt.subplots(figsize=(10, 10))
    if pts is not None and len(pts):
        ax.scatter(pts[:, 0], pts[:, 1], s=0.2, c="0.75", rasterized=True)
    cmap = plt.get_cmap("tab20")
    seq_arr = np.array([seq_of(n) for n in main["names"]])
    xy = [Cg[:, :2]]
    for k, s in enumerate(seqs):
        g = gts[s]
        ts = [info[n][0] for n in info if seq_of(n) == s]
        if ts:
            sel = (g[:, 0] >= min(ts)) & (g[:, 0] <= max(ts))
            ax.plot(g[sel, 1], g[sel, 2], "-", color=cmap(k % 20), lw=1, alpha=0.5)
            xy.append(g[sel, 1:3])
        m = seq_arr == s
        if m.any():
            ax.plot(Cg[m, 0], Cg[m, 1], ".", color=cmap(k % 20), ms=2, label=s)
    # limits from the true paths and the cameras, not the map points: a wrong map shrinks to a point when aligned
    lo, hi = np.percentile(np.concatenate(xy), [0.5, 99.5], axis=0)
    pad = 0.1 * (hi - lo) + 100
    ax.set_xlim(lo[0] - pad[0], hi[0] + pad[0])
    ax.set_ylim(lo[1] - pad[1], hi[1] + pad[1])
    ax.set_aspect("equal")
    ax.set_title(f"{a.name}: true paths (lines) and the main model's cameras (dots), game units", fontsize=9)
    ax.legend(fontsize=6, markerscale=4, loc="best")
    fig.savefig(f"{a.out}/{a.name}_paths.png", dpi=110)
    plt.close(fig)


# ------------------------------------------------------------------------------------------------------------ merge
def sim3_compose(b, a):
    """b after a, for Sim(3) given as (s, R, t) with x -> s R x + t."""
    return b[0] * a[0], b[1] @ a[1], b[0] * b[1] @ a[2] + b[2]


def sim3_inverse(a):
    return 1 / a[0], a[1].T, -(1 / a[0]) * a[1].T @ a[2]


def sim3_apply(a, X):
    return (a[0] * (a[1] @ X.T)).T + a[2]


def project(R, t, X):
    """Pixel coordinates of world points X in a camera with world-to-camera R, t; nan behind the camera."""
    Y = (R @ X.T).T + t
    z = np.where(Y[:, 2] > 1e-6, Y[:, 2], np.nan)
    return np.stack([CAM[0] * Y[:, 0] / z + CAM[2], CAM[1] * Y[:, 1] / z + CAM[3]], 1)


def merge_pieces(models, prefix, seqs, info, min_piece):
    """Every model of every solo map (<models>/<prefix><clip>/<k>/) with at least min_piece frames, as a piece:
    its frames' world-to-camera poses and, per frame, the 3D point and pixel of each observed keypoint. COLMAP may
    register one frame in two models of the same clip, so poses are kept per piece, never per frame."""
    import pycolmap
    pieces = []
    for s in seqs:
        for d in sorted(glob.glob(f"{models}/{prefix}{s}/*/")):
            if not os.path.exists(f"{d}/images.bin"):
                continue
            rec = pycolmap.Reconstruction(d)
            P = {"dir": d, "seq": s, "names": [], "R": {}, "t": {}, "obs": {}}
            for im in rec.images.values():
                if im.name not in info or not im.has_pose:
                    continue
                T = im.cam_from_world()
                obs = {}
                for idx in im.get_observation_point2D_idxs():
                    p2 = im.points2D[idx]
                    obs[int(idx)] = (np.array(rec.points3D[p2.point3D_id].xyz), np.array(p2.xy))
                P["names"].append(im.name)
                P["R"][im.name] = np.array(T.rotation.matrix())
                P["t"][im.name] = np.array(T.translation)
                P["obs"][im.name] = obs
            if len(P["names"]) < min_piece:
                continue
            P["names"].sort(key=lambda n: info[n][0])
            P["C"] = np.array([-P["R"][n].T @ P["t"][n] for n in P["names"]])
            P["time"] = np.array([info[n][0] for n in P["names"]])
            P["pts"] = np.array([p.xyz for p in rec.points3D.values()]).reshape(-1, 3)
            P["col"] = np.array([p.color for p in rec.points3D.values()]).reshape(-1, 3)
            pieces.append(P)
    return pieces


def merge_links(db, pieces, min_inliers):
    """Frame pairs that tie two pieces together, with the 3D-3D correspondences they give: every verified pair
    (switched-off pairs count too) whose two frames are in different pieces, and every frame that is in two pieces
    (its own keypoints tie them exactly). A link is (frame in a, frame in b, Xa, Xb, pixels in a, pixels in b)."""
    import sqlite3
    import pycolmap
    inst = {}
    for p, P in enumerate(pieces):
        for n in P["names"]:
            inst.setdefault(n, []).append(p)
    links = {}

    def add(pa, x, pb, y, pairs):
        if pa > pb:
            pa, x, pb, y, pairs = pb, y, pa, x, [(v, u) for u, v in pairs]
        ox, oy = pieces[pa]["obs"][x], pieces[pb]["obs"][y]
        sel = [(ox[u], oy[v]) for u, v in pairs if u in ox and v in oy]
        if len(sel) < 6:
            return
        links.setdefault((pa, pb), []).append(
            (x, y, np.array([q[0][0] for q in sel]), np.array([q[1][0] for q in sel]),
             np.array([q[0][1] for q in sel]), np.array([q[1][1] for q in sel])))

    for n, ps in inst.items():                     # the same frame in two pieces
        for i in range(len(ps)):
            for j in range(i + 1, len(ps)):
                common = set(pieces[ps[i]]["obs"][n]) & set(pieces[ps[j]]["obs"][n])
                add(ps[i], n, ps[j], n, [(k, k) for k in common])
    con = sqlite3.connect(db)
    name_of = dict(con.execute("SELECT image_id, name FROM images").fetchall())
    for table in ("two_view_geometries", "tvg_off"):
        try:
            got = con.execute(f"SELECT pair_id, rows, data FROM {table} WHERE rows >= ?", (min_inliers,)).fetchall()
        except sqlite3.OperationalError:
            continue
        for pid, rows, data in got:
            i, j = pycolmap.pair_id_to_image_pair(int(pid))
            x, y = name_of[i], name_of[j]
            if x not in inst or y not in inst:
                continue
            m = [(int(u), int(v)) for u, v in np.frombuffer(data, np.uint32).reshape(rows, 2)]
            for px in inst[x]:
                for py in inst[y]:
                    if px != py:
                        add(px, x, py, y, m)
    con.close()
    return links


def merge_fit(L, pieces, rng, iters, px, min_link_points):
    """Sim(3) S with piece b's coordinates = S(piece a's) from the links between two pieces, by RANSAC: a hypothesis
    from 3 correspondences of 2 different links, scored by the reprojection error in both pieces. Returns S, the
    links whose points agree with it (at least min_link_points each) and the inlier count."""
    a_names = [l[0] for l in L]
    b_names = [l[1] for l in L]
    Xa = np.concatenate([l[2] for l in L])
    Xb = np.concatenate([l[3] for l in L])
    ua = np.concatenate([l[4] for l in L])
    ub = np.concatenate([l[5] for l in L])
    lid = np.concatenate([np.full(len(l[2]), k) for k, l in enumerate(L)])
    pa, pb = L[0][6], L[0][7]
    Ra = np.stack([pieces[pa]["R"][a_names[k]] for k in lid])
    ta = np.stack([pieces[pa]["t"][a_names[k]] for k in lid])
    Rb = np.stack([pieces[pb]["R"][b_names[k]] for k in lid])
    tb = np.stack([pieces[pb]["t"][b_names[k]] for k in lid])

    def residual(S, idx=slice(None)):
        """Reprojection error of each correspondence in both pieces (pixels; the larger of the two)."""
        qb = np.einsum("nij,nj->ni", Rb[idx], sim3_apply(S, Xa[idx])) + tb[idx]
        qa = np.einsum("nij,nj->ni", Ra[idx], sim3_apply(sim3_inverse(S), Xb[idx])) + ta[idx]
        err = []
        for q, u in ((qb, ub[idx]), (qa, ua[idx])):
            e = np.full(len(q), np.inf)
            ok = q[:, 2] > 1e-6
            e[ok] = np.linalg.norm(np.stack([CAM[0] * q[ok, 0] / q[ok, 2] + CAM[2],
                                             CAM[1] * q[ok, 1] / q[ok, 2] + CAM[3]], 1) - u[ok], axis=1)
            err.append(e)
        return np.maximum(err[0], err[1])

    sample = rng.choice(len(Xa), min(len(Xa), 3000), replace=False)   # hypotheses are scored on a subset
    best, best_n = None, 0
    for _ in range(iters):
        k = rng.choice(len(Xa), 3, replace=False)
        if len(set(lid[k])) < 2 and len(L) > 1:
            continue
        try:
            S = umeyama(Xa[k], Xb[k])
        except np.linalg.LinAlgError:
            continue
        if not np.isfinite(S[0]) or S[0] <= 0:
            continue
        n = int((residual(S, sample) < px).sum())
        if n > best_n:
            best, best_n = S, n
    if best is None:
        return None
    for _ in range(2):                             # refit on the inliers
        inl = residual(best) < px
        if inl.sum() < 3:
            break
        best = umeyama(Xa[inl], Xb[inl])
    inl = residual(best) < px
    per_link = np.bincount(lid[inl], minlength=len(L))
    support = [k for k in range(len(L)) if per_link[k] >= min_link_points]
    return best, support, int(inl.sum())


def sim3_angle(a, b):
    """Angle in degrees between the rotations of two Sim(3)s."""
    return float(np.degrees(np.arccos(np.clip((np.trace(a[1] @ b[1].T) - 1) / 2, -1, 1))))


def cmd_merge(a):
    """Our merge. Each player's clip is mapped alone first: solo maps are reliable, but a clip often breaks into a few
    pieces. Two pieces are tied by the frame pairs between them (verified matches, or one frame registered in both):
    RANSAC finds the Sim(3) on which most of their 3D-3D correspondences agree, judged by the reprojection error in
    both pieces, and a pair supports it when at least --min_link_points of its points do. CS2 reuses buildings and
    textures, so a look-alike place gives a few pairs that agree on a wrong join, usually turned by 90 or 180 degrees
    about the vertical. A join between two groups of pieces is therefore made only when two different piece pairs
    agree on it (a loop of two witnesses), or when one piece pair alone is strong: at least --strong_links supporting
    pairs from --strong_moments different moments. The best-supported join is made first, then the next one is
    looked for. Each final group is one map, scored like eval. With ground truth, <name>_edges.csv lists every
    candidate join with its true error (for the report only; the merge never looks at it)."""
    seqs = parse_seqs(a.seqs, a.frames)
    info = {n: (t, c) for n, t, c in read_frames(a.frames, set(seqs))}
    gts = {s: load_gt(a.gt, a.match, s) for s in seqs}
    subs = merge_pieces(a.models, a.prefix, seqs, info, a.min_piece)
    print(f"{len(subs)} pieces with at least {a.min_piece} frames from {len(seqs)} clips "
          f"({len({n for x in subs for n in x['names']})} of {len(info)} frames)")
    links = merge_links(a.db, subs, a.min_inliers)

    rng = np.random.default_rng(0)
    edges = []
    for (pa, pb), L in sorted(links.items()):
        if len(L) < a.min_links:
            continue
        got = merge_fit([l + (pa, pb) for l in L], subs, rng, a.iters, a.px, a.min_link_points)
        if got is None:
            continue
        S, support, points = got
        moments = {(round(info[L[k][0]][0] / 2), round(info[L[k][1]][0] / 2)) for k in support}
        e = {"a": pa, "b": pb, "S": S, "links": len(L), "support": len(support), "moments": len(moments),
             "points": points, "joined": ""}
        e["usable"] = e["support"] >= a.min_links and e["moments"] >= a.min_moments
        e["strong"] = e["support"] >= a.strong_links and e["moments"] >= a.strong_moments
        edges.append(e)

    def label(p):
        x = subs[p]
        return f"{x['seq']} {x['time'].min():.0f}-{x['time'].max():.0f} s ({len(x['names'])} frames)"

    root = list(range(len(subs)))
    to_root = [(1.0, np.eye(3), np.zeros(3)) for _ in subs]   # piece coordinates -> its group's coordinates

    def find(p):
        while root[p] != p:
            p = root[p]
        return p

    def group_cams(g):
        return np.concatenate([sim3_apply(to_root[p], subs[p]["C"]) for p in range(len(subs)) if find(p) == g])

    def moves(e, g_from):
        """The Sim(3) from group g_from's coordinates to the other group's that edge e implies."""
        if find(e["b"]) == g_from:     # piece b's coordinates = S(piece a's)
            return sim3_compose(to_root[e["a"]], sim3_compose(sim3_inverse(e["S"]), sim3_inverse(to_root[e["b"]])))
        return sim3_compose(to_root[e["b"]], sim3_compose(e["S"], sim3_inverse(to_root[e["a"]])))

    def agree(M1, M2, cams):
        d1, d2 = sim3_apply(M1, cams), sim3_apply(M2, cams)
        spread = np.linalg.norm(d1 - d1.mean(0), axis=1).mean() + 1e-9
        return sim3_angle(M1, M2) < a.agree_deg and np.linalg.norm(d1 - d2, axis=1).mean() < a.agree_frac * spread

    log, step = [], 0
    while True:
        by_pair = {}
        for e in edges:
            if not e["usable"]:
                continue
            ga, gb = find(e["a"]), find(e["b"])
            if ga != gb:
                by_pair.setdefault((min(ga, gb), max(ga, gb)), []).append(e)
        best = None
        for (g_to, g_from), es in by_pair.items():
            cams = group_cams(g_from)
            Ms = [moves(e, g_from) for e in es]
            for i, e in enumerate(es):
                wit = [es[j] for j in range(len(es)) if j == i or agree(Ms[i], Ms[j], cams)]
                score = sum(w["support"] for w in wit)
                ok = len(wit) >= 2 or e["strong"]
                cand = (ok, score, g_to, g_from, e, Ms[i], wit)
                if best is None or (ok, score) > (best[0], best[1]):
                    best = cand
        if best is None or not best[0]:
            break
        _, score, g_to, g_from, e, M, wit = best
        step += 1
        for p in range(len(subs)):
            if find(p) == g_from:
                to_root[p] = sim3_compose(M, to_root[p])
        root[g_from] = g_to
        for w in wit:
            w["joined"] = f"join {step}" if w is e else f"witness {step}"
        how = "strong alone" if len(wit) == 1 else f"{len(wit)} piece pairs agree"
        log.append(f"  join {step} ({how}): " + "; ".join(
            f"{label(w['a'])} + {label(w['b'])}: {w['support']} of {w['links']} frame pairs, {w['moments']} moments"
            for w in wit))
    left = sorted((e for e in edges if e["usable"] and find(e["a"]) != find(e["b"])), key=lambda e: -e["support"])
    for e in left[:a.list_rejected]:
        log.append(f"  not joined {label(e['a'])} + {label(e['b'])}: {e['support']} of {e['links']} frame pairs, "
                   f"{e['moments']} moments, no second piece pair agrees")

    results, saved = [], []
    for r in sorted({find(p) for p in range(len(subs))}):
        members = sorted((p for p in range(len(subs)) if find(p) == r), key=lambda p: -len(subs[p]["names"]))
        names, seen, C, Rl, pts, col = [], set(), [], [], [], []
        for p in members:
            S = to_root[p]
            for n in subs[p]["names"]:
                if n in seen:                      # a frame in two pieces counts once
                    continue
                seen.add(n)
                names.append(n)
                C.append(sim3_apply(S, (-subs[p]["R"][n].T @ subs[p]["t"][n])[None])[0])
                Rl.append(S[1] @ subs[p]["R"][n].T)
            pts.append(sim3_apply(S, subs[p]["pts"]) if len(subs[p]["pts"]) else subs[p]["pts"])
            col.append(subs[p]["col"])
        if len(names) < 3:
            continue
        saved.append((names, C, Rl))
        ev = evaluate_model(names, np.array(C), np.array(Rl), info, gts, a.min_frames)
        if ev:
            ev["dir"] = f"group of {len(members)} pieces"
            ev["points"] = int(sum(len(x) for x in pts))
            results.append((ev, np.concatenate(pts), np.concatenate(col)))
    if a.save_poses:
        # every map the merge made, in its own coordinates, for refine: world-to-camera rotation and translation
        with open(a.save_poses, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["group", "name"] + [f"r{i}{j}" for i in range(3) for j in range(3)] + ["tx", "ty", "tz"])
            for g, (names, C, Rl) in enumerate(saved):
                for n, c, rl in zip(names, C, Rl):
                    Rcw = np.asarray(rl).T
                    w.writerow([g, n] + [f"{v:.9f}" for v in Rcw.ravel()] + [f"{v:.6f}" for v in -Rcw @ c])
    print("\n".join(log))
    write_report(a, seqs, info, gts, results)
    with open(f"{a.out}/{a.name}_joins.txt", "w") as f:
        f.write("\n".join(log) + "\n")

    # for the report: the true error of every candidate join (each piece aligned to the ground truth on its own)
    G, fit = [], []
    for x in subs:
        P, _, ok = gt_at(gts[x["seq"]], x["time"])
        G.append(umeyama(x["C"][ok], P[ok]) if ok.sum() >= 3 else None)
        fit.append(float(np.sqrt(np.mean(np.sum((sim3_apply(G[-1], x["C"][ok]) - P[ok]) ** 2, 1))))
                   if G[-1] is not None else float("nan"))
    count = {"usable": [0, 0], "joined": [0, 0], "witness": [0, 0]}
    with open(f"{a.out}/{a.name}_edges.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["piece_a", "piece_b", "same_player", "frame_pairs", "support", "moments", "points", "strong",
                    "decision", "true_rot_err_deg", "true_pos_err_rel", "piece_a_own_ate", "piece_b_own_ate"])
        for e in sorted(edges, key=lambda e: -e["support"]):
            rot = pos = float("nan")
            if G[e["a"]] is not None and G[e["b"]] is not None:
                St = sim3_compose(sim3_inverse(G[e["b"]]), G[e["a"]])
                rot = sim3_angle(e["S"], St)
                ca, cb = subs[e["a"]]["C"], subs[e["b"]]["C"]
                spread = np.linalg.norm(cb - cb.mean(0), axis=1).mean() + 1e-9
                pos = float(np.linalg.norm(sim3_apply(e["S"], ca) - sim3_apply(St, ca), axis=1).mean() / spread)
                wrong = int(rot > 10 or pos > 0.5)
                if e["usable"]:
                    count["usable"][wrong] += 1
                for k in ("joined", "witness"):
                    if e["joined"].startswith(k[:4]):
                        count[k][wrong] += 1
            w.writerow([label(e["a"]), label(e["b"]), int(subs[e["a"]]["seq"] == subs[e["b"]]["seq"]), e["links"],
                        e["support"], e["moments"], e["points"], int(e["strong"]),
                        e["joined"] or ("not joined" if e["usable"] else "too weak"), f"{rot:.1f}", f"{pos:.2f}",
                        f"{fit[e['a']]:.1f}", f"{fit[e['b']]:.1f}"])
    txt = (f"  check against the ground truth (not used by the merge; wrong = turned > 10 deg or shifted > 0.5 of "
           f"the piece's size, each piece aligned alone, so a piece that is itself wrong, see piece_*_own_ate in "
           f"{a.name}_edges.csv, blurs this): of {sum(count['usable'])} usable piece pairs {count['usable'][1]} are wrong; "
           f"joins made {sum(count['joined'])}, wrong {count['joined'][1]}; witnesses {sum(count['witness'])}, "
           f"wrong {count['witness'][1]}")
    print(txt)
    with open(f"{a.out}/{a.name}_joins.txt", "a") as f:
        f.write(txt + "\n")


def cmd_refine(a):
    """Ours, refined. The merge moves each piece as one rigid block, so a piece that bends a little stays bent, and
    the players are tied only where two pieces were joined. Here each merged map of several players (merge
    --save_poses) is refined as a whole: every verified match in the database is triangulated with the merged poses,
    then bundle adjustment moves all frames and points of all players together, the camera fixed, with a robust loss,
    and drops points with large errors (COLMAP's iterative global refinement). A match between two look-alike places
    does not fit the merged poses, so it is not triangulated. Each player's views shared with the others can then
    straighten that player's own path. The ground truth is used only to score the result."""
    import pycolmap
    seqs = parse_seqs(a.seqs, a.frames)
    info = {n: (t, c) for n, t, c in read_frames(a.frames, set(seqs))}
    gts = {s: load_gt(a.gt, a.match, s) for s in seqs}
    groups = {}
    for row in csv.DictReader(open(a.poses)):
        if row["name"] in info:
            groups.setdefault(int(row["group"]), []).append(row)
    db = pycolmap.Database.open(a.db)
    results = []
    for g, rows in sorted(groups.items()):
        players = {seq_of(r["name"]) for r in rows}
        if len(players) < a.min_players:
            continue
        t0 = time.time()
        o = pycolmap.DatabaseCacheOptions()
        o.min_num_matches = a.min_matches
        o.image_names = {r["name"] for r in rows}
        cache = pycolmap.DatabaseCache.create(db, o)
        rec = pycolmap.Reconstruction()
        rec.load(cache)
        missing = 0
        for r in rows:
            im = rec.find_image_with_name(r["name"])
            if im is None:              # no verified pair left for this frame (e.g. filter --loop_min switched off
                missing += 1            # its only pairs), so the cache did not load it: it cannot be refined
                continue
            Rcw = np.array([float(r[f"r{i}{j}"]) for i in range(3) for j in range(3)]).reshape(3, 3)
            U, _, Vt = np.linalg.svd(Rcw)                  # re-orthonormalise after the text round trip
            frame = rec.frame(im.frame_id)
            frame.rig_from_world = pycolmap.Rigid3d(pycolmap.Rotation3d(U @ Vt),
                                                    np.array([float(r[k]) for k in ("tx", "ty", "tz")]))
            rec.register_frame(im.frame_id)
        if missing:
            print(f"group {g}: {missing} of {len(rows)} frames have no verified pair left in the database, not refined")
        mapper = pycolmap.IncrementalMapper(cache)
        mapper.begin_reconstruction(rec)
        tri = pycolmap.IncrementalTriangulatorOptions()
        for image_id in list(rec.reg_image_ids()):
            mapper.triangulate_image(tri, image_id)
        n_before = rec.num_points3D()
        mo = pycolmap.IncrementalMapperOptions()
        ba = pycolmap.BundleAdjustmentOptions()
        ba.refine_focal_length = False
        ba.refine_principal_point = False
        ba.refine_extra_params = False
        ba.ceres.loss_function_type = pycolmap.LossFunctionType.CAUCHY
        ba.ceres.loss_function_scale = a.loss_px
        ba.ceres.solver_options.max_num_iterations = a.ba_iters
        mapper.iterative_global_refinement(a.refinements, 0.0005, mo, ba, tri, normalize_reconstruction=False)
        mapper.end_reconstruction(False)
        names, C, R = model_poses(rec, info)
        print(f"group {g}: {len(rows)} frames of {len(players)} players, {n_before} points triangulated, "
              f"{rec.num_points3D()} after refinement, {len(names)} frames kept, {(time.time() - t0) / 60:.1f} min")
        if len(names) < 3:
            continue
        ev = evaluate_model(names, C, R, info, gts, a.min_frames)
        if ev:
            ev["dir"] = f"merged group {g}, refined"
            ev["points"] = rec.num_points3D()
            pts = np.array([p.xyz for p in rec.points3D.values()]).reshape(-1, 3)
            col = np.array([p.color for p in rec.points3D.values()]).reshape(-1, 3)
            results.append((ev, pts, col))
    db.close()
    write_report(a, seqs, info, gts, results)


# ----------------------------------------------------------------------------------------------------------- concat
def cmd_concat(a):
    """Several clips played one after the other, for a SLAM system: <out>/frames/ (links), rgb.txt in the format of
    ORB-SLAM3's mono_tum (frame i at i / fps s) and index.csv (that time, the frame's name, its clip time)."""
    seqs = parse_seqs(a.seqs, a.frames)
    shutil.rmtree(a.out, ignore_errors=True)
    os.makedirs(f"{a.out}/frames")
    k = 0
    with open(f"{a.out}/rgb.txt", "w") as f, open(f"{a.out}/index.csv", "w") as g:
        f.write(f"# rgb\n# {os.path.basename(a.out)}\n# timestamp filename\n")
        for s in seqs:
            for n, t, _ in read_frames(a.frames, {s}):
                link = f"frames/{k + 1:06d}.jpg"
                os.symlink(os.path.abspath(os.path.join(a.frames, n)), f"{a.out}/{link}")
                f.write(f"{k / a.fps:.6f} {link}\n")
                g.write(f"{k / a.fps:.6f},{n},{t:.3f}\n")
                k += 1
    print(f"{a.out}: {len(seqs)} clips, {k} frames one after the other ({k / a.fps:.0f} s at {a.fps:g} fps)")


# ----------------------------------------------------------------------------------------------------- matchability
def cmd_matchability(a):
    import sqlite3
    import pycolmap
    fr = read_frames(a.frames)
    info = {n: t for n, t, _ in fr}
    seqs = sorted({seq_of(n) for n in info})
    gts = {s: load_gt(a.gt, a.match, s) for s in seqs}
    con = sqlite3.connect(a.db)
    name_of = dict(con.execute("SELECT image_id, name FROM images").fetchall())
    verified = {}
    for table in ("two_view_geometries", "tvg_off"):   # tvg_off: pairs switched off by filter, counted here as well
        try:
            got = con.execute(f"SELECT pair_id, rows, config FROM {table}").fetchall()
        except sqlite3.OperationalError:
            continue
        for pid, n, cfg in got:
            i, j = pycolmap.pair_id_to_image_pair(int(pid))
            verified[frozenset((name_of[i], name_of[j]))] = (int(n), int(cfg))
    con.close()
    pose = {}
    for s in seqs:
        ns = [n for n in info if seq_of(n) == s]
        P, R, _ = gt_at(gts[s], np.array([info[n] for n in ns]))
        for n, p, r in zip(ns, P, R):
            pose[n] = (p, r[:, 2])
    rows = []
    for line in open(a.pairs):
        x, y = line.split()
        if seq_of(x) == seq_of(y) or x not in pose or y not in pose:
            continue
        d = float(np.linalg.norm(pose[x][0] - pose[y][0]))
        ang = float(np.degrees(np.arccos(np.clip(pose[x][1] @ pose[y][1], -1, 1))))
        n, cfg = verified.get(frozenset((x, y)), (0, 0))
        rows.append((x, y, int(x.split("_")[0] == y.split("_")[0]), d, ang, n, cfg))
    with open(f"{a.out}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["name0", "name1", "same_round", "dist_units", "angle_deg", "inliers", "config"])
        w.writerows([(x, y, sr, f"{d:.0f}", f"{g:.1f}", n, c) for x, y, sr, d, g, n, c in rows])
    D = np.array([r[3] for r in rows]).reshape(-1)
    A = np.array([r[4] for r in rows]).reshape(-1)
    N = np.array([r[5] for r in rows]).reshape(-1)
    dbins, abins = [0, 150, 300, 600, 1000, 1e9], [0, 30, 60, 90, 181]
    out = [f"== {a.name}: {len(rows)} pairs of frames from two different players; share with at least "
           f"{a.min_inliers} verified matches, by distance between the cameras (rows, game units) and angle between "
           f"their viewing directions (columns)",
           "               " + "".join(f"{abins[k]:>3}-{abins[k + 1]:<3} deg     " for k in range(len(abins) - 1))]
    for i in range(len(dbins) - 1):
        cells = []
        for k in range(len(abins) - 1):
            sel = (D >= dbins[i]) & (D < dbins[i + 1]) & (A >= abins[k]) & (A < abins[k + 1])
            cells.append(f"{100 * (N[sel] >= a.min_inliers).mean():5.1f} % of {sel.sum():<6}" if sel.sum() else " " * 16)
        label = f"{dbins[i]:.0f}-{dbins[i + 1]:.0f}" if dbins[i + 1] < 1e8 else f">{dbins[i]:.0f}"
        out.append(f"  {label:>11}  " + "".join(cells))
    print("\n".join(out))
    with open(f"{a.out}.txt", "w") as f:
        f.write("\n".join(out) + "\n")


# ------------------------------------------------------------------------------------------------------------ table
def cmd_table(a):
    """The main table: one row per clip, from the easiest (largest share of clean frames) to the hardest; per column one
    run's ATE (% of the path it covers) and the share of the clip's frames it placed. A column is label=eval name,
    where {clip} and {round} stand for the row's clip and round (joint=inc_aliked_{round}, solo=solo_aliked_{clip});
    with :own after the name, a player of a joint map is scored with its own Sim(3) instead of the map's; with :merged,
    the clip is scored in the map of at least two players that holds most of its frames (a round has two teams, so a
    merge may give one map per team), and a clip in no such map counts as not merged."""
    clips = sorted(os.path.basename(os.path.dirname(f)) for f in glob.glob(f"{a.frames}/*/frames.csv"))
    cols = []
    for c in a.columns:
        label, spec = c.split("=", 1)
        name, _, mode = spec.partition(":")
        cols.append((label, name, mode))
    cache = {}

    def cell(name, clip, mode):
        path = f"{a.evals}/{name}.json"
        if path not in cache:
            cache[path] = json.load(open(path)) if os.path.exists(path) else None
        d = cache[path]
        if d is None:
            return None, "not run"
        if mode == "merged":
            got = [m["players"][clip] for m in d["models"] if len(m["merged"]) >= 2 and clip in m["merged"]]
            v = max(got, key=lambda x: x["frames"]) if got else None
            if v is None:
                return None, "not merged"
        else:
            v = d["models"][0]["players"].get(clip) if d["models"] else None
        if v is None or v["frames"] < a.min_frames:
            return None, "not in map"
        ate = v["ate_own"] if mode == "own" else v["ate"]
        pct = 100 * ate / v["path"] if v["path"] > 1 else float("nan")
        reg = 100 * v["frames"] / max(d["kept"].get(clip, 0), 1)
        return (pct, reg), f"{pct:6.2f} % {reg:4.0f} %"

    def level(share):
        return "easy" if share >= 60 else "medium" if share >= 30 else "hard"

    rows = []
    for c in clips:
        fr = read_frames(a.frames, {c})
        share = 100 * sum(x[2] for x in fr) / max(len(fr), 1)
        rows.append((c, share, len(fr), [cell(name.format(clip=c, round=c.split("_")[0]), c, mode)
                                         for _, name, mode in cols]))
    rows.sort(key=lambda r: -r[1])
    out = [f"== Main table: ATE as % of the path each run covers, then the share of the clip's frames it placed",
           f"   (clean = share of the clip's frames with no flash, smoke, fire or hit; easy >= 60 %, hard < 30 %)",
           f"{'clip':<22}{'clean':>6}{'frames':>7}  " + "".join(f"{lab[:18]:>18}" for lab, _, _ in cols)]
    for c, share, n, cells in rows:
        out.append(f"{c:<22}{share:5.0f}%{n:>7}  " + "".join(f"{txt:>18}" for _, txt in cells))
    out.append("Median ATE (% of path) and mean share placed, over the clips each run placed:")
    for lev in ("easy", "medium", "hard", "all"):
        sel = [r for r in rows if lev == "all" or level(r[1]) == lev]
        if not sel:
            continue
        txt = []
        for k in range(len(cols)):
            got = [r[3][k][0] for r in sel if r[3][k][0] is not None]
            txt.append(f"{np.median([g[0] for g in got]):6.2f} % {np.mean([g[1] for g in got]):4.0f} %" if got
                       else "-")
        out.append(f"  {lev + f' ({len(sel)} clips)':<33}" + "".join(f"{t:>18}" for t in txt))
    out.append("  (a clip a run did not place counts in neither number; compare how many each run placed:)")
    for k, (lab, _, _) in enumerate(cols):
        out.append(f"    {lab}: placed {sum(1 for r in rows if r[3][k][0] is not None)} of {len(rows)} clips")
    print("\n".join(out))
    if a.out:
        with open(f"{a.out}.txt", "w") as f:
            f.write("\n".join(out) + "\n")
        with open(f"{a.out}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["clip", "clean_pct", "frames", "level"] + [x for lab, _, _ in cols
                                                                  for x in (f"{lab}_ate_pct", f"{lab}_placed_pct")])
            for c, share, n, cells in rows:
                w.writerow([c, f"{share:.1f}", n, level(share)] + [x for v, _ in cells for x in (
                    (f"{v[0]:.3f}", f"{v[1]:.1f}") if v else ("", ""))])
        # the same table for the LaTeX report (booktabs): "--" = the run left this clip out of its map, "n.r." = not run
        tex = ["\\begin{tabular}{llrr" + "rr" * len(cols) + "}", "\\toprule",
               "Clip & Level & Clean (\\%) & Frames & " + " & ".join(
                   f"\\multicolumn{{2}}{{c}}{{{lab.replace('_', ' ')}}}" for lab, _, _ in cols) + " \\\\",
               " & & & & " + " & ".join("ATE (\\%) & Placed (\\%)" for _ in cols) + " \\\\", "\\midrule"]
        for c, share, n, cells in rows:
            vals = []
            for v, txt in cells:
                vals += [f"{v[0]:.2f}", f"{v[1]:.0f}"] if v else (["n.r.", ""] if txt == "not run" else ["--", ""])
            tex.append(f"{c.replace('_', ' ')} & {level(share)} & {share:.0f} & {n} & " + " & ".join(vals) + " \\\\")
        tex += ["\\bottomrule", "\\end{tabular}"]
        with open(f"{a.out}.tex", "w") as f:
            f.write("\n".join(tex) + "\n")


# ---------------------------------------------------------------------------------------------------------- summary
def cmd_summary(a):
    rows = []
    for f in sorted(a.evals):
        d = json.load(open(f))
        kept = d["kept"]
        if not d["models"]:
            rows.append(f"{d['name']:<34} no model")
            continue
        m = d["models"][0]
        frames_all = sum(kept.values())
        ates = [v["ate_pct"] for v in m["players"].values() if v["frames"] >= 10 and v["ate_pct"] == v["ate_pct"]]
        rows.append(f"{d['name']:<34} {len(m['merged']):>2} of {len(kept):<2} players  "
                    f"{100 * m['frames'] / max(frames_all, 1):5.1f} % frames  ATE {m['ate']:7.1f} units "
                    f"({m['ate'] * UNIT_M:5.2f} m)  median player ATE {np.median(ates) if ates else float('nan'):6.2f} % "
                    f"of path  models {len(d['models'])}")
    print("\n".join(rows))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("frames")
    p.add_argument("clips"), p.add_argument("gt"), p.add_argument("out"), p.add_argument("seqs")
    p.add_argument("--match", default="m01")
    p.add_argument("--fps", type=float, default=4)
    p.add_argument("--quality", type=int, default=3)
    p.add_argument("--scope_margin", type=float, default=0.3)
    p.add_argument("--death_margin", type=float, default=0.1)
    p.add_argument("--start", type=float, default=0)
    p.add_argument("--end", type=float, default=1e9)
    p.add_argument("--force", action="store_true")
    p = sub.add_parser("team_clips")
    p.add_argument("clips"), p.add_argument("gt"), p.add_argument("out"), p.add_argument("seqs")
    p.add_argument("--match", default="m01")
    p.add_argument("--fps", type=float, default=60, help="the recordings' frame rate")
    p.add_argument("--crf", type=int, default=18)
    p.add_argument("--preset", default="fast")
    p.add_argument("--width", type=int, default=0, help="scale to this width; 0 keeps 1920x1080")
    p.add_argument("--death_margin", type=float, default=0.1)
    p.add_argument("--scope_margin", type=float, default=0.3)
    p.add_argument("--limit_s", type=float, default=0, help="for tests: at most this many seconds per clip")
    p.add_argument("--force", action="store_true")
    p = sub.add_parser("retrieval")
    p.add_argument("frames"), p.add_argument("out")
    p.add_argument("--model", default="dinov2_vitb14")
    p.add_argument("--batch", type=int, default=16)
    p = sub.add_parser("pairs")
    p.add_argument("frames"), p.add_argument("out")
    p.add_argument("--retrieval")
    p.add_argument("--window", type=int, default=5)
    p.add_argument("--quad", type=int, default=5)
    p.add_argument("--topk", type=int, default=10)
    p.add_argument("--topk_round", type=int, default=5)
    p.add_argument("--loop_k", type=int, default=3)
    p.add_argument("--loop_gap", type=float, default=5.0)
    p = sub.add_parser("sift")
    p.add_argument("frames"), p.add_argument("db"), p.add_argument("pairs")
    p.add_argument("--max_features", type=int, default=4096)
    p.add_argument("--threads", type=int, default=-1)
    p = sub.add_parser("learned")
    p.add_argument("frames"), p.add_argument("db"), p.add_argument("pairs"), p.add_argument("cache")
    p.add_argument("--feature", choices=["aliked", "superpoint"], default="aliked")
    p.add_argument("--max_kp", type=int, default=2048)
    p.add_argument("--gpu_cache", type=int, default=1500)
    p.add_argument("--keep_cache", action="store_true")
    p = sub.add_parser("filter")
    p.add_argument("db")
    p.add_argument("--near_s", type=float, default=2.1)
    p.add_argument("--loop_min", type=int, default=80)
    p.add_argument("--cross_min", type=int, default=30)
    p.add_argument("--no_planar", action="store_true")
    p.add_argument("--planar_min", type=int, default=150)
    p.add_argument("--restore", action="store_true")
    p = sub.add_parser("map")
    p.add_argument("frames"), p.add_argument("db"), p.add_argument("out"), p.add_argument("seqs")
    p.add_argument("--mapper", choices=["global", "incremental"], default="global")
    p.add_argument("--threads", type=int, default=-1)
    p.add_argument("--max_minutes", type=float, default=0)
    p = sub.add_parser("eval")
    p.add_argument("frames"), p.add_argument("gt"), p.add_argument("model"), p.add_argument("out"), p.add_argument("name")
    p.add_argument("seqs")
    p.add_argument("--match", default="m01")
    p.add_argument("--min_frames", type=int, default=10)
    p.add_argument("--list_models", type=int, default=6)
    p = sub.add_parser("eval_traj")
    p.add_argument("frames"), p.add_argument("gt"), p.add_argument("seq_dir"), p.add_argument("traj")
    p.add_argument("out"), p.add_argument("name"), p.add_argument("seqs")
    p.add_argument("--match", default="m01")
    p.add_argument("--min_frames", type=int, default=10)
    p.add_argument("--list_models", type=int, default=6)
    p.add_argument("--divisor", type=float, default=1.0, help="15 for DPVO, whose times are frame numbers at 15 fps")
    p = sub.add_parser("merge")
    p.add_argument("frames"), p.add_argument("gt"), p.add_argument("db"), p.add_argument("models")
    p.add_argument("out"), p.add_argument("name"), p.add_argument("seqs")
    p.add_argument("--prefix", default="solo_aliked_", help="the solo maps are <models>/<prefix><clip>/<k>/")
    p.add_argument("--match", default="m01")
    p.add_argument("--min_piece", type=int, default=10)
    p.add_argument("--min_inliers", type=int, default=30)
    p.add_argument("--min_link_points", type=int, default=6)
    p.add_argument("--min_links", type=int, default=3, help="supporting frame pairs for a piece pair to count")
    p.add_argument("--min_moments", type=int, default=2)
    p.add_argument("--strong_links", type=int, default=20, help="supporting frame pairs to join without a witness")
    p.add_argument("--strong_moments", type=int, default=4)
    p.add_argument("--agree_deg", type=float, default=5.0, help="two joins agree within this rotation")
    p.add_argument("--agree_frac", type=float, default=0.15, help="... and camera shift (share of the group's size)")
    p.add_argument("--px", type=float, default=10.0)
    p.add_argument("--iters", type=int, default=2000)
    p.add_argument("--min_frames", type=int, default=10)
    p.add_argument("--list_models", type=int, default=6)
    p.add_argument("--list_rejected", type=int, default=8)
    p.add_argument("--save_poses", help="CSV of every merged map's poses, for refine")
    p = sub.add_parser("refine")
    p.add_argument("frames"), p.add_argument("gt"), p.add_argument("db"), p.add_argument("poses")
    p.add_argument("out"), p.add_argument("name"), p.add_argument("seqs")
    p.add_argument("--match", default="m01")
    p.add_argument("--min_players", type=int, default=2, help="refine only maps of at least this many players")
    p.add_argument("--min_matches", type=int, default=15)
    p.add_argument("--refinements", type=int, default=3)
    p.add_argument("--ba_iters", type=int, default=50)
    p.add_argument("--loss_px", type=float, default=2.0, help="scale of the robust (Cauchy) loss, in pixels")
    p.add_argument("--min_frames", type=int, default=10)
    p.add_argument("--list_models", type=int, default=6)
    p = sub.add_parser("concat")
    p.add_argument("frames"), p.add_argument("out"), p.add_argument("seqs")
    p.add_argument("--fps", type=float, default=15)
    p = sub.add_parser("matchability")
    p.add_argument("frames"), p.add_argument("gt"), p.add_argument("db"), p.add_argument("pairs"), p.add_argument("out")
    p.add_argument("name")
    p.add_argument("--match", default="m01")
    p.add_argument("--min_inliers", type=int, default=15)
    p = sub.add_parser("table")
    p.add_argument("frames"), p.add_argument("evals"), p.add_argument("columns", nargs="+")
    p.add_argument("--out")
    p.add_argument("--min_frames", type=int, default=10)
    p = sub.add_parser("summary")
    p.add_argument("evals", nargs="+")
    a = ap.parse_args()
    globals()["cmd_" + a.cmd](a)


if __name__ == "__main__":
    main()
