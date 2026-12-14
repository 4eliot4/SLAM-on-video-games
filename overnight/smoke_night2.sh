# smoke_night2.sh: quick checks before the second overnight run, about 5 minutes. Run it while online: it downloads
# the Mask R-CNN weights (about 170 MB) once. Every line should start with PASS.
# Usage, in WSL: bash ~/cs2/night2/smoke_night2.sh
C=$HOME/cs2
M=$C/masks
T=$C/smoke2
export O=$C/night2
source "$O/lib.sh"
mkdir -p "$M" "$T"
pass() { echo "PASS $1"; }
fail() { echo "FAIL $1"; }

# 1. Frames and ground truth of every clip; missing frames are made now
for x in "clip1 m01_r03_B2_devil110_clean.mp4" "clipA m01_r03_A_devil110_hud.mp4" "clipB m01_r03_B_devil110_killfeed.mp4" \
         "clipC m01_r03_C_logga_hud.mp4" "clipC2 m01_r03_C2_logga_clean.mp4" "clipD m01_r03_D_switch_hud.mp4" \
         "clipD2 m01_r03_D2_switch_clean.mp4"; do
  set -- $x
  prep_clip "$1" "$2" 15 > /dev/null 2>&1
  n=$(ls "$C/$1_frames" 2>/dev/null | wc -l)
  if [ "$n" -gt 400 ] && [ -f "$C/$1_gt.tum" ]; then pass "$1: $n frames and ground truth"; else fail "$1: $n frames, ground truth $(test -f "$C/$1_gt.tum" && echo found || echo missing)"; fi
done

# 2. The Python environments
conda activate vggt-slam
if python -c "import cv2, torch, torchvision; assert torch.cuda.is_available(); print(torchvision.__version__)" > "$T/env.txt" 2>&1; then pass "vggt-slam env: torchvision $(tail -1 "$T/env.txt"), GPU visible"; else fail "vggt-slam env: $(tail -1 "$T/env.txt")"; fi
conda activate cs2eval
if python -c "import numpy, scipy" > /dev/null 2>&1; then pass "cs2eval env"; else fail "cs2eval env: numpy or scipy missing"; fi

# 3. Mask R-CNN: download the weights, then find the players in 10 frames of B2
conda activate vggt-slam
cd "$C" || exit 1
if python player_masks.py --download > "$T/players.log" 2>&1 && python player_masks.py clip1_frames "$T/players" --limit 10 >> "$T/players.log" 2>&1; then
  pass "player masks: $(tail -1 "$T/players.log")"
else
  fail "player masks"; tail -5 "$T/players.log"
fi

# 4. The HUD mask of clip A (about a minute)
if python hud_mask.py clipA_frames clip1_frames "$M/clipA_hud" > "$T/hud.log" 2>&1; then
  pass "HUD mask: $(head -1 "$T/hud.log")"
else
  fail "HUD mask"; tail -5 "$T/hud.log"
fi

# 5. DPVO with that mask, on 150 frames of clip A from 30 s on, while the player walks. (The first 19 s are
#    freeze time: ORB-SLAM3 cannot start a map without motion and then hangs when it saves its biggest map.)
conda activate dpvo
cd "$HOME/DPVO" || exit 1
rm -rf "$T/a150"
mkdir -p "$T/a150"
ls "$C/clipA_frames" | sed -n 451,600p | while read -r f; do ln -s "$C/clipA_frames/$f" "$T/a150/$f"; done
rm -f saved_trajectories/smoke_mask.txt
DPVO_MASK="$M/clipA_hud.png" python demo.py --imagedir="$T/a150" --calib=calib/cs2_960x540.txt --stride=1 --save_trajectory --name smoke_mask > "$T/dpvo.log" 2>&1
if grep -q "static mask removes" "$T/dpvo.log" && [ -f saved_trajectories/smoke_mask.txt ]; then
  pass "DPVO with the HUD mask: $(grep -m1 'static mask removes' "$T/dpvo.log"), $(wc -l < saved_trajectories/smoke_mask.txt) poses"
else
  fail "DPVO with the HUD mask"; tail -8 "$T/dpvo.log"
fi
rm -f saved_trajectories/smoke_mask.txt

# 6. ORB-SLAM3 with that mask, on the same 150 frames
conda deactivate
conda deactivate
cd "$HOME/ORB_SLAM3" || exit 1
rm -rf "$T/orb"
mkdir -p "$T/orb"
ln -s "$T/a150" "$T/orb/frames"
(cd "$T/orb" && python3 "$C/make_rgb_list.py" frames 15 > rgb.txt)
ORB_SLAM3_MASK="$M/clipA_hud.png" ./Examples/Monocular/mono_tum Vocabulary/ORBvoc.txt "$C/cs2_orb.yaml" "$T/orb" > "$T/orb.log" 2>&1
if grep -q "cs2 mask" "$T/orb.log"; then
  pass "ORB-SLAM3 with the HUD mask: $(grep -m1 'cs2 mask' "$T/orb.log")"
else
  fail "ORB-SLAM3 with the HUD mask (was it rebuilt after the patch?)"; tail -5 "$T/orb.log"
fi
echo "Smoke test done. The HUD mask preview is $M/clipA_hud_preview.jpg"
