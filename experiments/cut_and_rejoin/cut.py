"""Cut every solo map where its path breaks, and write each piece as a COLMAP model of its own.
    cut.py <models in> <models out> [--gap SECONDS]
A break is a step more than 2x faster than the path's 90th-percentile step (break_check.py). With --gap, the map is
also cut where no frame was registered for longer than that. Only the estimated path is used, never the true one."""
import argparse
import glob
import os
import shutil

import numpy as np
import pycolmap

import break_check as bc

MIN_FRAMES = 10                        # mpov.py merge ignores smaller pieces too
p = argparse.ArgumentParser()
p.add_argument("src"), p.add_argument("dst"), p.add_argument("--gap", type=float, default=0)
a = p.parse_args()
shutil.rmtree(a.dst, ignore_errors=True)
for s in sorted(os.listdir(a.src)):
    n_out = 0
    for d in sorted(glob.glob(f"{a.src}/{s}/*/")):
        if not os.path.exists(f"{d}/images.bin"):
            continue
        rec = pycolmap.Reconstruction(d)
        im = sorted((i for i in rec.images.values() if i.has_pose), key=lambda i: i.name)
        if len(im) < MIN_FRAMES:
            continue
        names = [i.name for i in im]
        t = np.array([int(n.split("/t")[1][:6]) / 1000 for n in names])
        v, p90 = bc.speeds(t, np.array([i.projection_center() for i in im]))
        cut = set(np.where(v > bc.THRESHOLD * p90)[0].tolist())
        for i in sorted(cut):
            print(f"{s} map {os.path.basename(d[:-1])}: break between {t[i]:.2f} and {t[i + 1]:.2f} s, "
                  f"{v[i] / p90:.1f}x the usual top speed")
        if a.gap:
            for i in np.where(np.diff(t) > a.gap)[0].tolist():
                if i not in cut:
                    print(f"{s} map {os.path.basename(d[:-1])}: gap between {t[i]:.2f} and {t[i + 1]:.2f} s")
                cut.add(i)
        e = [0] + [i + 1 for i in sorted(cut)] + [len(t)]
        for x, y in zip(e[:-1], e[1:]):
            if y - x < MIN_FRAMES:
                print(f"{s} map {os.path.basename(d[:-1])}: {t[x]:.2f}-{t[y - 1]:.2f} s dropped ({y - x} frames)")
                continue
            out = f"{a.dst}/{s}/{n_out}"
            if len(e) == 2:
                shutil.copytree(d, out)
            else:
                keep = set(names[x:y])
                r = pycolmap.Reconstruction(d)
                for i in [i for i in r.images.values() if i.has_pose and i.name not in keep]:
                    r.deregister_frame(i.frame_id)
                os.makedirs(out)
                r.write(out)
            print(f"{s}/{n_out}: {t[x]:.2f}-{t[y - 1]:.2f} s, {y - x} frames")
            n_out += 1
