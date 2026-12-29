#!/usr/bin/env bash
# setup.sh: prepares a Linux machine with an NVIDIA GPU for the final run, see README.md. Everything goes into one work
# folder, so deleting that folder (and what its fast/ points to) removes it again. Run it again at any time: it skips what
# is already there.
# Usage: bash setup.sh [work folder]        default: /workspace/final_run, or ~/final_run where there is no /workspace
# In front of it, FRAMES=<loopmap_frames.tar> and WEIGHTS=<model.safetensors> say where these files are, if it does not
# find them by itself.
# Python, the frames and the matches need a fast disk. On many rented machines /workspace is a network drive; they then go
# to the machine's own disk, and fast/ in the work folder is a link to it (FAST=<folder> in front chooses the place).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
if [ -n "${1:-}" ]; then W=$1; elif [ -d /workspace ]; then W=/workspace/final_run; else W=$HOME/final_run; fi
LOOPMAP=551a64e4ec9ec6f1b6e22516589888ed719cee05        # LoopMap's version of 28 Dec 2026
# at most the versions of our tests, so that a newer one cannot break a step in the middle of the night
TOOLS="numpy<2.6 scipy<1.19 pillow<13 matplotlib<3.12 einops<0.9 safetensors<0.9 opencv-python-headless<6 huggingface_hub<2
imageio-ffmpeg<0.9 pycolmap==4.2.1"
stop() { echo "STOP: $*"; exit 1; }
free_gb() { df -Pk "$1" | awk 'NR == 2 {print int($4 / 1048576)}'; }
disk() { df -Pk "$1" | awk 'NR == 2 {print $1}'; }
first() { local f; for f in "$@"; do if [ -f "$f" ]; then echo "$f"; return; fi; done; }

echo "== Machine"
command -v nvidia-smi > /dev/null || stop "there is no NVIDIA GPU here (nvidia-smi is missing)"
nvidia-smi --query-gpu=index,name,memory.total,memory.free,driver_version --format=csv
mkdir -p "$W/code" "$W/weights" "$W/cache"
cd "$W"
W=$PWD
if [ ! -e fast ]; then                                  # also when it links to a folder that is gone
  rm -f fast
  case $(stat -f -c %T .) in
    ext*|xfs|btrfs|zfs|overlay*|tmpfs|f2fs) mkdir fast ;;
    *) FAST=${FAST:-/tmp/final_run_fast}
       mkdir -p "$FAST"
       if [ "$(free_gb "$FAST")" -ge 15 ]; then ln -s "$FAST" fast; else mkdir fast; fi ;;
  esac
fi
echo "work folder: $W, $(free_gb .) GB free; its fast part: $(readlink -f fast), $(free_gb fast/) GB free"
if [ ! -f fast/env_done ]; then
  if [ "$(disk .)" = "$(disk fast/)" ]; then need=22; else need=10; fi
  [ "$(free_gb .)" -ge $need ] || stop "$W needs $need GB of free space"
  [ "$(free_gb fast/)" -ge 15 ] || stop "$(readlink -f fast) needs 15 GB of free space"
fi

echo "== Code and true paths"
cp "$HERE/run.py" "$HERE"/../scripts/{mpov.py,loopmap_windows.py,final_map.py,final_map_viewer.html,map_checks.py} code/
tar -xzf "$HERE/ground_truth.tar.gz"
echo "$(ls gt/*_gt.tum | wc -l) true paths (expected: 20)"

echo "== Python with PyTorch, COLMAP and LoopMap (some minutes)"
if [ ! -f fast/env_done ]; then
  rm -rf fast/env
  own=""
  for py in python3 python; do
    if [ -z "$own" ] && $py -c "import sys, venv, ensurepip, torch, torchvision
assert sys.version_info >= (3, 10) and tuple(map(int, torch.__version__.split('.')[:2])) >= (2, 4)
assert torch.zeros(1).cuda().item() == 0" > /dev/null 2>&1; then own=$py; fi
  done
  if [ -n "$own" ]; then
    echo "with the PyTorch that is already on this machine"
    $own -m venv --system-site-packages fast/env
    install() { fast/env/bin/python -m pip install --quiet --disable-pip-version-check "$@"; }
    install $TOOLS
  else
    echo "with its own PyTorch (about 3 GB to download)"
    export UV_CACHE_DIR=$W/fast/uv_cache UV_PYTHON_INSTALL_DIR=$W/fast/python UV_NO_MODIFY_PATH=1
    [ -x fast/bin/uv ] || curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR="$W/fast/bin" sh
    fast/bin/uv venv --quiet --python 3.12 fast/env
    install() { fast/bin/uv pip install --quiet --python fast/env/bin/python --torch-backend=auto "$@"; }
    install torch torchvision $TOOLS
  fi
  rm -rf fast/loopmap_code
  mkdir fast/loopmap_code
  curl -LsSf "https://github.com/facebookresearch/loopmap/archive/$LOOPMAP.tar.gz" | tar -xz --strip-components=1 -C fast/loopmap_code
  install --no-deps ./fast/loopmap_code
  rm -rf fast/uv_cache
  touch fast/env_done
fi
if ! { command -v gcc || command -v cc || command -v clang; } > /dev/null; then
  { [ "$(id -u)" = 0 ] && apt-get update -qq && apt-get install -y -qq gcc libc6-dev > /dev/null; } ||
    echo "no C compiler here: LoopMap will work, but in its slower plain mode"
fi

echo "== Frames"
if [ ! -f fast/frames_done ]; then
  tar=$(first "${FRAMES:-}" loopmap_frames.tar "$HERE/loopmap_frames.tar" /workspace/loopmap_frames.tar ~/loopmap_frames.tar /tmp/loopmap_frames.tar)
  [ -n "$tar" ] || stop "loopmap_frames.tar (371 MB, on the team's shared drive) is missing: copy it into $W and run this again"
  tar -xf "$tar" -C fast frames
  touch fast/frames_done
fi
ln -sfn fast/frames frames
echo "$(find fast/frames -name '*.jpg' | wc -l) frames (expected: 5508)"

echo "== LoopMap's weights"
if [ ! -s weights/model.safetensors ]; then
  w=$(first "${WEIGHTS:-}" /workspace/vamr/weights/loopmap/model.safetensors /tmp/vamrfast/model.safetensors \
    ~/.cache/huggingface/hub/models--facebook--loopmap/snapshots/*/model.safetensors)
  if [ -z "$w" ]; then
    echo "LoopMap's weights (4.3 GB) are missing. Either put WEIGHTS=<path of model.safetensors> in front of this command,"
    echo "or download them with a Hugging Face account that has access to https://huggingface.co/facebook/loopmap :"
    echo "  cd $W && fast/env/bin/hf auth login && fast/env/bin/hf download facebook/loopmap model.safetensors --local-dir weights"
    stop "run this again once they are there"
  fi
  ln -sf "$(readlink -f "$w")" weights/model.safetensors
fi

echo "== Test"
fast/env/bin/python -c "import torch; torch.zeros(1).cuda(); print('PyTorch', torch.__version__, 'on', torch.cuda.get_device_name(0))"
fast/env/bin/python -c "import pycolmap, scipy, matplotlib, imageio_ffmpeg; print('pycolmap', pycolmap.__version__)"
fast/env/bin/python -c "from loopmap.inference import LoopMapper; from safetensors import safe_open
print('LoopMap with', len(safe_open('weights/model.safetensors', 'pt').keys()), 'weights')"
cat > start.sh <<'END'
#!/usr/bin/env bash
# start.sh: starts the final run, or continues it. Words after it go to code/run.py, which explains them at its top.
cd "$(dirname "$0")"
[ -x fast/env/bin/python ] || { echo "First run setup.sh again: this machine's own disk was emptied."; exit 1; }
case " $* " in *" --"*) exec fast/env/bin/python code/run.py "$@" ;; esac
nohup "$PWD/fast/env/bin/python" "$PWD/code/run.py" "$@" >> console.log 2>&1 < /dev/null &
sleep 5
tail -n 3 console.log
END
echo "READY. Start with:  bash $W/start.sh"
