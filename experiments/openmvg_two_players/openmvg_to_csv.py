# Usage: python3 openmvg_to_csv.py sfm.json out.csv
# sfm.json: an OpenMVG reconstruction converted with  openMVG_main_ConvertSfM_DataFormat -i sfm_data.bin -o sfm.json -V -E
# The pictures must be named devil_f001140.jpg (player, underscore, f, frame number). Writes name,x,y,z with name
# as devil/f001140.jpg and (x, y, z) the camera centre, which score_colmap.py reads.
import json, sys, re
d = json.load(open(sys.argv[1]))
def find(o, key):                      # first value of `key` anywhere inside o
    if isinstance(o, dict):
        if key in o: return o[key]
        for v in o.values():
            r = find(v, key)
            if r is not None: return r
    elif isinstance(o, list):
        for v in o:
            r = find(v, key)
            if r is not None: return r
    return None
centre = {}
for e in d.get("extrinsics", []):
    c = find(e["value"], "center")
    if c is not None: centre[e["key"]] = c
rows, nviews = [], len(d.get("views", []))
for v in d.get("views", []):
    data = v["value"]
    fn, pose = find(data, "filename"), find(data, "id_pose")
    if fn is None or pose not in centre: continue
    m = re.match(r"([A-Za-z0-9]+)_f(\d+)\.jpg", fn.split("/")[-1])
    if m: rows.append(f"{m.group(1)}/f{m.group(2)}.jpg,{centre[pose][0]},{centre[pose][1]},{centre[pose][2]}")
open(sys.argv[2], "w").write("\n".join(rows) + "\n")
print(f"{len(rows)} of {nviews} pictures have a camera position")
