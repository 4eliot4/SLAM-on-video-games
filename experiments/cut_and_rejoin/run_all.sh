#!/bin/bash
# From the three recordings to the table. Needs video/m01_r03_CT_{esco,allganja,vovchik}_clean.avi (team Drive,
# Multiple_POVs), about 2 GB of disk, and hours of computing. Every step that is already done is skipped.
#   PY=python THREADS=8 ./run_all.sh
set -e
cd "$(dirname "$0")"
PY=${PY:-python}; THREADS=${THREADS:-8}; MPOV=../cs2_slam/scripts/mpov.py
mkdir -p logs models
[ -f data/replay.csv ] || ./get_data.sh

extract() {  # player, last frame: every 15th frame of the 60 fps recording from frame 1140 (0:19), 960x540
  [ -d frames/r03_CT_$1 ] && return
  mkdir -p images/$1
  ffmpeg -v error -i video/m01_r03_CT_$1_clean.avi -fps_mode passthrough -q:v 2 \
    -vf "select='gte(n,1140)*lte(n,$2)*not(mod(n-1140,15))',scale=960:540:flags=area" images/$1/tmp_%05d.jpg
  $PY -c "
import glob, os
for k, f in enumerate(sorted(glob.glob('images/$1/tmp_*.jpg'))): os.rename(f, 'images/$1/%06d.jpg' % (1140 + 15 * k))"
}
extract esco 5610; extract allganja 2730; extract vovchik 6570
$PY prepare.py
$PY pairs.py

for p in esco allganja vovchik; do                     # 1. every player alone
  s=r03_CT_$p
  [ -d models/solo_sift_$s ] && continue
  $PY $MPOV sift frames sift.db pairs_${p}_$p.txt --threads $THREADS > logs/sift_$p.txt 2>&1
  $PY $MPOV map frames sift.db models/solo_sift_$s $s --mapper incremental --threads $THREADS > logs/map_$p.txt 2>&1
done
for l in esco_allganja esco_vovchik allganja_vovchik; do   # matches between players
  $PY $MPOV sift frames sift.db pairs_$l.txt --threads $THREADS > logs/sift_$l.txt 2>&1
done
$PY cut.py models models_cut                           # 2. and 3. find the breaks and cut there
rm -rf cache
$PY rejoin.py cache | tee results/joins.txt            # 4. join again, with and without the check
$PY table.py | tee results/table.txt
$PY figures.py
