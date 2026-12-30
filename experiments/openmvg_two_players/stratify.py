# Usage: python3 stratify.py aligned_paths.csv NAME:flags.csv [NAME:flags.csv ...]
# Splits the error of every estimated camera position by what the game says was happening at that moment
# (flags from gt_round.py): clean, smoke/fire/HE close by (hazard), flashed (blinded), hit in the last second.
# A frame can be in several groups. "any trouble" = hazard, flashed or hit.
import sys, csv, numpy as np
flags = {}
for a in sys.argv[2:]:
    name, path = a.split(":", 1)
    d = {k: [] for k in ("t", "clean", "hazard", "flashed", "hit")}
    for r in csv.DictReader(open(path)):
        for k in d: d[k].append(float(r[k]))
    flags[name] = {k: np.array(v) for k, v in d.items()}
rows = list(csv.DictReader(open(sys.argv[1])))
P = np.array([r["player"] for r in rows]); T = np.array([float(r["t_s"]) for r in rows]); E = np.array([float(r["error_m"]) for r in rows])
F = {k: np.zeros(len(rows), bool) for k in ("clean", "hazard", "flashed", "hit")}
for n, fl in flags.items():
    m = P == n
    idx = np.clip(np.searchsorted(fl["t"], T[m]), 0, len(fl["t"]) - 1)
    for k in F: F[k][m] = fl[k][idx] > 0.5
F["any trouble"] = F["hazard"] | F["flashed"] | F["hit"]
def line(label, m, base):
    if m.sum() == 0: return f"{label:<26}{0:>7}"
    return f"{label:<26}{m.sum():>7}{100 * m.sum() / base.sum():>8.0f} %{np.sqrt((E[m] ** 2).mean()):>10.2f}{np.median(E[m]):>10.2f}{E[m].max():>9.1f}"
print(f"{'frames':<26}{'count':>7}{'share':>10}{'RMSE m':>10}{'median m':>10}{'worst m':>9}")
for n in list(flags) + ["ALL"]:
    sel = np.ones(len(rows), bool) if n == "ALL" else P == n
    print(f"-- {n}")
    print(line("all frames", sel, sel))
    for k in ("clean", "any trouble", "hazard", "flashed", "hit"):
        print(line(k, sel & F[k], sel))
