# run.py: the final run. All ten players of a round in one map, for rounds 8 and 4, with scores and pictures for the
# report, then the comparisons. It runs on a Linux machine with an NVIDIA GPU prepared by setup.sh; start.sh starts it.
#   start.sh                 everything that is not done yet: the same line continues a stopped run
#   start.sh fuse_ draw_     only the steps whose names start like this, done or not
#   start.sh --list          every step with its command, without running anything
# First it tries every program on 20 seconds of three players (folder test/), so that a problem shows within minutes and
# not in the middle of the night. Then the steps run in the order of this file, several at a time where the processor
# allows it; one that fails is tried once more. status.txt gets a line per step with its key numbers, logs/<step>.log
# everything it printed.
# CORES=<n> in front limits the processor cores (default: all this machine gives us), GPU=<n> chooses the GPU.
#
# The method (fixed before the run, no choice is made by looking at the true paths):
#   1. LoopMap turns each player's whole clip into camera poses and depth; our SIFT matches refine it (posed_)
#   2. the players' maps are joined where the matches between them agree, no player may jump, then all joins are adjusted
#      together, and a join that most others contradict is left out (final_)
#   3. one bundle adjustment of all ten players (refined_)
#   4. every picture's depth goes into that map: the 3D map and the pictures (fuse_, draw_, viewer_, movie_)
# Comparisons: the same without the checks and with one after the other added (v1_ to v4_), and with only one half of the
# no-jump check (v5_, v6_), each repeated 40 times without a random tenth of the joins; LoopMap on windows of 20 s, or on
# all ten players at once; our own SIFT maps instead of LoopMap (seqsift: matches close in time only, sift: all matches).
# Names: r07 is round 8 and r03 is round 4, because the files count the rounds already played.
import csv
import fcntl
import glob
import os
import re
import subprocess
import sys
import tarfile
import time

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY, CODE = f"{W}/fast/env/bin/python", f"{W}/code"    # fast/ is on the machine's own disk, see setup.sh
MP, LW, FM, MC = ([PY, f"{CODE}/{f}.py"] for f in ("mpov", "loopmap_windows", "final_map", "map_checks"))
WEIGHTS = f"{W}/weights/model.safetensors"
SIFT, SEQ, TEST = "fast/sift.db", "fast/seq.db", f"{W}/fast/test.db"     # the matches; for each set of solo maps its own
ROUNDS = {"r07": "round 8", "r03": "round 4"}
PLAYERS = ["T_devil110", "T_berty", "T_f0rz1k", "T_logga", "T_urugvay",
           "CT_allganja", "CT_esco", "CT_uvuvwevwe", "CT_escq", "CT_vovchik"]
CLIPS = {r: [f"{r}_{p}" for p in PLAYERS] for r in ROUNDS}
SETS = {**{r: [r] for r in ROUNDS}, "all": list(ROUNDS)}
CHECK = ["--cut", "--no_jump"]
VARIANTS = {"v1": ("joined without checks", []), "v2": ("+ no player may jump", CHECK),
            "v3": ("+ all joins together", CHECK + ["--settle"]), "v4": ("+ vote", CHECK + ["--settle", "--vote"]),
            "v5": ("maps cut, jumps allowed", CHECK[:1]), "v6": ("no jumps, maps not cut", CHECK[1:])}
KEY = re.compile(r"main model:|^== |placed:|repeats, |settled |outvoted|window \d+:|^done:|SIFT:|3D map:|^drew|^movie|^viewer"
                 r"|^packed|Error|error:|out of memory")
LIST = "--list" in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith("-")]


# ---------------------------------------------------------------------------------------------------------- machine
def cores():
    """How many cores we may really use: a rented container sees all cores of its host, but gets only a share."""
    n = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count()
    try:
        quota, period = open("/sys/fs/cgroup/cpu.max").read().split()
        n = min(n, max(1, int(quota) // int(period))) if quota != "max" else n
    except (OSError, ValueError):
        pass
    if os.environ.get("RUNPOD_CPU_COUNT", "").isdigit():
        n = min(n, int(os.environ["RUNPOD_CPU_COUNT"]))
    return int(os.environ.get("CORES") or n)


def memory():
    """GB of main memory we may use."""
    n = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30
    for f in ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
        try:
            n = min(n, int(open(f).read()) / 2 ** 30)
        except (OSError, ValueError):
            pass
    if os.environ.get("RUNPOD_MEM_GB", "").isdigit():
        n = min(n, int(os.environ["RUNPOD_MEM_GB"]))
    return n


def gpu():
    """Index, free and total memory (GB) and name of the GPU to use."""
    out = subprocess.run(["nvidia-smi", "--query-gpu=index,memory.free,memory.total,name", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True).stdout
    cards = [line.split(", ") for line in out.strip().splitlines()]
    want = os.environ.get("GPU") or os.environ.get("CUDA_VISIBLE_DEVICES", "").split(",")[0]
    mine = [c for c in cards if c[0] == want] or sorted(cards, key=lambda c: -float(c[1]))
    if not mine:
        sys.exit("nvidia-smi shows no GPU")
    return int(mine[0][0]), float(mine[0][1]) / 1024, float(mine[0][2]) / 1024, mine[0][3]


def log(text):
    line = time.strftime("%d %b %H:%M ") + text
    print(line, flush=True)
    with open(f"{W}/status.txt", "a") as f:
        f.write(line + "\n")


# --------------------------------------------------------------------------------------------------------- scheduler
STEPS = []


def step(name, cmd, needs=(), cores=1, gb=3, gpu=False, where=".", threads=None):
    """One command. needs: steps that must be done before. cores and gb: what it uses, so that not too much runs at once.
    threads: for the maths libraries, if not the same as cores (a merge with several processes)."""
    STEPS.append({"name": name, "cmd": [str(c) for c in cmd], "needs": list(needs), "cores": min(cores, CORES), "gb": gb,
                  "gpu": gpu, "where": where, "threads": threads or cores})
    return name


def run_steps():
    """Runs the steps in their order, as many at a time as cores and memory allow, one on the GPU. A step that fails is
    tried once more; if that fails, too, the steps that need it are left out and the others go on. Returns the names that
    did not work."""
    todo, state, live = list(STEPS), {}, []
    names = {s["name"] for s in todo}
    STEPS.clear()
    for s in list(todo):
        done = os.path.exists(f"done/{s['name']}")
        if (not any(s["name"].startswith(o) for o in ONLY)) if ONLY else done:
            todo.remove(s)
            state[s["name"]] = "ok"
    if LIST:
        for s in todo:
            print(f"{s['name']}\t{' '.join(s['cmd']).replace(W + '/', '')}")
        return []
    total = len(todo)
    while todo or live:
        for s in list(todo):
            bad = [n for n in s["needs"] if state.get(n) == "failed"]
            if bad:
                todo.remove(s)
                state[s["name"]] = "failed"
                log(f"left out {s['name']}: {bad[0]} did not work")
                continue
            if any(n in names and n not in state for n in s["needs"]) or (s["gpu"] and any(x["gpu"] for x, _, _ in live)):
                continue
            if live and (sum(x["cores"] for x, _, _ in live) + s["cores"] > CORES or
                         sum(x["gb"] for x, _, _ in live) + s["gb"] > MEMORY):
                break                                            # it is next: nothing less important may take its place
            todo.remove(s)
            env = dict(ENV, OMP_NUM_THREADS=str(s["threads"]), OPENBLAS_NUM_THREADS=str(s["threads"]))
            with open(f"logs/{s['name']}.log", "a" if s.get("again") else "w") as out:
                live.append((s, time.time(), subprocess.Popen(s["cmd"], env=env, cwd=s["where"], stdin=subprocess.DEVNULL,
                                                              stdout=out, stderr=subprocess.STDOUT)))
        time.sleep(0.5)
        for x in [x for x in live if x[2].poll() is not None]:
            live.remove(x)
            s, start, p = x
            minutes, again = (time.time() - start) / 60, p.returncode != 0 and not s.get("again")
            if again:
                todo.insert(0, dict(s, again=True))
            else:
                state[s["name"]] = "failed" if p.returncode else "ok"
            if p.returncode == 0:
                open(f"done/{s['name']}", "w").close()
            log(f"{'FAILED' if p.returncode else 'ok'} {s['name']}, {minutes:.1f} min " + (
                "(trying it once more)" if again else f"({total - len(todo) - len(live)} of {total})"))
            with open("times.csv", "a") as f:
                f.write(f"{s['name']},{minutes:.2f},{s['cores']},{p.returncode}\n")
            lines = open(f"logs/{s['name']}.log", errors="replace").read().replace("\r", "\n").strip().splitlines()
            for line in ([v for v in lines if KEY.search(v)] or lines)[-3:]:
                log("      " + line.strip()[:240])
    return [n for n, v in state.items() if v == "failed"]


# -------------------------------------------------------------------------------------------------------------- steps
def merge(name, kind, seqs, options, db=SIFT, repeats=0, jobs=1):
    return MP + ["merge", "frames", "gt", db, "models", "eval", name, seqs, "--prefix", f"{kind}_", "--save_poses",
                 f"poses/{name}.csv", *options, *(["--repeats", repeats, "--jobs", jobs] if repeats else [])]


def refine(name, poses, seqs, db=SIFT, threads=4, *more):
    # held loosely: after the merge a player can still be a metre or two off, and a tight hold makes the path wavy there
    return MP + ["refine", "frames", "gt", db, f"poses/{poses}.csv", "eval", name, seqs, "--prior", "0.1", "--save_poses",
                 f"poses/{name}.csv", "--threads", threads, *more]


def pictures(name, poses, needs, films=True):
    """The 3D map of one poses file, and everything drawn from it."""
    m = f"figures/{name}.npz"
    first = step(f"fuse_{name}", FM + ["fuse", "frames", "gt", "loopmap_clips", f"poses/{poses}.csv", m], needs, 1, 9)
    out = [step(f"draw_{name}", FM + ["draw", m, f"figures/{name}"], [first], 1, 9)]
    if films:
        out += [step(f"draw_{name}_dark", FM + ["draw", m, f"figures/{name}_dark", "--dark"], [first], 1, 9),
                step(f"viewer_{name}", FM + ["viewer", m, f"figures/{name}.html"], [first], 1, 4),
                step(f"movie_{name}", FM + ["movie", m, f"figures/{name}.mp4"], [first], 2, 9)]
    return out


def trial():
    """Every program once, on the first 20 s of three players who start together. Finds out, too, whether LoopMap's fast
    mode works on this GPU; without it LoopMap runs in its plain mode."""
    clips = [f"r07_{p}" for p in PLAYERS[1:5:2]] + ["r07_T_devil110"]
    if not LIST and not os.path.exists("test/clips.csv"):
        for d in ("eval", "poses", "models", "figures"):
            os.makedirs(f"test/{d}", exist_ok=True)
        for c in clips:
            os.makedirs(f"test/frames/{c}", exist_ok=True)
            rows = list(csv.DictReader(open(f"frames/{c}/frames.csv")))[:80]
            with open(f"test/frames/{c}/frames.csv", "w", newline="") as f:
                w = csv.DictWriter(f, rows[0].keys())
                w.writeheader()
                w.writerows(rows)
            for r in rows:
                if not os.path.lexists(f"test/frames/{r['name']}"):
                    os.symlink(f"{W}/frames/{r['name']}", f"test/frames/{r['name']}")
        if not os.path.lexists("test/gt"):
            os.symlink(f"{W}/gt", "test/gt")
        subprocess.run(LW + ["plan", "test/frames", "test/clips.csv", "--whole", "clip"], check=True, env=ENV)
    if LIST or not os.path.exists("loopmap_mode"):
        for mode in (LOW,) if LOW else ([], ["--plain"]):
            if mode == ["--plain"] and not LIST:
                log("LoopMap's fast mode does not work here; trying its plain mode")
            step("test_loop" + ("_plain" if "--plain" in mode else ""),
                 LW + ["run", "frames", "clips.csv", "loopmap_clips", WEIGHTS, "--depth", "2", *mode], gpu=True, where="test")
            if not run_steps() and not LIST:
                with open("loopmap_mode", "w") as f:
                    f.write(" ".join(mode))
                break
        else:
            if not LIST:
                return False
    n = CORES
    a = step("test_retrieval", MP + ["retrieval", "frames", "retr.npz"], gpu=True, where="test")
    a = step("test_pairs", MP + ["pairs", "frames", "pairs.txt", "--retrieval", "retr.npz", "--quad", "3"], [a], where="test")
    a = step("test_sift", MP + ["sift", "frames", TEST, "pairs.txt", "--threads", n, "--drop_descriptors"], [a], n, where="test")
    a = step("test_filter", MP + ["filter", TEST], [a], where="test")
    b = step("test_posed", MP + ["posed", "frames", "gt", TEST, "loopmap_clips", "models", "eval", "posed", "all", "--prefix",
                                 "loopclip_", "--threads", n], [a], n, where="test")
    c = step("test_map", MP + ["map", "frames", TEST, f"models/sift_{clips[0]}", clips[0], "--mapper", "incremental",
                               "--threads", n], [b], n, where="test")
    b = step("test_merge", merge("final", "loopclip", "all", VARIANTS["v4"][1], TEST, 2, 2), [c], 2, where="test", threads=1)
    b = step("test_refine", refine("refined", "final", "all", TEST, n, "--min_players", "1"), [b], n, where="test")
    m = "figures/map.npz"
    b = step("test_fuse", FM + ["fuse", "frames", "gt", "loopmap_clips", "poses/refined.csv", m], [b], where="test")
    step("test_draw", FM + ["draw", m, "figures/map", "--width", "1200"], [b], where="test")
    step("test_viewer", FM + ["viewer", m, "figures/map.html"], [b], where="test")
    step("test_movie", FM + ["movie", m, "figures/map.mp4", "--width", "640", "--speed", "4"], [b], where="test")
    step("test_steps", FM + ["steps", "frames", "gt", "figures/steps.png", "Joined=poses/final.csv", "Refined=poses/refined.csv"],
         [b], where="test")
    return not run_steps()


def everything():
    mode = open("loopmap_mode").read().split() if os.path.exists("loopmap_mode") else []
    half, few = max(1, CORES // 2), min(4, CORES)

    # 1. LoopMap on every player's whole clip, and the matches between all pictures
    a = step("retrieval", MP + ["retrieval", "frames", "retr.npz"], (), 2, 6, True)      # short, and then the processor has work
    clips = step("loop_clips", LW + ["run", "frames", "clips.csv", "loopmap_clips", WEIGHTS, "--depth", "2", *mode], (), 2, 12, True)
    a = step("pairs", MP + ["pairs", "frames", "pairs.txt", "--retrieval", "retr.npz", "--quad", "3"], [a])
    n = max(1, CORES - 2)
    a = step("sift", MP + ["sift", "frames", SIFT, "pairs.txt", "--threads", n, "--drop_descriptors"], [a], n, 10)
    db = step("filter", MP + ["filter", SIFT], [a])
    posed = {c: step(f"posed_loopclip_{c}", MP + ["posed", "frames", "gt", SIFT, "loopmap_clips", "models", "eval",
                                                  f"posed_loopclip_{c}", c, "--prefix", "loopclip_", "--threads", min(3, CORES)],
                     [clips, db], 3, 4) for r in ROUNDS for c in CLIPS[r]}
    of = lambda what, seqs: [what[c] for r in SETS[seqs] for c in CLIPS[r]]

    # 2. The result: one map per round, refined, and its pictures
    shown = []
    for r in ROUNDS:
        b = step(f"final_{r}", merge(f"final_{r}", "loopclip", r, VARIANTS["v4"][1]), of(posed, r), 1, 8)
        b = step(f"refined_{r}", refine(f"refined_{r}", f"final_{r}", r, SIFT, half), [b], half, 10)
        shown += pictures(f"map_{r}", f"refined_{r}", [b])
    one = {c: step(f"solo_loopclip_{c}", MP + ["eval", "frames", "gt", f"models/loopclip_{c}", "eval", f"solo_loopclip_{c}", c],
                   [posed[c]]) for c in posed}
    step("pack_main", [PY, f"{CODE}/run.py", "--pack=main"], shown + list(one.values()), 1, 2)

    # 3. Both rounds in one map
    b = step("final_all", merge("final_all", "loopclip", "all", VARIANTS["v4"][1]), of(posed, "all"), 1, 14)
    b = step("refined_all", refine("refined_all", "final_all", "all", SIFT, half), [b], half, 18)
    pictures("map_all", "refined_all", [b])

    # 4. What each part of the method changes, over 40 repeats (v6 needs maps in several pieces, LoopMap's are in one)
    for s in SETS:
        for v, (_, options) in list(VARIANTS.items())[:5]:
            step(f"{v}_loopclip_{s}", merge(f"{v}_loopclip_{s}", "loopclip", s, options, repeats=40, jobs=few), of(posed, s), few,
                 16 if s == "all" else 10, threads=1)
        step(f"steps_{s}", FM + ["steps", "frames", "gt", f"figures/steps_{s}.png", f"Joined without checks=poses/v1_loopclip_{s}.csv",
                                 f"No player may jump=poses/v2_loopclip_{s}.csv", f"All joins together, vote=poses/final_{s}.csv",
                                 f"Refined=poses/refined_{s}.csv", "--columns", "4"],
             [f"v1_loopclip_{s}", f"v2_loopclip_{s}", f"refined_{s}"])
    for r in ROUNDS:
        pictures(f"before_{r}", f"v1_loopclip_{r}", [f"v1_loopclip_{r}"], films=False)

    # 5. LoopMap in windows of 20 s, put together per player, and LoopMap on all ten players of a round at once
    a = step("loop_windows", LW + ["run", "frames", "windows.csv", "loopmap_windows", WEIGHTS, *mode], [clips], 2, 12, True)
    win = {c: step(f"posed_loopwin_{c}", MP + ["posed", "frames", "gt", SIFT, "loopmap_windows", "models", "eval",
                                               f"posed_loopwin_{c}", c, "--prefix", "loopwin_", "--threads", min(3, CORES)],
                   [a, db], 3, 4) for c in posed}
    for r in ROUNDS:
        for v in ("v1", "v4"):
            step(f"{v}_loopwin_{r}", merge(f"{v}_loopwin_{r}", "loopwin", r, ["--chain", *VARIANTS[v][1]], repeats=40, jobs=few),
                 of(win, r), few, 10, threads=1)
    line = " ".join(LW + ["run", "frames", "rounds.csv", "loopmap_rounds", WEIGHTS])
    a = step("loop_rounds", ["bash", "-c", f"{line} {' '.join(mode)} || {line} --low_vram"], [clips], 2, 40, True)
    for r in ROUNDS:
        step(f"loopround_{r}", MP + ["eval_poses", "frames", "gt", "eval", f"loopround_{r}", r, f"loopmap_rounds/{r}_all/0.csv",
                                     "--save_poses", f"poses/loopround_{r}.csv"], [a])

    # 6. Our own SIFT maps in place of LoopMap: matches close in time only (a copy of the matches without the others), then all
    copy = f"import sqlite3; sqlite3.connect('{SIFT}').backup(sqlite3.connect('{SEQ}'))"
    a = step("seq_db", ["bash", "-c", f'{PY} -c "{copy}" && {" ".join(MP)} filter {SEQ} --loop_min 1000000000'], [db])
    for kind, base, need in (("seqsift", SEQ, a), ("sift", SIFT, db)):
        made = {c: step(f"model_{kind}_{c}", MP + ["map", "frames", base, f"models/{kind}_{c}", c, "--mapper", "incremental",
                                                   "--max_minutes", "60", "--threads", min(3, CORES)], [need], 3, 4) for c in posed}
        one.update({f"{kind}_{c}": step(f"solo_{kind}_{c}", MP + ["eval", "frames", "gt", f"models/{kind}_{c}", "eval",
                                                                   f"solo_{kind}_{c}", c], [made[c]]) for c in posed})
        for s in SETS if kind == "seqsift" else ROUNDS:
            for v in VARIANTS if kind == "seqsift" else ("v1", "v4", "v6"):
                step(f"{v}_{kind}_{s}", merge(f"{v}_{kind}_{s}", kind, s, VARIANTS[v][1], base, 40, few), of(made, s), few,
                     16 if s == "all" else 10, threads=1)
            if s != "all":
                step(f"refined_{kind}_{s}", refine(f"refined_{kind}_{s}", f"v4_{kind}_{s}", s, base, half), [f"v4_{kind}_{s}"], half, 10)
    return run_steps()


# ------------------------------------------------------------------------------------------------------------ results
def table():
    """RESULTS.txt: the numbers for the report."""
    out = [f"Results of the final run, {time.strftime('%d %B %Y, %H:%M')}", open("machine.txt").read().strip(), ""]
    names = {"refined": "the final map", "final": "before the bundle adjustment"}
    for s, what in (*ROUNDS.items(), ("all", "both rounds in one map")):
        runs = [f"{k}_{s}" for k in names] + [f"{v}_loopclip_{s}" for v in VARIANTS] + [
            f"v4_loopwin_{s}", f"loopround_{s}", f"v4_seqsift_{s}", f"refined_seqsift_{s}", f"v4_sift_{s}", f"refined_sift_{s}"]
        runs = [r for r in runs if os.path.exists(f"eval/{r}_paths.csv")]
        if runs:
            got = subprocess.run(MC + ["windows", "eval", "gt", *runs, "--out", f"eval/windows_{s}.csv"], capture_output=True, text=True)
            out += [f"== {what}: share of the pictures placed, ATE of the whole map; each 20 s of a player alone: median ATE, how many "
                    f"are over 1 m, and the error of 1 s of movement", got.stdout.rstrip() or got.stderr[-600:], ""]
    runs = [f"solo_{k}_{{clip}}" for k in ("loopclip", "seqsift", "sift") if glob.glob(f"eval/solo_{k}_*_paths.csv")]
    if runs:
        got = subprocess.run(MC + ["windows", "eval", "gt", *runs, "--out", "eval/windows_solo.csv"], capture_output=True, text=True)
        out += ["== each player alone (LoopMap on the whole clip, our SIFT with matches close in time, our SIFT with all matches)",
                got.stdout.rstrip() or got.stderr[-600:], ""]
    rows = []
    for f in sorted(glob.glob("eval/v*_repeats.csv")):
        r = [(float(x["ate_m_largest_map"]), float(x["largest_map"]), float(x["right"])) for x in csv.DictReader(open(f))]
        ate = sorted(x[0] for x in r)
        q = [ate[min(len(ate) - 1, int(p * len(ate)))] for p in (0.1, 0.5, 0.9)]
        v, kind, s = os.path.basename(f)[:-12].split("_")
        rows.append((kind, list(SETS).index(s), v, f"{kind:9s} {ROUNDS.get(s, 'both'):8s} {VARIANTS[v][0]:24s} {q[0]:6.2f} {q[1]:6.2f} {q[2]:6.2f} m "
                     f"{100 * sum(x < 3 for x in ate) / len(ate):4.0f} % {100 * sorted(x[1] for x in r)[len(r) // 2]:4.0f} % "
                     f"{100 * sorted(x[2] for x in r)[len(r) // 2]:4.0f} %"))
    if rows:
        out += ["== repeats without a random tenth of the joins: ATE of the largest map (10, 50 and 90 % of the repeats), how often it is "
                "under 3 m, then the median share of the pictures in the largest map and within 1 m of the truth"] + [x[-1] for x in sorted(rows)]
    with open("RESULTS.txt", "w") as f:
        f.write("\n".join(out) + "\n")


def pack(what):
    """The files to send back: first the maps of the two rounds, at the end everything. What is only needed to draw the
    pictures again from other angles goes into a file of its own."""
    table()
    small = ["RESULTS.txt", "machine.txt", "status.txt", "times.csv"] + sorted(glob.glob("logs/*.log")) + sorted(glob.glob("poses/*.csv")) + [
        f for f in sorted(glob.glob("eval/*")) if not f.endswith(".ply")] + [
        f for f in sorted(glob.glob("figures/*")) if not f.endswith((".npz", ".ply"))] + sorted(glob.glob("loopmap_*/jobs.csv"))
    name = f"results_{what}.tar.gz"
    with tarfile.open(name + ".tmp", "w:gz") as t:
        for f in small:
            t.add(f)
    os.replace(name + ".tmp", name)
    print(f"packed {name}: {len(small)} files, {os.path.getsize(name) / 1e6:.0f} MB")
    big = sorted(glob.glob("figures/map_*.npz")) + sorted(glob.glob("loopmap_*/*/*.csv")) + sorted(glob.glob("loopmap_clips/*/*_depth.npz"))
    with tarfile.open("maps_and_depth.tar.tmp", "w") as t:
        for f in big:
            t.add(f)
    os.replace("maps_and_depth.tar.tmp", "maps_and_depth.tar")
    print(f"packed maps_and_depth.tar: {len(big)} files, {os.path.getsize('maps_and_depth.tar') / 1e6:.0f} MB")
    log(f"RESULTS {'OF THE TWO ROUNDS ' if what == 'main' else ''}READY: {W}/{name}")


# --------------------------------------------------------------------------------------------------------------- main
os.chdir(W)
pack_what = [a.split("=")[1] for a in sys.argv if a.startswith("--pack=")]
if pack_what:
    pack(pack_what[0])
    sys.exit()
CARD, FREE, TOTAL, NAME = (0, 48.0, 48.0, "") if LIST else gpu()
CORES, MEMORY = cores(), 0.9 * memory()
LOW = ["--low_vram"] if FREE < 20 else []
ENV = dict(os.environ, CUDA_DEVICE_ORDER="PCI_BUS_ID", CUDA_VISIBLE_DEVICES=str(CARD), PYTHONUNBUFFERED="1",
           PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True", TORCH_HOME=f"{W}/cache/torch", HF_HOME=f"{W}/cache/hf",
           MPLCONFIGDIR=f"{W}/cache/matplotlib")
if LIST:
    trial()
    everything()
    sys.exit()
if not os.path.exists(PY):
    sys.exit("Run setup.sh again: this machine's own disk was emptied")
lock = open("fast/lock", "w")
try:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError:
    sys.exit("It is already running: see status.txt")
for d in ("done", "logs", "models", "eval", "poses", "figures", "cache"):
    os.makedirs(d, exist_ok=True)
for f, made in ((SIFT, ("sift", "filter")), (SEQ, ("seq_db",))):         # gone with the machine's own disk: make them again
    for name in made:
        if not os.path.exists(f) and os.path.exists(f"done/{name}"):
            os.remove(f"done/{name}")
machine = f"{NAME}, {FREE:.0f} of {TOTAL:.0f} GB free; {CORES} processor cores, {MEMORY:.0f} GB of memory"
with open("machine.txt", "w") as f:
    f.write(machine + "\n")
log(f"start: {machine}")
if not ONLY:
    if not trial():
        log("STOPPED: the short test did not work, so the long run was not started. Please send the folder logs/ and status.txt.")
        sys.exit(1)
    log("the short test worked; now the whole run")
for plan, more in (("clips", ["--whole", "clip"]), ("windows", []), ("rounds", ["--whole", "round"])):
    if not os.path.exists(f"{plan}.csv"):
        subprocess.run(LW + ["plan", "frames", f"{plan}.csv", *more], check=True, env=ENV)
bad = everything()
if not ONLY:
    pack("all")
    log(f"all steps done{', without ' + ', '.join(bad) if bad else ''}. Send back results_all.tar.gz and maps_and_depth.tar, then this "
        "machine can be stopped.")
