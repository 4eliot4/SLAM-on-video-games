#!/usr/bin/env bash
# Joint OpenMVG global SfM on pictures of several players, then score against the replay.
# usage: ./run_openmvg.sh IMAGE_DIR WORK_DIR
# IMAGE_DIR: flat folder, picture names <player>_f<frame>.jpg, 960x540 (fx=fy=360, cx=480, cy=270)
set -e
IMG=${1:?image dir}; OM=${2:?work dir}
mkdir -p "$OM/matches"
openMVG_main_SfMInit_ImageListing -i "$IMG" -o "$OM/matches" -k "360;0;480;0;360;270;0;0;1" -c 1
openMVG_main_ComputeFeatures -i "$OM/matches/sfm_data.json" -o "$OM/matches" -m SIFT -p HIGH
openMVG_main_ComputeMatches -i "$OM/matches/sfm_data.json" -o "$OM/matches/matches.putative.bin"
openMVG_main_GeometricFilter -i "$OM/matches/sfm_data.json" -m "$OM/matches/matches.putative.bin" -g e -o "$OM/matches/matches.e.bin"
openMVG_main_SfM -s GLOBAL -i "$OM/matches/sfm_data.json" -m "$OM/matches" -M "$OM/matches/matches.e.bin" -o "$OM/out_global"
openMVG_main_ConvertSfM_DataFormat -i "$OM/out_global/sfm_data.bin" -o "$OM/sfm.json" -V -E
python3 openmvg_to_csv.py "$OM/sfm.json" "$OM/centres.csv"
echo "next: python3 score_colmap.py $OM/centres.csv devil:GT1.tum berty:GT2.tum --separate"
echo "      python3 rte.py aligned_paths.csv 5 10"
