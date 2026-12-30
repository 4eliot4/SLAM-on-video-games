# lib.sh: the jobs of the overnight run. run_overnight.sh runs each job in its own bash with this file sourced.
C=$HOME/cs2
R=$C/results
O=${O:-$C/overnight}
source "$HOME/miniconda3/etc/profile.d/conda.sh"

gpu_start() { nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -l 1 > "$R/$1_gpu.log" 2>/dev/null & GPU_PID=$!; }
gpu_stop() { kill "$GPU_PID" 2>/dev/null; wait "$GPU_PID" 2>/dev/null; return 0; }

# score <run> <divisor> [first frame]: put the run on the ground-truth clock, score it with evo, print its results line
score() {
  conda activate cs2eval
  cd "$C" || return 1
  local clip=${1%%_*}
  python retime.py "results/$1.txt" "$2" "results/$1_sec.txt" $3 || return 1
  evo_ape tum "${clip}_gt.tum" "results/$1_sec.txt" --align --correct_scale --t_max_diff 0.02 --plot_mode xy --no_warnings --save_plot "results/$1.pdf" --save_results "results/$1.zip" > /dev/null || return 1
  python row.py "$1"
}

# prep_clip <clip> <video in ~/cs2/clips> <fps>: a 960x540 video and its frames, as in runbook step B6
prep_clip() {
  cd "$C" || return 1
  local n
  n=$(ls "$1_frames" 2>/dev/null | wc -l)
  if [ "$n" -gt 100 ]; then echo "$1: $n frames already there"; return 0; fi
  ffmpeg -nostdin -y -loglevel error -i "clips/$2" -vf "fps=$3,scale=960:540" -an "$1_${3}fps.mp4" || return 1
  mkdir -p "$1_frames"
  ffmpeg -nostdin -y -loglevel error -i "$1_${3}fps.mp4" "$1_frames/%06d.png" || return 1
  echo "$1: $(ls "$1_frames" | wc -l) frames"
}

# Ground truth. Every file is shifted by 2/60 s (runbook H6), because each frame shows the game 33 ms early.
# gt_same <clip>: same player and ticks as clip 1 (B2), so the same ground truth
gt_same() { conda activate cs2eval; cd "$C" && cp clip1_gt_raw.tum "$1_gt_raw.tum" && python shift_gt.py "$1"; }
# gt_copy <clip> <other clip>: same ground truth as another clip
gt_copy() { conda activate cs2eval; cd "$C" && cp "$2_gt_raw.tum" "$1_gt_raw.tum" && python shift_gt.py "$1"; }
# gt_player <clip> <part of the player name> <start tick> <end tick>
gt_player() {
  conda activate cs2eval; cd "$C" || return 1
  local name
  name=$(python find_player.py m01.dem "$3" "$2") || return 1
  python gt_from_demo.py m01.dem "$name" de_mirage "$3" "$4" "$1" || return 1
  mv "$1_gt.tum" "$1_gt_raw.tum" && python shift_gt.py "$1"
}
# gt_switch <clip>: clips D and D2, the enemy until tick 24838, then DEVIL 110 from tick 24839 (30.0 s in)
gt_switch() {
  conda activate cs2eval; cd "$C" || return 1
  local enemy
  enemy=$(python find_player.py m01.dem 23000 uvuvwevwe) || return 1
  python gt_from_demo.py m01.dem "$enemy" de_mirage 22919 24838 dpart1 || return 1
  python gt_from_demo.py m01.dem "DEVIL 110" de_mirage 24839 26759 dpart2 || return 1
  { cat dpart1_gt.tum; awk '{ $1 = sprintf("%.6f", $1 + 30.0); print }' dpart2_gt.tum; } > "$1_gt_raw.tum"
  rm -f dpart1_gt.tum dpart2_gt.tum
  python shift_gt.py "$1"
}

# dpvo <clip> <run> <fps> [loop]: DPVO, or DPV-SLAM with "loop" (runbook D4, D8)
dpvo() {
  conda activate dpvo; cd "$HOME/DPVO" || return 1
  local opts="" rc
  if [ "$4" = loop ]; then opts="--opts LOOP_CLOSURE True"; fi
  rm -f "saved_trajectories/$2.txt"
  gpu_start "$2"; SECONDS=0
  python demo.py --imagedir="$C/$1_frames" --calib=calib/cs2_960x540.txt --stride=1 --save_trajectory --name "$2" $opts
  rc=$?; echo $SECONDS > "$R/$2_seconds.txt"; gpu_stop
  [ $rc -eq 0 ] || return $rc
  cp "saved_trajectories/$2.txt" "$R/$2.txt" && score "$2" "$3"
}

# mast3r <clip> <run> [calib]: MASt3R-SLAM (runbook E3, E4). Its times assume 30 fps, hence 0.5 for 15 fps frames.
mast3r() {
  conda activate mast3r-slam; cd "$HOME/MASt3R-SLAM" || return 1
  local opts="" rc
  if [ "$3" = calib ]; then opts="--calib config/intrinsics_cs2.yaml"; fi
  rm -rf "logs/$2"
  gpu_start "$2"; SECONDS=0
  python main.py --dataset "$C/$1_frames" --config config/base.yaml $opts --save-as "$2" --no-viz
  rc=$?; echo $SECONDS > "$R/$2_seconds.txt"; gpu_stop
  [ $rc -eq 0 ] || return $rc
  cp "logs/$2/$1_frames.txt" "$R/$2.txt" && score "$2" 0.5
}

# vggt <clip> <run> <fps>: VGGT-SLAM 2.0 (runbook F2), again with --submap_size 4 if 8 runs out of GPU memory
vggt() {
  conda activate vggt-slam; cd "$HOME/VGGT-SLAM" || return 1
  local sub rc=1
  for sub in 8 4; do
    gpu_start "$2"; SECONDS=0
    python main.py --image_folder "$C/$1_frames" --max_loops 1 --submap_size $sub --log_results --skip_dense_log --log_path "$R/$2.txt" 2>&1 | tee "$R/$2_vggt.log"
    rc=${PIPESTATUS[0]}; echo $SECONDS > "$R/$2_seconds.txt"; gpu_stop
    if [ $rc -eq 0 ]; then break; fi
    grep -qi "out of memory" "$R/$2_vggt.log" || return $rc
    echo "Out of GPU memory with --submap_size $sub"
  done
  [ $rc -eq 0 ] || return $rc
  score "$2" "$3" 1
}

# orb <clip> <run> <fps>: ORB-SLAM3 monocular (runbook G8 to G10). Saves <run> (its last map) and <run>big (its biggest map).
orb() {
  local seq="$C/orb_seq/$1" yaml="$C/cs2_orb.yaml"
  mkdir -p "$seq"; ln -sfn "$C/$1_frames" "$seq/frames"
  (cd "$seq" && python3 "$C/make_rgb_list.py" frames "$3" > rgb.txt) || return 1
  if [ "$3" = 30 ]; then sed 's/^Camera.fps: 15/Camera.fps: 30/' "$C/cs2_orb.yaml" > "$C/cs2_orb30.yaml"; yaml="$C/cs2_orb30.yaml"; fi
  conda deactivate; conda deactivate
  cd "$HOME/ORB_SLAM3" || return 1
  rm -f KeyFrameTrajectory.txt KeyFrameTrajectoryBiggestMap.txt
  ./Examples/Monocular/mono_tum Vocabulary/ORBvoc.txt "$yaml" "$seq" > "$R/$2_log.txt" 2>&1
  tail -4 "$R/$2_log.txt"
  test -f KeyFrameTrajectoryBiggestMap.txt || return 1
  cp KeyFrameTrajectory.txt "$R/$2.txt"; cp KeyFrameTrajectoryBiggestMap.txt "$R/$2big.txt"
  awk '/Images in the sequence/ {n=$5} /mean tracking time/ {print n * $4}' "$R/$2_log.txt" > "$R/$2_seconds.txt"
  cp "$R/$2_seconds.txt" "$R/$2big_seconds.txt"
  echo "maps started: $(grep -c 'New Map created' "$R/$2_log.txt")"
  score "$2" 1
  score "$2big" 1e9
}

# vipe <clip> <run>: ViPE's pose_only_long pipeline on the 15 fps video (runbook G3, G4); 4 to 6 h or more per clip
vipe() {
  conda activate cu128; cd "$HOME/vipe" || return 1
  export CUDA_HOME=$CONDA_PREFIX
  local rc
  gpu_start "$2"; SECONDS=0
  uv run vipe infer "$C/$1_15fps.mp4" -p pose_only_long -o "$C/vipe_results"
  rc=$?; echo $SECONDS > "$R/$2_seconds.txt"; gpu_stop
  [ $rc -eq 0 ] || return $rc
  conda activate cs2eval; cd "$C" || return 1
  python vipe_to_tum.py vipe_results "$1_15fps" 15 "results/$2_sec.txt" || return 1
  evo_ape tum "$1_gt.tum" "results/$2_sec.txt" --align --correct_scale --t_max_diff 0.02 --plot_mode xy --no_warnings --save_plot "results/$2.pdf" --save_results "results/$2.zip" > /dev/null || return 1
  python row.py "$2"
}

# stretches <clip> <stretch>...: every run of a clip on the same stretches (runbook H5)
stretches() {
  conda activate cs2eval; cd "$C" || return 1
  local clip=$1; shift
  python span.py "$clip" "$@" | tee "results/span_$clip.txt"
}

# all_rows: every run's full results line, as in runbook H1
all_rows() {
  conda activate cs2eval; cd "$C" || return 1
  for z in results/*.zip; do python row.py "$(basename "$z" .zip)"; done | tee results/h1_all.txt
}

# report: REPORT.txt with the job list, the results lines, the stretch tables and the end of every failed job's log
report() {
  {
    echo "Overnight run report, updated $(date '+%Y-%m-%d %H:%M')"
    echo; echo "== Jobs (time finished, job, result, minutes) =="; cat "$O/status.tsv"
    echo; echo "== Results, one line per run =="
    for f in "$O"/logs/*.log; do case "$f" in */rows_*) ;; *) grep -h ": Tracked" "$f";; esac; done
    echo; echo "== ORB-SLAM3 maps started, VGGT-SLAM keyframes per second =="
    grep -H "maps started" "$O"/logs/*.log 2>/dev/null; grep -H "Average FPS" "$R"/*_vggt.log 2>/dev/null
    echo; echo "== Same stretches =="; cat "$R"/span_*.txt 2>/dev/null
    echo; echo "== Failed jobs: last 25 lines of each log =="
    awk -F'\t' '$3 == "failed" || $3 == "timeout" {print $2}' "$O/status.tsv" | sort -u | while read -r j; do echo "--- $j"; tail -25 "$O/logs/$j.log"; done
    echo; echo "== Disk D: =="; df -h /mnt/d | tail -1
  } > "$O/REPORT.txt" 2>&1
  mkdir -p /mnt/d/cs2data/overnight 2>/dev/null && cp "$O/REPORT.txt" "$O/status.tsv" /mnt/d/cs2data/overnight/ 2>/dev/null
  return 0
}
