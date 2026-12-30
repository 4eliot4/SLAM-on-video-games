# vipe_to_tum.py: turn ViPE's pose output into a TUM trajectory with timestamps in seconds,
# and print the camera intrinsics ViPE estimated.
# Usage, from ~/cs2: python vipe_to_tum.py vipe_results clip1_15fps 15 results/clip1_vipe_sec.txt
import sys
import numpy as np
from scipy.spatial.transform import Rotation

out_dir, name, fps, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
d = np.load(f"{out_dir}/pose/{name}.npz")
T, t = d["data"], d["inds"] / fps  # camera-to-world 4x4 matrices and frame indices
q = Rotation.from_matrix(T[:, :3, :3]).as_quat()  # qx qy qz qw
np.savetxt(out, np.column_stack([t, T[:, :3, 3], q]), fmt="%.6f")
k = np.load(f"{out_dir}/intrinsics/{name}.npz")["data"]
print(len(t), "poses; median intrinsics (fx fy cx cy):", np.median(k, axis=0))
