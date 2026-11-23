#!/bin/bash
# timing_check.sh: is there a constant delay between the video frames and the ground truth?
# Scores one precise run (ORB-SLAM3's biggest map works well) with small time offsets.
# The smallest rmse should be at 0; at -0.033 the frames show the game 33 ms before their timestamps.
# Usage, from ~/cs2 with cs2eval active: bash timing_check.sh clip1 results/clip1_orbslam3big_sec.txt
clip=${1:?usage: bash timing_check.sh <clip> <run_sec.txt>}
run=${2:?usage: bash timing_check.sh <clip> <run_sec.txt>}
for o in -0.067 -0.033 0 0.033 0.067; do
  echo "t_offset $o"
  evo_ape tum "${clip}_gt.tum" "$run" --align --correct_scale --t_max_diff 0.02 --t_offset $o --no_warnings | grep rmse
done
