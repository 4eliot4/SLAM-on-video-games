# run_night2.sh: the second overnight run. It runs the jobs below one after another; a failed job is logged and
# skipped, and finished jobs are remembered, so running it again resumes where it stopped. REPORT.txt is updated
# after every job and copied to D:\cs2data\night2. It needs no internet once smoke_night2.sh has passed.
# Usage, in WSL:  cd ~/cs2 && bash night2/run_night2.sh               every job not yet done
#                 cd ~/cs2 && bash night2/run_night2.sh clipA_dpvo    only jobs whose names start like this, done or not
export O=$HOME/cs2/night2
export HF_HUB_OFFLINE=1
M=$HOME/cs2/masks
mkdir -p "$O/logs" "$O/done" "$HOME/cs2/results" "$M"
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
  timeout -k 120 "$((limit * 60))" bash -c 'source "$O/lib.sh"; source "$O/lib2.sh"; "$@"' _ "$@" < /dev/null > "$O/logs/$name.log" 2>&1
  rc=$?
  if [ $rc -eq 0 ]; then status=ok; elif [ $rc -eq 124 ] || [ $rc -eq 137 ]; then status=timeout; else status=failed; fi
  if [ $status = ok ]; then touch "$O/done/$name"; fi
  printf '%s\t%s\t%s\t%s\n' "$(date '+%H:%M')" "$name" "$status" "$(( (SECONDS - t0) / 60 ))" >> "$O/status.tsv"
  echo "$(date '+%H:%M') $status $name, $(( (SECONDS - t0) / 60 )) min"
  grep -h -E ": Tracked|in this map|frame offset|players in" "$O/logs/$name.log" 2>/dev/null
  bash -c 'source "$O/lib.sh"; source "$O/lib2.sh"; report2' > /dev/null 2>&1
}

B2="27.4 69.1 31.1:65.3 19.3:65 65:82 82:111"
C2S="42:61.9 19.3:111 19.3:65 65:82 82:111"
D2S="11.9:26.7 29.9 30.2:60"

# 0. Frames of every clip (skipped when they are already there)
job prep_clip1 30 prep_clip clip1 m01_r03_B2_devil110_clean.mp4 15
job prep_clipA 30 prep_clip clipA m01_r03_A_devil110_hud.mp4 15
job prep_clipB 30 prep_clip clipB m01_r03_B_devil110_killfeed.mp4 15
job prep_clipC 30 prep_clip clipC m01_r03_C_logga_hud.mp4 15
job prep_clipC2 30 prep_clip clipC2 m01_r03_C2_logga_clean.mp4 15
job prep_clipD 30 prep_clip clipD m01_r03_D_switch_hud.mp4 15
job prep_clipD2 30 prep_clip clipD2 m01_r03_D2_switch_clean.mp4 15

# 1. Where the HUD is: each HUD clip compared with the clean render of the same moments
job masks_clipA 20 hud_mask clipA clip1
job masks_clipB 20 hud_mask clipB clip1
job masks_clipC 20 hud_mask clipC clipC2
job masks_clipD 20 hud_mask clipD clipD2

# 2. The HUD clips again, with each system told to ignore the HUD; two runs of each
for r in "" _r2; do
  for c in clipA clipB clipC clipD; do
    job ${c}_dpvslam_hudmask$r 45 dpvo_masked $c ${c}_dpvslam_hudmask$r 15 loop "$M/${c}_hud.png" -
    job ${c}_dpvo_hudmask$r 45 dpvo_masked $c ${c}_dpvo_hudmask$r 15 - "$M/${c}_hud.png" -
    job ${c}_orbslam3_hudmask$r 20 orb_masked $c ${c}_orbslam3_hudmask$r 15 "$M/${c}_hud.png"
  done
done
job span_clipA 30 stretches clipA $B2
job span_clipB 30 stretches clipB $B2
job span_clipC 30 stretches clipC $C2S
job span_clipD 30 stretches clipD $D2S

# 3. Moving players: find them in the clean clips, then run DPVO and DPV-SLAM without them; two runs of each
for c in clip1 clipC2 clipD2; do job masks_${c}_players 30 player_masks $c; done
for r in "" _r2; do
  for c in clip1 clipC2 clipD2; do
    job ${c}_dpvslam_playermask$r 45 dpvo_masked $c ${c}_dpvslam_playermask$r 15 loop - "$M/${c}_players"
    job ${c}_dpvo_playermask$r 45 dpvo_masked $c ${c}_dpvo_playermask$r 15 - - "$M/${c}_players"
  done
done
job span_clip1 30 stretches clip1 $B2
job span_clipC2 30 stretches clipC2 $C2S
job span_clipD2 30 stretches clipD2 $D2S

# 4. Scene cuts: look for them in every clip, then split D2 at its cut and run each side on its own
job cuts 20 detect_cuts clip1 clipA clipB clipC clipC2 clipD clipD2
job split_clipD2 10 split_cut clipD2
for p in clipD2a clipD2b; do
  job ${p}_dpvslam 20 dpvo $p ${p}_dpvslam 15 loop
  job ${p}_dpvo 20 dpvo $p ${p}_dpvo 15
  job ${p}_orbslam3 10 orb $p ${p}_orbslam3 15
  job ${p}_vggtslam 40 vggt $p ${p}_vggtslam 15
  job ${p}_dpvslam_r2 20 dpvo $p ${p}_dpvslam_r2 15 loop
  job ${p}_dpvo_r2 20 dpvo $p ${p}_dpvo_r2 15
done
job span_clipD2a 15 stretches clipD2a 11.9:26.7 29.9
job span_clipD2b 15 stretches clipD2b 30

# 5. Two players in one map: B2 then C2, and C2 then B2, played as one sequence
job concat_clipBC 10 concat clipBC clip1 clipC2
job concat_clipCB 10 concat clipCB clipC2 clip1
for m in clipBC clipCB; do
  for r in "" _r2 _r3; do job ${m}_orbslam3$r 20 orb $m ${m}_orbslam3$r 15; done
  job ${m}_vggtslam 90 vggt $m ${m}_vggtslam 15
done
job merge_summary 15 merge_summary

# 6. Poses for a dense reconstruction, as COLMAP text models: the ground truth and DPV-SLAM's poses
for c in clip1 clipC2; do
  job colmap_${c}_gt 10 colmap_export $c gt
  job colmap_${c}_dpvslam 10 colmap_export $c ${c}_dpvslam
done

# 7. A second run of plain DPVO and DPV-SLAM on each HUD clip, for a fairer comparison with the masked runs
for c in clipA clipB clipC clipD; do
  job ${c}_dpvslam_r2 45 dpvo $c ${c}_dpvslam_r2 15 loop
  job ${c}_dpvo_r2 45 dpvo $c ${c}_dpvo_r2 15
done
job span2_clipA 30 stretches clipA $B2
job span2_clipB 30 stretches clipB $B2
job span2_clipC 30 stretches clipC $C2S
job span2_clipD 30 stretches clipD $D2S

# 8. Slow: MASt3R-SLAM on B2 then C2 (when lost, it tries to relocalize in its map instead of starting a new one)
job clipBC_mast3r 240 mast3r clipBC clipBC_mast3r_nocalib
job merge_summary2 15 merge_summary
job rows_night2 15 all_rows
echo "$(date '+%H:%M') all jobs done. Report: ~/cs2/night2/REPORT.txt (also D:\\cs2data\\night2\\REPORT.txt)"
