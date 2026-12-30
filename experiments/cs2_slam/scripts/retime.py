# retime.py: put a trajectory on the ground-truth clock (seconds from the clip start).
# Usage: python retime.py <in> <divisor> <out> [first frame number]
# new time = (old time - first) / divisor; rows are sorted and repeated times dropped.
import sys
import numpy as np

est = np.loadtxt(sys.argv[1], ndmin=2)
first = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
est[:, 0] = (est[:, 0] - first) / float(sys.argv[2])
est = est[np.argsort(est[:, 0], kind="stable")]
est = est[np.concatenate([[True], np.diff(est[:, 0]) > 1e-6])]
np.savetxt(sys.argv[3], est, fmt="%.6f")
print(f"Wrote {sys.argv[3]}: {len(est)} poses from {est[0, 0]:.2f} s to {est[-1, 0]:.2f} s")
