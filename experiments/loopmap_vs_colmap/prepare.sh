#!/usr/bin/env bash
set -euo pipefail
cd /workspace/vamr
mkdir -p bench/gt /tmp/vamrfast
cp plan.json bench/plan.json
ids=()
while read -r label unused steam end; do
    test -s "data/m01_r03_${label}_clean.avi" || { echo "Missing video for $label"; exit 1; }
    ids+=("$steam:$label")
done < r03.txt
gt_env/bin/python gt_round.py data/m01_de_mirage.dem 19680 26784 bench/gt m01_r03 "${ids[@]}"
cp weights/loopmap/model.safetensors /tmp/vamrfast/
.venv/bin/python preload.py
while read -r label unused steam end; do
    test -f "/tmp/vamrfast/$label/ready" || { echo "Incomplete frame cache for $label"; exit 1; }
done < r03.txt
