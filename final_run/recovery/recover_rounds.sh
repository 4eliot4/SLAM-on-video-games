#!/bin/bash
set -euo pipefail
cd /workspace/final_run
exec 9>fast/recover.lock
flock -n 9
grep -q 'CAMERA CHECK PASSED' logs/check_round_camera.log
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONUNBUFFERED=1
py=fast/env/bin/python
log(){ echo "$(date '+%d %b %H:%M') $*" | tee -a status.txt console.log; }
step(){
 local name=$1 start=$SECONDS rc=0
 shift
 if test -e done/"$name"; then return; fi
 log "recovering $name (camera only, 512 px)"
 "$@" >>logs/"$name".log 2>&1 || rc=$?
 printf '%s,%.2f,2,%s\n' "$name" "$(awk -v t=$((SECONDS-start)) 'BEGIN{print t/60}')" "$rc" >>times.csv
 if ((rc)); then log "FAILED recovery $name, see logs/$name.log"; exit "$rc"; fi
 touch done/"$name"
 log "ok $name (recovered)"
}
step loop_rounds "$py" code/round_only.py run frames rounds.csv loopmap_rounds weights/model.safetensors
for r in r07 r03; do
 test "$(wc -l <loopmap_rounds/${r}_all/0.csv)" -eq "$(($(grep -c "^${r}_all," rounds.csv)+1))"
 step "loopround_$r" "$py" code/mpov.py eval_poses frames gt eval "loopround_$r" "$r" "loopmap_rounds/${r}_all/0.csv" --save_poses "poses/loopround_$r.csv"
 test -s "poses/loopround_$r.csv"
done
log 'Recovered loop_rounds, loopround_r07 and loopround_r03. Original skip messages superseded.'
if ! kill -0 738 2>/dev/null; then "$py" code/run.py --pack=all; fi
