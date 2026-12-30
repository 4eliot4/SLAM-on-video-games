set -eu
cd /workspace/final_run
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
while test -e /proc/20826; do sleep 2; done
test ! -f done/loop_rounds || exit 0
fast/env/bin/python -u code/check_round_camera.py
