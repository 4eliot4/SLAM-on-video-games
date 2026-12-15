# setup_night3.sh: run once before the third overnight run, while online; about 15 minutes. It makes the Python
# environment ~/cs2/sfmenv (a venv on top of the mast3r-slam conda env, so PyTorch with CUDA is not downloaded again;
# about 100 MB), downloads the model weights it lacks (DINOv2 ViT-B/14, about 350 MB unless VGGT-SLAM already fetched
# it; ALIKED, SuperPoint and their LightGlue matchers, about 100 MB), makes the ground truth of all 20 clips, then runs
# every step of the night on 20 s of two players with the network blocked for Python. Every line should start with PASS.
# Usage, in WSL: bash ~/cs2/night3/setup_night3.sh
export O=$HOME/cs2/night3
source "$O/lib.sh"
source "$O/lib3.sh"
T=$C/smoke3
mkdir -p "$P" "$T"
pass() { echo "PASS $1"; }
fail() { echo "FAIL $1"; }

# 1. Disk space on D: (WSL's disk lives there) and the inputs
free=$(df -BG --output=avail /mnt/d | tail -1 | tr -dc 0-9)
if [ "${free:-0}" -ge 22 ]; then pass "D: has $free GB free"; else fail "D: has ${free:-0} GB free; the night writes about 15 GB and starts no job below 6 GB free, so with less than 22 GB its last jobs are skipped (runbook L2, if short of space)"; fi
n=0
miss=""
for c in $ALL; do
  r=${c%%_*}
  f=$CLIPS/m01_$r/m01_${r}_${c#*_}_clean.avi
  if [ -s "$f" ]; then n=$((n + 1)); else miss="$miss $f"; fi
done
if [ $n -eq 20 ]; then pass "all 20 clips in $CLIPS"; else fail "$n of 20 clips; missing:$miss"; fi
miss=""
for f in "$C/m01.dem" "$C/mpov.py" "$C/gt_round.py" "$C/cs2_orb.yaml" "$HOME/ORB_SLAM3/Examples/Monocular/mono_tum" \
         "$HOME/DPVO/demo.py" "$HOME/DPVO/calib/cs2_960x540.txt"; do
  test -e "$f" || miss="$miss $f"
done
if [ -z "$miss" ]; then pass "demo, scripts, ORB-SLAM3 and DPVO found"; else fail "missing:$miss"; fi

# 2. The Python environment: pycolmap 4.2.1 (COLMAP with GLOMAP), kornia and LightGlue in a venv on top of mast3r-slam
if [ ! -x "$PY" ]; then "$HOME/miniconda3/envs/mast3r-slam/bin/python" -m venv --system-site-packages "$C/sfmenv"; fi
conda activate mast3r-slam
{
  "$PY" -m pip install pycolmap==4.2.1 kornia==0.8.1
  "$PY" -m pip install --no-deps git+https://github.com/cvg/LightGlue.git
  "$PY" -c "import cv2" || "$PY" -m pip install "opencv-python-headless<4.12"
} > "$T/pip.log" 2>&1
if "$PY" -c "import pycolmap, torch, kornia, lightglue, cv2, PIL, matplotlib; assert torch.cuda.is_available(); print(f'pycolmap {pycolmap.__version__}, torch {torch.__version__}, {torch.cuda.get_device_name(0)}')" > "$T/env.txt" 2>&1; then
  pass "Python: $(tail -1 "$T/env.txt")"
else
  fail "Python: $(tail -1 "$T/env.txt"); the pip output is in $T/pip.log"
fi

# 3. Model weights (online, once): DINOv2 ViT-B/14 for retrieval, ALIKED and SuperPoint with their LightGlue matchers
if "$PY" - > "$T/weights.txt" 2>&1 <<'EOF'
import torch
torch.hub.load("facebookresearch/dinov2", "dinov2_vitb14", trust_repo=True)
from lightglue import ALIKED, LightGlue, SuperPoint
ALIKED(model_name="aliked-n16"), LightGlue(features="aliked"), SuperPoint(), LightGlue(features="superpoint")
print("weights are in", torch.hub.get_dir())
EOF
then
  pass "model weights: $(tail -1 "$T/weights.txt")"
else
  fail "model weights: $(tail -1 "$T/weights.txt")"
fi

# 4. Ground truth and flags of all 20 clips
gt3 > "$T/gt.log" 2>&1
n=$(ls "$P"/gt/m01_r0[37]_*_gt.tum 2>/dev/null | wc -l)
if [ "$n" -eq 20 ]; then
  pass "ground truth of $n players; r03 $(head -1 "$P/gt/m01_r03_players.txt"), r07 $(head -1 "$P/gt/m01_r07_players.txt")"
else
  fail "ground truth: $n of 20 files"; tail -5 "$T/gt.log"
fi

# 5. Every step of the night on 20 s of two T players of round 8 who walk together (10 to 30 s), in ~/cs2/smoke3/run.
#    A dead proxy blocks the network for Python, so a step that would download something fails here and not at night.
export http_proxy=http://127.0.0.1:9 https_proxy=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 HTTPS_PROXY=http://127.0.0.1:9
export HF_HUB_OFFLINE=1
GT=$P/gt
P=$T/run
rm -rf "$P"
mkdir -p "$P/eval"
ln -s "$GT" "$P/gt"
# step <name> <line to show> <command...>: runs the command in a subshell, then prints PASS with that line, or FAIL
step() {
  local name=$1 show=$2 line
  shift 2
  if ( "$@" ) > "$P/$name.log" 2>&1; then
    line=$(grep -v -E '^[IW][0-9]{4}' "$P/$name.log" | grep -E "$show" | tail -1)
    [ -n "$line" ] || line=$(grep -v -E '^[IW][0-9]{4}' "$P/$name.log" | tail -1)
    pass "$name: $(echo "$line" | cut -c1-170)"
  else
    fail "$name"; grep -v -E '^[IW][0-9]{4}' "$P/$name.log" | tail -6
  fi
}
step frames "kept" mp frames "$CLIPS" "$P/gt" "$P/frames" r07_T_logga,r07_T_urugvay --start 10 --end 30
step frames15 "kept" mp frames "$CLIPS" "$P/gt" "$P/frames15" r07_T_logga --fps 15 --start 10 --end 30
step team "Wrote" mp team_clips "$CLIPS" "$P/gt" "$P/team" r07_CT_vovchik --limit_s 2
step retrieval "Wrote" retrieval3
step pairs "Wrote" pairs3
step aliked "LightGlue:" features3 aliked
step sift "^SIFT" features3 sift
step match_aliked "share" matchability3 aliked
step inc_aliked "main model" sfm aliked incremental r07 inc_aliked_r07 10
step glob_sift "main model" sfm sift global r07 glob_sift_r07 0
step solo "main model" solo aliked r07_T_logga
step solo2 "main model" solo aliked r07_T_urugvay
step merge "main model" merge3 aliked r07 merge_aliked_r07
step orb "main model|maps started" orb3 r07_T_logga orb_r07
step dpvslam "main model" dpvslam3 r07_T_logga dpvslam_r07_T_logga
step table "all" table3
if grep -q "main model: 2 of 2 players merged" "$P/inc_aliked.log"; then
  pass "joint SfM put the two players in one map: $(grep -o 'ATE [0-9.]* units = [0-9.]* m' "$P/inc_aliked.log" | head -1)"
else
  fail "joint SfM did not put the two players in one map; see $P/inc_aliked.log"
fi
if grep -q "main model: 2 of 2 players merged" "$P/merge.log"; then
  pass "our merge put the two players in one map: $(grep -o 'ATE [0-9.]* units = [0-9.]* m' "$P/merge.log" | head -1)"
else
  fail "our merge did not put the two players in one map; see $P/merge.log"
fi
echo "Setup done. The night's main table on this test is $P/eval/table.txt; the merged map is $P/eval/merge_aliked_r07_paths.png"
