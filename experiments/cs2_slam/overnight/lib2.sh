# lib2.sh: the jobs of the second overnight run: masks for the HUD and the players, scene cuts, two players in one
# map, and poses for a dense reconstruction. run_night2.sh sources lib.sh (the first run's jobs), then this file.
M=$C/masks

# Runs on clipBC and clipCB (two players' clips played one after the other) are scored with merge_eval.py instead
# of row.py: their ground truth jumps from one player to the other, and row.py would count that jump as path.
eval "$(declare -f score | sed '1s/^score /score_orig /')"
score() {
  case "$1" in
    clipBC_*|clipCB_*) score_merge "$@" ;;
    *) score_orig "$@" ;;
  esac
}
score_merge() {
  conda activate cs2eval
  cd "$C" || return 1
  local clip=${1%%_*}
  python retime.py "results/$1.txt" "$2" "results/$1_sec.txt" $3 || return 1
  evo_ape tum "${clip}_gt.tum" "results/$1_sec.txt" --align --correct_scale --t_max_diff 0.02 --plot_mode xy --no_warnings --save_plot "results/$1.pdf" --save_results "results/$1.zip" > /dev/null || return 1
  python merge_eval.py "$clip" "$1"
}

# hud_mask <clip with the HUD> <clean clip of the same moments>: masks/<clip>_hud.png and a preview
hud_mask() {
  conda activate vggt-slam
  cd "$C" || return 1
  mkdir -p "$M"
  python hud_mask.py "$1_frames" "$2_frames" "$M/$1_hud"
}

# player_masks <clip>: masks/<clip>_players/, one mask per frame
player_masks() {
  conda activate vggt-slam
  cd "$C" || return 1
  python player_masks.py "$1_frames" "$M/$1_players"
}

# dpvo_masked <clip> <run> <fps> <loop or -> <mask for every frame or -> <folder of per-frame masks or ->
# DPVO (or DPV-SLAM with loop) placing no patches on the masks; needs patch_dpvo_mask.py
dpvo_masked() {
  if [ "$5" != - ]; then test -f "$5" || { echo "No mask $5"; return 1; }; export DPVO_MASK="$5"; fi
  if [ "$6" != - ]; then test -d "$6" || { echo "No masks in $6"; return 1; }; export DPVO_MASK_DIR="$6"; fi
  dpvo "$1" "$2" "$3" "$4"
}

# orb_masked <clip> <run> <fps> <mask>: ORB-SLAM3 ignoring keypoints on the mask; needs patch_orbslam3_mask.py
orb_masked() {
  test -f "$4" || { echo "No mask $4"; return 1; }
  export ORB_SLAM3_MASK="$4"
  orb "$1" "$2" "$3"
  local rc=$?
  grep -q "cs2 mask" "$R/$2_log.txt" || { echo "ORB-SLAM3 did not report the mask: was it rebuilt after patch_orbslam3_mask.py?"; return 1; }
  return $rc
}

# detect_cuts <clip>...: the strongest frame-to-frame changes of each clip, also in results/cuts.txt
detect_cuts() {
  conda activate vggt-slam
  cd "$C" || return 1
  python cuts.py detect "$@" | tee results/cuts.txt
  return "${PIPESTATUS[0]}"
}

# split_cut <clip>: <clip>a and <clip>b, the two sides of its cut, each with its own frames and ground truth
split_cut() {
  conda activate vggt-slam
  cd "$C" || return 1
  python cuts.py split "$1"
}

# concat <new clip> <first clip> <second clip>: the two clips as one sequence, for the two-player map test
concat() {
  conda activate cs2eval
  cd "$C" || return 1
  python concat_clips.py "$1" "$2" "$3"
}

# merge_summary: every run on the two-player sequences, also in results/merge.txt
merge_summary() {
  conda activate cs2eval
  cd "$C" || return 1
  local f run
  for f in results/clipBC_*_sec.txt results/clipCB_*_sec.txt; do
    [ -f "$f" ] || continue
    run=$(basename "$f" _sec.txt)
    python merge_eval.py "${run%%_*}" "$run"
  done | tee results/merge.txt
}

# colmap_export <clip> <gt or a run>: the poses as a COLMAP text model in ~/cs2/colmap/
colmap_export() {
  conda activate cs2eval
  cd "$C" || return 1
  mkdir -p colmap
  if [ "$2" = gt ]; then
    python tum_to_colmap.py "$1_gt.tum" "$1_frames" "colmap/$1_gt"
  else
    python tum_to_colmap.py "results/$2_sec.txt" "$1_frames" "colmap/$2" --align "$1_gt.tum"
  fi
}

# report2: REPORT.txt for this run, copied to D:\cs2data\night2 together with the HUD mask previews
report2() {
  local c f j
  {
    echo "Second overnight run report, updated $(date '+%Y-%m-%d %H:%M')"
    echo; echo "== Jobs (time finished, job, result, minutes) =="; cat "$O/status.tsv"
    echo; echo "== HUD and player masks =="
    grep -h -E "frame offset|region x|WARNING|players in" "$O"/logs/masks_*.log 2>/dev/null
    echo; echo "== Results, one line per run =="
    for f in "$O"/logs/*.log; do case "$f" in */rows_*) ;; *) grep -h ": Tracked" "$f";; esac; done
    echo; echo "== Masks in use (count of runs) =="
    grep -h "cs2 mask" "$O"/logs/*.log "$R"/*_hudmask*_log.txt 2>/dev/null | sort | uniq -c
    echo; echo "== ORB-SLAM3 maps started =="
    grep -H "maps started" "$O"/logs/*.log 2>/dev/null | sed "s|^$O/logs/||"
    echo; echo "== Scene cuts =="
    cat "$R/cuts.txt" 2>/dev/null; grep -h "^clipD2" "$O"/logs/split_*.log 2>/dev/null
    echo; echo "== Two players in one map =="
    grep -h -E "in this map|nothing to compare" "$O"/logs/clipBC_*.log "$O"/logs/clipCB_*.log 2>/dev/null
    echo; echo "== Same stretches =="
    for c in clipA clipB clipC clipD clip1 clipC2 clipD2 clipD2a clipD2b; do cat "$R/span_$c.txt" 2>/dev/null; done
    echo; echo "== Poses for reconstruction =="; grep -h "^Wrote" "$O"/logs/colmap_*.log 2>/dev/null
    echo; echo "== Failed jobs: last 25 lines of each log =="
    awk -F'\t' '$3 == "failed" || $3 == "timeout" {print $2}' "$O/status.tsv" | sort -u | while read -r j; do echo "--- $j"; tail -25 "$O/logs/$j.log"; done
    echo; echo "== Disk D: =="; df -h /mnt/d | tail -1
  } > "$O/REPORT.txt" 2>&1
  mkdir -p /mnt/d/cs2data/night2 2>/dev/null && cp "$O/REPORT.txt" "$O/status.tsv" /mnt/d/cs2data/night2/ 2>/dev/null
  cp "$M"/*_preview.jpg /mnt/d/cs2data/night2/ 2>/dev/null
  return 0
}
