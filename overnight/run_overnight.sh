# run_overnight.sh: runs the overnight jobs one after another. A failed job is logged and skipped; finished jobs
# are remembered, so running it again resumes where it stopped. REPORT.txt is updated after every job.
# Usage, in WSL:  bash ~/cs2/overnight/run_overnight.sh               every job not yet done
#                 bash ~/cs2/overnight/run_overnight.sh clipA_vggt    only jobs whose names start like this, done or not
export O=$HOME/cs2/overnight
mkdir -p "$O/logs" "$O/done" "$HOME/cs2/results"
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
  timeout -k 120 "$((limit * 60))" bash -c 'source "$O/lib.sh"; "$@"' _ "$@" < /dev/null > "$O/logs/$name.log" 2>&1
  rc=$?
  if [ $rc -eq 0 ]; then status=ok; elif [ $rc -eq 124 ] || [ $rc -eq 137 ]; then status=timeout; else status=failed; fi
  if [ $status = ok ]; then touch "$O/done/$name"; fi
  printf '%s\t%s\t%s\t%s\n' "$(date '+%H:%M')" "$name" "$status" "$(( (SECONDS - t0) / 60 ))" >> "$O/status.tsv"
  echo "$(date '+%H:%M') $status $name, $(( (SECONDS - t0) / 60 )) min"
  grep -h ": Tracked" "$O/logs/$name.log" 2>/dev/null
  bash -c 'source "$O/lib.sh"; report' > /dev/null 2>&1
}

B2="27.4 69.1 31.1:65.3 19.3:65 65:82 82:111"

# 1. Inputs: frames and ground truth for the new clips, and clip 1 (B2) at 30 fps
job prep_clipA 30 prep_clip clipA m01_r03_A_devil110_hud.mp4 15
job prep_clipB 30 prep_clip clipB m01_r03_B_devil110_killfeed.mp4 15
job prep_clipC2 30 prep_clip clipC2 m01_r03_C2_logga_clean.mp4 15
job prep_clipD2 30 prep_clip clipD2 m01_r03_D2_switch_clean.mp4 15
job prep_clipC 30 prep_clip clipC m01_r03_C_logga_hud.mp4 15
job prep_clipD 30 prep_clip clipD m01_r03_D_switch_hud.mp4 15
job prep_clip1f30 30 prep_clip clip1f30 m01_r03_B2_devil110_clean.mp4 30
job gt_clipA 10 gt_same clipA
job gt_clipB 10 gt_same clipB
job gt_clip1f30 10 gt_same clip1f30
job gt_clipC2 20 gt_player clipC2 logga 19680 26784
job gt_clipC 10 gt_copy clipC clipC2
job gt_clipD2 20 gt_switch clipD2
job gt_clipD 10 gt_copy clipD clipD2

# 2. HUD test: A (full HUD) and B (kill feed, weapon, crosshair) show the same moments as B2
for c in clipA clipB; do
  job ${c}_dpvslam 45 dpvo $c ${c}_dpvslam 15 loop
  job ${c}_dpvo 45 dpvo $c ${c}_dpvo 15
  job ${c}_orbslam3 20 orb $c ${c}_orbslam3 15
  job ${c}_mast3r 180 mast3r $c ${c}_mast3r_nocalib
  job ${c}_vggtslam 120 vggt $c ${c}_vggtslam 15
  job span_$c 30 stretches $c $B2
done

# 3. Other players' views, clean: C2 (a teammate) and D2 (an enemy, then DEVIL 110 after the switch at 30 s)
for c in clipC2 clipD2; do
  job ${c}_dpvslam 45 dpvo $c ${c}_dpvslam 15 loop
  job ${c}_dpvo 45 dpvo $c ${c}_dpvo 15
  job ${c}_orbslam3 20 orb $c ${c}_orbslam3 15
  job ${c}_mast3r 180 mast3r $c ${c}_mast3r_nocalib
  job ${c}_vggtslam 120 vggt $c ${c}_vggtslam 15
done
job span_clipC2 30 stretches clipC2 19.3:111 19.3:65 65:82 82:111
job span_clipD2 30 stretches clipD2 29.9 30.2:60

# 4. Repeatability on B2 (two more runs each), and B2 at 30 fps
for r in r2 r3; do
  job clip1_dpvslam$r 45 dpvo clip1 clip1_dpvslam$r 15 loop
  job clip1_dpvo$r 45 dpvo clip1 clip1_dpvo$r 15
  job clip1_orbslam3$r 20 orb clip1 clip1_orbslam3$r 15
done
job clip1_vggtslamr2 120 vggt clip1 clip1_vggtslamr2 15
job clip1f30_dpvslam 60 dpvo clip1f30 clip1f30_dpvslam 30 loop
job clip1f30_dpvo 60 dpvo clip1f30 clip1f30_dpvo 30
job clip1f30_orbslam3 20 orb clip1f30 clip1f30_orbslam3 30
job span_clip1 30 stretches clip1 $B2
job span_clip1f30 30 stretches clip1f30 $B2

# 5. The same two views with the HUD on
for c in clipC clipD; do
  job ${c}_dpvslam 45 dpvo $c ${c}_dpvslam 15 loop
  job ${c}_dpvo 45 dpvo $c ${c}_dpvo 15
  job ${c}_orbslam3 20 orb $c ${c}_orbslam3 15
  job ${c}_mast3r 180 mast3r $c ${c}_mast3r_nocalib
  job ${c}_vggtslam 120 vggt $c ${c}_vggtslam 15
done
job span_clipC 30 stretches clipC 19.3:111 19.3:65 65:82 82:111
job span_clipD 30 stretches clipD 29.9 30.2:60
job rows_1 15 all_rows

# 6. Long: ViPE (4 to 6 h or more each) on A, then C2
job clipA_vipe 720 vipe clipA clipA_vipe
job span_clipA_vipe 30 stretches clipA $B2
job clipC2_vipe 720 vipe clipC2 clipC2_vipe
job span_clipC2_vipe 30 stretches clipC2 19.3:111 19.3:65 65:82 82:111
job rows_2 15 all_rows
echo "$(date '+%H:%M') all jobs done. Report: ~/cs2/overnight/REPORT.txt (also D:\\cs2data\\overnight\\REPORT.txt)"
