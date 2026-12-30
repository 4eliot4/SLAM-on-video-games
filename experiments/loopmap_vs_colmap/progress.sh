cd /workspace/vamr
pid=$(cat bench/pid)
if kill -0 "$pid" 2>/dev/null; then echo "Runner active PID $pid"; else echo "Runner inactive"; fi
tail -n 7 bench/live.log
echo "Completed windows: $(find bench -name done | wc -l) / 37"
echo "Current GPU processes:"
nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv
echo "Per-window wall times (seconds):"
awk '/ PREP bench\//{start=$1;win=$3} / ok .* hybrid / && fast && start{print win,start,$1} /FAST mode/{fast=1}' bench/live.log | tail -4 | while read win start end; do echo "$win $(( $(date -d "$end" +%s) - $(date -d "$start" +%s) ))"; done
echo "Completed attempts / 148"
find bench -mindepth 2 -maxdepth 2 \( -name colmap.json -o -name hybrid.json -o -name vggt.json -o -name loopmap.json \) | wc -l
grep -l '"failed"' bench/*/*.json 2>/dev/null || true
df -h /workspace | tail -1
nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv
test ! -f bench/summary.csv || cat bench/summary.csv

