import glob, os, re, subprocess, statistics as st
os.chdir(os.path.expanduser("~/cs2"))
for clip in ["clip1","clipA","clipC2","clipC","clipD2","clipD"]:
    runs = sorted(os.path.basename(f)[:-8] for f in glob.glob(f"results/{clip}_*_big.txt"))
    if not runs: continue
    out = subprocess.run(["python3","score.py",clip]+runs,capture_output=True,text=True).stdout
    g = {}
    for line in out.splitlines():
        p = line.split()
        try: ate = float(p[-1]); cov = float(p[2])
        except (ValueError, IndexError): continue
        g.setdefault(re.sub(r"_r\d+$","",p[0]),[]).append((ate,cov))
    print(f"\n{clip}")
    for k,v in g.items():
        a=[x[0] for x in v]; c=[x[1] for x in v]
        print(f"  {k:22s} n={len(v)}  ATE median {st.median(a):.2f}% (min {min(a):.2f}, max {max(a):.2f})  map length median {st.median(c):.1f} s")
