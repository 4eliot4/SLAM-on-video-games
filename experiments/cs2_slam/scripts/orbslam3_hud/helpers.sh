biggest() { awk '$1+0>0{if(!a)a=$1;b=$1} END{printf "longest map: %.1f s (from %.1f to %.1f s)\n",(b-a)/1e9,a/1e9,b/1e9}' "$1"; }
# run_orb <frames name, e.g. clipA> <run name, e.g. clipA_plain_r1>
run_orb() {
  cd ~/cs2 && python3 make_rgb_list.py $1_frames 15 > rgb.txt || return 1
  cd ~/ORB_SLAM3 && ./Examples/Monocular/mono_tum Vocabulary/ORBvoc.txt ${ORB_YAML:-$HOME/cs2/cs2_orb.yaml} ~/cs2 > ~/cs2/results/$2_log.txt 2>&1
  cp KeyFrameTrajectory.txt ~/cs2/results/$2.txt
  cp KeyFrameTrajectoryBiggestMap.txt ~/cs2/results/$2_big.txt
  echo "$2: maps started: $(grep -c 'New Map created' ~/cs2/results/$2_log.txt)"
  biggest ~/cs2/results/$2_big.txt
  grep -h "cs2 mask" ~/cs2/results/$2_log.txt | head -1
  cd ~/cs2
}
