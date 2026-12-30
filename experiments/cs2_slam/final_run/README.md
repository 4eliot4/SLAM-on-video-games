[Front page](../../../README.md) · [All parts](../../README.md) · [This part](../README.md) · [Wiki](../../../wiki/Home.md)

# The final run: all ten players of a round in one map

This is the last run for the report. It makes one map of all ten players for round 8 and one for round 4, scores both maps against the replay, and draws the 3D maps and pictures. After that it makes one map of both rounds together and the comparisons that show what each part of the method changes.

**We ran it on 29 December 2026.** The maps are 0.16 m (round 8) and 0.25 m (round 4) off: [docs/results_final.md](../docs/results_final.md). This page shows how to make them again.

It works by itself on a Linux machine with an NVIDIA GPU. You set it up with one command, start it with one command, and copy the results back.

It first tries every program for a few minutes on 20 seconds of three players. If something does not fit on your machine, it stops there and says so.

## What it needs

- **An NVIDIA GPU with 24 GB.** We used an RTX A6000 with 48 GB. The final maps need 16.9 GiB of it. Only one comparison, LoopMap on all ten players of a round at once, needs 38 GiB. With less than 20 GB free, LoopMap runs in its slower low-memory mode.
- **Processor and memory:** 8 cores or more and 32 GB or more. Most of the time goes into steps that use only the processor, so more cores make it faster. One comparison needs more: LoopMap on all ten players at once was stopped twice on our computer with 50 GB. Step 3 shows how to avoid that.
- **Disk:** about 25 GB.
- **`loopmap_frames.tar`** (371 MB): our 5,508 pictures. They are too big for GitHub, so they are on the team's shared drive.
- **LoopMap's weights**, `model.safetensors` (4.3 GB), from [Hugging Face](https://huggingface.co/facebook/loopmap). You have to ask for access there, and they are for non-commercial research only. The setup says where to put the file or how to download it.

The replay is not needed. The true paths are in `ground_truth.tar.gz`.

## Steps

**1. Get the code** onto the machine: clone this repository and go into the folder of this README (`experiments/cs2_slam/final_run`).

**2. Copy the pictures** there too, for example to `/workspace/loopmap_frames.tar`. Do not unpack the file, the setup does that. (The README inside it belongs to an older, smaller test.)

**3. Set it up.** Run this in the folder of this README:

```bash
bash setup.sh
```

Check: the last line starts with `READY`. If it starts with `STOP`, it says what is missing. You can run the command again at any time.

**If the machine has 50 GB of memory or less** and you want all comparisons, use this command instead. It does the same setup, but for LoopMap on all ten players at once it then calculates only the cameras and no depth. The final maps do not depend on this.

```bash
bash setup_camera.sh /workspace/final_run
```

Check: there is a line that starts with `READY`, and the last line starts with `loop_rounds` and contains `round_only.py`.

**4. Start it:**

```bash
bash /workspace/final_run/start.sh
```

It keeps running when you close the window.

**5. Look after about 15 minutes, and later whenever you like:**

```bash
tail -n 40 /workspace/final_run/status.txt
```

Check: there is a line `the short test worked; now the whole run`. If there is a line with `STOPPED` instead, send us `status.txt` and the folder `logs/`.

**6. Copy the first results back** as soon as `status.txt` says `RESULTS OF THE TWO ROUNDS READY`. These are the maps we need most:

```
/workspace/final_run/results_main.tar.gz
```

**7. Copy everything back** when `status.txt` says `all steps done`. After that the machine can be stopped.

```
/workspace/final_run/results_all.tar.gz
/workspace/final_run/maps_and_depth.tar
```

**How long it takes:** with 8 cores and an RTX A6000, the two maps were ready after 77 minutes, the first results with their pictures after 88 minutes, and everything after 6 hours and 51 minutes.

## If something goes wrong

- **The run or the machine stopped:** run `setup.sh`, then `start.sh`. Both continue where they were.
- **One step failed:** the run tries it once more and then goes on with the others. `logs/<step>.log` shows why. To do only that step again: `bash /workspace/final_run/start.sh <step>`.
- **`loop_rounds` was killed:** the computer's memory was full. The final maps do not need this step. To do it with less memory, run `bash setup_camera.sh /workspace/final_run` in the folder of this README, then `bash /workspace/final_run/start.sh loop_rounds loopround_r07 loopround_r03`.
- **It should use less of the machine:** `CORES=8 GPU=1 bash /workspace/final_run/start.sh` limits the processor cores and chooses the GPU.
- **It should stop:** `pkill -f /workspace/final_run/code/`

## The files in this folder

| File | What it is |
| --- | --- |
| `setup.sh` | installs everything into one work folder and writes `start.sh` there |
| `run.py` | all steps of the run with their settings; `start.sh` starts it |
| `ground_truth.tar.gz` | the true paths of the 20 videos, only for the scores |
| `setup_camera.sh` | the same as `setup.sh`, but LoopMap on all ten players at once calculates only the cameras |
| `recovery/code/round_camera.py` | the change in LoopMap: it calculates the cameras and leaves out the depth |
| `recovery/code/round_only.py` | our [`loopmap_windows.py`](../scripts/loopmap_windows.py) with this change |
| `recovery/code/check_round_camera.py` | the test: on 16 pictures, both versions give the same cameras |
| `recovery/*.sh` | what was started by hand on 29 December, kept as a record. They contain the paths and process numbers of that computer, so do not run them. |

## What comes out

`r07` in a file name is round 8 and `r03` is round 4, because the files count the rounds already played.

| File | What it is |
| --- | --- |
| `RESULTS.txt` | all numbers for the report |
| `figures/map_r07_above.jpg`, `_3d_1` to `_3d_4` | the 3D map with the ten paths, from above and from four sides |
| `figures/map_r07_above_truth.jpg` | the same, with the true paths in grey |
| `figures/map_r07_..._empty.jpg` | the map without paths |
| `figures/map_r07_dark_...` | the same pictures on a dark background, for slides |
| `figures/map_r07.html` | the map to turn, zoom and play in a browser |
| `figures/map_r07.mp4` | the round replayed in the map |
| `figures/steps_r07.png` and `.pdf` | the map after each step of the method |
| `figures/before_r07_...` | the 3D map without our checks, for the comparison |
| `poses/`, `eval/`, `logs/` | the camera poses, the scores and what every step printed |
| `maps_and_depth.tar` | the 3D points and the depth, to draw the pictures again from other sides |

`map_all` is the map of both rounds.

## The method

All settings were fixed before the run. The true paths are used only for the scores and to turn the finished map the right way round.

1. **A map of each player.** LoopMap turns a player's whole video into camera poses and depth. Our SIFT matches then refine these poses.
2. **Joining the players.** Two maps are joined where enough picture matches between them agree. A join is refused if a player would have to move faster than possible (`--no_jump`), and a map is cut where it does so itself (`--cut`).
3. **All joins together.** All joins are adjusted at the same time, so small errors do not add up from join to join (`--settle`). A join is left out if most others fit better without it (`--vote`).
4. **One last refinement.** One bundle adjustment of all ten players together.
5. **The 3D map.** The depth of every picture is put into the finished map.

## The comparisons

Every variant of the merge is repeated 40 times, each time without a random tenth of the joins. One single result can be luck; the repeats show how reliable a variant is.

| Name in the files | What it compares |
| --- | --- |
| `v1` | joining without checks |
| `v2` | with the check that no player may jump |
| `v3` | with all joins adjusted together |
| `v4` | with the vote: the full method |
| `v5` | only the first half of the check: maps are cut where a player would jump, but joins are not refused |
| `v6` | only the second half: joins are refused, but maps are not cut |
| `loopclip` | LoopMap on each player's whole video: the main result |
| `loopwin` | LoopMap on windows of 20 seconds, put together afterwards |
| `loopround` | LoopMap on all ten players at once, without our merge |
| `seqsift`, `sift` | our own SIFT maps instead of LoopMap: only matches close in time, or all matches |

`bash /workspace/final_run/start.sh --list` prints every step with its command.
