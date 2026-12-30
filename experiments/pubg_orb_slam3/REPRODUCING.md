[Front page](../../README.md) · [All parts](../README.md) · [This part](README.md) · [Wiki](../../wiki/Home.md)

# Reproduction notes

These scripts target Apple Silicon macOS with Homebrew under `/opt/homebrew`. Linux and Windows builds need path/toolchain adjustments. The saved results are from the original experiment; the clean-checkout build procedure below has not been rerun end to end.

## Build

Requirements: Xcode command-line tools, Git, CMake, Python 3, FFmpeg, and Homebrew Eigen 3, Boost, and OpenSSL. `environment.json` records the original environment. `requirements-lock.txt` records installed Python versions; package availability on another machine may differ.

Start from the team repository root, then enter the experiment directory. All subsequent commands run from that directory:

```bash
cd experiments/pubg_orb_slam3
```

```bash
mkdir -p vendor logs data results
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt

git clone https://github.com/UZ-SLAMLab/ORB_SLAM3.git vendor/ORB_SLAM3
git -C vendor/ORB_SLAM3 checkout 4452a3c4ab75b1cde34e5505a36ec3f9edcdc4c4
git -C vendor/ORB_SLAM3 apply ../../source_changes.patch
tar -xf vendor/ORB_SLAM3/Vocabulary/ORBvoc.txt.tar.gz -C vendor/ORB_SLAM3/Vocabulary

git clone --branch 4.10.0 --depth 1 https://github.com/opencv/opencv.git vendor/opencv
.venv/bin/python scripts/build_opencv.py
.venv/bin/python scripts/build_slam.py
```

The patch is the authoritative record of the source changes. Do not additionally run `patch_headless.py` after applying it; that helper records part of the original adaptation workflow. The build expects Eigen at `/opt/homebrew/opt/eigen@3`, OpenSSL at `/opt/homebrew/opt/openssl@3`, and Boost serialization in `/opt/homebrew/lib`.

Changes remove the Pangolin viewer dependency, adapt legacy C++ constructs for Apple Clang, and add diagnostic accessors. The headless map drawer retains camera-pose state. The upstream boolean increment is replaced with assignment to `true` to preserve its old boolean-increment behavior under C++17.

## Prepare input

Obtain the source footage separately from the credited source, using an authorized copy. Place the approximately 60-second segment starting at source time 02:12 in `data/pubg_clip.mp4`. The preparation script uses its first 30 seconds. Source offsets are approximate; acquisition/seek differences can change the extracted frames.

```bash
.venv/bin/python scripts/prepare_clip.py
mkdir -p data/walk_frames
ffmpeg -hide_banner -loglevel error -i data/pubg_clip.mp4 -ss 24 -t 18 -vf 'fps=30,scale=960:540' -q:v 3 data/walk_frames/%06d.jpg
.venv/bin/python scripts/prepare_walk_manifest.py
.venv/bin/python scripts/prepare_crop.py
```

The shared manifest helper regenerates absolute paths for the local checkout. It was added for sharing; the original frame directories and path-specific manifests are not included. The project root used by these scripts is the experiment directory, not the team repository root.

## Run and render

Use new names so saved reference results are preserved:

```bash
.venv/bin/python scripts/run_trial.py --name rerun_initial --fov 90
.venv/bin/python scripts/summarize.py results/rerun_initial data/frames --source-start 132

.venv/bin/python scripts/run_trial.py --name rerun_walk --fov 90 --walk
.venv/bin/python scripts/summarize.py results/rerun_walk data/walk_frames --source-start 156

.venv/bin/python scripts/run_trial.py --name rerun_crop --fov 90 --crop
.venv/bin/python scripts/summarize.py results/rerun_crop data/walk_crop_frames --source-start 156
```

Each runner call has a 180-second subprocess timeout. Installation and compilation take substantially longer than processing these short clips. The preview renderer also needs FFmpeg. The retained logs describe original runs, with local project paths replaced by `<PROJECT_ROOT>`; they are not commands to execute verbatim.
