import glob, os, re, sys, statistics as st, collections
R = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else '~/cs2/results')
groups = collections.defaultdict(list)
for big in sorted(glob.glob(R + '/*_big.txt')):
    name = os.path.basename(big)[:-8]
    m = re.match(r'(.+)_r\d+$', name)
    log = f'{R}/{name}_log.txt'
    if not m or not os.path.exists(log):
        continue
    t = []
    for l in open(big):
        try: t.append(float(l.split()[0]) / 1e9)
        except (ValueError, IndexError): pass
    text = open(log, errors='ignore').read()
    pts = [int(x) for x in re.findall(r'New Map created with (\d+) points', text)]
    groups[m.group(1)].append((max(t) - min(t) if t else 0.0, len(pts), text.count('Fail to track local map'),
                               st.mean(pts) if pts else 0.0))
print(f"{'condition':22} runs | longest map s: mean (min-max) | maps started | frames lost | points at start")
for g, rows in sorted(groups.items()):
    c = lambda i: [r[i] for r in rows]
    print(f"{g:22} {len(rows):4} | {st.mean(c(0)):6.1f} ({min(c(0)):.1f}-{max(c(0)):.1f}) | {st.mean(c(1)):6.1f} | {st.mean(c(2)):8.0f} | {st.mean(c(3)):6.0f}")
