[Front page](../../../README.md) · [All parts](../../README.md) · [This part](../README.md) · [Wiki](../../../wiki/Home.md)

# Runbook: every step and command, from the recordings to the results

Parts A to I are the procedure of the first week in November 2026, from recording the clips to the tables in [results_week1.md](results_week1.md). Parts J to M are the four overnight runs, and Part N is the final run of 29 December. If you only want the final maps, go to [Part N](#part-n-the-final-run).

The runbook assumes a Windows laptop with an NVIDIA GPU (ours: RTX 4060 Laptop GPU, 8 GB), Ubuntu 22.04 in WSL2 for everything that needs Linux, and this repository inside Ubuntu. The commands call this part of it (`experiments/cs2_slam`) `~/VAMR_CS2`; step C3 sets that name up. Most steps end with a **Check:** that says what to look for. The clip we benchmarked is called `clip1` from Part B on; to run another clip, see [Adapting to another clip](#adapting-to-another-clip) at the end.

## Before you start

Five quick checks on the Windows laptop prevent the most likely failures. Everything in this runbook runs on that laptop: Parts A and B in Windows, Parts C to H and J inside Ubuntu (WSL2).

- **Keep C: clean; everything goes on D:.** About 100 GB free on D: is enough: our rough estimate is 50 to 70 GB for Ubuntu, CUDA, the conda environments, model weights and videos. Write down C:'s free space now (File Explorer, This PC) to compare after the cleanup in Part I.
- **Update the NVIDIA driver** in the NVIDIA App. NVIDIA's WSL guide says this Windows driver is the only driver you need, also for Ubuntu.
- **Keep your CS2 account safe.** HLAE always starts CS2 with `-insecure`, which blocks VAC-protected servers, and its FAQ says you will not get banned as long as you only watch demos with it. Never queue for a match in a CS2 that HLAE or CS Demo Manager started; close it and start CS2 normally from Steam.
- **Close anti-cheat clients** such as FACEIT AC before recording. HLAE's FAQ lists them as a cause of launch failures.
- **After a CS2 update**, update HLAE too if it stops working. Its recent releases adjusted to CS2 updates within a few days.

**Folder convention used below.** Everything we create on Windows goes under two folders on D:: `D:\cs2data` (demos, clips, tools) and `D:\WSL` (Ubuntu's virtual disk and its swap file). Inside Ubuntu, D: appears as `/mnt/d`. Our working copies live in `~/cs2` inside Ubuntu, which is physically inside `D:\WSL`. Only CS Demo Manager's app and its small database stay on C:, because its docs give no way to move them; Part I removes them.

## Part A, Windows: record the clips and share them

CS Demo Manager (CS:DM) downloads your replays, starts CS2 through HLAE, and records any player's first-person view straight to MP4. Its documentation is linked under Sources.

- **A1. Install CS Demo Manager.** Download the latest Windows installer from its [GitHub releases](https://github.com/akiver/cs-demo-manager/releases) and install it. Start it, keep **Embedded (recommended)** on the connection screen, and click **Connect**. It brings its own database. The app (in %LOCALAPPDATA%\\Programs\\CS Demo Manager) and its database (in %USERPROFILE%\\.csdm) stay on C:, which its docs give no option to change; Part I removes both.
- **A2. Install HLAE and FFmpeg on D:, not through CS:DM's install buttons.** Download HLAE's portable .zip from its [GitHub releases](https://github.com/advancedfx/advancedfx/releases) and extract it to `D:\cs2data\tools\HLAE`. Download an FFmpeg Windows build, for example the essentials .zip from [gyan.dev](https://www.gyan.dev/ffmpeg/builds/), and extract it to `D:\cs2data\tools\ffmpeg`. Then in CS:DM open **Settings → Video**, click **Enable custom location** in the HLAE section and select `HLAE.exe`, and do the same in the FFmpeg section for `ffmpeg.exe` (in its `bin` folder). Custom locations turn off auto-update, so after a CS2 update, download a fresh HLAE .zip.
- **A3. Set every video option** as in the table below. **Settings → Video** only holds the HLAE and FFmpeg locations. The other options (Output, HLAE config folder and parameters, FFmpeg) appear in the video window you open from a match's **Video** tab, and the per-sequence options in the sequence window. After the first test clip, check in VLC (**Tools → Codec Information**) that it really is 1920×1080 and not stretched.
- **A4. Get the replay.** With Steam running, click **Download** in the sidebar, open the **Valve** tab, click **Continue**, pick a match and click **Download**. Only your last 8 matchmaking matches are listed. For an older match, paste its share code under **Pending Downloads → Share Code**; codes expire one month after the match. The docs do not say where downloads are saved, so search Windows for the new .dem, move it to D:\\cs2data\\demos, and add that folder as a demos folder in CS:DM's settings. Then on the Demos page, select that folder, select the demo, click Analyze, and open the resulting match from the Matches page.
- **A5. Choose the clip segments.** Open the match and note start and end ticks for the four clips from the round timeline. Replays run at 64 ticks per second, so 30 seconds is 1,920 ticks. Write the ticks into the clip log ([dataset.md](dataset.md)).
- **A6. Create one sequence per clip.** In the match, open the **Video** tab, click **Add new sequence**, and type the start and end ticks. Right-click an event on the timeline, choose **Focus camera** and pick the player. Untick **Player voices** and **Show X-Ray**. For the clean version (no HUD, crosshair or gun), put `sv_cheats 1`, `cl_drawhud 0` and `r_drawviewmodel 0` in the sequence's **CFG** box, one per line. **Show only death notices** gives the kill-feed version instead.
- **A7. Record.** Click **Add to queue**, then **Resume** (the queue starts paused). CS:DM starts CS2 through HLAE and records. Each video lands in a subfolder named after its video ID inside `D:\cs2data\clips`. Play it in VLC; Windows Media Player may show a black screen.
- **A8. Optional, skipped in week 1: add a live clip.** First set the NVIDIA App's recording save location to `D:\cs2data\instant-replay`, so its videos stop landing on C:. Then copy your Instant Replay clip of a death and spectate into `D:\cs2data\clips` and log it as clip 3.
- **A9. Share the replay and the clips with the team.** Upload the whole `.dem` and all clips to the shared folder, named like `m01_r05_<player>_hud.mp4`, and complete the clip log.

| Section | Option | Value | Why |
| --- | --- | --- | --- |
| HLAE | Custom location | `D:\cs2data\tools\HLAE\HLAE.exe` | Keeps HLAE off C: |
| HLAE | Config folder | `D:\cs2data\tools\hlae-config` (create the empty folder first) | HLAE calls this optional but recommended: a fresh config, so recording never changes your normal CS2 settings |
| HLAE | Parameters | Leave empty | Not needed |
| FFmpeg | Custom location | `...\tools\ffmpeg\<build folder>\bin\ffmpeg.exe` | Keeps FFmpeg off C: |
| Output | Recording system | HLAE | Records straight to video, with no raw image files |
| Output | Output | Video | We only need the video file |
| Output | Encoder software | FFmpeg | VirtualDub writes uncompressed .avi, meant for editing |
| Output | Width × Height | 1920 × 1080 | Native 16:9; our camera intrinsics assume it |
| Output | Frame rate | 60 | We reduce it to 15 fps later (step B6) |
| Output | Output folder | `D:\cs2data\clips` | Keeps videos off C: |
| Output | Close the game when recording is done | On | Frees the GPU, and you never play in the CS2 that HLAE started |
| Output | Keep recorded files if the game crashes | On | A crash still leaves the part already recorded |
| Output | Show only death notices | Off, except for a kill-feed version | On hides the HUD except the kill feed; the gun and crosshair stay |
| Output | Concatenate sequences | Off | One file per clip, matching its tick range |
| FFmpeg | Video container | mp4 | Every tool in Parts B to H reads it |
| FFmpeg | Video codec | libx264 | The default, and widely supported |
| FFmpeg | Quality (-crf) | 18 | Not 0: lossless files are huge and some players cannot play them |
| FFmpeg | Audio codec, Audio bitrate | Leave the defaults | We do not record audio |
| FFmpeg | Input parameters | Leave empty | Not needed |
| FFmpeg | Output parameters | Leave empty | If filled in, Quality is ignored and `-crf` must go in here instead |
| In-game (per sequence) | Record audio | On or off, your choice | SLAM ignores audio and it adds little to the file size; gunshot sounds could even help sync live clips |
| In-game | Player voices | Off | Keeps other players' voice chat out of clips we share |
| In-game | Show X-Ray | Off | Outlines through walls would create fake image features |
| In-game | Show assists | Off | Less text in the kill feed |
| Players (per sequence) | Force highlight kills | Off | The red borders are extra overlays |
| Players | Names, hide or show kills, voices | Leave as they are | No effect on our data |
| CFG (per sequence) | Game commands | Clean version: `sv_cheats 1`, `cl_drawhud 0`, `r_drawviewmodel 0`, one per line. HUD version: empty. Either can add the optional `mirv_camio` line below | Runs when the sequence starts; the three commands hide the HUD, crosshair and gun |

**Faster for many players.** Right-click a player on the match scoreboard and choose **Generate video**, or use **Generate player's sequences** in the Video tab. That dialog sets the camera POV and start and stop delays for all of that player's sequences.

**Optional experiment: exact camera export.** Put `mirv_camio export start D:\cs2data\clips\clip1.cam` in the sequence's **CFG** box, which runs at the start of the sequence. Afterwards, check whether the file contains one line per frame. If it does, it is more exact ground truth than the replay ticks in Part C.

## Part B, Windows: Ubuntu in WSL2, CUDA and conda

Most SLAM code expects Linux, so it runs in Ubuntu 22.04 inside WSL2, and the GPU works there through the Windows driver. Use 22.04 rather than a newer Ubuntu: the projects below were tested on it, and its compiler works with CUDA 12.1.

**Pasting tip.** In PowerShell, paste one line at a time. In the Ubuntu window, a block of several lines is fine: if Windows Terminal warns about a multi-line paste, choose **Paste anyway**, because each line is a separate command.

- **B0. Point WSL at D: before installing anything.** By default WSL keeps its swap file in `%Temp%` on C: and puts new distributions under `%LocalAppData%\wsl`, also on C:. The settings below move both to `D:\WSL`. `sparseVhd` (marked experimental by Microsoft) lets Ubuntu's virtual disk give space back to D: when you delete files inside it; it only applies to disks created after it is set, so do this step first. In PowerShell, run these two lines one at a time:

```powershell
mkdir D:\WSL
notepad $env:USERPROFILE\.wslconfig
```

Notepad asks whether to create the file: click **Yes**, paste the text below, save with Ctrl+S, and close Notepad.

```text
[general]
distributionInstallPath=D:\\WSL

[wsl2]
swapFile=D:\\WSL\\swap.vhdx

[experimental]
sparseVhd=true
```

Check it with `Get-Content $env:USERPROFILE\.wslconfig`; it must show exactly these lines.

- **B1. Install Ubuntu 22.04.** Open PowerShell with **Run as administrator** and run the commands below, then restart Windows. The --location option puts Ubuntu's virtual disk in D:\\WSL\\Ubuntu-22.04; afterwards that folder must contain an ext4.vhdx file. If the name is not accepted, `wsl --list --online` shows the exact one. Then open **Ubuntu 22.04** from the Start menu and create a Linux username and password. `wsl -l -v` must show VERSION 2.

```powershell
wsl --install -d Ubuntu-22.04 --location D:\WSL\Ubuntu-22.04
wsl --update
wsl -l -v
Get-ChildItem D:\WSL\Ubuntu-22.04
```

**If `--location` is not accepted, or Ubuntu still landed on C:,** move it with Microsoft's export and import commands. Run these in PowerShell after creating your Linux user:

```powershell
wsl --export Ubuntu-22.04 D:\WSL\ubuntu.tar
wsl --unregister Ubuntu-22.04
wsl --import Ubuntu-22.04 D:\WSL\Ubuntu-22.04 D:\WSL\ubuntu.tar
Remove-Item D:\WSL\ubuntu.tar
```

An imported Ubuntu logs you in as root. To get your own user back, run this inside Ubuntu (with your Linux username), then `wsl --terminate Ubuntu-22.04` in PowerShell:

```bash
printf '[user]\ndefault=YOUR_LINUX_USERNAME\n' | sudo tee -a /etc/wsl.conf
```

- **B2. Check the GPU inside Ubuntu.** Run `nvidia-smi`; it must list the RTX 4060. Never install an NVIDIA driver inside Ubuntu.
- **B3. Install basic tools.**

```bash
sudo apt update && sudo apt install -y build-essential git wget unzip ffmpeg
```

- **B4. Install the CUDA 12.1 toolkit**, which provides `nvcc` for compiling the SLAM code. NVIDIA's guide says the old WSL-specific repository is deprecated, so use the normal Ubuntu 22.04 repository and a versioned toolkit package (never `cuda-drivers`). At the end, `nvcc --version` must report release 12.1.

```bash
wget https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2204/x86_64/cuda-keyring_1.1-1_all.deb
sudo dpkg -i cuda-keyring_1.1-1_all.deb
sudo apt update
sudo apt install -y cuda-toolkit-12-1
echo 'export CUDA_HOME=/usr/local/cuda-12.1' >> ~/.bashrc
echo 'export PATH=$CUDA_HOME/bin:$PATH' >> ~/.bashrc
source ~/.bashrc
nvcc --version
```

- **B5. Install Miniconda.** If conda asks you to accept its Terms of Service for the default channels, run the `conda tos accept` commands it prints.

```bash
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3-latest-Linux-x86_64.sh -b -p $HOME/miniconda3
$HOME/miniconda3/bin/conda init bash
source ~/.bashrc
```

- **B6. Copy the clips into Ubuntu and make SLAM-sized frames.** No renaming is needed. First list where your clips are on D:, and adjust the folder in the `cp` line below if it differs. The second block turns clip B2 into the working copy that Parts C to H call `clip1`: a 960×540, 15 fps video without audio, plus about 1,665 PNG frames. Working on Ubuntu's own disk is much faster than reading `/mnt/d`.

```bash
find /mnt/d/cs2data -name "*.mp4"
```

```bash
mkdir -p ~/cs2/clips ~/cs2/results
cp /mnt/d/cs2data/clips/m01_r03/*.mp4 ~/cs2/clips/
cd ~/cs2
ffmpeg -i clips/m01_r03_B2_devil110_clean.mp4 -vf "fps=15,scale=960:540" -an clip1_15fps.mp4
mkdir -p clip1_frames
ffmpeg -i clip1_15fps.mp4 clip1_frames/%06d.png
ls clip1_frames | wc -l
```

**Camera intrinsics for these frames:** fx = fy = 360, cx = 480, cy = 270, no distortion.

**If a build is killed** while compiling CUDA code, Ubuntu ran out of memory. Run the same install command again with `MAX_JOBS=2` in front of it.

**Keep D: lean as you go.** After each install in Parts C to G, clear the download caches inside Ubuntu. Frame folders can be deleted once a clip is scored, because ffmpeg recreates them in seconds. To see how much Ubuntu uses, run `df -h /` inside it or check the size of `D:\WSL` in File Explorer.

```bash
conda clean --all -y
pip cache purge
```

## Part C, in WSL: ground truth from the replay

The replay stores every player's position and view angles at every tick. The script below turns one player's tick range into a camera path in TUM format, and draws that path on the map's radar image.

- **C1. Create the evaluation environment**, which Part H uses too.

```bash
conda create -n cs2eval python=3.11 -y
conda activate cs2eval
pip install demoparser2 "awpy[plot]" evo
```

- **C2. Copy the replay into Ubuntu.** Copy the replay you moved to `D:\cs2data\demos` in step A4 with `cp "/mnt/d/cs2data/demos/<match>.dem" ~/cs2/m01.dem`.
- **C3. Get this repository and copy its scripts into `~/cs2`.** The second command gives the folder `experiments/cs2_slam` the short name `~/VAMR_CS2`, which all later steps use. The scripts are in [`scripts/`](../scripts): `gt_from_demo.py` makes the ground truth, `retime.py`, `row.py` and `span.py` score the runs, and the rest are small helpers for Parts G and H. Check: `ls` lists the copied files.

```bash
cd ~
git clone https://github.com/4eliot4/SLAM-on-video-games.git
ln -s ~/SLAM-on-video-games/experiments/cs2_slam ~/VAMR_CS2
cp ~/VAMR_CS2/scripts/*.py ~/VAMR_CS2/scripts/*.sh ~/cs2/
ls ~/cs2/*.py ~/cs2/*.sh
```

- **C4. Run it with the same ticks as the CS:DM sequence.** The player name must match the scoreboard. If it does not, the script prints the names it found.

```bash
conda activate cs2eval
cd ~/cs2
python gt_from_demo.py m01.dem "DEVIL 110" de_mirage 19680 26784 clip1
```

- **C5. Check the answer key.** Stay in `~/cs2` with `cs2eval` active, as in C4. Run the three blocks below one at a time and compare with what each should show.

  ```bash
  head -3 clip1_gt.tum
  ```

  Shows the first three poses. Each line has 8 numbers: the time in seconds, the position x, y, z in game units, and the orientation as 4 quaternion numbers. The time must start at `0.000000` and grow by `0.015625` (one tick) or `0.031250` (if the replay stores every other tick).

  ```bash
  wc -l clip1_gt.tum
  tail -1 clip1_gt.tum
  ```

  Counts the poses and shows the last one. Expect about 7,105 lines (or about 3,553), and a last time close to `111.0`.

  ```bash
  explorer.exe .
  ```

  Opens `~/cs2` in Windows Explorer. Open `clip1_path.png`: the red line must start at T spawn, go through mid and end at B site, the same route you see in clip B2. It should follow the map's corridors, with no straight jumps through walls. If the line looks mirrored or rotated against the map, the game's angle convention differs from the script's assumption. If the picture is missing because the script printed "Radar plot skipped", the answer key itself is still fine for scoring.

**What we tested.** On the real replay the plotted path follows the route seen in clip B2, and after the timing correction in H6 the most precise SLAM runs agree with the ground truth to about 5 game units (12 cm). The ATE in Part H uses positions only.

## Part D, in WSL: DPV-SLAM

Environment `dpvo`, folder `~/DPVO`.

- **D1. Install.** Check: the `python -c` line prints `2.3.1 12.1 True`.

```bash
cd ~
git clone https://github.com/princeton-vl/DPVO.git --recursive
cd DPVO
conda env create -f environment.yml
conda activate dpvo
wget https://gitlab.com/libeigen/eigen/-/archive/3.4.0/eigen-3.4.0.zip
unzip eigen-3.4.0.zip -d thirdparty
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())"
pip install --no-build-isolation .
./download_models_and_data.sh
```

- **D2. Smoke test** on the repo's sample video.

```bash
python demo.py --imagedir=movies/IMG_0492.MOV --calib=calib/iphone.txt --stride=5 --plot
```

- **D3. Write the calibration file.**

```bash
echo "360 360 480 270" > calib/cs2_960x540.txt
```

- **D4. Run clip 1 with loop closure, timed and with a GPU log.** Takes a few minutes.

```bash
conda activate dpvo
cd ~/DPVO
nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -l 1 > ~/cs2/results/clip1_dpvslam_gpu.log &
SECONDS=0
python demo.py --imagedir=$HOME/cs2/clip1_frames --calib=calib/cs2_960x540.txt --stride=1 --plot --save_trajectory --opts LOOP_CLOSURE True
echo $SECONDS > ~/cs2/results/clip1_dpvslam_seconds.txt
kill $!
```

- **D5. Copy the trajectory.** Check: `wc` prints `1666`.

```bash
cp ~/DPVO/saved_trajectories/result.txt ~/cs2/results/clip1_dpvslam.txt
wc -l ~/cs2/results/clip1_dpvslam.txt
```

- **D6. Set up scoring.** This makes evo save its plots as files instead of opening windows. `retime.py` and `row.py` came with the repository in step C3. Check: `ls` lists both files.

```bash
conda activate cs2eval
evo_config set plot_backend Agg
ls ~/cs2/retime.py ~/cs2/row.py
```

- **D7. Score it.** Check: the last line shows Tracked, ATE, Speed and Peak GPU. Copy it into the results table (H1).

```bash
conda activate cs2eval
cd ~/cs2
python retime.py results/clip1_dpvslam.txt 15 results/clip1_dpvslam_sec.txt
evo_ape tum clip1_gt.tum results/clip1_dpvslam_sec.txt --align --correct_scale --t_max_diff 0.02 --plot_mode xy --no_warnings --save_plot results/clip1_dpvslam.pdf --save_results results/clip1_dpvslam.zip
python row.py clip1_dpvslam
```

- **D8. Optional: plain DPVO**, the same run without loop closure.

```bash
conda activate dpvo
cd ~/DPVO
nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -l 1 > ~/cs2/results/clip1_dpvo_gpu.log &
SECONDS=0
python demo.py --imagedir=$HOME/cs2/clip1_frames --calib=calib/cs2_960x540.txt --stride=1 --save_trajectory --name clip1_dpvo
echo $SECONDS > ~/cs2/results/clip1_dpvo_seconds.txt
kill $!
cp saved_trajectories/clip1_dpvo.txt ~/cs2/results/clip1_dpvo.txt
conda activate cs2eval
cd ~/cs2
python retime.py results/clip1_dpvo.txt 15 results/clip1_dpvo_sec.txt
evo_ape tum clip1_gt.tum results/clip1_dpvo_sec.txt --align --correct_scale --t_max_diff 0.02 --plot_mode xy --no_warnings --save_plot results/clip1_dpvo.pdf --save_results results/clip1_dpvo.zip
python row.py clip1_dpvo
```

## Part E, in WSL: MASt3R-SLAM

Environment `mast3r-slam`, folder `~/MASt3R-SLAM`. The checkpoints are about 3 GB.

- **E1. Install.** Check: the torch line prints `2.5.1+cu121 12.1 True`, and the last line prints a usage list that includes `--no-viz`. Running it again replaces a broken environment; `git clone` then says the folder exists, which is fine. `windows` is the README's branch for WSL; the build fixes come from [issue 122](https://github.com/rmurai0610/MASt3R-SLAM/issues/122).

```bash
conda deactivate
cd ~
conda create -n mast3r-slam python=3.11 -y
conda activate mast3r-slam
pip install torch==2.5.1 torchvision==0.20.1 torchaudio==2.5.1 --index-url https://download.pytorch.org/whl/cu121
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())"
git clone https://github.com/rmurai0610/MASt3R-SLAM.git --recursive
cd MASt3R-SLAM
git checkout windows
git submodule update --init --recursive
pip install setuptools==70.0.0
pip install --no-build-isolation -e thirdparty/mast3r
pip install -e thirdparty/in3d
pip install --no-build-isolation -e .
mkdir -p checkpoints/
wget -c https://download.europe.naverlabs.com/ComputerVision/MASt3R/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric.pth -P checkpoints/
wget -c https://download.europe.naverlabs.com/ComputerVision/MASt3R/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric_retrieval_trainingfree.pth -P checkpoints/
wget -c https://download.europe.naverlabs.com/ComputerVision/MASt3R/MASt3R_ViTLarge_BaseDecoder_512_catmlpdpt_metric_retrieval_codebook.pkl -P checkpoints/
python main.py --help
```

- **E2. Copy the intrinsics file** ([`configs/intrinsics_cs2.yaml`](../configs/intrinsics_cs2.yaml)).

```bash
cp ~/VAMR_CS2/configs/intrinsics_cs2.yaml config/
```

- **E3. Run clip 1 with our intrinsics.** If it stops with "CUDA out of memory", write OOM in the results table and go to Part F. Lines saying `Failed to relocalize` mean it has lost track; let it run to the end.

```bash
conda activate mast3r-slam
cd ~/MASt3R-SLAM
nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -l 1 > ~/cs2/results/clip1_mast3r_calib_gpu.log &
SECONDS=0
python main.py --dataset $HOME/cs2/clip1_frames --config config/base.yaml --calib config/intrinsics_cs2.yaml --save-as calib --no-viz
echo $SECONDS > ~/cs2/results/clip1_mast3r_calib_seconds.txt
kill $!
cp logs/calib/clip1_frames.txt ~/cs2/results/clip1_mast3r_calib.txt
```

- **E4. Run it again without intrinsics.**

```bash
conda activate mast3r-slam
cd ~/MASt3R-SLAM
nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -l 1 > ~/cs2/results/clip1_mast3r_nocalib_gpu.log &
SECONDS=0
python main.py --dataset $HOME/cs2/clip1_frames --config config/base.yaml --save-as nocalib --no-viz
echo $SECONDS > ~/cs2/results/clip1_mast3r_nocalib_seconds.txt
kill $!
cp logs/nocalib/clip1_frames.txt ~/cs2/results/clip1_mast3r_nocalib.txt
```

- **E5. Score both runs.** The `0.5` doubles its times: it assumes 30 fps, our frames are 15 fps.

```bash
conda activate cs2eval
cd ~/cs2
python retime.py results/clip1_mast3r_calib.txt 0.5 results/clip1_mast3r_calib_sec.txt
evo_ape tum clip1_gt.tum results/clip1_mast3r_calib_sec.txt --align --correct_scale --t_max_diff 0.02 --plot_mode xy --no_warnings --save_plot results/clip1_mast3r_calib.pdf --save_results results/clip1_mast3r_calib.zip
python row.py clip1_mast3r_calib
python retime.py results/clip1_mast3r_nocalib.txt 0.5 results/clip1_mast3r_nocalib_sec.txt
evo_ape tum clip1_gt.tum results/clip1_mast3r_nocalib_sec.txt --align --correct_scale --t_max_diff 0.02 --plot_mode xy --no_warnings --save_plot results/clip1_mast3r_nocalib.pdf --save_results results/clip1_mast3r_nocalib.zip
python row.py clip1_mast3r_nocalib
```

## Part F, in WSL: VGGT-SLAM 2.0

Environment `vggt-slam`, folder `~/VGGT-SLAM`. The first run downloads 5 GB of VGGT weights.

- **F1. Install.** These are the steps of the repo's `setup.sh` without SAM 3 and Perception Encoder, which only the optional object search uses, plus the 352 MB loop-closure checkpoint that nothing else downloads ([issue 36](https://github.com/MIT-SPARK/VGGT-SLAM/issues/36)). Check: the torch line starts with `2.3.1` and ends with `12.1 True`, and the last line prints a usage list that includes `--log_results`. Red pip lines about dependency conflicts are fine if both checks pass.

```bash
conda deactivate
cd ~
git clone https://github.com/MIT-SPARK/VGGT-SLAM
cd VGGT-SLAM
conda create -n vggt-slam python=3.11 -y
conda activate vggt-slam
pip install -r requirements.txt
mkdir -p third_party
git clone https://github.com/Dominic101/salad.git third_party/salad
pip install -e third_party/salad
git clone https://github.com/MIT-SPARK/VGGT_SPARK.git third_party/vggt
pip install -e third_party/vggt
pip install -e .
pip install "numpy<2" opencv-python==4.11.0.86
mkdir -p ~/.cache/torch/hub/checkpoints
wget -c https://github.com/serizba/salad/releases/download/v1.0.0/dino_salad.ckpt -P ~/.cache/torch/hub/checkpoints/
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())"
python main.py --help
```

- **F2. Run clip 1.** If it stops with "CUDA out of memory", run it again with `--submap_size 4`. If that fails too, write OOM in the results table.

```bash
conda activate vggt-slam
cd ~/VGGT-SLAM
nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -l 1 > ~/cs2/results/clip1_vggtslam_gpu.log &
SECONDS=0
python main.py --image_folder $HOME/cs2/clip1_frames --max_loops 1 --submap_size 8 --log_results --skip_dense_log --log_path $HOME/cs2/results/clip1_vggtslam.txt
echo $SECONDS > ~/cs2/results/clip1_vggtslam_seconds.txt
kill $!
```

- **F3. Score it.** The final `1` is there because its frame numbers start at 1.

```bash
conda activate cs2eval
cd ~/cs2
python retime.py results/clip1_vggtslam.txt 15 results/clip1_vggtslam_sec.txt 1
evo_ape tum clip1_gt.tum results/clip1_vggtslam_sec.txt --align --correct_scale --t_max_diff 0.02 --plot_mode xy --no_warnings --save_plot results/clip1_vggtslam.pdf --save_results results/clip1_vggtslam.zip
python row.py clip1_vggtslam
```

## Part G, optional, in WSL: ViPE and ORB-SLAM3

ViPE: environment `cu128`, folder `~/vipe`. ORB-SLAM3: no conda environment, folder `~/ORB_SLAM3`, runs on the CPU.

**ViPE (NVIDIA)**

- **G1. Check the driver.** The output must show `CUDA Version: 12.8` or higher. If it is lower, update the NVIDIA driver in Windows first.

```bash
nvidia-smi | head -4
```

- **G2. Install.**

```bash
cd ~
git clone https://github.com/nv-tlabs/vipe.git
cd vipe
conda env create -f envs/cu128.yml
conda activate cu128
export CUDA_HOME=$CONDA_PREFIX
uv sync
```

- **G3. Run clip 1.** The slowest run by far: about 4 hours on the RTX 4060 laptop. A sleep pauses it and spoils its time, so first plug in the charger, keep the lid open and turn sleep off with the two PowerShell lines, one at a time (set it back later in Settings → System → Power & battery). Then run the Ubuntu block. The bottom line, `SLAM Pass (long)`, counts the frames done out of 1666; `BA iters … energy` lines are its bundle adjustment and are normal. Check: the last lines say `Saving pose artifacts to …` and `Finished`.

```powershell
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0
```

```bash
conda activate cu128
cd ~/vipe
nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -l 1 > ~/cs2/results/clip1_vipe_gpu.log &
SECONDS=0
uv run vipe infer $HOME/cs2/clip1_15fps.mp4 -p pose_only_long -o $HOME/cs2/vipe_results
echo $SECONDS > ~/cs2/results/clip1_vipe_seconds.txt
kill $!
```

- **G4. Convert and score.** Check: the intrinsics it prints should be close to `360 360 480 270`.

```bash
conda activate cs2eval
cd ~/cs2
python vipe_to_tum.py vipe_results clip1_15fps 15 results/clip1_vipe_sec.txt
evo_ape tum clip1_gt.tum results/clip1_vipe_sec.txt --align --correct_scale --t_max_diff 0.02 --plot_mode xy --no_warnings --save_plot results/clip1_vipe.pdf --save_results results/clip1_vipe.zip
python row.py clip1_vipe
```

**ORB-SLAM3**

- **G5. Type your Ubuntu password once**, so the next block does not stop to ask for it.

```bash
sudo -v
```

- **G6. Build Pangolin**, its viewer library. The two `conda deactivate` lines leave every conda environment, so the build uses Ubuntu's libraries, not conda's. Check: the last lines start with `-- Installing:` or `-- Up-to-date:`.

```bash
conda deactivate
conda deactivate
sudo apt install -y cmake libeigen3-dev libopencv-dev libboost-all-dev libssl-dev
cd ~
git clone https://github.com/stevenlovegrove/Pangolin.git
cd Pangolin
git checkout v0.8
yes | ./scripts/install_prerequisites.sh recommended
mkdir build && cd build && cmake .. && make -j4 && sudo make install && sudo ldconfig
```

- **G7. Build ORB-SLAM3.** The first three `sed` lines adapt it to Ubuntu 22.04. The fourth makes `mono_tum` also save its biggest map: ORB-SLAM3 starts a new map each time it loses track, and its normal output keeps only the last one. The fifth turns off its 3D viewer, which crashes under WSL (`Segmentation fault` right after `Starting the Viewer`) and is not needed. Red errors while it builds `Thirdparty/Sophus` don't matter, because ORB-SLAM3 only uses Sophus's headers. Check: the last line lists `Examples/Monocular/mono_tum`. If it doesn't, the last 20 lines of the output show the error. [`scripts/patch_orbslam3.sh`](../scripts/patch_orbslam3.sh) makes the same five changes.

```bash
conda deactivate
conda deactivate
cd ~
git clone https://github.com/UZ-SLAMLab/ORB_SLAM3.git
cd ORB_SLAM3
sed -i 's/++11/++14/g' CMakeLists.txt
sed -i 's/find_package(OpenCV 4.4)/find_package(OpenCV 4)/' CMakeLists.txt
sed -i 's/make -j$/make -j4/' build.sh
sed -i 's|SLAM.SaveKeyFrameTrajectoryTUM("KeyFrameTrajectory.txt");|&\n    SLAM.SaveKeyFrameTrajectoryEuRoC("KeyFrameTrajectoryBiggestMap.txt");|' Examples/Monocular/mono_tum.cc
sed -i 's/System::MONOCULAR,true);/System::MONOCULAR,false);/' Examples/Monocular/mono_tum.cc
chmod +x build.sh && ./build.sh
ls -l Examples/Monocular/mono_tum
```

- **G8. Write the image list and the camera settings.** The settings file is [`configs/cs2_orb.yaml`](../configs/cs2_orb.yaml). Check: `head` shows three `#` lines, then `0.000000 clip1_frames/000001.png`.

```bash
cd ~/cs2
python3 make_rgb_list.py clip1_frames 15 > rgb.txt
cp ~/VAMR_CS2/configs/cs2_orb.yaml ~/cs2/
head -4 rgb.txt
```

- **G9. Run it.** It plays the clip back in real time at 15 fps, so it takes about 2–3 minutes, with no window. `Fail to track local map!` and `A new map is started` lines mean it lost track and started again. The output is also saved to a log. The `awk` line stores the total tracking time (frames × the mean tracking time it prints at the end), so H1 shows its Speed as 1 ÷ the mean tracking time. Check: no `cp` errors, and the last line is the number of maps it started (12 on clip 1).

```bash
conda deactivate
conda deactivate
cd ~/ORB_SLAM3
./Examples/Monocular/mono_tum Vocabulary/ORBvoc.txt ~/cs2/cs2_orb.yaml ~/cs2 2>&1 | tee ~/cs2/results/clip1_orbslam3_log.txt
cp KeyFrameTrajectory.txt ~/cs2/results/clip1_orbslam3.txt
cp KeyFrameTrajectoryBiggestMap.txt ~/cs2/results/clip1_orbslam3big.txt
awk '/Images in the sequence/ {n=$5} /mean tracking time/ {print n * $4}' ~/cs2/results/clip1_orbslam3_log.txt > ~/cs2/results/clip1_orbslam3_seconds.txt
cp ~/cs2/results/clip1_orbslam3_seconds.txt ~/cs2/results/clip1_orbslam3big_seconds.txt
grep -c "New Map created" ~/cs2/results/clip1_orbslam3_log.txt
```

- **G10. Score both maps.** The last map's times are already in seconds, hence the `1`; the biggest map's are in nanoseconds, hence the `1e9`.

```bash
conda activate cs2eval
cd ~/cs2
python retime.py results/clip1_orbslam3.txt 1 results/clip1_orbslam3_sec.txt
evo_ape tum clip1_gt.tum results/clip1_orbslam3_sec.txt --align --correct_scale --t_max_diff 0.02 --plot_mode xy --no_warnings --save_plot results/clip1_orbslam3.pdf --save_results results/clip1_orbslam3.zip
python row.py clip1_orbslam3
python retime.py results/clip1_orbslam3big.txt 1e9 results/clip1_orbslam3big_sec.txt
evo_ape tum clip1_gt.tum results/clip1_orbslam3big_sec.txt --align --correct_scale --t_max_diff 0.02 --plot_mode xy --no_warnings --save_plot results/clip1_orbslam3big.pdf --save_results results/clip1_orbslam3big.zip
python row.py clip1_orbslam3big
```

## Part H, in WSL: compare the runs and fill the results table

Environment `cs2eval`, folder `~/cs2`. Each system is already scored at the end of its own part.

- **H1. Print the results line of every run so far.** Copy the output into your results table. For clip 1, Clip is B2 and HUD is Off. It only reads saved files, so run it as often as you like. Lines starting `no pose` are stretches without any pose: lost tracking if the player moved or turned a lot in them, standing still if not.

```bash
conda activate cs2eval
cd ~/cs2
for z in results/*.zip; do python row.py $(basename $z .zip); done
```

- **H2. Put every run in one table**, saved as `results/table.csv`.

```bash
conda activate cs2eval
cd ~/cs2
evo_res results/*.zip --use_filenames --save_table results/table.csv --no_warnings
```

- **H3. Check the video timing.** ORB-SLAM3's biggest map is precise enough (about 7 units of error) to show whether the frames and the ground truth are off by a frame or two at 60 fps. Check: the smallest `rmse` should be at `t_offset 0`. On clip 1 it was at −0.033 (4.7 against 7.4 at 0): each frame shows the game 33 ms before its timestamp, most likely because every video file starts with two empty frames. H6 corrects that.

```bash
conda activate cs2eval
cd ~/cs2
bash timing_check.sh clip1 results/clip1_orbslam3big_sec.txt
```

- **H4. Open the plots for the report**, the `clip1_*.pdf` files, in Windows Explorer.

```bash
cd ~/cs2/results && explorer.exe .
```

- **H5. Score every run on the same stretches.** A run's own ATE only covers the part it tracked, so this scores every run on the same stretches of the clip, aligning each stretch on its own. A stretch is an end time (from 0 s) or `start:end`. 27.4 and 69.1 are where the two MASt3R-SLAM runs stopped, 31.1:65.3 is ORB-SLAM3's biggest map, 69.1:111 is the rest of the clip, and 19.3:65, 65:82 and 82:111 split the clip after freeze time into the steady part, the flicks and dark corridor, and the firefight. For a new run, add its stretch from H1's `poses from … to … s` line. Check: one line per run and stretch.

```bash
conda activate cs2eval
cd ~/cs2
python span.py clip1 27.4 69.1 31.1:65.3 69.1:111 19.3:65 65:82 82:111
```

- **H6. Correct the 33 ms delay and score every run again**, only if H3 found it. This keeps the original ground truth as `clip1_gt_raw.tum` and writes `clip1_gt.tum` with every timestamp 2/60 s later, so it matches what the frames show; running it twice is safe. It then scores every run again, without re-running any system, and repeats the H3 check. Check: `shift_gt.py` reports timestamps from `0.033333` s, every run says `rescored`, and the smallest `rmse` is now at `t_offset 0`. Then run H1 and H5 again. For a new clip, run the same with its name in place of `clip1`.

```bash
conda activate cs2eval
cd ~/cs2
python shift_gt.py clip1
bash rescore.sh clip1
bash timing_check.sh clip1 results/clip1_orbslam3big_sec.txt
```

## Part J, in WSL: run everything else unattended

[`overnight/run_overnight.sh`](../overnight/run_overnight.sh) runs the rest of the plan in one go. It prepares clips A, B, C, C2, D and D2 and clip 1 at 30 fps, makes their ground truth (shifted by 2/60 s as in H6), and runs DPV-SLAM, DPVO, ORB-SLAM3, MASt3R-SLAM and VGGT-SLAM on each. Then it repeats the fast systems on clip 1 and runs ViPE on A and C2. Each job has a time limit; a failed job is logged and skipped, and finished jobs are remembered, so running it again resumes. After every job it updates `~/cs2/overnight/REPORT.txt` and copies it to `D:\cs2data\overnight\REPORT.txt`. It needs no internet. Expect about 4 hours before ViPE, which then takes 4 to 6 hours or more per clip. Our run is in [results_overnight.md](results_overnight.md).

It needs Parts B to H done first: the environments, `~/cs2/clips` with the seven videos, `~/cs2/m01.dem` and the scripts and camera files in `~/cs2`.

- **J1. Keep the laptop awake** (PowerShell, one line at a time). Keep the charger in and the lid open, and pause Windows Update for a week, so it does not restart overnight. Check: neither line prints anything.

```powershell
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0
```

- **J2. Start it** (Ubuntu). This copies the runner and its helper scripts from the clone into `~/cs2` and starts it. Leave the window open; closing it stops the run. Check: `start prep_clipA`, then `ok prep_clipA` a few minutes later.

```bash
mkdir -p ~/cs2/overnight
cd ~/VAMR_CS2
cp overnight/lib.sh overnight/run_overnight.sh ~/cs2/overnight/
cp scripts/shift_gt.py scripts/make_rgb_list.py scripts/vipe_to_tum.py scripts/find_player.py ~/cs2/
cd ~/cs2 && bash overnight/run_overnight.sh < /dev/null 2>&1 | tee -a overnight/console.log
```

- **J3. In the morning,** read `D:\cs2data\overnight\REPORT.txt`, or run `cat ~/cs2/overnight/REPORT.txt`. To stop early, press Ctrl+C. To continue later, run the last line of J2 again. To run jobs again, finished or not, put the start of their names after `run_overnight.sh`. Check: the Jobs section lists every job as ok, failed or timeout.

```bash
cd ~/cs2 && bash overnight/run_overnight.sh clipA_vggtslam < /dev/null 2>&1 | tee -a overnight/console.log
```

## Part K, in WSL: the second overnight run (masks, cuts, two players in one map)

[`overnight/run_night2.sh`](../overnight/run_night2.sh) tests the fixes the brief asks for and prepares the shared map. It needs Part J done first, takes about 5 hours, and needs no internet once K4 has passed. What came out: [results_night2.md](results_night2.md).

- **HUD:** finds the HUD by comparing each HUD clip with its clean render ([`hud_mask.py`](../scripts/hud_mask.py)), then runs DPV-SLAM, DPVO and ORB-SLAM3 with that area ignored, twice each, plus a second plain run of DPVO and DPV-SLAM for comparison.
- **Moving players:** finds the players in the clean clips with torchvision's Mask R-CNN ([`player_masks.py`](../scripts/player_masks.py)), then runs DPVO and DPV-SLAM without them, twice each.
- **Scene cuts:** looks for cuts in every clip ([`cuts.py`](../scripts/cuts.py)), splits D2 at its cut and runs each side on its own.
- **Two players in one map:** plays B2 then C2, and C2 then B2, as one sequence ([`concat_clips.py`](../scripts/concat_clips.py)), and checks whether ORB-SLAM3, VGGT-SLAM and MASt3R-SLAM put both players in one map ([`merge_eval.py`](../scripts/merge_eval.py)).
- **Poses for a dense reconstruction:** COLMAP text models of the ground truth and of DPV-SLAM's poses for B2 and C2 ([`tum_to_colmap.py`](../scripts/tum_to_colmap.py)).

The masks need small patches to DPVO ([`patch_dpvo_mask.py`](../scripts/patch_dpvo_mask.py)) and ORB-SLAM3 ([`patch_orbslam3_mask.py`](../scripts/patch_orbslam3_mask.py)). Without a mask, both run exactly as before.

- **K1. Get the new scripts** (Ubuntu, online). This clones the repository if the laptop does not have it yet (as in C3), otherwise it updates it. Only the new scripts are copied into `~/cs2`. Check: the last line lists `lib.sh lib2.sh run_night2.sh smoke_night2.sh`.

```bash
cd ~
test -e VAMR_CS2 || git clone https://github.com/4eliot4/SLAM-on-video-games.git
test -e VAMR_CS2 || ln -s ~/SLAM-on-video-games/experiments/cs2_slam VAMR_CS2
cd ~/VAMR_CS2 && git pull
mkdir -p ~/cs2/night2
cp overnight/lib.sh overnight/lib2.sh overnight/run_night2.sh overnight/smoke_night2.sh ~/cs2/night2/
cp scripts/hud_mask.py scripts/player_masks.py scripts/cuts.py scripts/concat_clips.py scripts/merge_eval.py scripts/tum_to_colmap.py ~/cs2/
ls ~/cs2/night2
```

- **K2. Patch DPVO.** Check: it prints `Patched .../dpvo/net.py` and `Wrote .../dpvo/cs2_mask.py`.

```bash
conda activate dpvo
python ~/VAMR_CS2/scripts/patch_dpvo_mask.py ~/DPVO
```

- **K3. Patch and rebuild ORB-SLAM3**, outside conda. Takes a minute or two. Check: the last line is `[100%] Built target mono_tum` and no line says `error`.

```bash
conda deactivate
conda deactivate
python3 ~/VAMR_CS2/scripts/patch_orbslam3_mask.py ~/ORB_SLAM3
cd ~/ORB_SLAM3/build && make -j4 mono_tum 2>&1 | grep -E "error|Built target mono_tum"
```

- **K4. Smoke test** (online, about 5 minutes). It downloads the Mask R-CNN weights (about 170 MB) once, makes the HUD mask of clip A and runs DPVO and ORB-SLAM3 with it on 150 frames. Check: every line starts with `PASS`.

```bash
bash ~/cs2/night2/smoke_night2.sh
```

- **K5. Start it.** Keep the laptop awake as in J1 and leave the window open. Check: `start prep_clip1`, then `ok prep_clip1`.

```bash
cd ~/cs2 && bash night2/run_night2.sh < /dev/null 2>&1 | tee -a night2/console.log
```

- **K6. In the morning,** read `D:\cs2data\night2\REPORT.txt`; the HUD mask previews (`*_hud_preview.jpg`) are next to it. To continue a stopped run, run the last line of K5 again; to rerun jobs, put the start of their names after `run_night2.sh`, as in J3.

## Part L, in WSL: the third overnight run (players' maps merged into one, offline)

[`overnight/run_night3.sh`](../overnight/run_night3.sh) puts several players' views of a round into one map, offline, with structure from motion ([`mpov.py`](../scripts/mpov.py), on pycolmap 4.2, which includes GLOMAP). It uses the 20 clips of December: rounds 4 (`m01_r03`) and 8 (`m01_r07`), one clip per player, with no HUD and no weapon. The jobs run most important first:

- **Ground truth and frames:** the ground truth and per-tick flags of all 20 players ([`gt_round.py`](../scripts/gt_round.py)). Then 4 fps frames from the end of the freeze time to 0.1 s before each player's death, leaving out frames through a sniper scope (the scope overlay is drawn even without the HUD). Flashes, smokes and hits stay in. After a death, a recording shows the death cam for about 4 s and then follows the killer, so its frames copy another player's clip; the picture cuts within 20 ms of the replay's death tick. Each frame is the one stamped exactly at the time in its name. Before 15 December, ffmpeg's fps filter took the last frame of each interval instead, 117 ms late at 4 fps and 17 ms at 15 fps. That alone added about 16 units (0.42 m) to the ATE of 4 fps maps, so earlier 4 fps numbers are too high: on 20 s of two players (SIFT), our merged map went from 15.0 to 3.7 units (0.09 m) with the fix.
- **Which frames to match:** neighbours in time, plus the most similar frames of the other players by DINOv2 retrieval. ALIKED features and LightGlue matches on the GPU.
- **Our method:** each player is mapped alone first (incremental SfM). These solo maps are accurate but often break into a few pieces, for example at a flash. The pieces of all players are then merged. Two pieces are joined only if two different pairs of pieces agree on the join, or if one pair is strongly supported (at least 20 frame pairs from 4 moments). CS2 reuses buildings and textures, so look-alike places give joins that are wrong, usually turned by 90 or 180 degrees. In tests on round 4 (five players, SIFT, before that timing fix), merging on any supported pair put everyone in one map 22.7 m off; our rule kept the four T players together at 0.58 m and left the CT, who never shares a view with them, apart. The merge runs per round and for both rounds together (it is the same game map).
- **Baselines:** DPV-SLAM on each clip; ORB-SLAM3 on each round's clips played one after the other, which merges maps online when it recognizes a place; all players of a round in one SfM (in tests it glued look-alike places together).
- **Comparisons, in this order:** the naive merge, a stricter match filter for the joint SfM, SIFT instead of ALIKED, global instead of incremental SfM, and two more ORB-SLAM3 runs per round (it varies from run to run).
- **Matchability:** how often two players' frames match, by their true distance and viewing angle.
- **Clips for the team** (after our merge, about 20 minutes): the same cut of every clip as MP4 at 1920x1080 and 60 fps, with ground truth per frame and a README, in `D:\cs2data\team_clips` (about 2.4 GB). The full recordings run past each death, so the team should use these instead.

The main table has one row per clip, easiest first (by the share of clean frames), with each method's ATE and the share of the clip's frames it placed. For the merges, a clip is scored in the map of at least two players that holds most of its frames. Each merge also writes `*_joins.txt` (which pieces were joined, and why) and `*_edges.csv` (every candidate join with its true error, for the report). Expect about 12.5 hours for everything. Our merge of both rounds should be done after about 4 hours, the clips for the team soon after, and the online baselines after about 7.5. The run writes about 15 GB on D: (Ubuntu's disk and the clips for the team) and starts no job with less than 6 GB free, so start with about 22 GB free. It needs no internet once L2 has passed.

- **L1. Get the new scripts** (Ubuntu, online). Check: the last line lists `lib.sh lib3.sh run_night3.sh setup_night3.sh`.

```bash
cd ~/VAMR_CS2 && git pull
mkdir -p ~/cs2/night3
cp overnight/lib.sh overnight/lib3.sh overnight/run_night3.sh overnight/setup_night3.sh ~/cs2/night3/
cp scripts/mpov.py scripts/gt_round.py ~/cs2/
ls ~/cs2/night3
```

- **L2. Set up and test** (online, about 15 minutes). This makes `~/cs2/sfmenv`, a Python environment on top of the mast3r-slam one, so PyTorch is not downloaded again (about 100 MB). It downloads the model weights it lacks: DINOv2, about 350 MB unless VGGT-SLAM already fetched it; ALIKED, SuperPoint and LightGlue, about 100 MB. Then it makes the ground truth of all 20 clips and runs every step of the night on 20 s of two players, with Python's network access blocked so that anything still needing a download fails now and not at night. Check: every line starts with `PASS`, and the last two say the two players are in one map (joint SfM, then our merge), each with an ATE under about 1 m.

```bash
bash ~/cs2/night3/setup_night3.sh
```

- **If L2 says D: is short of space** (Ubuntu). Ubuntu's disk is one file on D: that grows but never shrinks by itself, so files deleted inside Ubuntu free space on D: only after `fstrim`. First delete what the night does not need: the PNG frames of the November clips (`frames` in `lib.sh` makes them again in seconds), L2's test folder and the download caches. Check: the second line shows less used than the first, and the list shows what is biggest now.

```bash
df -h / | tail -1
rm -rf ~/cs2/*_frames ~/cs2/smoke3 ~/.cache/pip
conda clean --all -y > /dev/null
df -h / | tail -1
du -xsh ~/miniconda3/envs/* ~/.cache/* ~/cs2/* ~/MASt3R-SLAM ~/VGGT-SLAM ~/vipe 2>/dev/null | sort -h | tail -12
```

  Then hand the freed space back to D: (it asks for your Ubuntu password). Check: `fstrim` reports some GiB trimmed on `/`, and the last line shows more space available on D: than before.

```bash
sudo apt-get clean && sudo fstrim -av && df -h /mnt/d | tail -1
```

  If D: did not gain space, the disk file is not sparse and has to be compacted. In PowerShell run as administrator, one line at a time: `wsl --shutdown`, then `Get-ChildItem D:\WSL -Recurse -Filter *.vhdx | Select-Object FullName` to find the file, then `diskpart`. In diskpart: `select vdisk file="<that file>"`, `attach vdisk readonly`, `compact vdisk`, `detach vdisk`, `exit`. Then run L2 again.

- **L3. Start it.** Keep the laptop awake as in J1 and leave the window open. Check: `start gt`, then `ok gt` within a minute.

```bash
cd ~/cs2 && bash night3/run_night3.sh < /dev/null 2>&1 | tee -a night3/console.log
```

- **L4. In the morning,** read `D:\cs2data\night3\REPORT.txt` and upload the folder `D:\cs2data\night3` to the shared drive. Also upload `D:\cs2data\team_clips` next to `Multiple_POVs`, and tell the team to use it. Its `README.txt` explains the clips, and [dataset_multi_pov.md](dataset_multi_pov.md) gives the full guide. Its `eval` folder holds every score, the main table (`table.txt`, and `table.tex` for the LaTeX report) and a plot of each map over the true paths (`*_paths.png`). To continue a stopped run, run the last line of L3 again; to rerun jobs, put the start of their names after `run_night3.sh`, as in J3. If `status.tsv` lists jobs as `skipped-disk`, D: had less than 6 GB free when their turn came, and the runner skipped them rather than fail. Free some space (as under L2), then run the last line of L3 again: it runs every job not yet done, the skipped ones included. On 15 December this happened at 12:52, and 55 jobs ran the next day.

- **L5. Score ORB-SLAM3 again and merge both rounds with SIFT** (Ubuntu, online for `git pull`, about 20 minutes; added 17 December). The night's ORB-SLAM3 runs are fine, but its scoring read their times as seconds. Our patch saves ORB-SLAM3's biggest map in nanoseconds, so every run said "no model with ground truth". The job `rescore_orb` scores the six runs again without running them. `merge_sift_all` is our SIFT merge of both rounds, which the night did not include. Naming the two jobs runs only them, so the timed-out incremental SfM jobs do not start again. After each job the runner rebuilds the main table (now with ours as SIFT) and the report, and copies them to `D:\cs2data\night3`. Check: `ok merge_sift_all` with one `main model:` line, then `ok rescore_orb` with six.

```bash
cd ~/VAMR_CS2 && git pull
cp overnight/lib.sh overnight/lib3.sh overnight/run_night3.sh overnight/setup_night3.sh ~/cs2/night3/
cp scripts/mpov.py scripts/gt_round.py ~/cs2/
cd ~/cs2 && bash night3/run_night3.sh merge_sift_all rescore_orb < /dev/null 2>&1 | tee -a night3/console.log
```

  Then upload `D:\cs2data\night3` to the shared drive again, replacing the earlier copy. Part M runs both jobs too, so skip L5 if you go on to Part M.

## Part M, in WSL: the fourth overnight run (why some players' maps fold, and fixes)

[`overnight/run_night4.sh`](../overnight/run_night4.sh) follows up night 3 ([results_night3.md](results_night3.md)). It works on night 3's frames, match databases and solo maps in `~/cs2/mpov`, so it computes no features again and needs no internet. Night 3's analysis found that most wrong solo maps are folded: a match between two look-alike places that one player passed at different times puts frames that were truly 10 to 70 m apart within 3 m of each other. Every wrong join in the merges involved such a piece. The jobs, most important first:

- **Check** (about 2 minutes): the new code on two players of round 4.
- **What L5 would do:** our SIFT merge of both rounds, and ORB-SLAM3 scored again.
- **Sequential solo maps:** each player mapped again from frame pairs at most 2.1 s apart, so no far pair can fold the map, and revisits are left to the merge. Then merged, with SIFT and later with ALIKED.
- **Refinement (new):** the merge moves each piece as one rigid block. `mpov.py refine` triangulates every verified match with the merged poses, then runs one bundle adjustment of all players together, with the camera fixed and a robust loss. Matches between look-alike places do not fit the merged poses and are dropped. It runs on night 3's merges, on the sequential ones, and once on night 3's without the far pairs, to see whether refining alone undoes a fold.
- **The join rule:** from "a second agreeing pair of pieces always needed" to the naive merge, on each set of solo maps, to show how many players each rule places against how many joins it gets wrong.
- **Fairer baselines:** all players in one SfM with SIFT too (global, and incremental with the strict filter), and DPV-SLAM twice more per clip, as it varies from run to run.

The report has the main table in four parts (ours and its variants, the join rules, the baselines, the solo maps), one line per map and every join checked against the ground truth. Expect about 7 hours before the last two jobs, the incremental SfM of all players, which take up to 3 hours each; if they are still running in the morning, stop the run. It writes about 3 GB on D:.

- **M1. Get the new scripts** (Ubuntu, online). Check: the `ls` line lists `lib.sh lib3.sh lib4.sh run_night4.sh`, and the last line shows at least 10G available on D:.

```bash
cd ~/VAMR_CS2 && git pull
mkdir -p ~/cs2/night4
cp overnight/lib.sh overnight/lib3.sh overnight/lib4.sh overnight/run_night4.sh ~/cs2/night4/
cp scripts/mpov.py ~/cs2/
ls ~/cs2/night4
df -h /mnt/d | tail -1
```

- **M2. Start it.** Keep the laptop awake as in J1 and leave the window open. Check: `start check4`, then within about 3 minutes `ok check4` with two `main model:` lines and one `group` line. If it says `failed check4`, let it run anyway: the other jobs do not depend on it.

```bash
cd ~/cs2 && bash night4/run_night4.sh < /dev/null 2>&1 | tee -a night4/console.log
```

- **M3. In the morning,** press Ctrl+C if it is still running, then copy the folder `D:\cs2data\night4` to the shared drive. Its `REPORT.txt` has the tables; its `eval` folder holds every score and plot. If `check4` failed, also copy the output of `tail -30 ~/cs2/night4/logs/check4.log`. To continue a stopped run, run the line of M2 again; to rerun jobs, put the start of their names after `run_night4.sh`, as in J3.

- **M4. Rerun the failed refinement** (Ubuntu, online for `git pull`, about an hour; added 21 December; optional). The night finished 126 of its 128 jobs ([results_night4.md](results_night4.md)). `ba_sift_noloop_r03` failed at once: with the loop pairs switched off, some frames of night 3's round-4 map had no verified pair left, and `mpov.py refine` stopped on the first of them. It now skips such frames and counts them. This job tests whether refinement alone undoes round 4's fold. Naming the two jobs runs only them, and `table_end` rebuilds the tables. Every job sets the match filter it needs, so the rerun changes no other result. Check: `ok ba_sift_noloop_r03`, then `group` lines (one may say how many frames had no verified pair left) and a `main model:` line, then `ok table_end`.

```bash
cd ~/VAMR_CS2 && git pull
cp scripts/mpov.py ~/cs2/
cd ~/cs2 && bash night4/run_night4.sh ba_sift_noloop_r03 table_end < /dev/null 2>&1 | tee -a night4/console.log
```

  Then copy `D:\cs2data\night4` to the shared drive again, replacing the earlier copy. `ba_seqaliked_r07`, which hit its time limit, is not worth another run: ALIKED's merges are 14–30 m off.

## Part N: the final run

The final run needs a GPU with 24 GB or more, so it does not run on the laptop. Its folder has everything except the pictures and LoopMap's weights, and its own steps: [final_run/README.md](../final_run/README.md). What it is built on is in [results_joins.md](results_joins.md), and its results are in [results_final.md](results_final.md).

The pictures for it (`loopmap_frames.tar`, 371 MB) are the frames of Part L. To pack them again in WSL:

```bash
cd ~/cs2/mpov && tar -cf /mnt/d/cs2data/loopmap_frames.tar frames
ls -lh /mnt/d/cs2data/loopmap_frames.tar
```

## Part I: clean up when the project is done

After the hand-in on 4 January. In PowerShell, enter one line at a time.

- **I1. Save what you want to keep** (Ubuntu), then upload it to the shared folder.

```bash
mkdir -p /mnt/d/cs2data/keep
cp -r ~/cs2/results ~/cs2/*_gt.tum ~/cs2/*_path.png /mnt/d/cs2data/keep/
```

- **I2. Delete Ubuntu and everything in it** (PowerShell). This cannot be undone, so do I1 first.

```powershell
wsl --shutdown
wsl --unregister Ubuntu-22.04
```

- **I3. Delete the D: folders** (PowerShell), once the shared folder has everything.

```powershell
Remove-Item -Recurse -Force D:\WSL
Remove-Item -Recurse -Force D:\cs2data
```

- **I4. Uninstall CS Demo Manager** in **Settings → Apps → Installed apps**. If nothing else uses WSL, uninstall **Windows Subsystem for Linux** and any **Ubuntu 22.04** entry there too.
- **I5. Delete the leftover settings and data** (PowerShell).

```powershell
Remove-Item "$env:USERPROFILE\.wslconfig"
Remove-Item -Recurse -Force "$env:USERPROFILE\.csdm"
```

- **I6. Check the result.** Compare C:'s free space with the number from "Before you start". Set the NVIDIA App's recording folder back if you like.

## Sources

Pages opened on 19 Nov 2026 while writing this runbook:

- CS Demo Manager: [installation](https://cs-demo-manager.com/docs/installation), [video generation](https://cs-demo-manager.com/docs/guides/video), [downloading demos](https://cs-demo-manager.com/docs/guides/downloads)
- HLAE: [FAQ](https://doc.hlae.site/faq/FAQ) (VAC and `-insecure`, installation), [releases](https://github.com/advancedfx/advancedfx/releases)
- Windows and CUDA: [Microsoft's WSL install guide](https://learn.microsoft.com/en-us/windows/wsl/install), [NVIDIA CUDA on WSL guide](https://docs.nvidia.com/cuda/wsl-user-guide/index.html)
- Replays: [demoparser2](https://github.com/LaihoE/demoparser), [awpy plotting](https://awpy.readthedocs.io/en/stable/plot.html)
- Systems: [DPVO and DPV-SLAM](https://github.com/princeton-vl/DPVO), [MASt3R-SLAM](https://github.com/rmurai0610/MASt3R-SLAM) and its [intrinsics file](https://github.com/rmurai0610/MASt3R-SLAM/blob/main/config/intrinsics.yaml), [VGGT-SLAM](https://github.com/MIT-SPARK/VGGT-SLAM) and its [main.py](https://github.com/MIT-SPARK/VGGT-SLAM/blob/main/main.py) (flags and defaults), [ViPE](https://github.com/nv-tlabs/vipe) with its [installation](https://github.com/nv-tlabs/vipe/blob/main/docs/installation.md) and [usage](https://nv-tlabs.github.io/vipe/usage/) pages, [ORB-SLAM3](https://github.com/UZ-SLAMLab/ORB_SLAM3)
- Scoring: [evo](https://github.com/MichaelGrupp/evo) and its [metrics page](https://github.com/MichaelGrupp/evo/wiki/Metrics)

* Disk locations and cleanup (opened 20 Nov 2026): [WSL basic commands](https://learn.microsoft.com/en-us/windows/wsl/basic-commands) (`--location`, export, import, unregister), [WSL settings](https://learn.microsoft.com/en-us/windows/wsl/wsl-config) (swap file, install path, sparse disk), and CS Demo Manager's [database](https://cs-demo-manager.com/docs/guides/database) and [application folder](https://cs-demo-manager.com/docs/guides/application-folder) pages

- Output files, timestamps and flags, checked in the source code on 22 Nov 2026: DPVO [demo.py](https://github.com/princeton-vl/DPVO/blob/main/demo.py) and [stream.py](https://github.com/princeton-vl/DPVO/blob/main/dpvo/stream.py); MASt3R-SLAM [main.py](https://github.com/rmurai0610/MASt3R-SLAM/blob/windows/main.py), [evaluate.py](https://github.com/rmurai0610/MASt3R-SLAM/blob/windows/mast3r_slam/evaluate.py) and [dataloader.py](https://github.com/rmurai0610/MASt3R-SLAM/blob/windows/mast3r_slam/dataloader.py); VGGT-SLAM [main.py](https://github.com/MIT-SPARK/VGGT-SLAM/blob/main/main.py), [submap.py](https://github.com/MIT-SPARK/VGGT-SLAM/blob/main/vggt_slam/submap.py) and [map.py](https://github.com/MIT-SPARK/VGGT-SLAM/blob/main/vggt_slam/map.py); ViPE [io.py](https://github.com/nv-tlabs/vipe/blob/main/vipe/utils/io.py) and [cu128.yml](https://github.com/nv-tlabs/vipe/blob/main/envs/cu128.yml); ORB-SLAM3 [EuRoC.yaml](https://github.com/UZ-SLAMLab/ORB_SLAM3/blob/master/Examples/Monocular/EuRoC.yaml) and [mono\_tum.cc](https://github.com/UZ-SLAMLab/ORB_SLAM3/blob/master/Examples/Monocular/mono_tum.cc); Pangolin [install\_prerequisites.sh](https://github.com/stevenlovegrove/Pangolin/blob/v0.8/scripts/install_prerequisites.sh); evo [ape\_parser.py](https://github.com/MichaelGrupp/evo/blob/master/evo/cli/ape_parser.py) and [file\_interface.py](https://github.com/MichaelGrupp/evo/blob/master/evo/tools/file_interface.py)

* Install fixes and failure messages, checked on 22 Nov 2026: VGGT-SLAM's [setup.sh](https://github.com/MIT-SPARK/VGGT-SLAM/blob/main/setup.sh), [requirements.txt](https://github.com/MIT-SPARK/VGGT-SLAM/blob/main/requirements.txt), [loop\_closure.py](https://github.com/MIT-SPARK/VGGT-SLAM/blob/main/vggt_slam/loop_closure.py) and [issue 36](https://github.com/MIT-SPARK/VGGT-SLAM/issues/36); SALAD's [hubconf.py](https://github.com/serizba/salad/blob/main/hubconf.py) (checkpoint link); MASt3R-SLAM's [base.yaml](https://github.com/rmurai0610/MASt3R-SLAM/blob/windows/config/base.yaml) (tracking-loss and relocalization thresholds)

## Adapting to another clip

1. Make its frames as in B6, with a new name such as `clip2`.
2. Make its ground truth as in C4, with the clip's player and ticks from [dataset.md](dataset.md). Clips D and D2 switch to another player at tick 24839, so their ground truth has two pieces (see dataset.md).
3. Run each system as in Parts D to G, replacing `clip1` in every file name.
4. Before scoring, check the timing (H3) and correct it (H6) with the new clip's name. All our recordings start with the same two empty frames, so expect the same 2/60 s delay.
