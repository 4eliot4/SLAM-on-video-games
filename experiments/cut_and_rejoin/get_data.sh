#!/bin/bash
# Fetch Eliot's archived round 4 results (branch Eliot/Multi_3D, pinned commit) into data/.
set -e
cd "$(dirname "$0")"
C=bf181cc
git cat-file -e $C 2>/dev/null || git fetch origin Eliot/Multi_3D
mkdir -p data
for f in replay positions original_paths original_accuracy; do git show $C:scores/$f.csv > data/$f.csv; done
ls -la data
