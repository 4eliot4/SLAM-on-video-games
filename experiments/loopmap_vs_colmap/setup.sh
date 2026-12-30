#!/usr/bin/env bash
# Target image: runpod/pytorch:1.0.2-cu1281-torch280-ubuntu2404
set -euo pipefail
mkdir -p /workspace/vamr/{data,results,third_party,weights}
cd /workspace/vamr
checkout() {
    local repo="third_party/$1"
    if [[ ! -d "$repo/.git" ]]; then
        git init -q "$repo"
        git -C "$repo" remote add origin "https://github.com/facebookresearch/$1.git"
        git -C "$repo" fetch --depth 1 origin "$2"
        git -C "$repo" checkout --detach FETCH_HEAD
    fi
    [[ "$(git -C "$repo" rev-parse HEAD)" == "$2" ]] || { echo "Check revision in $repo"; exit 1; }
}
checkout vggt a288dd0f14786c93483e45524328726ab7b1b4ce
checkout loopmap c9000a8307def5920f118fdb3dc70438f164d3f6
python -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install -e third_party/loopmap pycolmap-cuda12==4.2.1 trimesh hydra-core iopath 'huggingface_hub>=1'
site_dir=$(python -c 'import site; print(site.getsitepackages()[0])')
echo "$PWD/third_party/vggt" > "$site_dir/vggt.pth"
if [[ ! -f weights/vggt.pt ]]; then
    curl -fL --retry 3 https://huggingface.co/facebook/VGGT-1B/resolve/main/model.pt -o weights/vggt.pt.part
    echo "d15bf50a8615c8225ed48b51ea5cac673d82442ec0309036df555a053253afe0  weights/vggt.pt.part" | sha256sum -c -
    mv weights/vggt.pt.part weights/vggt.pt
fi
python -c 'import torch, pycolmap; from loopmap import LoopMap; from vggt.models.vggt import VGGT; assert torch.cuda.is_available() and pycolmap.has_cuda'
# After access approval at https://huggingface.co/facebook/loopmap
# hf auth login
# hf download facebook/loopmap model.safetensors --local-dir weights/loopmap
