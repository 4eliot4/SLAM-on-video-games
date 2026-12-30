# span.py: the error of every run over the same stretch of the clip, so that runs that tracked
# different parts of it can be compared fairly. Each stretch is END (from 0 s) or START:END, in seconds.
# Usage, from ~/cs2: python span.py clip1 27.4 69.1 31.1:65.3 69.1:111
import sys, glob, json, os, subprocess, tempfile, zipfile
import numpy as np

clip = sys.argv[1]
stretches = [tuple(float(v) for v in s.split(":")) if ":" in s else (0.0, float(s)) for s in sys.argv[2:]]
gt = np.loadtxt(f"{clip}_gt.tum")
tmp = tempfile.mkdtemp()
for start, end in stretches:
    for f in sorted(glob.glob(f"results/{clip}_*_sec.txt")):
        run = os.path.basename(f)[: -len("_sec.txt")]
        name = f"{run}, {start:g} to {end:g} s"
        est = np.loadtxt(f, ndmin=2)
        est = est[(est[:, 0] >= start) & (est[:, 0] <= end)]
        if len(est) < 3:
            print(f"{name}: fewer than 3 poses, skipped")
            continue
        np.savetxt(f"{tmp}/crop.txt", est, fmt="%.6f")
        done = subprocess.run(["evo_ape", "tum", f"{clip}_gt.tum", f"{tmp}/crop.txt", "--align", "--correct_scale",
                               "--t_max_diff", "0.02", "--no_warnings", "--save_results", f"{tmp}/crop.zip"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if done.returncode or not os.path.exists(f"{tmp}/crop.zip"):
            print(f"{name}: evo_ape failed")
            continue
        with zipfile.ZipFile(f"{tmp}/crop.zip") as z:
            rmse = json.loads(z.read("stats.json"))["rmse"]
        os.remove(f"{tmp}/crop.zip")
        inside = (gt[:, 0] >= est[0, 0]) & (gt[:, 0] <= est[-1, 0])
        length = np.linalg.norm(np.diff(gt[inside, 1:4], axis=0), axis=1).sum()
        if length < 1:
            print(f"{name}: the player did not move, so there is no path to compare with")
            continue
        print(f"{name}: ATE {100 * rmse / length:.2f} % of path "
              f"(rmse {rmse:.1f} of {length:.0f} units; poses from {est[0, 0]:.1f} to {est[-1, 0]:.1f} s)")
