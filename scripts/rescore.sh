#!/bin/bash
# rescore.sh: score every saved run of a clip again, for example after shift_gt.py changed the ground truth.
# Usage, from ~/cs2 with the cs2eval environment active: bash rescore.sh clip1
clip=${1:?usage: bash rescore.sh <clip>}
for f in results/${clip}_*_sec.txt; do
  r=$(basename "$f" _sec.txt)
  if evo_ape tum "${clip}_gt.tum" "$f" --align --correct_scale --t_max_diff 0.02 --plot_mode xy --no_warnings \
      --save_plot "results/$r.pdf" --save_results "results/$r.zip" > /dev/null 2>&1; then
    echo "rescored $r"
  else
    echo "FAILED $r"
  fi
done
