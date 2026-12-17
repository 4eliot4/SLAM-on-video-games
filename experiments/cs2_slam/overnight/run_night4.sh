# run_night4.sh: the fourth overnight run (runbook Part M), on night 3's frames, databases and solo maps in ~/cs2/mpov.
# It runs the jobs below one after another, most important first; a failed job is logged and skipped, and finished
# jobs are remembered, so running it again resumes where it stopped. REPORT.txt is updated after every job and copied
# to D:\cs2data\night4, with every score, table and plot in D:\cs2data\night4\eval. It needs no internet.
# Usage, in WSL:  cd ~/cs2 && bash night4/run_night4.sh             every job not yet done
#                 cd ~/cs2 && bash night4/run_night4.sh ba_        only jobs whose names start like this, done or not
export O=$HOME/cs2/night4
export HF_HUB_OFFLINE=1
source "$O/lib.sh"
source "$O/lib3.sh"
source "$O/lib4.sh"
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
  timeout -k 120 "$((limit * 60))" bash -c 'source "$O/lib.sh"; source "$O/lib3.sh"; source "$O/lib4.sh"; "$@"' _ "$@" \
    < /dev/null > "$O/logs/$name.log" 2>&1
  rc=$?
  if [ $rc -eq 0 ]; then status=ok; elif [ $rc -eq 124 ] || [ $rc -eq 137 ]; then status=timeout; else status=failed; fi
  if [ $status = ok ]; then touch "$O/done/$name"; fi
  printf '%s\t%s\t%s\t%s\n' "$(date '+%H:%M')" "$name" "$status" "$(( (SECONDS - t0) / 60 ))" >> "$O/status.tsv"
  echo "$(date '+%H:%M') $status $name, $(( (SECONDS - t0) / 60 )) min"
  grep -h -E "main model:|mapping of|switched off|^group |maps started" "$O/logs/$name.log" 2>/dev/null | cut -c1-200
  bash -c 'source "$O/lib.sh"; source "$O/lib3.sh"; source "$O/lib4.sh"; report4' > /dev/null 2>&1
}

# 0. The new code on two players (about 2 min), then what night 3 left: ours with SIFT on both rounds, and ORB-SLAM3
#    scored again (its times are nanoseconds)
job check4 15 check4
job merge_sift_all 60 merge4 sift all merge_sift_all
job rescore_orb 20 rescore_orb3

# 1. Sequential SIFT solo maps (no pairs of one player's frames more than 2.1 s apart), merged; night 3's SIFT merges
#    again with their poses saved (the same result); then both refined
for c in $ALL; do job solo_seq_sift_$c 25 solo_seq sift $c; done
job merge_seqsift_r07 30 merge4 seqsift r07 merge_seqsift_r07
job merge_seqsift_r03 30 merge4 seqsift r03 merge_seqsift_r03
job merge_seqsift_all 60 merge4 seqsift all merge_seqsift_all
job merge_sift_r07 30 merge4 sift r07 merge_sift_r07
job merge_sift_r03 30 merge4 sift r03 merge_sift_r03
job ba_sift_r07 90 refine4 sift r07 merge_sift_r07 ba_sift_r07
job ba_seqsift_r07 90 refine4 seqsift r07 merge_seqsift_r07 ba_seqsift_r07
job ba_sift_r03 90 refine4 sift r03 merge_sift_r03 ba_sift_r03
job ba_seqsift_r03 90 refine4 seqsift r03 merge_seqsift_r03 ba_seqsift_r03

# 2. The join rule on both sets of SIFT solo maps, from witnesses only to the naive merge (1 to 2 min each)
for s in sift seqsift; do
  for r in r07 r03; do
    for rule in wit loose naive; do job ${rule}_${s}_$r 30 rule4 $rule $s $r; done
  done
done

# 3. All players in one global SfM with SIFT (ALIKED's ran in night 3)
job glob_sift_r07 90 sfm sift global r07 glob_sift_r07 0
job glob_sift_r03 90 sfm sift global r03 glob_sift_r03 0

# 4. Sequential ALIKED solo maps, merged with each join rule, and refined
for c in $ALL; do job solo_seq_aliked_$c 25 solo_seq aliked $c; done
job merge_seqaliked_r07 30 merge4 seqaliked r07 merge_seqaliked_r07
job merge_seqaliked_r03 30 merge4 seqaliked r03 merge_seqaliked_r03
job merge_seqaliked_all 60 merge4 seqaliked all merge_seqaliked_all
for r in r07 r03; do
  for rule in wit loose naive; do job ${rule}_seqaliked_$r 30 rule4 $rule seqaliked $r; done
done
job ba_seqaliked_r07 90 refine4 seqaliked r07 merge_seqaliked_r07 ba_seqaliked_r07
job ba_seqaliked_r03 90 refine4 seqaliked r03 merge_seqaliked_r03 ba_seqaliked_r03

# 5. Night 3's maps refined without one player's far pairs (does refining alone undo a fold?), both rounds refined
#    (the biggest bundle adjustments), and night 3's ALIKED merges refined
job ba_sift_noloop_r07 90 refine4 sift r07 merge_sift_r07 ba_sift_noloop_r07 --loop_min 1000000000
job ba_sift_noloop_r03 90 refine4 sift r03 merge_sift_r03 ba_sift_noloop_r03 --loop_min 1000000000
job ba_sift_all 150 refine4 sift all merge_sift_all ba_sift_all
job ba_seqsift_all 150 refine4 seqsift all merge_seqsift_all ba_seqsift_all
job merge_aliked_r07 30 merge4 aliked r07 merge_aliked_r07
job merge_aliked_r03 30 merge4 aliked r03 merge_aliked_r03
job ba_aliked_r07 90 refine4 aliked r07 merge_aliked_r07 ba_aliked_r07
job ba_aliked_r03 90 refine4 aliked r03 merge_aliked_r03 ba_aliked_r03

# 6. DPV-SLAM twice more per clip: it varies from run to run
for k in r2 r3; do
  for c in $ALL; do job dpvslam_${c}_$k 20 dpvslam3 $c dpvslam_${c}_$k; done
done

# 7. Last, the longest: all players in one incremental SfM with SIFT and night 3's strict filter (with ALIKED only
#    round 4 finished). Mapping stops after 100 min, which leaves 70 min for the final bundle adjustment.
job strict_sift_r07 170 sfm sift incremental r07 strict_sift_r07 100 --cross_min 100 --loop_min 150
job strict_sift_r03 170 sfm sift incremental r03 strict_sift_r03 100 --cross_min 100 --loop_min 150
job table_end 10 table4

echo "$(date '+%H:%M') all jobs done. Report: ~/cs2/night4/REPORT.txt (also D:\\cs2data\\night4\\REPORT.txt)"
