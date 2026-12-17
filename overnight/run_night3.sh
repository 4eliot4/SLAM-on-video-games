# run_night3.sh: the third overnight run, several players' views of one round mapped together offline. It runs the
# jobs below one after another, most important first; a failed job is logged and skipped, and finished jobs are
# remembered, so running it again resumes where it stopped. REPORT.txt is updated after every job and copied to
# D:\cs2data\night3, with every score, table and plot in D:\cs2data\night3\eval. The clips cut for the team go to
# D:\cs2data\team_clips. It needs no internet once setup_night3.sh has passed.
# Usage, in WSL:  cd ~/cs2 && bash night3/run_night3.sh               every job not yet done
#                 cd ~/cs2 && bash night3/run_night3.sh inc_aliked    only jobs whose names start like this, done or not
export O=$HOME/cs2/night3
export HF_HUB_OFFLINE=1
source "$O/lib.sh"
source "$O/lib3.sh"
mkdir -p "$O/logs" "$O/done" "$P/eval"
touch "$O/status.tsv"
ONLY="$*"

# job <name> <limit in minutes> <function> <arguments...>
job() {
  local name=$1 limit=$2 match=no p free t0 rc status
  shift 2
  if [ -n "$ONLY" ]; then
    for p in $ONLY; do case "$name" in "$p"*) match=yes;; esac; done
    [ "$match" = yes ] || return 0
  elif [ -f "$O/done/$name" ]; then
    return 0
  fi
  free=$(df -BG --output=avail /mnt/d | tail -1 | tr -dc 0-9)
  if [ "${free:-0}" -lt 6 ]; then
    echo "$(date '+%H:%M') skipped $name: less than 6 GB free on D:"
    printf '%s\t%s\t%s\t%s\n' "$(date '+%H:%M')" "$name" "skipped-disk" "0" >> "$O/status.tsv"
    return 0
  fi
  echo "$(date '+%H:%M') start $name"
  t0=$SECONDS
  timeout -k 120 "$((limit * 60))" bash -c 'source "$O/lib.sh"; source "$O/lib3.sh"; "$@"' _ "$@" < /dev/null > "$O/logs/$name.log" 2>&1
  rc=$?
  if [ $rc -eq 0 ]; then status=ok; elif [ $rc -eq 124 ] || [ $rc -eq 137 ]; then status=timeout; else status=failed; fi
  if [ $status = ok ]; then touch "$O/done/$name"; fi
  printf '%s\t%s\t%s\t%s\n' "$(date '+%H:%M')" "$name" "$status" "$(( (SECONDS - t0) / 60 ))" >> "$O/status.tsv"
  echo "$(date '+%H:%M') $status $name, $(( (SECONDS - t0) / 60 )) min"
  grep -h -E "main model:|mapping of|switched off|^SIFT|LightGlue:|maps started" "$O/logs/$name.log" 2>/dev/null | cut -c1-200
  bash -c 'source "$O/lib.sh"; source "$O/lib3.sh"; report3' > /dev/null 2>&1
}

# 0. Ground truth, frames at 4 fps for mapping, a DINOv2 descriptor per frame, and the frame pairs to match
job gt 10 gt3
job frames 60 frames3 frames 4
job retrieval 30 retrieval3
job pairs 15 pairs3

# 1. ALIKED features with LightGlue matches (GPU), and which views of two players match
job aliked 240 features3 aliked
job match_aliked 20 matchability3 aliked

# 2. Ours: each player mapped alone, then the solo maps of a round merged where two pairs of pieces agree on the join;
#    the same for both rounds together (one game map), and the naive merge that joins on any supported pair (ablation)
for c in $ALL; do job solo_aliked_$c 25 solo aliked $c; done
job merge_aliked_r07 30 merge3 aliked r07 merge_aliked_r07
job merge_aliked_r03 30 merge3 aliked r03 merge_aliked_r03
job merge_aliked_all 60 merge3 aliked all merge_aliked_all
job naive_aliked_r07 30 merge3 aliked r07 naive_aliked_r07 --strong_links 3 --strong_moments 2
job naive_aliked_r03 30 merge3 aliked r03 naive_aliked_r03 --strong_links 3 --strong_moments 2
job table 10 table3

# 2b. The clips cut to each player's own view, with ground truth per frame, for the team (D:\cs2data\team_clips)
job team_clips 60 team3

# 3. Online baselines at 15 fps: ORB-SLAM3 on each round's clips one after the other, DPV-SLAM on each clip
job frames15 90 frames3 frames15 15
job orb_r07 45 orb3 r07 orb_r07
job orb_r03 45 orb3 r03 orb_r03
for c in $ALL; do job dpvslam_$c 20 dpvslam3 $c dpvslam_$c; done
job table_online 10 table3

# 4. Offline baseline: all ten players of a round in one SfM, then the same with a stricter filter (ablation)
job inc_aliked_r07 170 sfm aliked incremental r07 inc_aliked_r07 150
job inc_aliked_r03 170 sfm aliked incremental r03 inc_aliked_r03 150
job strict_aliked_r07 170 sfm aliked incremental r07 strict_aliked_r07 150 --cross_min 100 --loop_min 150
job strict_aliked_r03 170 sfm aliked incremental r03 strict_aliked_r03 150 --cross_min 100 --loop_min 150

# 5. SIFT (COLMAP's own features, CPU) instead of ALIKED: solo maps and merge
job sift 240 features3 sift
job match_sift 20 matchability3 sift
for c in $ALL; do job solo_sift_$c 25 solo sift $c; done
job merge_sift_r07 30 merge3 sift r07 merge_sift_r07
job merge_sift_r03 30 merge3 sift r03 merge_sift_r03
job merge_sift_all 60 merge3 sift all merge_sift_all     # added after night 3: SIFT gave the best maps

# 6. Global SfM (GLOMAP, now part of COLMAP) instead of incremental, all players of a round together
job glob_aliked_r07 90 sfm aliked global r07 glob_aliked_r07 0
job glob_aliked_r03 90 sfm aliked global r03 glob_aliked_r03 0

# 7. Repeats of ORB-SLAM3, which differs from run to run
job orb_r07_r2 45 orb3 r07 orb_r07_r2
job orb_r03_r2 45 orb3 r03 orb_r03_r2
job orb_r07_r3 45 orb3 r07 orb_r07_r3
job orb_r03_r3 45 orb3 r03 orb_r03_r3
job rescore_orb 20 rescore_orb3     # added after night 3, whose ORB-SLAM3 scores read nanoseconds as seconds
job table_end 10 table3

echo "$(date '+%H:%M') all jobs done. Report: ~/cs2/night3/REPORT.txt (also D:\\cs2data\\night3\\REPORT.txt)"
