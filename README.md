# Multi-player SLAM on CS2 gameplay

This VAMR project reconstructs a common map from ten first-person views per round and compares estimated trajectories with replay ground truth. The final experiment covers 5,508 images across two rounds. See [the scores](results/final/RESULTS.txt) and [step timings](results/final/times.csv).

## Reproduce the final experiment

Use a Linux machine with an NVIDIA GPU, a separate fresh work directory and the team's external frame archive and LoopMap checkpoint. The ground truth for all 20 clips is bundled. The setup script installs dependencies and fetches the pinned LoopMap source. See [hardware and setup details](final_run/README.md) for the original instructions.

```bash
export FRAMES=/absolute/path/loopmap_frames.tar
export WEIGHTS=/absolute/path/model.safetensors
WORK="$HOME/cs2-final-work"
bash final_run/setup_camera.sh "$WORK"
cd "$WORK"
bash start.sh
tail -f status.txt
```

The runner performs a short trial before the full experiment. It writes RESULTS.txt, figures, poses, evaluations and archives in the work directory. Check status.txt for skipped steps even if an archive exists. Use a fresh directory for each configuration because the runner reuses completion markers.

## Whole-round memory adjustment

The December 29 run on an RTX A6000 passed all 13 trial steps. The original whole-round comparison exhausted host RAM. Three steps were recovered separately before final packaging. The final timing records include both failed attempts and successful retries. The recovered round 8 and round 4 comparisons placed 100% of frames with ATEs of 0.40 m and 2.71 m respectively.

The new setup_camera.sh wrapper selects the recovered camera-only implementation for whole rounds at setup time. It edits only the installed runner. The original scripts and per-clip depth pipeline remain intact. For the original dense inference path use final_run/setup.sh instead. Historical setup notes predate the successful GPU run.

The camera-only path retains camera and register tokens for decoding and skips dense predictions. On the first 16 frames the original and modified predictions matched exactly for camera matrices and intrinsics. Full-round equivalence was not tested. After rounds.csv exists, run `fast/env/bin/python code/check_round_camera.py` from an idle work directory to repeat the sample check.

## Source layout

- [scripts](scripts/) contains preprocessing, mapping, fusion, evaluation and the HTML viewer template.
- [configs](configs/), [overnight](overnight/) and [docs](docs/) cover calibration and earlier experiments. [Background](BACKGROUND.md) preserves the team's original overview. Some historical links refer to results outside this export.
- [final_run/recovery](final_run/recovery/) preserves the exact additional Python files and shell scripts from the pod. The historical shell scripts contain machine-specific paths and process IDs. Use the setup wrapper for new runs.

Source snapshot from [SLAM-on-video-games](https://github.com/4eliot4/SLAM-on-video-games/tree/3bdf1cf1a308eca08f9273664ecb02fa8aa07063/experiments/cs2_slam), with the recovery additions and final metrics. Frames, model weights, generated maps, videos, environments and historical result archives are excluded. Consult the team and upstream projects for data access and redistribution terms.
