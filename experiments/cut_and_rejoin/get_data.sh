#!/bin/bash
# Copy the archived round 4 results of the LoopMap part (../loopmap_vs_colmap/scores) into data/.
set -e
cd "$(dirname "$0")"
mkdir -p data
for f in replay positions original_paths original_accuracy; do cp ../loopmap_vs_colmap/scores/$f.csv data/$f.csv; done
ls -la data
