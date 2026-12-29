# loopmap_windows.py: LoopMap on our frames, one window at a time, so that mpov.py can merge the players' LoopMap maps.
#   plan   cut each player's frames (mpov.py frames, 4 per second) into windows of at most --size frames; neighbouring
#          windows share at least --overlap frames, which ties them exactly in the merge. More than --gap seconds
#          without a frame (a scoped view) starts a new window. --whole clip makes no windows: LoopMap then sees a
#          player's whole clip at once, so nothing has to be put together again. --whole round gives it all players of a
#          round at once (window 0 of "r03_all"), as a comparison for the merge.
#   run    LoopMap on every window that is not done yet: <out>/<clip>/<k>.csv holds one row per frame, its name and
#          world-to-camera rotation and translation (r00..r22, tx, ty, tz; LoopMap's own origin and scale), and the focal
#          length LoopMap estimated, in pixels of a 960-pixel-wide image (the true one is 360). With --depth 2,
#          <out>/<clip>/<k>_depth.npz also keeps the depth of every 2nd pixel in both directions, in the same scale as
#          the translations, for the 3D map (final_map.py).
#          <out>/jobs.csv: frames, seconds and GPU memory of every window. Run it again to continue a stopped run.
#   check  which windows are done
# run needs only the frames folder, the plan, a GPU, LoopMap (github.com/facebookresearch/loopmap) and its checkpoint, so
# it can run on another machine: copy the frames folder and the plan there, and the <out> folder back. Don't name <out>
# just loopmap: Python could then find that folder instead of the package.
# Usage:
#   python loopmap_windows.py plan ~/cs2/mpov/frames ~/cs2/mpov/loopmap_windows.csv [--clips r03,r07] [--whole clip]
#   python loopmap_windows.py run ~/cs2/mpov/frames ~/cs2/mpov/loopmap_windows.csv ~/cs2/mpov/loopmap_poses model.safetensors
#   python loopmap_windows.py check ~/cs2/mpov/loopmap_windows.csv ~/cs2/mpov/loopmap_poses
# GPU memory by LoopMap's own table (its images are larger than ours): 8 GB for 100 frames, 32 GB for 500, 42 GB for
# 2,000; with --low_vram 12 GB for 500. Our longest clip has 431 frames, our longest round 2,901. Try one window first with
# --limit 1. It also runs on a Mac's own GPU (about 11 GB for 80 frames); without installing LoopMap, put
# PYTHONPATH=<its repository> in front.
import argparse
import csv
import glob
import os
import sys
import time

import numpy as np

COLS = ["name"] + [f"r{i}{j}" for i in range(3) for j in range(3)] + ["tx", "ty", "tz", "f"]


def read_plan(path):
    """{(clip, window): [frame names in time order]}"""
    out = {}
    for r in csv.DictReader(open(path)):
        out.setdefault((r["clip"], int(r["window"])), []).append(r["name"])
    return out


def cmd_plan(a):
    want = a.clips.split(",") if a.clips else None
    rows, sizes, whole = [], [], {}
    for f in sorted(glob.glob(f"{a.frames}/*/frames.csv")):
        clip = os.path.basename(os.path.dirname(f))
        if want and not any(clip == w or clip.startswith(w + "_") for w in want):
            continue
        fr = sorted((float(r["t"]), r["name"]) for r in csv.DictReader(open(f)))
        if a.whole:
            whole.setdefault(clip if a.whole == "clip" else clip.split("_")[0] + "_all", []).extend(fr)
            continue
        parts, k = [[]], 0
        for t, n in fr:                            # split where frames are missing
            if parts[-1] and t - parts[-1][-1][0] > a.gap:
                parts.append([])
            parts[-1].append((t, n))
        for part in parts:
            n = len(part)
            if n < a.min_frames:
                continue
            count = 1 if n <= a.size else int(np.ceil((n - a.overlap) / (a.size - a.overlap)))
            for s in np.round(np.linspace(0, max(n - a.size, 0), count)).astype(int):
                win = part[s:s + a.size]
                rows += [(clip, k, f"{t:.3f}", name) for t, name in win]
                sizes.append(len(win))
                k += 1
    for clip, fr in whole.items():
        rows += [(clip, 0, f"{t:.3f}", name) for t, name in fr]
        sizes.append(len(fr))
    with open(a.plan, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["clip", "window", "t", "name"])
        w.writerows(rows)
    print(f"{len(sizes)} windows of {min(sizes)} to {max(sizes)} frames, {len({r[3] for r in rows})} different frames "
          f"of {len({r[3].split('/')[0] for r in rows})} clips -> {a.plan}")


def cmd_run(a):
    import torch
    from loopmap.inference import LoopMapper, load_images
    plan = read_plan(a.plan)
    todo = [k for k in plan if not os.path.exists(f"{a.out}/{k[0]}/{k[1]}.csv")]
    if a.clips:
        want = a.clips.split(",")
        todo = [k for k in todo if any(k[0] == w or k[0].startswith(w + "_") for w in want)]
    if a.limit:
        todo = todo[:a.limit]
    missing = [n for k in todo for n in plan[k] if not os.path.exists(f"{a.frames}/{n}")]
    if missing:
        sys.exit(f"{len(missing)} frames are missing in {a.frames}, for example {missing[0]}")
    print(f"{len(plan)} windows, {len(todo)} to do")
    os.makedirs(a.out, exist_ok=True)
    dev = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    kw = {"accelerate": "low_vram"} if a.low_vram else {"accelerate": "off"} if a.plain else {}
    mapper = LoopMapper.from_checkpoint(a.checkpoint, device=dev, **kw)
    failed = 0
    for clip, k in todo:
        names = plan[(clip, k)]
        t0 = time.time()
        if dev == "cuda":
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
        elif dev == "mps":
            torch.mps.empty_cache()
        try:
            batch = load_images([f"{a.frames}/{n}" for n in names], long_side=a.long_side, resize_policy="strict")
            res = mapper.loop(batch).primary
            c2w, K = (x.cpu().numpy().astype(float) for x in (res.camera_to_world, res.intrinsics))
            size, depth = tuple(res.depth.shape[-2:]), None
            if a.depth:                            # without --depth only the cameras leave the GPU
                depth = res.depth[:, a.depth // 2::a.depth, a.depth // 2::a.depth].float().cpu().numpy()
            del res
            status = "ok"
        except RuntimeError as e:                  # torch's out-of-memory error is a RuntimeError
            status, failed = "out of memory" if "memory" in str(e).lower() else "failed", failed + 1
            print(f"{clip} window {k}: {status}: {str(e).splitlines()[0][:160]}")
        gib = (torch.cuda.max_memory_reserved() if dev == "cuda" else
               torch.mps.driver_allocated_memory() if dev == "mps" else 0) / 2 ** 30
        if status == "ok":
            focal = K[:, 0, 0] * 960 / a.long_side
            if len(c2w) != len(names) or not np.isfinite(c2w).all():
                sys.exit(f"{clip} window {k}: LoopMap gave {len(c2w)} poses for {len(names)} frames, or not finite ones")
            os.makedirs(f"{a.out}/{clip}", exist_ok=True)
            if depth is not None:                  # before the CSV, which marks the window as done
                np.savez_compressed(f"{a.out}/{clip}/{k}_depth.npz", names=np.array(names), size=np.array(size), step=a.depth,
                                    depth=np.clip(depth, 0, 6e4).astype(np.float16))
            tmp = f"{a.out}/{clip}/{k}.tmp"
            with open(tmp, "w", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(COLS)
                for n, m, f in zip(names, c2w, focal):
                    R = m[:3, :3].T
                    w.writerow([n] + [f"{v:.9f}" for v in R.ravel()] + [f"{v:.9f}" for v in -R @ m[:3, 3]] + [f"{f:.2f}"])
            os.replace(tmp, f"{a.out}/{clip}/{k}.csv")
        new = not os.path.exists(f"{a.out}/jobs.csv")
        with open(f"{a.out}/jobs.csv", "a", newline="") as fh:
            w = csv.writer(fh)
            if new:
                w.writerow(["clip", "window", "frames", "status", "seconds", "gpu_gib_reserved", "low_vram", "long_side"])
            w.writerow([clip, k, len(names), status, f"{time.time() - t0:.1f}", f"{gib:.2f}", int(a.low_vram), a.long_side])
        print(f"{clip} window {k}: {len(names)} frames, {status}, {time.time() - t0:.0f} s, {gib:.1f} GiB of GPU memory",
              flush=True)
    print(f"done: {len(todo) - failed} windows, {failed} failed")
    if failed:
        sys.exit(1)


def cmd_check(a):
    plan = read_plan(a.plan)
    done = [k for k in plan if os.path.exists(f"{a.out}/{k[0]}/{k[1]}.csv")]
    print(f"{len(done)} of {len(plan)} windows done")
    left = [k for k in plan if k not in set(done)]
    if left:
        print("not done: " + ", ".join(f"{c} {k}" for c, k in left[:20]) + (" ..." if len(left) > 20 else ""))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("frames"), p.add_argument("plan")
    p.add_argument("--clips", help="rounds or clips, comma-separated (default: all)")
    p.add_argument("--size", type=int, default=80)
    p.add_argument("--overlap", type=int, default=16)
    p.add_argument("--gap", type=float, default=2.0)
    p.add_argument("--min_frames", type=int, default=10)
    p.add_argument("--whole", choices=["clip", "round"], help="no windows: every whole clip, or every whole round, at once")
    p = sub.add_parser("run")
    p.add_argument("frames"), p.add_argument("plan"), p.add_argument("out"), p.add_argument("checkpoint")
    p.add_argument("--clips", help="only these rounds or clips, comma-separated")
    p.add_argument("--limit", type=int, default=0, help="at most this many windows, for a test")
    p.add_argument("--long_side", type=int, default=512, help="image width given to LoopMap, a multiple of 16")
    p.add_argument("--low_vram", action="store_true", help="LoopMap's low-memory mode, for small GPUs")
    p.add_argument("--plain", action="store_true", help="without LoopMap's own GPU code (slower, more memory), if that fails")
    p.add_argument("--depth", type=int, default=0, help="also save the depth of every so many-th pixel (0: don't)")
    p = sub.add_parser("check")
    p.add_argument("plan"), p.add_argument("out")
    a = ap.parse_args()
    globals()["cmd_" + a.cmd](a)
