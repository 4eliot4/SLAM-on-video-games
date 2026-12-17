# lib3.sh: the jobs of the third overnight run, offline mapping of several players' views of a round (structure from
# motion, scripts/mpov.py). Ours: each player is mapped alone, then the solo maps are merged where two pairs of pieces
# agree on the join. Baselines: all players of a round in one SfM, and two online systems, ORB-SLAM3 on a round's clips
# played one after the other and DPV-SLAM on each clip.
# run_night3.sh and setup_night3.sh source lib.sh (conda and $C), then this file. Everything goes to ~/cs2/mpov.
P=$C/mpov
CLIPS=${CLIPS:-/mnt/d/cs2data/clips}
PY=$C/sfmenv/bin/python
LABELS="T_devil110 T_berty T_f0rz1k T_logga T_urugvay CT_allganja CT_esco CT_uvuvwevwe CT_escq CT_vovchik"
IDS="76561198309127098:T_devil110 76561198041153890:T_berty 76561198025688718:T_f0rz1k 76561198141757104:T_logga
76561198854753551:T_urugvay 76561198449861232:CT_allganja 76561198932448625:CT_esco 76561198143016362:CT_uvuvwevwe
76561199144214770:CT_escq 76561199491006035:CT_vovchik"
ALL=$(for r in r03 r07; do for l in $LABELS; do printf '%s_%s ' "$r" "$l"; done; done)
ALLC=$(echo $ALL | tr ' ' ',')

# mp <subcommand> <arguments>: mpov.py in ~/cs2/sfmenv, a venv on top of the mast3r-slam env (PyTorch with CUDA)
mp() { conda activate mast3r-slam; "$PY" "$C/mpov.py" "$@"; }

# gt3: ground truth and per-tick flags of all ten players, rounds 4 (r03, ticks 19680-26784) and 8 (r07, 45129-52150)
gt3() {
  conda activate cs2eval
  python "$C/gt_round.py" "$C/m01.dem" 19680 26784 "$P/gt" m01_r03 $IDS || return 1
  python "$C/gt_round.py" "$C/m01.dem" 45129 52150 "$P/gt" m01_r07 $IDS
}

# frames3 <folder> <fps>: frames of all 20 clips from the end of the freeze time to 0.1 s before each player's death
# (then a recording shows the death cam and the killer's view), none scoped
frames3() { mp frames "$CLIPS" "$P/gt" "$P/$1" "$ALLC" --fps "$2"; }

# team3: the same cut of all 20 clips as MP4 (1920x1080, 60 fps) with ground truth per frame and a README, in
# D:\cs2data\team_clips, for the team to use instead of the full recordings; about 2.4 GB and 20 minutes
TEAM=${TEAM:-/mnt/d/cs2data/team_clips}
team3() { mp team_clips "$CLIPS" "$P/gt" "$TEAM" "$ALLC"; }

# retrieval3, pairs3: a DINOv2 descriptor per frame, then the frame pairs to match (neighbours in time, the 10 most
# similar frames of other players, 5 of the other round, 3 of the same player at least 5 s away).
# RETRIEVAL_MODEL=thumb swaps DINOv2 for tiny thumbnails, for tests without PyTorch.
retrieval3() { mp retrieval "$P/frames" "$P/retr.npz" --model "${RETRIEVAL_MODEL:-dinov2_vitb14}"; }
pairs3() { mp pairs "$P/frames" "$P/pairs.txt" --retrieval "$P/retr.npz" --quad 3; }

# features3 <sift|aliked|superpoint>: features and verified matches of every pair, in ~/cs2/mpov/<feature>.db
features3() {
  if [ "$1" = sift ]; then
    mp sift "$P/frames" "$P/sift.db" "$P/pairs.txt"
  else
    mp learned "$P/frames" "$P/$1.db" "$P/pairs.txt" "$P/cache_$1" --feature "$1"
  fi
}

# matchability3 <feature>: for pairs of frames of two players, the share with at least 30 verified matches (what the
# filter keeps) against the true distance and angle between the two cameras
matchability3() {
  mp matchability "$P/frames" "$P/gt" "$P/$1.db" "$P/pairs.txt" "$P/eval/match_$1" "match_$1" --min_inliers 30
}

# sfm <feature> <global|incremental> <clips> <run> <max minutes of mapping> [filter options, or none]: one map, scored.
# Clips are a round (r03), a clip (r03_T_berty) or all. Without options the filter uses its defaults.
sfm() {
  local feat=$1 mapper=$2 seqs=$3 run=$4 cap=$5
  shift 5
  if [ "$1" = none ]; then
    mp filter "$P/$feat.db" --restore || return 1
  else
    mp filter "$P/$feat.db" "$@" || return 1
  fi
  mp map "$P/frames" "$P/$feat.db" "$P/models/$run" "$seqs" --mapper "$mapper" --max_minutes "$cap" || return 1
  mp eval "$P/frames" "$P/gt" "$P/models/$run" "$P/eval" "$run" "$seqs"
}

# solo <feature> <clip>: one player's frames mapped alone (about 30 MB of model per clip, kept for merge3)
solo() { sfm "$1" incremental "$2" "solo_$1_$2" 20; }

# merge3 <feature> <clips> <run> [merge options]: ours, the solo maps of those clips (a round, or all) merged, scored.
# <run>_joins.txt says which pieces were joined and why; <run>_edges.csv checks every candidate join against the
# ground truth (for the report; the merge itself never uses it).
merge3() {
  local feat=$1 seqs=$2 run=$3
  shift 3
  mp merge "$P/frames" "$P/gt" "$P/$feat.db" "$P/models" "$P/eval" "$run" "$seqs" --prefix "solo_${feat}_" "$@"
}

# seq3 <clips>: those clips' 15 fps frames one after the other, in ~/cs2/mpov/seq/<clips>, for a SLAM system
seq3() { test -f "$P/seq/$1/index.csv" || mp concat "$P/frames15" "$P/seq/$1" "$1" --fps 15; }

# orb3 <clips> <run>: ORB-SLAM3 on those clips played one after the other at 15 fps. When the view jumps to the next
# player it loses track and starts a new map; it merges two maps when it recognizes a place. Scored: its biggest map,
# which our patch saves with SaveKeyFrameTrajectoryEuRoC, in nanoseconds (hence --divisor 1e9).
orb3() {
  local log=$P/slam/$2_log.txt
  seq3 "$1" || return 1
  mkdir -p "$P/slam"
  conda deactivate
  conda deactivate
  cd "$HOME/ORB_SLAM3" || return 1
  rm -f KeyFrameTrajectory.txt KeyFrameTrajectoryBiggestMap.txt
  ./Examples/Monocular/mono_tum Vocabulary/ORBvoc.txt "$C/cs2_orb.yaml" "$P/seq/$1" > "$log" 2>&1
  tail -3 "$log"
  test -f KeyFrameTrajectoryBiggestMap.txt || return 1
  cp KeyFrameTrajectoryBiggestMap.txt "$P/slam/$2.txt"
  cp KeyFrameTrajectory.txt "$P/slam/$2_last.txt"
  echo "maps started: $(grep -c 'New Map created' "$log"); lines about merging: $(grep -c -i 'merge' "$log")"
  grep -i 'merge' "$log" | sort | uniq -c | sort -rn | head -5
  mp eval_traj "$P/frames15" "$P/gt" "$P/seq/$1" "$P/slam/$2.txt" "$P/eval" "$2" "$1" --divisor 1e9
}

# rescore_orb3: scores the six ORB-SLAM3 runs again, without running them. Added after night 3, whose scoring read
# ORB-SLAM3's nanoseconds as seconds and so found no model. The round is in the run's name: orb_r07_r2 is round r07.
rescore_orb3() {
  local r
  for r in orb_r07 orb_r03 orb_r07_r2 orb_r03_r2 orb_r07_r3 orb_r03_r3; do
    mp eval_traj "$P/frames15" "$P/gt" "$P/seq/${r:4:3}" "$P/slam/$r.txt" "$P/eval" "$r" "${r:4:3}" --divisor 1e9 || return 1
  done
}

# dpvslam3 <clip> <run>: DPV-SLAM (DPVO with loop closure) on one clip at 15 fps, the online baseline per clip
dpvslam3() {
  seq3 "$1" || return 1
  mkdir -p "$P/slam"
  conda activate dpvo
  cd "$HOME/DPVO" || return 1
  rm -f "saved_trajectories/$2.txt"
  python demo.py --imagedir="$P/seq/$1/frames" --calib=calib/cs2_960x540.txt --stride=1 --save_trajectory --name "$2" \
    --opts LOOP_CLOSURE True || return 1
  cp "saved_trajectories/$2.txt" "$P/slam/$2.txt" || return 1
  mp eval_traj "$P/frames15" "$P/gt" "$P/seq/$1" "$P/slam/$2.txt" "$P/eval" "$2" "$1" --divisor 15
}

# table3: the main table (one row per clip, easiest first) and one line per map, in ~/cs2/mpov/eval. ORB-SLAM3 saves
# only its keyframes, so its share placed counts keyframes.
table3() {
  local f
  # ours: SIFT solo maps merged (night 3 showed that SIFT, not ALIKED, gives undistorted solo maps); then ours with
  # ALIKED and the naive merge on the same ALIKED solo maps, each player alone (its biggest piece), all players in
  # one global SfM, the online baselines, and ours on both rounds together
  mp table "$P/frames" "$P/eval" "ours=merge_sift_{round}:merged" "ours_aliked=merge_aliked_{round}:merged" \
    "naive_aliked=naive_aliked_{round}:merged" "solo_sift=solo_sift_{clip}" "solo_aliked=solo_aliked_{clip}" \
    "joint_global=glob_aliked_{round}:merged" "orb3_kf=orb_{round}" "dpvslam=dpvslam_{clip}" \
    "ours_2rounds=merge_sift_all:merged" --out "$P/eval/table" || return 1
  for f in "$P"/eval/*.json; do
    case "$(basename "$f")" in solo_*|dpvslam_*|match_*|"*.json") ;; *) echo "$f";; esac
  done | xargs -r "$PY" "$C/mpov.py" summary > "$P/eval/summary.txt"
}

# report3: REPORT.txt for this run, copied to D:\cs2data\night3, and every score and plot to D:\cs2data\night3\eval
report3() {
  local f j
  table3 > /dev/null 2>&1
  {
    echo "Third overnight run report, updated $(date '+%Y-%m-%d %H:%M')"
    echo; echo "== Jobs (time finished, job, result, minutes) =="; cat "$O/status.tsv"
    echo; cat "$P/eval/table.txt" 2>/dev/null
    echo; echo "== One line per map (players merged, frames placed, ATE) =="; cat "$P/eval/summary.txt" 2>/dev/null
    echo; echo "== Maps of several players in detail =="
    for f in "$P"/eval/merge_*.txt "$P"/eval/naive_*.txt "$P"/eval/inc_*.txt "$P"/eval/strict_*.txt \
             "$P"/eval/glob_*.txt "$P"/eval/orb_*.txt; do
      [ -f "$f" ] && cat "$f"
    done
    echo; echo "== Which views of two players match =="; cat "$P"/eval/match_*.txt 2>/dev/null
    echo; echo "== Frames, features, matches, filter, mapping time, ORB-SLAM3 maps =="
    grep -h -E "^r0[37]_.*kept|^Wrote|^SIFT|LightGlue|features of|switched|mapping of|maps started" "$O"/logs/*.log 2>/dev/null
    echo; echo "== Failed jobs: last 25 lines of each log =="
    awk -F'\t' '$3 == "failed" || $3 == "timeout" {print $2}' "$O/status.tsv" | sort -u | while read -r j; do
      echo "--- $j"; tail -25 "$O/logs/$j.log"
    done
    echo; echo "== Disk =="; df -h /mnt/d | tail -1; du -sh "$P"/* 2>/dev/null
  } > "$O/REPORT.txt" 2>&1
  mkdir -p /mnt/d/cs2data/night3/eval 2>/dev/null && cp "$O/REPORT.txt" "$O/status.tsv" /mnt/d/cs2data/night3/ 2>/dev/null
  cp "$P"/eval/*.txt "$P"/eval/*.json "$P"/eval/*.csv "$P"/eval/*.png "$P"/eval/*.tex /mnt/d/cs2data/night3/eval/ 2>/dev/null
  return 0
}
