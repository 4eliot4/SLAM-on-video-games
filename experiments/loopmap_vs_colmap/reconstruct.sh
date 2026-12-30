#!/usr/bin/env bash
set -euo pipefail
cd /workspace/vamr/mirage
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3
py=../../.venv/bin/python
for d in long pieces refined; do
  if [[ -e "$d" ]]; then echo "Preserving existing $d. See mirage/README.md for individual stages."; exit 1; fi
done
mkdir long pieces refined
cd long
for stage in long match_long fit merge evaluate; do "$py" "../$stage.py"; done
cd ../pieces
"$py" ../split.py
cd ../refined
"$py" ../stitch.py
for stage in match_long fit joint evaluate compare export; do "$py" "../$stage.py"; done
"$py" ../preview2.py visual
"$py" ../compact.py visual
