# lib4.sh: the jobs of the fourth overnight run (runbook Part M), on top of lib3.sh: the same folder (~/cs2/mpov),
# frames, databases and solo maps as night 3, so no features are computed again. What night 3 left open:
#  1. Why some solo maps are wrong. Night 3's solo maps also used pairs of one player's frames more than 5 s apart
#     (retrieval's loop pairs, kept with at least 80 verified matches). In most wrong maps, frames 10 to 70 m apart
#     sit within 3 m of each other, mostly frames more than 5 s apart: a loop pair between two look-alike places
#     probably folded the map (9 of the 11 wrong ALIKED solo maps, 2 of the 3 wrong SIFT ones). Sequential solo maps
#     use pairs within 2.1 s only; revisits are then joined, if at all, by the merge's rule, which in night 3 never
#     joined two accurate pieces wrongly.
#  2. refine: the merge moves each piece as a rigid block; one bundle adjustment of each merged map, all players
#     together, can also straighten a piece that bends. ba_sift_noloop_ refines night 3's maps without the far pairs
#     of one player, to see whether refining alone undoes a fold.
#  3. The join rule, from witnesses only to the naive merge, on each set of solo maps: coverage against wrong joins.
#  4. Fair baselines: all players in one SfM with SIFT as well, and DPV-SLAM twice more per clip (it varies).
# Names: a set of solo maps is sift or aliked (night 3) or seqsift or seqaliked (night 4); merge_<set>_<round> is ours
# on that set, wit_ / loose_ / naive_ the other join rules, ba_<set>_<round> ours refined.

# db4 <set>: the database of a set of solo maps
db4() { case "$1" in *sift) echo sift;; *) echo aliked;; esac; }
# pre4 <set>: the folder prefix of its solo maps
pre4() { case "$1" in seq*) echo "solo_seq_${1#seq}_";; *) echo "solo_$1_";; esac; }

# solo_seq <feature> <clip>: a player's map from frame pairs within 2.1 s of each other only
solo_seq() { sfm "$1" incremental "$2" "solo_seq_$1_$2" 20 --loop_min 1000000000; }

# merge4 <set> <clips> <run> [merge options]: our merge of that set's solo maps (a round, or all for both rounds),
# scored; it also saves every merged map's poses for refine4. The merge reads every verified pair, switched off or
# not, so the filter's state does not matter here.
merge4() {
  local set=$1 seqs=$2 run=$3
  shift 3
  mkdir -p "$P/poses"
  mp merge "$P/frames" "$P/gt" "$P/$(db4 "$set").db" "$P/models" "$P/eval" "$run" "$seqs" --prefix "$(pre4 "$set")" \
    --save_poses "$P/poses/$run.csv" "$@"
}

# refine4 <set> <clips> <merge run> <run> [filter options]: that merge's maps refined by bundle adjustment, using
# every pair the filter keeps; by default pairs within 2.1 s, one player's pairs further apart with at least 80
# matches, two players' with at least 30. A pair between look-alike places does not fit the merged poses and is not
# triangulated, unless the merged map is already folded the same way.
refine4() {
  local set=$1 seqs=$2 from=$3 run=$4
  shift 4
  test -f "$P/poses/$from.csv" || { echo "no poses from $from"; return 1; }
  mp filter "$P/$(db4 "$set").db" "$@" || return 1
  mp refine "$P/frames" "$P/gt" "$P/$(db4 "$set").db" "$P/poses/$from.csv" "$P/eval" "$run" "$seqs"
}

# rule4 <rule> <set> <round>: our merge with another join rule. wit: a second agreeing piece pair always needed;
# loose: one pair alone joins with 10 supporting frame pairs from 3 moments; naive: with 3 from 2 (any supported join)
rule4() {
  case "$1" in
    wit) merge4 "$2" "$3" "wit_$2_$3" --strong_links 1000000000 ;;
    loose) merge4 "$2" "$3" "loose_$2_$3" --strong_links 10 --strong_moments 3 ;;
    naive) merge4 "$2" "$3" "naive_$2_$3" --strong_links 3 --strong_moments 2 ;;
  esac
}

# check4: the new code on real data before the long jobs: two players of round 4 (night 3's SIFT solo maps)
# merged, with their poses saved, then refined. About 2 minutes.
CHECK4=${CHECK4:-r03_T_berty,r03_T_devil110}
check4() {
  merge4 sift "$CHECK4" check4_merge || return 1
  refine4 sift "$CHECK4" check4_merge check4_ba || return 1
  grep -q "main model" "$P/eval/check4_ba.txt"
}

# table4: the main table in four parts that fit on a screen (ours and its variants, the join rules, the baselines,
# solo maps and both rounds), every column in table4.csv, and one line per map in summary4.txt
T4_OURS="ours=merge_sift_{round}:merged ours_ba=ba_sift_{round}:merged ours_ba_noloop=ba_sift_noloop_{round}:merged
seq_sift=merge_seqsift_{round}:merged seq_sift_ba=ba_seqsift_{round}:merged seq_aliked=merge_seqaliked_{round}:merged
seq_aliked_ba=ba_seqaliked_{round}:merged ours_aliked=merge_aliked_{round}:merged ours_aliked_ba=ba_aliked_{round}:merged"
T4_RULES="ours=merge_sift_{round}:merged wit_sift=wit_sift_{round}:merged loose_sift=loose_sift_{round}:merged
naive_sift=naive_sift_{round}:merged seq_sift=merge_seqsift_{round}:merged wit_seqsift=wit_seqsift_{round}:merged
loose_seqsift=loose_seqsift_{round}:merged naive_seqsift=naive_seqsift_{round}:merged"
T4_BASE="ours=merge_sift_{round}:merged ours_ba=ba_sift_{round}:merged seq_sift_ba=ba_seqsift_{round}:merged
joint_global_sift=glob_sift_{round}:merged joint_strict_sift=strict_sift_{round}:merged orb3_kf=orb_{round}
orb3_kf_r2=orb_{round}_r2 orb3_kf_r3=orb_{round}_r3 dpvslam=dpvslam_{clip} dpvslam_r2=dpvslam_{clip}_r2
dpvslam_r3=dpvslam_{clip}_r3"
T4_MORE="solo_sift=solo_sift_{clip} solo_seq_sift=solo_seq_sift_{clip} solo_aliked=solo_aliked_{clip}
solo_seq_aliked=solo_seq_aliked_{clip} ours_2rounds=merge_sift_all:merged ours_2rounds_ba=ba_sift_all:merged
seq_2rounds=merge_seqsift_all:merged seq_2rounds_ba=ba_seqsift_all:merged
joint_global=glob_aliked_{round}:merged"
table4() {
  local f t
  for t in ours rules base more; do
    case $t in ours) f=$T4_OURS;; rules) f=$T4_RULES;; base) f=$T4_BASE;; more) f=$T4_MORE;; esac
    mp table "$P/frames" "$P/eval" $f --out "$P/eval/table4_$t" || return 1
  done
  mp table "$P/frames" "$P/eval" $(echo $T4_OURS $T4_RULES $T4_BASE $T4_MORE | tr ' ' '\n' | awk -F= '!seen[$1]++') \
    --out "$P/eval/table4" > /dev/null || return 1
  for f in "$P"/eval/*.json; do
    case "$(basename "$f")" in solo_*|dpvslam_*|match_*|check4_*|"*.json") ;; *) echo "$f";; esac
  done | xargs -r "$PY" "$C/mpov.py" summary > "$P/eval/summary4.txt"
}

# report4: REPORT.txt of night 4 in ~/cs2/night4, copied with every score to D:\cs2data\night4
report4() {
  local f j
  table4 > /dev/null 2>&1
  {
    echo "Fourth overnight run report, updated $(date '+%Y-%m-%d %H:%M')"
    echo; echo "== Jobs (time finished, job, result, minutes) =="; cat "$O/status.tsv"
    for f in ours rules base more; do
      case $f in
        ours) echo; echo "== Table 1 of 4: ours and its variants ==";;
        rules) echo; echo "== Table 2 of 4: the join rule ==";;
        base) echo; echo "== Table 3 of 4: ours against the baselines ==";;
        more) echo; echo "== Table 4 of 4: each player alone, both rounds together, night 3's global SfM ==";;
      esac
      cat "$P/eval/table4_$f.txt" 2>/dev/null
    done
    echo; echo "== One line per map (players merged, frames placed, ATE) =="; cat "$P/eval/summary4.txt" 2>/dev/null
    echo; echo "== Joins checked against the ground truth (not used by the merges) =="
    for f in "$P"/eval/*_joins.txt; do
      echo "$(basename "$f" _joins.txt): $(grep -h "check against" "$f" | sed 's/.*): //')"
    done
    echo; echo "== Refinement: points and time per map =="
    for f in "$O"/logs/check4.log "$O"/logs/ba_*.log; do
      [ -f "$f" ] || continue
      j=$(basename "$f" .log)
      grep -h "^group " "$f" | sed "s/^/$j, /"
      echo "$j: $(grep -c "Termination" "$f") bundle adjustments, $(grep -c "NO_CONVERGENCE" "$f") stopped at the iteration limit"
    done
    echo; echo "== Solo maps: models and the biggest one's error =="
    for f in "$P"/eval/solo_*.txt; do
      echo "$(basename "$f" .txt): $(head -1 "$f" | grep -o '[0-9]* models'), $(sed -n 2p "$f" | grep -o 'registered ([0-9]* %' | tr -d '('), $(sed -n 2p "$f" | grep -o 'ATE [0-9.]* units = [0-9.]* m')"
    done
    echo; echo "== Maps of several players in detail =="
    for f in "$P"/eval/merge_seq*.txt "$P"/eval/ba_*.txt "$P"/eval/glob_sift_*.txt "$P"/eval/strict_sift_*.txt \
             "$P"/eval/merge_sift_all.txt "$P"/eval/orb_*.txt; do
      [ -f "$f" ] && cat "$f"
    done
    echo; echo "== Failed jobs: last 25 lines of each log =="
    awk -F'\t' '$3 == "failed" || $3 == "timeout" {print $2}' "$O/status.tsv" | sort -u | while read -r j; do
      echo "--- $j"; tail -25 "$O/logs/$j.log"
    done
    echo; echo "== Disk =="; df -h /mnt/d | tail -1; du -sh "$P"/* 2>/dev/null
  } > "$O/REPORT.txt" 2>&1
  mkdir -p /mnt/d/cs2data/night4/eval 2>/dev/null && cp "$O/REPORT.txt" "$O/status.tsv" /mnt/d/cs2data/night4/ 2>/dev/null
  cp "$P"/eval/*.txt "$P"/eval/*.json "$P"/eval/*.csv "$P"/eval/*.png "$P"/eval/*.tex /mnt/d/cs2data/night4/eval/ 2>/dev/null
  return 0
}
