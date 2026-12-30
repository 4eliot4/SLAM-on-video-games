# mpov.py: offline mapping of several players' views of one CS2 round into one map (nights 3 and 4, final run). One subcommand per step:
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
#   merge         ours: the players' solo maps joined where two piece pairs agree on the join (look-alike places don't);
#                 --no_jump also refuses every join that makes a player jump, --settle then adjusts all joins together,
#                 and --vote takes out a join that most others speak against (docs/results_joins.md)
#   refine        ours, then one bundle adjustment of each merged map, all players together (night 4)
#   posed         another method's camera poses (LoopMap's, loopmap_windows.py) as solo maps, for merge
#   eval_poses    another method's poses of a whole map (LoopMap on all players at once), scored like merge
#   concat        clips one after the other as one sequence for a SLAM system; eval_traj scores its trajectory
#   matchability  for frame pairs from two different players: verified matches against the true change of viewpoint
#   table         the main table: one row per clip, from the easiest to the hardest, one column per run
#   summary       one line per eval output
# Frame names carry the clip time: r03_T_devil110/t045250.jpg is DEVIL 110 at 45.250 s of clip m01_r03.
# Ground truth comes from gt_round.py: <gt>/<match>_<round>_<label>_gt.tum, _flags.csv and <match>_<round>_players.txt.
import argparse
import collections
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


def patiently(f, *args):
    """COLMAP needs a short write lock whenever it opens a database, and gives up at once while another program has it.
    Steps that start together on one database therefore try again, for up to two minutes."""
    for k in range(120):
        try:
            return f(*args)
        except RuntimeError as e:
            if "database" not in str(e) or k == 119:
                raise
            time.sleep(0.5 + np.random.default_rng().random())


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
    return torch.hub.load("facebookresearch/dinov2", name, trust_repo=True, skip_validation=True)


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
    db = patiently(pycolmap.Database.open, a.db)
    print(f"SIFT: {db.num_images()} frames, {db.num_keypoints()} keypoints, {db.num_matched_image_pairs()} pairs matched, "
          f"{db.num_verified_image_pairs()} verified; features {t1 - t0:.0f} s, matching {time.time() - t1:.0f} s")
    db.close()
    if a.drop_descriptors:
        import sqlite3
        con = sqlite3.connect(a.db)
        con.execute("DELETE FROM descriptors")
        con.commit()
        con.execute("VACUUM")
        con.close()
    forget_filter(a.db)


# ------------------------------------------------------------------------------- features: ALIKED/SuperPoint + LightGlue
def cmd_learned(a):
    import pycolmap
    import torch
    from lightglue import ALIKED, LightGlue, SuperPoint
    from lightglue.utils import load_image
    names = [n for n, _, _ in read_frames(a.frames)]
    db = patiently(pycolmap.Database.open, a.db)       # creates the database if it is not there; import_images needs one
    have = {im.name for im in db.read_all_images()}
    db.close()
    if any(n not in have for n in names):
        pycolmap.import_images(a.db, a.frames, camera_mode=pycolmap.CameraMode.SINGLE, image_names=names,
                               options=reader_options())
    db = patiently(pycolmap.Database.open, a.db)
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
    db = patiently(pycolmap.Database.open, a.db)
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
        recs = patiently(pycolmap.global_mapping, a.db, a.frames, a.out, o)
    else:
        o = pycolmap.IncrementalPipelineOptions()
        o.image_names = names
        o.num_threads = a.threads
        o.ba_refine_focal_length = False
        o.ba_refine_principal_point = False
        o.ba_refine_extra_params = False
        if a.max_minutes > 0:
            o.max_runtime_seconds = int(a.max_minutes * 60)
        recs = patiently(pycolmap.incremental_mapping, a.db, a.frames, a.out, o)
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
            if os.path.exists(f"{d}/extra.csv"):       # posed: frames with a given pose but no verified match
                for row in csv.DictReader(open(f"{d}/extra.csv")):
                    if row["name"] in info and row["name"] not in P["R"]:
                        P["names"].append(row["name"])
                        P["R"][row["name"]], P["t"][row["name"]] = row_pose(row)
                        P["obs"][row["name"]] = {}
            if len(P["names"]) < min_piece:
                continue
            P["names"].sort(key=lambda n: info[n][0])
            P["C"] = np.array([-P["R"][n].T @ P["t"][n] for n in P["names"]])
            P["time"] = np.array([info[n][0] for n in P["names"]])
            P["pts"] = np.array([p.xyz for p in rec.points3D.values()]).reshape(-1, 3)
            P["col"] = np.array([p.color for p in rec.points3D.values()]).reshape(-1, 3)
            pieces.append(P)
    return pieces


def cut_pieces(pieces, limit, min_piece):
    """Splits a piece wherever its player would have to move more than `limit` times as fast as usual (the piece's
    90th-percentile speed) from one frame to the next: there the solo map is broken, and usually both sides are right
    on their own. This is the rule of the team's cut-and-rejoin experiment; it uses no ground truth."""
    out = []
    for P in pieces:
        dt = np.diff(P["time"])
        v = np.linalg.norm(np.diff(P["C"], axis=0), axis=1) / dt
        top = np.percentile(v[dt <= 1.05 * np.median(dt)], 90)
        ends = [0] + [int(i) + 1 for i in np.where(v > limit * top)[0]] + [len(P["names"])]
        if len(ends) == 2:
            out.append(P)
            continue
        for i, j in zip(ends[:-1], ends[1:]):
            if j - i < min_piece:
                continue
            Q = dict(P, names=P["names"][i:j], C=P["C"][i:j], time=P["time"][i:j])
            for k in ("R", "t", "obs"):
                Q[k] = {n: P[k][n] for n in Q["names"]}
            if "parts" in P:                       # the windows of a chain, as far as they lie on this side
                Q["parts"] = [dict(x, names=[n for n in x["names"] if n in Q["R"]]) for x in P["parts"]]
                Q["parts"] = [x for x in Q["parts"] if x["names"]]
            # a point needs two frames of this side; its position tells it apart
            seen = collections.Counter(x.tobytes() for o in Q["obs"].values() for x, _ in o.values())
            Q["obs"] = {n: {m: v for m, v in o.items() if seen[v[0].tobytes()] > 1} for n, o in Q["obs"].items()}
            keep = np.array([seen[x.tobytes()] > 1 for x in P["pts"]], bool)
            Q["pts"], Q["col"] = P["pts"][keep], P["col"][keep]
            out.append(Q)
    return out


def chain_pieces(pieces, a):
    """Puts the pieces of one player that share frames together into one long piece, before any other join. LoopMap's
    windows overlap by design (loopmap_windows.py): the frames two of them share see the same keypoints, and their 3D
    points give the Sim(3) from one window to the next (merge_fit). Long pieces have more matches with the other
    players, so a look-alike place is outvoted more easily."""
    rng, out = np.random.default_rng(0), []
    for P in sorted(pieces, key=lambda x: (x["seq"], x["time"][0])):
        A = out[-1] if out and out[-1]["seq"] == P["seq"] else None
        L = []
        for n in (n for n in (A["names"] if A else []) if n in P["R"]):
            k = sorted(set(A["obs"][n]) & set(P["obs"][n]))
            if len(k) >= a.min_link_points:
                L.append((n, n, np.array([P["obs"][n][i][0] for i in k]), np.array([A["obs"][n][i][0] for i in k]),
                          np.array([P["obs"][n][i][1] for i in k]), np.array([A["obs"][n][i][1] for i in k]), 0, 1))
        got = merge_fit(L, [P, A], rng, a.iters, a.px, a.min_link_points) if len(L) >= a.min_links else None
        if got is None or len(got[1]) < a.min_links:
            out.append(P)
            continue
        S = got[0]                                 # the new window's coordinates -> the chain's
        Q = dict(A, R=dict(A["R"]), t=dict(A["t"]), obs=dict(A["obs"]))
        new = {"names": list(P["names"]), "R": {}, "t": {}, "obs": {}}    # the window itself, for settle
        for n, c in zip(P["names"], sim3_apply(S, P["C"])):
            obs = {i: (sim3_apply(S, x[None])[0], uv) for i, (x, uv) in P["obs"][n].items()}
            new["R"][n] = P["R"][n] @ S[1].T
            new["t"][n], new["obs"][n] = -new["R"][n] @ c, obs
            if n in A["R"]:                        # a shared frame keeps the chain's pose and gains the window's points
                Q["obs"][n] = {**obs, **A["obs"][n]}
                continue
            Q["R"][n], Q["t"][n], Q["obs"][n] = new["R"][n], new["t"][n], obs
        Q["parts"] = A.get("parts", [{k: A[k] for k in new}]) + [new]
        when = {**dict(zip(A["names"], A["time"])), **dict(zip(P["names"], P["time"]))}
        Q["names"] = sorted(when, key=when.get)
        Q["time"] = np.array([when[n] for n in Q["names"]])
        Q["C"] = np.array([-Q["R"][n].T @ Q["t"][n] for n in Q["names"]])
        Q["pts"] = np.concatenate([A["pts"], sim3_apply(S, P["pts"]) if len(P["pts"]) else P["pts"]])
        Q["col"] = np.concatenate([A["col"], P["col"]])
        out[-1] = Q
    return out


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


def merge_follow(subs, gap):
    """Pairs (p, q) of pieces of one player where q starts at most `gap` seconds after p ends. In a right map the
    player walks from the end of p to the start of q, so the step between them must be possible."""
    out = []
    for s in sorted({x["seq"] for x in subs}):
        o = sorted((p for p in range(len(subs)) if subs[p]["seq"] == s), key=lambda p: subs[p]["time"][0])
        out += [(p, q) for p, q in zip(o[:-1], o[1:]) if 0 < subs[q]["time"][0] - subs[p]["time"][-1] <= gap]
    return out


def merge_seam(P, Q, Tp, Tq, inside, limit):
    """The speed a player needs to get from the end of piece P to the start of piece Q in a joined map, as a multiple
    of the fastest possible one, measured at the seam and `inside` frames inside both pieces (the last frames before
    a break are often off themselves). Fastest possible: `limit` times the player's own 90th-percentile speed in the
    two pieces, since CS2 players mostly run at one top speed; so neither the map's scale nor ground truth is needed."""
    a, b = sim3_apply(Tp, P["C"]), sim3_apply(Tq, Q["C"])
    v = np.concatenate([np.linalg.norm(np.diff(c, axis=0), axis=1) / np.diff(x["time"]) for c, x in ((a, P), (b, Q))])
    dt = np.concatenate([np.diff(P["time"]), np.diff(Q["time"])])
    top = limit * np.percentile(v[dt < 0.3] if (dt < 0.3).any() else v, 90)
    return tuple(float(np.linalg.norm(b[i] - a[-1 - i]) / (Q["time"][i] - P["time"][-1 - i]) / max(top, 1e-12))
                 for i in (0, inside))


def seam_verdict(ratios):
    """-1: the player jumps (too fast both times), 1: walks on smoothly (possible both times), 0: unclear."""
    return -1 if min(ratios) > 1 else 0 if max(ratios) > 1 else 1


def merge_greedy(subs, edges, a, follow, banned=frozenset()):
    """The merge itself: the best-supported trusted join between two groups of pieces is made first, then the next one
    is looked for. A join is trusted when two different piece pairs agree on it or one piece pair alone is strong.
    With a.no_jump, a join that would make a player jump is refused; with a.smooth_witness, a player who walks on
    smoothly across it counts as a second witness. `banned` holds the indices of edges not to use. Returns each
    piece's group, its Sim(3) into the group's coordinates, the joins made, the refused ones, and the score (smooth
    follow-ons, total support) that merge_solve compares."""
    n = len(subs)
    root, T = list(range(n)), [(1.0, np.eye(3), np.zeros(3)) for _ in subs]
    joins, refused, cache = [], {}, {}

    def candidates(g_to, g_from, ks):
        """The trusted joins between two groups: (score, edge, the Sim(3) that moves g_from, witnesses, smooth)."""
        cams = np.concatenate([sim3_apply(T[p], subs[p]["C"]) for p in range(n) if root[p] == g_from])
        Ms = []
        for k in ks:                               # g_from's coordinates -> g_to's, as this edge implies
            e = edges[k]
            if root[e["b"]] == g_from:             # piece b's coordinates = S(piece a's)
                Ms.append(sim3_compose(T[e["a"]], sim3_compose(sim3_inverse(e["S"]), sim3_inverse(T[e["b"]]))))
            else:
                Ms.append(sim3_compose(T[e["b"]], sim3_compose(e["S"], sim3_inverse(T[e["a"]]))))
        moved = [sim3_apply(M, cams) for M in Ms]
        out = []
        for i, k in enumerate(ks):
            spread = np.linalg.norm(moved[i] - moved[i].mean(0), axis=1).mean() + 1e-9
            wit = [ks[j] for j in range(len(ks)) if j == i or (
                sim3_angle(Ms[i], Ms[j]) < a.agree_deg
                and np.linalg.norm(moved[i] - moved[j], axis=1).mean() < a.agree_frac * spread)]
            trusted, smooth = len(wit) >= 2 or edges[k]["strong"], 0
            if a.no_jump:
                seams = []
                for p, q in follow:
                    if {root[p], root[q]} == {g_to, g_from}:
                        Tp, Tq = (sim3_compose(Ms[i], T[x]) if root[x] == g_from else T[x] for x in (p, q))
                        seams.append((p, q, merge_seam(subs[p], subs[q], Tp, Tq, a.inside, a.speed_limit)))
                verdicts = [seam_verdict(x[2]) for x in seams]
                if -1 in verdicts:
                    if trusted:
                        refused[k] = [x for x, v in zip(seams, verdicts) if v == -1]
                    continue
                smooth = verdicts.count(1)
                trusted = trusted or (a.smooth_witness and smooth >= 1)
            if trusted:
                out.append((sum(edges[w]["support"] for w in wit), k, Ms[i], wit, smooth))
        return out

    while True:
        by_pair = {}
        for k, e in enumerate(edges):
            ga, gb = root[e["a"]], root[e["b"]]
            if e["usable"] and k not in banned and ga != gb:
                by_pair.setdefault((min(ga, gb), max(ga, gb)), []).append(k)
        best = None
        for pair, ks in by_pair.items():
            if pair not in cache:                  # unchanged until one of the two groups grows
                cache[pair] = candidates(*pair, ks)
            for cand in cache[pair]:
                if best is None or cand[0] > best[0][0]:
                    best = (cand, pair)
        if best is None:
            break
        (score, k, M, wit, smooth), (g_to, g_from) = best
        for p in range(n):
            if root[p] == g_from:
                T[p], root[p] = sim3_compose(M, T[p]), g_to
        cache = {pair: c for pair, c in cache.items() if g_to not in pair and g_from not in pair}
        joins.append({"edge": k, "wit": wit, "smooth": smooth, "support": score})
    good = sum(root[p] == root[q] and seam_verdict(merge_seam(subs[p], subs[q], T[p], T[q], a.inside, a.speed_limit)) == 1
               for p, q in follow) if a.no_jump else 0
    return {"root": root, "T": T, "joins": joins, "refused": refused, "score": (good, sum(j["support"] for j in joins))}


def merge_solve(subs, edges, a, banned=frozenset()):
    """merge_greedy, and with a.undo a second look at every join it made: if leaving one out (with its witnesses) lets
    more players walk on smoothly, or as many with more support, it is undone, until nothing improves."""
    follow = merge_follow(subs, a.gap) if a.no_jump else []
    best, undone = merge_greedy(subs, edges, a, follow, banned), []
    while a.no_jump and a.undo:
        tries = [banned | set(j["wit"]) for j in best["joins"]]
        tries = [(merge_greedy(subs, edges, a, follow, b), b) for b in tries]
        top = max(tries, key=lambda x: x[0]["score"], default=None)
        if top is None or top[0]["score"] <= best["score"]:
            break
        undone.append(sorted(top[1] - banned))
        best, banned = top
    return best, undone


def split_parts(P, size, overlap):
    """A piece as short parts for settle, each at most `size` frames long, neighbours sharing at least `overlap` frames
    (which hold them together). A chain of LoopMap windows already consists of parts."""
    if "parts" in P:
        return P["parts"]
    n = len(P["names"])
    count = 1 if n <= 1.25 * size else int(np.ceil((n - overlap) / (size - overlap)))
    out = []
    for s in np.round(np.linspace(0, max(n - size, 0), count)).astype(int):
        names = P["names"][s:s + size] if count > 1 else P["names"]
        out.append({k: names if k == "names" else {m: P[k][m] for m in names} for k in ("names", "R", "t", "obs")})
    return out


def settle_setup(subs, edges, links, a):
    """What settle works on: the parts of all pieces, and the ties between them. A tie is a set of spots that two parts
    both have in 3D: from the supporting frame pairs of a usable join, or from the frames two parts of one piece share.
    At most 400 spots per tie are kept, spread over its moments, and no tie counts more than 200 of them, so that one
    crate seen in 500 frames does not outvote everything else. Returns the parts, the ties' join (-1: inside a piece)
    and the ties' spots, one after the other."""
    rng = np.random.default_rng(0)
    parts, home, rows = [], [], []
    for p, P in enumerate(subs):
        new = split_parts(P, a.part, a.part_overlap)
        home.append(range(len(parts), len(parts) + len(new)))
        parts += [dict(x, piece=p, at={n: k for k, n in enumerate(x["names"])}) for x in new]

    def inside(k, n):                              # frames between n and the nearer end of part k
        return min(parts[k]["at"][n], len(parts[k]["names"]) - 1 - parts[k]["at"][n])

    def add(i, j, edge, spots):
        """spots: per frame pair (frame in i, frame in j, 3D in i, 3D in j, pixels in i, pixels in j, moment)"""
        when = collections.Counter()
        for q in spots:
            when[q[6]] += len(q[2])
        w = np.concatenate([np.full(len(q[2]), 1 / when[q[6]]) for q in spots])
        keep = np.sort(rng.choice(len(w), 400, replace=False, p=w / w.sum())) if len(w) > 400 else np.arange(len(w))
        of = np.concatenate([np.full(len(q[2]), k) for k, q in enumerate(spots)])[keep]
        full = [np.concatenate([q[k] for q in spots])[keep] for k in (2, 3, 4, 5)]
        pose = [np.stack([parts[z][k][spots[o][e]] for o in of]) for z, e in ((i, 0), (j, 1)) for k in ("R", "t")]
        rows.append((i, j, edge, len(keep), full + pose))

    for ks in home:                                # frames shared by two parts of one piece
        for i in ks:
            for j in ks:
                spots = []
                for n in (n for n in parts[i]["names"] if j > i and n in parts[j]["at"]):
                    oi, oj = parts[i]["obs"][n], parts[j]["obs"][n]
                    both = sorted(set(oi) & set(oj))
                    if both:
                        spots.append((n, n, np.array([oi[k][0] for k in both]), np.array([oj[k][0] for k in both]),
                                      np.array([oi[k][1] for k in both]), np.array([oj[k][1] for k in both]), n))
                if spots:
                    add(i, j, -1, spots)
    for k, e in enumerate(edges):                  # the joins
        if not e["usable"]:
            continue
        by = {}
        for q in e["who"]:
            x, y, Xa, Xb, ua, ub = links[(e["a"], e["b"])][q]
            i = max((z for z in home[e["a"]] if x in parts[z]["at"]), key=lambda z: inside(z, x))
            j = max((z for z in home[e["b"]] if y in parts[z]["at"]), key=lambda z: inside(z, y))
            by.setdefault((i, j), []).append((x, y, Xa, Xb, ua, ub, tuple(int(n.split("/t")[1][:3]) // 2 for n in (x, y))))
        for (i, j), spots in by.items():
            add(i, j, k, spots)
    if not rows:
        return parts, np.zeros(0, int), None
    size = np.array([r[3] for r in rows])
    tie = np.repeat(np.arange(len(rows)), size)
    flat = {"tie": tie, "end": np.cumsum(size), "i": np.array([r[0] for r in rows]), "j": np.array([r[1] for r in rows]),
            "w": (np.minimum(1, 200 / size))[tie]}
    flat.update({k: np.concatenate([r[4][q] for r in rows]) for q, k in enumerate(("Xi", "Xj", "ui", "uj", "Ri", "ti", "Rj", "tj"))})
    return parts, np.array([r[2] for r in rows]), flat


def settle_terms(T, src, dst, X, R, t, u, jac):
    """Spots known in part `src`, seen by the frames of part `dst`: pixel errors, and their change when `src` moves in the
    map by a small Sim(3) (stretch, turn, shift). Moving `dst` by the same amount changes them by the opposite."""
    s, Rm, tm = T
    Y = s[src, None] * np.einsum("nij,nj->ni", Rm[src], X) + tm[src]                    # in the map
    Q = np.einsum("nij,nj->ni", R, np.einsum("nji,nj->ni", Rm[dst], Y - tm[dst]) / s[dst, None]) + t    # in the camera
    ok = Q[:, 2] > 1e-6
    z = np.where(ok, Q[:, 2], 1.0)
    r = np.stack([CAM[0] * Q[:, 0] / z + CAM[2], CAM[1] * Q[:, 1] / z + CAM[3]], 1) - u
    r[~ok] = 1e4                                   # behind the camera
    if not jac:
        return r, None
    B = np.einsum("nij,nkj->nik", R, Rm[dst]) / s[dst, None, None]
    A = np.zeros((len(X), 3, 7))
    A[:, :, 0] = Y
    A[:, 0, 2], A[:, 0, 3], A[:, 1, 1], A[:, 1, 3], A[:, 2, 1], A[:, 2, 2] = Y[:, 2], -Y[:, 1], -Y[:, 2], Y[:, 0], Y[:, 1], -Y[:, 0]
    A[:, 0, 4] = A[:, 1, 5] = A[:, 2, 6] = 1
    P = np.zeros((len(X), 2, 3))
    P[:, 0, 0], P[:, 0, 2] = CAM[0] / z, -CAM[0] * Q[:, 0] / z ** 2
    P[:, 1, 1], P[:, 1, 2] = CAM[1] / z, -CAM[1] * Q[:, 1] / z ** 2
    J = P @ B @ A
    J[~ok] = 0
    return r, J


def settle(subs, setup, root, T, banned=frozenset(), thin=1):
    """All joins together. The merge makes one join after the other and never looks back: each join is as good as its own
    links, and small errors add up from join to join. Here every map is laid out again: all its pieces, in parts of about
    20 s, move a little until the links of all joins between them fit as well as possible at once, also of the joins that
    were not needed (Levenberg-Marquardt over one Sim(3) per part, reprojection error in both parts, Cauchy loss). Ties
    that are far off are left out, with a limit that shrinks from 320 to 20 pixels, so a look-alike place pulls nothing.
    This is the pose-graph step of submap SLAM; which joins to trust is decided before. No ground truth.
    Returns the pieces with their frames in map coordinates, the median pixel error of every usable join inside the maps
    (before, after), and what it did in one sentence. `thin`: use only every so many-th spot (faster, for comparing)."""
    parts, edge, F = setup
    groups = {}
    for k, x in enumerate(parts):
        groups.setdefault(root[x["piece"]], []).append(k)
    s = np.array([T[x["piece"]][0] for x in parts])
    R = np.stack([T[x["piece"]][1] for x in parts])
    t = np.stack([T[x["piece"]][2] for x in parts])
    error = {}
    for ks in groups.values():
        if F is None or len(ks) < 2:
            continue
        here = np.isin(F["i"], ks) & np.isin(F["j"], ks) & np.array([e < 0 or e not in banned for e in edge])
        sel = here[F["tie"]] & (np.arange(len(F["tie"])) % thin == 0)
        if not sel.any():
            continue
        ties = np.where(here)[0]
        size = np.bincount(F["tie"][sel], minlength=len(here))[ties]
        ties, size = ties[size > 0], size[size > 0]
        end = np.cumsum(size)
        start = end - size
        of = np.repeat(np.arange(len(ties)), size)
        num = np.full(len(parts), -1)
        num[ks] = np.arange(len(ks))
        ti, tj = num[F["i"][ties]], num[F["j"][ties]]
        i, j = ti[of], tj[of]
        D = {k: F[k][sel] for k in ("w", "Xi", "Xj", "ui", "uj", "Ri", "ti", "Rj", "tj")}
        mid = np.stack([s[k] * R[k] @ np.mean([-parts[k]["R"][n].T @ parts[k]["t"][n] for n in parts[k]["names"]], 0) + t[k]
                        for k in ks])
        c0, unit = mid.mean(0), max(np.linalg.norm(mid - mid.mean(0), axis=1).max(), 1e-9)
        S = (s[ks] / unit, R[ks].copy(), (t[ks] - c0) / unit)

        def errors(S, jac=False):
            return (settle_terms(S, i, j, D["Xi"], D["Rj"], D["tj"], D["uj"], jac),
                    settle_terms(S, j, i, D["Xj"], D["Ri"], D["ti"], D["ui"], jac))

        def middle(S):                             # median pixel error of each tie
            (r1, _), (r2, _) = errors(S)
            e = np.stack([np.linalg.norm(r1, axis=1), np.linalg.norm(r2, axis=1)], 1)
            return np.array([np.median(e[x:y]) for x, y in zip(start, end)])

        def cost(S, w, c):
            return sum(float((w * c * c * np.log1p((r ** 2).sum(1) / (c * c))).sum()) for r, _ in errors(S))

        first = middle(S)
        n, fixed = len(ks), int(np.argmax([len(parts[k]["names"]) for k in ks]))
        free = np.array([x for x in range(7 * n) if x // 7 != fixed])
        for c in (80.0, 40.0, 20.0, 10.0, 5.0):
            w = D["w"] * (middle(S) < 4 * c)[of]
            now, lam = cost(S, w, c), 1e-4
            for _ in range(20):
                H, g = np.zeros((7 * n, 7 * n)), np.zeros(7 * n)
                (r1, J1), (r2, J2) = errors(S, True)
                w1, w2 = w / (1 + (r1 ** 2).sum(1) / (c * c)), w / (1 + (r2 ** 2).sum(1) / (c * c))
                K1, K2 = w1[:, None, None] * J1, w2[:, None, None] * J2
                for m, (x, y) in enumerate(zip(start, end)):
                    if w[x] == 0:
                        continue
                    M = (K1[x:y].reshape(-1, 7).T @ J1[x:y].reshape(-1, 7) + K2[x:y].reshape(-1, 7).T @ J2[x:y].reshape(-1, 7))
                    v = K1[x:y].reshape(-1, 7).T @ r1[x:y].ravel() - K2[x:y].reshape(-1, 7).T @ r2[x:y].ravel()
                    p, q = slice(7 * ti[m], 7 * ti[m] + 7), slice(7 * tj[m], 7 * tj[m] + 7)
                    H[p, p] += M
                    H[q, q] += M
                    H[p, q] -= M
                    H[q, p] -= M
                    g[p] += v
                    g[q] -= v
                H, g = H[np.ix_(free, free)], g[free]
                done = True
                for _ in range(8):
                    d = np.zeros(7 * n)
                    d[free] = np.linalg.solve(H + np.diag(lam * np.diag(H) + 1e-9 * max(np.trace(H) / len(H), 1e-12)), -g)
                    d = d.reshape(n, 7)
                    es, W = np.exp(d[:, 0]), np.stack([exp_so3(v) for v in d[:, 1:4]])
                    S2 = (es * S[0], W @ S[1], es[:, None] * np.einsum("nij,nj->ni", W, S[2]) + d[:, 4:])
                    new = cost(S2, w, c)
                    if new < now:
                        done = now - new < 1e-5 * now
                        S, now, lam = S2, new, max(lam / 5, 1e-9)
                        break
                    lam *= 5
                if done:
                    break
        last = middle(S)
        for e in sorted(set(edge[ties].tolist()) - {-1}):
            mine = np.where(edge[ties] == e)[0]
            error[e] = tuple(float(np.average(np.minimum(v[mine], 1e3), weights=size[mine])) for v in (first, last))
        s[ks], R[ks], t[ks] = S[0] * unit, S[1], S[2] * unit + c0
    out = [dict(P, R={}, t={}, C=None, obs={}) for P in subs]
    where = [{} for _ in subs]
    for k, x in enumerate(parts):
        for n, m in x["at"].items():
            where[x["piece"]].setdefault(n, []).append((k, 0.5 + min(m, len(x["names"]) - 1 - m)))
    for p, P in enumerate(subs):
        for n in P["names"]:                       # a frame of two parts: between their two places, nearer to the part
            w = np.array([v for _, v in where[p][n]])                                 # in which it lies further inside
            w = w / w.sum()
            C = sum(v * (s[k] * R[k] @ (-parts[k]["R"][n].T @ parts[k]["t"][n]) + t[k]) for v, (k, _) in zip(w, where[p][n]))
            U, _, Vt = np.linalg.svd(sum(v * R[k] @ parts[k]["R"][n].T for v, (k, _) in zip(w, where[p][n])))
            out[p]["R"][n] = (U @ np.diag([1, 1, np.linalg.det(U @ Vt)]) @ Vt).T
            out[p]["t"][n] = -out[p]["R"][n] @ C
        out[p]["C"] = np.array([-out[p]["R"][n].T @ out[p]["t"][n] for n in P["names"]])
        ks = [k for k, x in enumerate(parts) if x["piece"] == p]
        if len(P["pts"]):                          # each point moves with the part whose cameras are nearest
            cams = [np.array([-parts[k]["R"][n].T @ parts[k]["t"][n] for n in parts[k]["names"]]) for k in ks]
            near = np.array(ks)[np.argmin([np.min(np.linalg.norm(P["pts"][:, None] - c[None, ::8], axis=2), 1) for c in cams], 0)]
            out[p]["pts"] = s[near, None] * np.einsum("nij,nj->ni", R[near], P["pts"]) + t[near]
    b, f = (np.array([v[k] for v in error.values()]) for k in (0, 1))
    say = (f"settled {len(parts)} parts of {len(subs)} pieces: of {len(error)} usable joins inside the maps, "
           f"{(b < FIT_PX).sum()} fitted within {FIT_PX:.0f} pixels before and {(f < FIT_PX).sum()} after "
           f"(median error {np.median(b):.1f} and {np.median(f):.1f} pixels)") if error else "settle: nothing to do"
    return out, error, say


FIT_PX = 15.0                                      # a join fits a settled map if its median error is below this


def merge_vote(subs, edges, setup, a, banned=frozenset(), thin=1):
    """The merge, settled, and then a vote. The merge trusts the join with the most frame pairs at that moment; whether
    it contradicts the others shows only when the map is finished. So we look at all usable joins inside the settled
    maps: some that do not fit are normal (look-alike places), but if leaving out one join that was made lets more of
    the evidence fit, that join was the wrong one. Evidence is counted in moments, at most 30 per join, because 60
    pictures of one crate are one observation. Tried are only joins on the way between two pieces whose own join does
    not fit. The idea of PCM (the largest set of joins that agree wins), judged on whole maps; no ground truth."""
    def attempt(b):
        got = merge_solve(subs, edges, a, b)
        _, error, _ = settle(subs, setup, got[0]["root"], got[0]["T"], b, 4)
        return got, b, error, sum(min(edges[k]["moments"], 30) for k, v in error.items() if v[1] < FIT_PX)

    best, left_out, tried = attempt(banned), [], set()
    for _ in range(12):
        (g, _), _, error, score = best
        near = {}                                  # the tree of joins
        for jn in g["joins"]:
            e = edges[jn["edge"]]
            near.setdefault(e["a"], []).append((e["b"], jn))
            near.setdefault(e["b"], []).append((e["a"], jn))
        blame = collections.Counter()
        for k in (k for k, v in error.items() if v[1] >= FIT_PX):
            back, todo = {edges[k]["a"]: None}, [edges[k]["a"]]
            for p in todo:
                for q, jn in near.get(p, []):
                    if q not in back:
                        back[q] = (p, jn)
                        todo.append(q)
            p = edges[k]["b"]
            while back.get(p):
                p, jn = back[p]
                blame[jn["edge"]] += min(edges[k]["moments"], 30)
        wit = {jn["edge"]: jn["wit"] for jn in g["joins"]}
        better = None
        for k, _ in blame.most_common(8):
            b = banned | {q for x in left_out for q in x} | set(wit[k])
            if b in tried:
                continue
            tried.add(b)
            new = attempt(b)
            if new[3] > score + 2 and (better is None or new[3] > better[0][3]):
                better = (new, wit[k])
        if better is None:
            break
        best = better[0]
        left_out.append(better[1])
    out, error, say = settle(subs, setup, best[0][0]["root"], best[0][0]["T"], best[1], thin)
    return best[0], out, error, say, left_out


def exp_so3(w):
    """The rotation by the vector w (radians)."""
    a = np.linalg.norm(w)
    K = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]])
    if a < 1e-8:
        return np.eye(3) + K
    return np.eye(3) + np.sin(a) / a * K + (1 - np.cos(a)) / (a * a) * K @ K


def placed(subs, root, T, truth, total):
    """An honest score of a merge. One wrong join moves a block of frames far away; that spoils the ATE of the whole
    map although the rest is right, and a small map can have a small ATE. So each map is laid on the ground truth by
    its largest consistent part (RANSAC), and we count its frames within 1 m of the truth and those more than 2 m off,
    as shares of ALL frames. Returns these two shares and the number of players for the map with the most right
    frames, then the ATE (m) and the share of frames of the largest map."""
    rng, rows = np.random.default_rng(0), []
    for g in sorted(set(root)):
        X, Y, seen = [], [], set()
        for p in sorted((p for p in range(len(subs)) if root[p] == g), key=lambda p: -len(subs[p]["names"])):
            for n, c, y in zip(subs[p]["names"], sim3_apply(T[p], subs[p]["C"]), truth[p]):
                if n not in seen and np.isfinite(y).all():
                    seen.add(n)
                    X.append(c)
                    Y.append(y)
        if len(X) < 30:
            continue
        X, Y, best, most = np.array(X), np.array(Y), None, -1
        for _ in range(1500):
            k = rng.choice(len(X), 3, replace=False)
            try:
                S = umeyama(X[k], Y[k])
            except np.linalg.LinAlgError:
                continue
            if np.isfinite(S[0]) and S[0] > 0:
                n = int((np.linalg.norm(sim3_apply(S, X) - Y, axis=1) < 1).sum())
                if n > most:
                    best, most = S, n
        for _ in range(3):
            ok = np.linalg.norm(sim3_apply(best, X) - Y, axis=1) < 1
            if ok.sum() >= 3:
                best = umeyama(X[ok], Y[ok])
        e = np.linalg.norm(sim3_apply(best, X) - Y, axis=1)
        ate = float(np.sqrt((np.linalg.norm(sim3_apply(umeyama(X, Y), X) - Y, axis=1) ** 2).mean()))
        rows.append(((e < 1).sum() / total, (e > 2).sum() / total, len({n.split("/")[0] for n in seen}), ate,
                     len(X) / total))
    if not rows:
        return 0.0, 0.0, 0, float("nan"), 0.0
    top, big = max(rows), max(rows, key=lambda r: r[4])
    return top[0], top[1], top[2], big[3], big[4]


def in_parallel(fn, items, jobs):
    """fn of every item, in `jobs` processes that share this one's memory (Linux only; elsewhere use one)."""
    global _job
    if jobs < 2:
        return [fn(x) for x in items]
    import multiprocessing
    _job = fn                                      # the processes inherit it, so nothing has to be sent to them
    with multiprocessing.get_context("fork").Pool(jobs) as pool:
        return pool.map(run_job, items, chunksize=1)


def run_job(x):
    return _job(x)


def cmd_merge(a):
    """Our merge. Each player's clip is mapped alone first: solo maps are reliable, but a clip often breaks into a few
    pieces. Two pieces are tied by the frame pairs between them (verified matches, or one frame registered in both):
    RANSAC finds the Sim(3) on which most of their 3D-3D correspondences agree, judged by the reprojection error in
    both pieces, and a pair supports it when at least --min_link_points of its points do. CS2 reuses buildings and
    textures, so a look-alike place gives a few pairs that agree on a wrong join, usually turned by 90 or 180 degrees
    about the vertical. A join between two groups of pieces is therefore made only when two different piece pairs
    agree on it (a loop of two witnesses), or when one piece pair alone is strong: at least --strong_links supporting
    pairs from --strong_moments different moments. The best-supported join is made first, then the next one is
    looked for. --no_jump adds a check that needs no ground truth (from the team's cut-and-rejoin experiment): after a
    join no player may jump. Two pieces of one player that follow each other within --gap seconds must be one possible
    step apart; if the step is too fast at the seam and also 0.5 s inside both pieces, the join is refused, however
    many frame pairs support it. That experiment also took a smooth walk as a second witness and undid joins
    (--smooth_witness --undo); over repeated merges, refusing alone was the more reliable rule. --chain first puts the
    overlapping windows of each player together, --cut first splits pieces that are broken inside. --settle adjusts all
    joins of each map together at the end (settle), --vote then leaves out a join that most others contradict (merge_vote).
    Each final group is one map, scored like eval and by the share of frames placed right (placed). --repeats merges
    again and again, each time without a random --drop of the usable joins: a result that depends on luck shows there.
    With ground truth, <name>_edges.csv lists every candidate join with its true error (for the report only; the merge
    never looks at it)."""
    seqs = parse_seqs(a.seqs, a.frames)
    info = {n: (t, c) for n, t, c in read_frames(a.frames, set(seqs))}
    gts = {s: load_gt(a.gt, a.match, s) for s in seqs}
    subs = merge_pieces(a.models, a.prefix, seqs, info, a.min_piece)
    if a.chain:
        n, subs = len(subs), chain_pieces(subs, a)
        print(f"{n} pieces: those of one player that share frames put together, {len(subs)} are left")
    if a.cut:
        n, subs = len(subs), cut_pieces(subs, a.speed_limit, a.min_piece)
        print(f"{n} pieces cut where the player would have to jump: {len(subs)} pieces")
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
             "points": points, "joined": "", "who": support}
        e["usable"] = e["support"] >= a.min_links and e["moments"] >= a.min_moments
        e["strong"] = e["support"] >= a.strong_links and e["moments"] >= a.strong_moments
        edges.append(e)

    def label(p):
        x = subs[p]
        return f"{x['seq']} {x['time'].min():.0f}-{x['time'].max():.0f} s ({len(x['names'])} frames)"

    t0, left_out = time.time(), []
    still, setup = [(1.0, np.eye(3), np.zeros(3))] * len(subs), settle_setup(subs, edges, links, a) if a.settle else None
    if a.vote:
        (got, undone), settled, error, say, left_out = merge_vote(subs, edges, setup, a)
    else:
        got, undone = merge_solve(subs, edges, a)
        if a.settle:
            settled, error, say = settle(subs, setup, got["root"], got["T"])
    root, to_root = got["root"], got["T"]
    for step, jn in enumerate(got["joins"], 1):
        for k in jn["wit"]:
            edges[k]["joined"] = f"join {step}" if k == jn["edge"] else f"witness {step}"
    log = []
    for ks in left_out:
        for k in ks:
            edges[k]["joined"] = "outvoted"
        log.append("  outvoted (more of the other joins fit without it): " + "; ".join(
            f"{label(edges[k]['a'])} + {label(edges[k]['b'])}: {edges[k]['support']} frame pairs, {edges[k]['moments']} moments" for k in ks))
    for step, jn in enumerate(got["joins"], 1):
        how = "strong alone" if len(jn["wit"]) == 1 else f"{len(jn['wit'])} piece pairs agree"
        if len(jn["wit"]) == 1 and not edges[jn["edge"]]["strong"]:
            how = "one piece pair"
        if jn["smooth"]:
            how += f", {jn['smooth']} player{'s walk' if jn['smooth'] > 1 else ' walks'} on smoothly"
        log.append(f"  join {step} ({how}): " + "; ".join(
            f"{label(edges[k]['a'])} + {label(edges[k]['b'])}: {edges[k]['support']} of {edges[k]['links']} frame pairs, "
            f"{edges[k]['moments']} moments" for k in jn["wit"]))
    if a.no_jump:
        for ks in undone:
            log.append("  undone (more players walk on smoothly without it): " + "; ".join(
                f"{label(edges[k]['a'])} + {label(edges[k]['b'])}: {edges[k]['support']} frame pairs" for k in ks))
        for k, seams in sorted(got["refused"].items(), key=lambda x: -edges[x[0]]["support"]):
            e = edges[k]
            if e["joined"]:
                continue
            e["joined"] = "refused"
            log.append(f"  refused {label(e['a'])} + {label(e['b'])}: {e['support']} of {e['links']} frame pairs, "
                       f"{e['moments']} moments; it makes " + ", ".join(
                           f"{subs[p]['seq']} jump at {subs[q]['time'][0]:.1f} s ({r[0]:.1f}x and {r[1]:.1f}x the "
                           f"fastest possible step)" for p, q, r in seams))
        follow = merge_follow(subs, a.gap)
        seen = [seam_verdict(merge_seam(subs[p], subs[q], to_root[p], to_root[q], a.inside, a.speed_limit))
                for p, q in follow if root[p] == root[q]]
        log.append(f"  no-jump check: {len(follow)} places where a player's next piece follows within {a.gap:g} s, "
                   f"{len(seen)} of them inside one map: {seen.count(1)} smooth, {seen.count(0)} unclear, "
                   f"{seen.count(-1)} jumps; {time.time() - t0:.0f} s")
    truth = []
    for x in subs:
        P, _, ok = gt_at(gts[x["seq"]], x["time"])
        truth.append(np.where(ok[:, None], P * UNIT_M, np.nan))
    final, Tf = subs, to_root                      # the pieces as the map holds them, and their Sim(3) into the map
    if a.settle:
        Tf = still
        first = placed(subs, root, to_root, truth, len(info))
        log.append(f"  {say}. Before it: {100 * first[0]:.0f} % of all frames within 1 m of the truth, "
                   f"{100 * first[1]:.0f} % more than 2 m off, ATE of the largest map {first[3]:.2f} m")
        final = settled
    right, wrong, players, _, _ = placed(final, root, Tf, truth, len(info))
    log.append(f"  placed: {100 * right:.0f} % of all frames within 1 m of the truth and {100 * wrong:.0f} % more than 2 m "
               f"off, in the map with the most right frames ({players} players), laid on the truth by its largest "
               f"consistent part")
    if a.repeats:
        usable = [k for k, e in enumerate(edges) if e["usable"]]

        def once(r):
            rng = np.random.default_rng(1000 + r)
            off = frozenset(k for k in usable if rng.random() < a.drop)
            if a.vote:
                (g, _), x = merge_vote(subs, edges, setup, a, off, 4)[:2]
            else:
                g, _ = merge_solve(subs, edges, a, off)
                x = settle(subs, setup, g["root"], g["T"], off, 4)[0] if a.settle else subs
            return placed(x, g["root"], still if a.settle else g["T"], truth, len(info))
        runs = in_parallel(once, range(a.repeats), a.jobs)
        with open(f"{a.out}/{a.name}_repeats.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["repeat", "right", "wrong", "players", "ate_m_largest_map", "largest_map"])
            w.writerows([r] + [f"{v:.4f}" for v in x] for r, x in enumerate(runs))
        q = np.percentile(np.array(runs), [10, 50, 90], axis=0)
        log.append(f"  {a.repeats} repeats, each without a random {100 * a.drop:.0f} % of the usable joins "
                   f"(10/50/90 % values): right {'/'.join(f'{100 * v:.0f}' for v in q[:, 0])} %, "
                   f"wrong {'/'.join(f'{100 * v:.0f}' for v in q[:, 1])} %, "
                   f"ATE of the largest map {'/'.join(f'{v:.1f}' for v in q[:, 3])} m, "
                   f"under 3 m in {100 * np.mean([x[3] < 3 for x in runs]):.0f} % of the repeats")
    left = sorted((e for e in edges if e["usable"] and root[e["a"]] != root[e["b"]] and not e["joined"]),
                  key=lambda e: -e["support"])
    for e in left[:a.list_rejected]:
        log.append(f"  not joined {label(e['a'])} + {label(e['b'])}: {e['support']} of {e['links']} frame pairs, "
                   f"{e['moments']} moments, no second piece pair agrees")

    results, saved = [], []
    for r in sorted(set(root)):
        members = sorted((p for p in range(len(subs)) if root[p] == r), key=lambda p: -len(subs[p]["names"]))
        names, seen, C, Rl, pts, col = [], set(), [], [], [], []
        for p in members:
            S, x = Tf[p], final[p]
            for n in x["names"]:
                if n in seen:                      # a frame in two pieces counts once
                    continue
                seen.add(n)
                names.append(n)
                C.append(sim3_apply(S, (-x["R"][n].T @ x["t"][n])[None])[0])
                Rl.append(S[1] @ x["R"][n].T)
            pts.append(sim3_apply(S, x["pts"]) if len(x["pts"]) else x["pts"])
            col.append(x["col"])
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
            w.writerow(["group", "name"] + POSE_COLS)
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


POSE_COLS = [f"r{i}{j}" for i in range(3) for j in range(3)] + ["tx", "ty", "tz"]


def row_pose(row):
    """World-to-camera rotation (made orthonormal again after the text round trip) and translation of a pose row."""
    U, _, Vt = np.linalg.svd(np.array([float(row[k]) for k in POSE_COLS[:9]]).reshape(3, 3))
    return U @ Vt, np.array([float(row[k]) for k in POSE_COLS[9:]])


def refine_near(mapper, rec, ba, tri, a):
    """COLMAP's iterative global refinement (adjust all, complete the tracks, drop bad points), with every camera held
    near its given position by a prior of --prior times the median distance to the points. Without it, a frame with
    hardly any points flies away and a stretch tied to the rest by few points slides: on simulated LoopMap windows
    (0.07 m off), 18 of 94 ended more than 1 m off. The hold has to be as loose as the given positions are wrong: 0.01
    for one player's map, 0.1 for a merged map (final_run), where 0.01 made the paths wavy in a made-up test."""
    import pycolmap
    X = {k: p.xyz for k, p in rec.points3D.items()}
    depth, priors = [], []
    for i in rec.reg_image_ids():
        im = rec.images[i]
        q = [X[im.points2D[k].point3D_id] for k in im.get_observation_point2D_idxs()]
        if q:
            depth += list((im.cam_from_world() * np.array(q))[:, 2])
    sigma = a.prior * float(np.median(depth))
    for i in rec.reg_image_ids():
        im, pp = rec.images[i], pycolmap.PosePrior()
        pp.pose_prior_id, pp.corr_data_id, pp.position = i, im.data_id, im.projection_center()
        pp.position_covariance = np.eye(3) * sigma ** 2
        pp.coordinate_system = pycolmap.PosePriorCoordinateSystem.CARTESIAN
        priors.append(pp)
    mapper.complete_and_merge_tracks(tri)
    mapper.retriangulate(tri)
    for _ in range(a.refinements):
        n = rec.compute_num_observations()
        mapper.observation_manager.filter_observations_with_negative_depth()
        config = pycolmap.BundleAdjustmentConfig()
        for i in rec.reg_image_ids():
            config.add_image(i)
        pycolmap.create_pose_prior_bundle_adjuster(ba, pycolmap.PosePriorBundleAdjustmentOptions(), config, priors,
                                                   rec).solve()
        changed = mapper.complete_and_merge_tracks(tri) + mapper.filter_points(pycolmap.IncrementalMapperOptions())
        if changed < 0.0005 * n:
            break


def map_from_poses(db, rows, a):
    """A map of the frames in `rows` (name, r00..r22, tx, ty, tz: world to camera, any scale). Every verified match
    between them is triangulated with these poses, then bundle adjustment moves all frames and points together, the
    camera fixed, with a robust loss, and drops points with large errors (COLMAP's iterative global refinement;
    --refinements 0 keeps the poses, --prior holds them near the given ones: refine_near). Returns the reconstruction,
    the number of points before the adjustment, and the rows left out: frames without any verified match left in the
    database."""
    import pycolmap
    o = pycolmap.DatabaseCacheOptions()
    o.min_num_matches = a.min_matches
    o.image_names = {r["name"] for r in rows}
    cache = pycolmap.DatabaseCache.create(db, o)
    rec = pycolmap.Reconstruction()
    rec.load(cache)
    missing = []
    for r in rows:
        im = rec.find_image_with_name(r["name"])
        if im is None:                 # no verified pair left for this frame (e.g. filter --loop_min switched off its
            missing.append(r)          # only pairs), so the cache did not load it
            continue
        R, t = row_pose(r)
        rec.frame(im.frame_id).rig_from_world = pycolmap.Rigid3d(pycolmap.Rotation3d(R), t)
        rec.register_frame(im.frame_id)
    mapper = pycolmap.IncrementalMapper(cache)
    mapper.begin_reconstruction(rec)
    tri = pycolmap.IncrementalTriangulatorOptions()
    for image_id in list(rec.reg_image_ids()):
        mapper.triangulate_image(tri, image_id)
    n_before = rec.num_points3D()
    if a.refinements > 0 and n_before > 0:
        ba = pycolmap.BundleAdjustmentOptions()
        ba.refine_focal_length = False
        ba.refine_principal_point = False
        ba.refine_extra_params = False
        ba.ceres.loss_function_type = pycolmap.LossFunctionType.CAUCHY
        ba.ceres.loss_function_scale = a.loss_px
        ba.ceres.solver_options.max_num_iterations = a.ba_iters
        ba.ceres.solver_options.num_threads = a.threads
        if a.prior > 0:
            refine_near(mapper, rec, ba, tri, a)
        else:
            mapper.iterative_global_refinement(a.refinements, 0.0005, pycolmap.IncrementalMapperOptions(), ba, tri,
                                               normalize_reconstruction=False)
    mapper.end_reconstruction(False)
    return rec, n_before, missing


def poses_left(rows, names, C):
    """The frames of `rows` that map_from_poses could not use, for lack of matches: they keep their given pose, moved
    along by the Sim(3) that best maps the other frames' given centres to the refined ones. Returns their names,
    world-to-camera rotations and translations."""
    given = {r["name"]: row_pose(r) for r in rows}
    left = [n for n in given if n not in set(names)]
    S = (1.0, np.eye(3), np.zeros(3))
    if left and len(names) >= 3:
        S = umeyama(np.array([-given[n][0].T @ given[n][1] for n in names]), C)
    R = [given[n][0] @ S[1].T for n in left]
    t = [-r @ sim3_apply(S, (-given[n][0].T @ given[n][1])[None])[0] for n, r in zip(left, R)]
    return left, R, t


def cmd_refine(a):
    """Ours, refined. The merge moves each piece as one rigid block, so a piece that bends a little stays bent, and
    the players are tied only where two pieces were joined. Here each merged map of several players (merge
    --save_poses) is refined as a whole (map_from_poses): all players' frames and points in one bundle adjustment. A
    match between two look-alike places does not fit the merged poses, so it is not triangulated. Each player's views
    shared with the others can then straighten that player's own path. The ground truth only scores the result."""
    import pycolmap
    seqs = parse_seqs(a.seqs, a.frames)
    info = {n: (t, c) for n, t, c in read_frames(a.frames, set(seqs))}
    gts = {s: load_gt(a.gt, a.match, s) for s in seqs}
    groups = {}
    for row in csv.DictReader(open(a.poses)):
        if row["name"] in info:
            groups.setdefault(int(row["group"]), []).append(row)
    db = patiently(pycolmap.Database.open, a.db)
    results, saved = [], []
    for g, rows in sorted(groups.items()):
        players = {seq_of(r["name"]) for r in rows}
        if len(players) < a.min_players:
            continue
        t0 = time.time()
        rec, n_before, missing = map_from_poses(db, rows, a)
        names, C, R = model_poses(rec, info)
        if missing:
            print(f"group {g}: {len(missing)} of {len(rows)} frames have no verified pair left in the database: they "
                  f"keep their merged pose, moved along with the rest")
            left, Rl, tl = poses_left(rows, names, C)
            names = names + left
            C = np.concatenate([C] + [(-r.T @ t)[None] for r, t in zip(Rl, tl)])
            R = np.concatenate([R] + [r.T[None] for r in Rl])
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
        saved.append((g, names, C, R))
    db.close()
    if a.save_poses:                               # the refined maps in the same form as merge --save_poses
        with open(a.save_poses, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["group", "name"] + POSE_COLS)
            for g, names, C, R in saved:
                for n, c, r in zip(names, C, R):
                    w.writerow([g, n] + [f"{v:.9f}" for v in r.T.ravel()] + [f"{v:.6f}" for v in -r.T @ c])
    write_report(a, seqs, info, gts, results)


# ------------------------------------------------------------------------------------------------------------ posed
def cmd_posed(a):
    """Another method's camera poses as solo maps that merge can read, for example LoopMap's (loopmap_windows.py).
    <poses>/<clip>/<k>.csv holds one window of one player's frames: name, r00..r22, tx, ty, tz (world to camera, any
    origin and scale). Our SIFT matches between the window's frames are triangulated with these poses and refined
    (map_from_poses), so each window becomes one piece, <models>/<prefix><clip>/<k>/, tied to the others by the same
    matches as our own solo maps. The refinement matters for the joins: small errors of single poses blur the points
    (with simulated errors of 0.25 degrees, two players merged to 3.7 m without it and to 0.24 m with it). --prior
    keeps every camera near its given position meanwhile, since frames and stretches with few matches would drift off.
    A frame without matches keeps its given pose, moved along with the window (extra.csv). Each window is scored as
    given and as saved."""
    import pycolmap
    seqs = parse_seqs(a.seqs, a.frames)
    info = {n: (t, c) for n, t, c in read_frames(a.frames, set(seqs))}
    gts = {s: load_gt(a.gt, a.match, s) for s in seqs}
    db = patiently(pycolmap.Database.open, a.db)
    table = []
    for s in seqs:
        root = f"{a.models}/{a.prefix}{s}"
        files = sorted(glob.glob(f"{a.poses}/{s}/*.csv"), key=lambda f: int(os.path.basename(f)[:-4]))
        if not files:
            print(f"{s}: no poses in {a.poses}/{s}")
            continue
        shutil.rmtree(root, ignore_errors=True)
        for f in files:
            rows = [r for r in csv.DictReader(open(f)) if r["name"] in info]
            if len(rows) < 3:
                print(f"{s} window {os.path.basename(f)[:-4]}: only {len(rows)} of its frames are ours, skipped")
                continue
            given = {r["name"]: row_pose(r) for r in rows}
            centre = {n: -R.T @ t for n, (R, t) in given.items()}
            rec, n_before, missing = map_from_poses(db, rows, a)
            names, C, R = model_poses(rec, info)
            out = f"{root}/{int(os.path.basename(f)[:-4])}"
            os.makedirs(out)
            rec.write(out)
            left, Rl, tl = poses_left(rows, names, C)
            extra = [[n] + [f"{v:.9f}" for v in r.ravel()] + [f"{v:.9f}" for v in t] for n, r, t in zip(left, Rl, tl)]
            if extra:
                with open(f"{out}/extra.csv", "w", newline="") as fh:
                    w = csv.writer(fh)
                    w.writerow(["name"] + POSE_COLS)
                    w.writerows(extra)
            ev0 = evaluate_model(list(given), np.array([centre[n] for n in given]),
                                 np.array([given[n][0].T for n in given]), info, gts, 1)
            ev1 = evaluate_model(names, C, R, info, gts, 1) if len(names) >= 3 else None
            ts = [info[r["name"]][0] for r in rows]
            table.append((s, int(os.path.basename(f)[:-4]), min(ts), max(ts), len(rows), len(left), rec.num_points3D(),
                          ev0["ate"] * UNIT_M if ev0 else float("nan"), ev1["ate"] * UNIT_M if ev1 else float("nan"),
                          float(np.median(ev0["rot"])) if ev0 else float("nan"),
                          float(np.median(ev1["rot"])) if ev1 else float("nan")))
            r = table[-1]
            print(f"{s} window {r[1]}: {r[2]:.1f}-{r[3]:.1f} s, {r[4]} frames ({r[5]} without matches), {r[6]} points, "
                  f"ATE {r[7]:.3f} m as given, {r[8]:.3f} m as saved, rotation {r[9]:.2f} and {r[10]:.2f} deg")
    db.close()
    os.makedirs(a.out, exist_ok=True)
    with open(f"{a.out}/{a.name}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["clip", "window", "t0", "t1", "frames", "without_matches", "points", "ate_given_m", "ate_saved_m",
                    "rot_given_deg", "rot_saved_deg"])
        w.writerows([list(r[:2]) + [f"{v:.4f}" if isinstance(v, float) else v for v in r[2:]] for r in table])
    if table:
        g, r = np.array([x[7] for x in table]), np.array([x[8] for x in table])
        line = (f"== {a.name}: {len(table)} windows of {len({x[0] for x in table})} clips, median ATE {np.nanmedian(g):.3f} m "
                f"as given, {np.nanmedian(r):.3f} m as saved; over 1 m: {int((g > 1).sum())} as given, "
                f"{int((r > 1).sum())} as saved")
        print(line)
        with open(f"{a.out}/{a.name}.txt", "w") as f:
            f.write(line + "\n")


def cmd_eval_poses(a):
    """Another method's camera poses of whole maps, scored exactly like merge's: for example LoopMap on all players of
    a round at once (loopmap_windows.py plan --whole round), to compare with our merge. Each CSV (name, r00..r22, tx,
    ty, tz: world to camera, any origin and scale) is one map. --save_poses writes them for refine."""
    seqs = parse_seqs(a.seqs, a.frames)
    info = {n: (t, c) for n, t, c in read_frames(a.frames, set(seqs))}
    gts = {s: load_gt(a.gt, a.match, s) for s in seqs}
    results, subs, truth, saved = [], [], [], []
    for k, f in enumerate(a.poses):
        rows = [r for r in csv.DictReader(open(f)) if r["name"] in info]
        pose = {r["name"]: row_pose(r) for r in rows}
        names = sorted(pose, key=lambda n: (seq_of(n), info[n][0]))
        if len(names) < 3:
            print(f"{f}: only {len(names)} of its frames are ours, skipped")
            continue
        C = np.array([-pose[n][0].T @ pose[n][1] for n in names])
        ev = evaluate_model(names, C, np.array([pose[n][0].T for n in names]), info, gts, a.min_frames)
        if ev:
            ev["dir"], ev["points"] = f, 0
            results.append((ev, np.zeros((0, 3)), np.zeros((0, 3))))
        subs.append({"names": names, "C": C})
        truth.append(np.full((len(names), 3), np.nan))
        for s in {seq_of(n) for n in names}:
            sel = [i for i, n in enumerate(names) if seq_of(n) == s]
            P, _, ok = gt_at(gts[s], np.array([info[names[i]][0] for i in sel]))
            truth[-1][sel] = np.where(ok[:, None], P * UNIT_M, np.nan)
        saved += [[k, r["name"]] + [r[c] for c in POSE_COLS] for r in rows]
    write_report(a, seqs, info, gts, results)
    right, wrong, players, _, _ = placed(subs, list(range(len(subs))), [(1.0, np.eye(3), np.zeros(3))] * len(subs),
                                         truth, len(info))
    line = (f"  placed: {100 * right:.0f} % of all frames within 1 m of the truth and {100 * wrong:.0f} % more than 2 m "
            f"off, in the map with the most right frames ({players} players), laid on the truth by its largest "
            f"consistent part")
    print(line)
    with open(f"{a.out}/{a.name}.txt", "a") as f:
        f.write(line + "\n")
    if a.save_poses:
        with open(a.save_poses, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["group", "name"] + POSE_COLS)
            w.writerows(saved)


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
    p.add_argument("--drop_descriptors", action="store_true", help="delete them after matching: the database shrinks to a third")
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
    p.add_argument("--no_jump", action="store_true", help="refuse joins that make a player jump (no ground truth used)")
    p.add_argument("--smooth_witness", action="store_true",
                   help="with --no_jump: a player who walks on smoothly counts as a join's second witness")
    p.add_argument("--undo", action="store_true", help="with --no_jump: undo a join if more players then walk on smoothly")
    p.add_argument("--gap", type=float, default=5.0, help="--no_jump looks at a player's pieces at most this far apart (s)")
    p.add_argument("--inside", type=int, default=2, help="... also this many frames inside both pieces")
    p.add_argument("--speed_limit", type=float, default=2.0, help="... against this times the 90th-percentile speed")
    p.add_argument("--chain", action="store_true", help="first put one player's pieces that share frames together")
    p.add_argument("--cut", action="store_true", help="first split pieces where the player moves faster than --speed_limit")
    p.add_argument("--settle", action="store_true", help="then adjust all joins together (one Sim(3) per part of a piece)")
    p.add_argument("--vote", action="store_true", help="with --settle: leave out a join if more of the others fit without it")
    p.add_argument("--part", type=int, default=80, help="--settle: at most this many frames per part (20 s)")
    p.add_argument("--part_overlap", type=int, default=16, help="... and this many shared by neighbouring parts")
    p.add_argument("--repeats", type=int, default=0, help="also merge this many times without a random share of the joins")
    p.add_argument("--drop", type=float, default=0.1, help="... this share")
    p.add_argument("--jobs", type=int, default=1, help="... this many at a time (Linux)")
    p = sub.add_parser("eval_poses")
    p.add_argument("frames"), p.add_argument("gt"), p.add_argument("out"), p.add_argument("name"), p.add_argument("seqs")
    p.add_argument("poses", nargs="+", help="one CSV per map: name, r00..r22, tx, ty, tz")
    p.add_argument("--match", default="m01")
    p.add_argument("--min_frames", type=int, default=10)
    p.add_argument("--list_models", type=int, default=6)
    p.add_argument("--save_poses", help="CSV of these poses for refine")
    p = sub.add_parser("refine")
    p.add_argument("frames"), p.add_argument("gt"), p.add_argument("db"), p.add_argument("poses")
    p.add_argument("out"), p.add_argument("name"), p.add_argument("seqs")
    p.add_argument("--match", default="m01")
    p.add_argument("--min_players", type=int, default=2, help="refine only maps of at least this many players")
    p.add_argument("--min_matches", type=int, default=15)
    p.add_argument("--refinements", type=int, default=3)
    p.add_argument("--ba_iters", type=int, default=50)
    p.add_argument("--loss_px", type=float, default=2.0, help="scale of the robust (Cauchy) loss, in pixels")
    p.add_argument("--prior", type=float, default=0.0,
                   help="hold each camera near its merged position: a prior of this times the median distance to the "
                        "points (0: no prior)")
    p.add_argument("--save_poses", help="CSV of the refined maps' poses, for final_map.py")
    p.add_argument("--threads", type=int, default=-1)
    p.add_argument("--min_frames", type=int, default=10)
    p.add_argument("--list_models", type=int, default=6)
    p = sub.add_parser("posed")
    p.add_argument("frames"), p.add_argument("gt"), p.add_argument("db"), p.add_argument("poses")
    p.add_argument("models"), p.add_argument("out"), p.add_argument("name"), p.add_argument("seqs")
    p.add_argument("--prefix", default="solo_loopmap_", help="writes <models>/<prefix><clip>/<k>/, for merge --prefix")
    p.add_argument("--match", default="m01")
    p.add_argument("--min_matches", type=int, default=15)
    p.add_argument("--refinements", type=int, default=2, help="rounds of bundle adjustment per window; 0 keeps the poses")
    p.add_argument("--ba_iters", type=int, default=50)
    p.add_argument("--loss_px", type=float, default=2.0)
    p.add_argument("--prior", type=float, default=0.01,
                   help="hold each camera near its given position: a prior of this times the median distance to the points")
    p.add_argument("--threads", type=int, default=-1)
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
