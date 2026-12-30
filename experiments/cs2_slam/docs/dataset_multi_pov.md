[Front page](../../../README.md) · [All parts](../../README.md) · [This part](../README.md) · [Wiki](../../../wiki/Home.md)

# Multi-player clips: every player's view of two rounds

These are 20 recordings of match `m01` on de_mirage, one for each of the 10 players in two rounds. Each shows the player's first-person view without HUD, weapon or crosshair, rendered from the match replay. The replay gives every frame its true camera pose. All clips of a round run on one clock, and all 20 share one world frame, the map's. So the set works for single-player SLAM (20 sequences of 11 to 108 s) and for merging several players' maps.

> **Do not run a model on a whole recording.** Each recording covers the whole round, whatever happens to the player:
> - **Freeze time** (the first 19.07 s of round 4 and the first 2.03 s of round 8): the players can turn but cannot move, so a monocular system has nothing to triangulate.
> - **After a death the recording goes on.** About 4 s of death cam follow, then the killer's view until the round ends (another live player's view if the killer is dead too). These frames copy another player's recording. They have no ground truth for this player, and the camera jumps at each switch. In multi-player work they would also fake views that two players never shared.
>
> Use the cut clips in `team_clips`, or cut the recordings to the windows in [Where each clip is usable](#where-each-clip-is-usable). Of the 36.8 min recorded, 23.8 min are usable.

## Files

- **`Multiple_POVs/` in the team's shared folder: the full recordings.**
  - `m01_r03/` and `m01_r07/` hold ten recordings each, named `m01_<r03|r07>_<side>_<player>_clean.avi`. They are AVI files with H.264 video (1920×1080, 60 fps) and a sound track.
  - `Multiple_POVs/m01_r03/` also holds the November clips (`m01_r03_A_…` to `m01_r03_D2_…`, `.mp4`). They are an older set, recorded with older versions of CS2 and HLAE and described in [dataset.md](dataset.md). B2 and C2 show the same views as `m01_r03_T_devil110` and `m01_r03_T_logga` (DEVIL 110 and logga-, over the same ticks), so do not count them as extra players.
- **`team_clips/`, next to `Multiple_POVs`: the same recordings, already cut** by [`mpov.py`](../scripts/mpov.py) `team_clips` in our third overnight run. Until it is uploaded, cut the recordings yourself (see [Getting frames](#getting-frames)). Each clip has three files in `m01_r03/` or `m01_r07/`, for example:
  - `m01_r03_T_berty.mp4`: H.264, 1920×1080, 60 fps, no sound. Frame i (counting from 0) is at i/60 s.
  - `m01_r03_T_berty_gt.txt`: the ground truth of every frame (see [Ground truth](#ground-truth)).
  - `m01_r03_T_berty_frames.csv`: for every frame, its time in the clip and in the full recording, and the flags `clean`, `scoped`, `flashed`, `hit` and `hazard`.

  The folder itself holds `README.txt`, a short version of this guide, and `clips.csv`, with one row per clip.
- **The replay**, `m01_de_mirage.dem`, is in the shared folder too. You need it only to make the ground truth again.

## Rounds and players

| Round of the match | Score when it starts | File names start with | Ticks | Freeze time ends |
|---|---|---|---|---|
| 4 | CT 3, T 0 | `m01_r03_` | 19680–26784 (111 s) | 19.065 s (tick 20898) |
| 8 | CT 5, T 2 | `m01_r07_` | 45129–52150 (110 s) | 2.033 s (tick 45257) |

The number in a file name counts the rounds already played, so it is one lower than the round. We keep the file names as they are. In text, always write the round (round 4, round 8), and use `r03` and `r07` only inside file names. When in doubt, give ticks.

Every player keeps their side and label in both rounds:

| Label | Name in the game | Steam ID |
|---|---|---|
| `T_devil110` | DEVIL 110 | 76561198309127098 |
| `T_berty` | berty | 76561198041153890 |
| `T_f0rz1k` | f0rz1k 7h | 76561198025688718 |
| `T_logga` | logga- | 76561198141757104 |
| `T_urugvay` | Уругвай | 76561198854753551 |
| `CT_allganja` | ALL GANJA MAN | 76561198449861232 |
| `CT_esco` | ESCO 28HETRZIä | 76561198932448625 |
| `CT_uvuvwevwe` | UvuvwevweOnyetenvweUgwemOsas | 76561198143016362 |
| `CT_escq` | {ESC}? | 76561199144214770 |
| `CT_vovchik` | {ESC}Vovchik | 76561199491006035 |

## Where each clip is usable

Each clip is usable from the end of the freeze time to 0.1 s before the player's death, or to the end of the recording if the player survives. `team_clips` holds exactly these frames.

- **Use (s):** the window's start and end, as time stamps in the full recording.
- **Decoded frames:** the frame numbers you get by reading the recording frame by frame from the start, counting from 0 (OpenCV, PyAV, or ffmpeg with `-fps_mode passthrough`). Frame i is at (i + 4)/60 s; see [Timing](#timing).
- **Ticks:** the replay ticks those frames show.
- **Ends:** the replay's death time, on the recording's clock. The picture cuts away within 20 ms of it.

#### Round 4 (files `m01_r03_…`)

| Clip | Player | Use (s) | Decoded frames | Ticks | Ends | Killed by |
|---|---|---|---|---|---|---|
| `T_devil110` | DEVIL 110 | 19.067–111.017 | 1140–6657 | 20898–26783 | survives | |
| `T_berty` | berty | 19.067–93.267 | 1140–5592 | 20898–25647 | dies at 93.38 s (tick 25654) | ESCO 28HETRZIä |
| `T_f0rz1k` | f0rz1k 7h | 19.067–30.483 | 1140–1825 | 20898–21629 | dies at 30.60 s (tick 21636) | Uvuvwevwe… |
| `T_logga` | logga- | 19.067–111.017 | 1140–6657 | 20898–26783 | survives | |
| `T_urugvay` | Уругвай | 19.067–111.017 | 1140–6657 | 20898–26783 | survives | |
| `CT_allganja` | ALL GANJA MAN | 19.067–45.683 | 1140–2737 | 20898–22602 | dies at 45.80 s (tick 22609) | berty |
| `CT_esco` | ESCO 28HETRZIä | 19.067–93.667 | 1140–5616 | 20898–25673 | dies at 93.77 s (tick 25679) | DEVIL 110 |
| `CT_uvuvwevwe` | UvuvwevweOnyetenvweUgwemOsas | 19.067–80.533 | 1140–4828 | 20898–24832 | dies at 80.64 s (tick 24839) | DEVIL 110 |
| `CT_escq` | {ESC}? | 19.067–56.017 | 1140–3357 | 20898–23263 | dies at 56.13 s (tick 23270) | Уругвай |
| `CT_vovchik` | {ESC}Vovchik | 19.067–109.767 | 1140–6582 | 20898–26703 | dies at 109.88 s (tick 26710) | Уругвай |

#### Round 8 (files `m01_r07_…`)

| Clip | Player | Use (s) | Decoded frames | Ticks | Ends | Killed by |
|---|---|---|---|---|---|---|
| `T_devil110` | DEVIL 110 | 2.033–109.733 | 118–6580 | 45257–52150 | survives | |
| `T_berty` | berty | 2.033–109.733 | 118–6580 | 45257–52150 | survives | |
| `T_f0rz1k` | f0rz1k 7h | 2.033–56.883 | 118–3409 | 45257–48767 | dies at 56.99 s (tick 48774) | Uvuvwevwe… |
| `T_logga` | logga- | 2.033–109.733 | 118–6580 | 45257–52150 | survives | |
| `T_urugvay` | Уругвай | 2.033–109.733 | 118–6580 | 45257–52150 | survives | |
| `CT_allganja` | ALL GANJA MAN | 2.033–47.783 | 118–2863 | 45257–48185 | dies at 47.89 s (tick 48192) | f0rz1k 7h |
| `CT_esco` | ESCO 28HETRZIä | 2.033–48.433 | 118–2902 | 45257–48227 | dies at 48.55 s (tick 48234) | f0rz1k 7h |
| `CT_uvuvwevwe` | UvuvwevweOnyetenvweUgwemOsas | 2.033–109.717 | 118–6579 | 45257–52149 | survives | |
| `CT_escq` | {ESC}? | 2.033–54.350 | 118–3257 | 45257–48605 | dies at 54.45 s (tick 48612) | f0rz1k 7h |
| `CT_vovchik` | {ESC}Vovchik | 2.033–37.917 | 118–2271 | 45257–47554 | dies at 38.03 s (tick 47561) | DEVIL 110 |

## How hard each clip is

- **Clean:** the share of usable frames that show no flash, no hit in the last second, and no smoke, fire or HE grenade close by. It is counted among the frames more than 0.3 s away from a scoped view.
- **Scoped:** the share of frames seen through the AWP's scope. The scope is drawn even with the HUD off: it zooms in and blacks out most of the image, so the camera intrinsics do not hold there. Our runs leave out the frames within 0.3 s of a scoped one.
- **Level**, as in our main table: easy at 60 % clean or more, medium from 30 % to 60 %, hard below 30 %.
- **Path:** the length of the camera's path.

Easiest first within each round:

| Clip | Length (s) | Frames | Path (m) | Clean | Scoped | Level |
|---|---:|---:|---:|---:|---:|---|
| `r03_CT_esco` | 74.6 | 4477 | 209 | 98.6 % | 0 % | easy |
| `r03_T_f0rz1k` | 11.4 | 686 | 62 | 91.3 % | 0 % | easy |
| `r03_CT_vovchik` | 90.7 | 5443 | 222 | 75.7 % | 0 % | easy |
| `r03_T_devil110` | 92.0 | 5518 | 299 | 70.0 % | 0 % | easy |
| `r03_T_logga` | 92.0 | 5518 | 390 | 67.3 % | 0 % | easy |
| `r03_CT_allganja` | 26.6 | 1598 | 125 | 66.3 % | 0 % | easy |
| `r03_T_berty` | 74.2 | 4453 | 221 | 65.8 % | 0 % | easy |
| `r03_T_urugvay` | 92.0 | 5518 | 257 | 48.3 % | 0 % | medium |
| `r03_CT_uvuvwevwe` | 61.5 | 3689 | 212 | 30.1 % | 0 % | medium |
| `r03_CT_escq` | 37.0 | 2218 | 130 | 29.8 % | 0 % | hard |
| `r07_T_urugvay` | 107.7 | 6463 | 369 | 99.1 % | 0 % | easy |
| `r07_T_f0rz1k` | 54.9 | 3292 | 143 | 98.9 % | 0 % | easy |
| `r07_CT_uvuvwevwe` | 107.7 | 6462 | 351 | 85.1 % | 0 % | easy |
| `r07_CT_allganja` | 45.8 | 2746 | 87 | 81.2 % | 55 % | easy |
| `r07_T_berty` | 107.7 | 6463 | 371 | 77.4 % | 1 % | easy |
| `r07_T_logga` | 107.7 | 6463 | 395 | 77.0 % | 0 % | easy |
| `r07_CT_escq` | 52.3 | 3140 | 190 | 76.9 % | 33 % | easy |
| `r07_T_devil110` | 107.7 | 6463 | 365 | 61.0 % | 0 % | easy |
| `r07_CT_esco` | 46.4 | 2785 | 149 | 48.9 % | 0 % | medium |
| `r07_CT_vovchik` | 35.9 | 2154 | 73 | 32.4 % | 0 % | medium |

Good first clips are `r07_T_urugvay` (99 % clean, 108 s), `r07_T_f0rz1k` (99 %, 55 s) and `r03_CT_esco` (99 %, 75 s). `r03_T_f0rz1k` is clean too, but it lasts only 11 s.

## Timing

Each round has one clock: t, the time in seconds since the recording started. All ten recordings of a round were rendered over the same ticks, so the same t is the same moment in all of them. We checked this on all 12 deaths: each recording cuts away within −20 to +7 ms of the replay's death tick.

- **The first frame is stamped 4/60 s, not 0**, because each file begins with empty slots.
  - Read frame by frame, frame i (counting from 0) is at t = (i + 4)/60 s.
  - OpenCV gives exactly this: after `cap.read()`, `cap.get(cv2.CAP_PROP_POS_MSEC)` is (i + 4)/60 × 1000 ms.
  - Do not trust `CAP_PROP_FRAME_COUNT`. It said 6661 for berty's round-4 recording, which has 6659 frames. Count the frames you read instead.
- **A plain `ffmpeg -i rec.avi frames/%06d.png` pads the start.** It writes the first frame 5 times, so that the images start at 0 s (6663 images for 6659 frames), and image m (numbered from 1) is at (m − 1)/60 s. To get the frames as stored, add `-fps_mode passthrough` (in ffmpeg before 5.1: `-vsync passthrough`).
- **Do not subsample with ffmpeg's fps filter** (`-vf fps=…`, or `-r` as an output option).
  - Because of the 4/60 s start, it labels frames late: by 1/60 s at 15 fps and by 7/60 s at 4 fps. That alone added 0.42 m of error to our 4 fps maps.
  - Take every k-th frame instead (see [Getting frames](#getting-frames)).
- **A frame shows the game 2/60 s before its time stamp.** The frame at t shows tick `start + 64 × (t − 2/60)`, where start is 19680 for round 4 and 45129 for round 8.
  - We measured this in week 1 and checked it again on these clips.
  - The ground truth already includes the shift: look up each frame at its own t.
- **In a team clip, frame i is at i/60 s from the clip's start**, and `_frames.csv` gives its time in the full recording. All team clips of a round start at the same moment, the end of the freeze time, so frame i of every round-4 clip shows the same instant.

## Ground truth

There are two forms:
- **Per frame, in `team_clips`:** `<clip>_gt.txt` in TUM format, one line per frame: `t x y z qx qy qz qw`. Here t counts from the clip's start (i/60), and positions are in metres. A `#` line at the top explains the columns.
- **Per tick, from the replay:** [`gt_round.py`](../scripts/gt_round.py) writes `<prefix>_<label>_gt.tum`, with one line per tick (64 per second), t on the full recording's clock, and positions in game units (1 unit = 0.0254 m).

What the poses mean:
- **Position:** the player's eye, 64 units above the feet when standing and 46 when crouched. It is in CS2's world axes (z up), which are the map's own coordinates, so all 20 clips share one world frame.
- **Rotation:** camera-to-world, with OpenCV camera axes (x right, y down, z forward).
- **Between ticks**, interpolate: positions linearly and rotations by slerp, as `team_clips` does. The nearest tick is never more than 8 ms away.
- **Score positions only.** The ground-truth rotation is unreliable during very fast turns.

Flags are given per tick in `_flags.csv` and per frame in `_frames.csv` (1 means yes):
- `alive`
- `scoped`
- `flashed`: during the blindness
- `hit`: hit in the last second
- `hazard`: a smoke within 700 units (about 18 m), or a fire or HE grenade within 500 units (about 13 m), measured horizontally
- `clean`: alive, past the freeze time and none of the others

**To make the ground truth again** you need the replay and Python with numpy, pandas and demoparser2. Run these commands in bash, because zsh does not split `$IDS` into words:

```bash
IDS="76561198309127098:T_devil110 76561198041153890:T_berty 76561198025688718:T_f0rz1k 76561198141757104:T_logga 76561198854753551:T_urugvay 76561198449861232:CT_allganja 76561198932448625:CT_esco 76561198143016362:CT_uvuvwevwe 76561199144214770:CT_escq 76561199491006035:CT_vovchik"
python scripts/gt_round.py m01_de_mirage.dem 19680 26784 gt m01_r03 $IDS
python scripts/gt_round.py m01_de_mirage.dem 45129 52150 gt m01_r07 $IDS
```

Besides the `_gt.tum` and `_flags.csv` files, this writes `gt/m01_r03_players.txt`. It gives the end of the freeze time and, for each player, when they are alive and their clean share over the whole recording.

## Camera

The game renders a pinhole camera without distortion, 106.26° wide at 16:9:

| Resolution | fx = fy | cx | cy |
|---|---|---|---|
| 1920×1080 | 720 | 960 | 540 |
| 960×540 | 360 | 480 | 270 |

These values do not hold while scoped.

## Getting frames

**From a team clip**, for example every 4th frame (15 fps) at 960×540:

```bash
mkdir -p frames
ffmpeg -i m01_r07_T_logga.mp4 -vf "select='not(mod(n,4))',setpts=N/(15*TB),scale=960:540:flags=area" -r 15 -q:v 2 frames/%06d.jpg
```

Image m (numbered from 1) is the clip's frame 4(m − 1), at t = (m − 1)/15 s. Its pose is the line of `_gt.txt` with the same t. For 30 fps, use `mod(n,2)` and 30 in both places; for 4 fps, use `mod(n,15)` and 4.

**From a full recording in Python**, read from the start and keep the decoded frames in the table's range. We have not checked OpenCV's seeking on these files, so do not jump ahead with `cap.set`:

```python
import cv2

cap = cv2.VideoCapture("m01_r03_T_berty_clean.avi")
first, last = 1140, 5592              # decoded frames, from the table
i = 0
while i <= last:
    ok, img = cap.read()
    if not ok:
        break
    if i >= first:
        t = (i + 4) / 60              # the same as cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
        ...                           # use img (BGR) and t
    i += 1
```

**A different cut**, for example smaller or with another margin before the death: run `mpov.py team_clips` yourself. It needs numpy, an ffmpeg with libx264 (`FFMPEG=/path/to/ffmpeg` chooses one), and the ground truth from `gt_round.py` in `gt`:

```bash
python scripts/mpov.py team_clips Multiple_POVs gt my_clips r03_T_berty,r07_T_logga --width 960 --death_margin 0.1
```

**With ffmpeg alone**, cut by time with `trim`, and put each bound a quarter of a frame early. `trim` rounds its bounds to the nearest frame, and a bound half a frame off can round either way. For decoded frames a to b the bounds are `start = (a + 3.75)/60` and `end = (b + 4.75)/60`. For berty in round 4 (frames 1140–5592):

```bash
ffmpeg -i m01_r03_T_berty_clean.avi -map 0:v:0 -an -vf "trim=start=19.0625:end=93.279167,setpts=PTS-STARTPTS" -c:v libx264 -crf 18 -pix_fmt yuv420p m01_r03_T_berty.mp4
```

We tried each of these on short pieces of the clips, and each gave exactly the intended frames.

## Scoring

Save a trajectory in TUM format (camera-to-world), with each frame's t. Then, with [evo](https://github.com/MichaelGrupp/evo):

```bash
evo_ape tum m01_r07_T_logga_gt.txt my_trajectory.txt -as
```

- `-as` first fits a similarity transform, including scale, because monocular scale is unknown.
- Report three numbers:
  - the RMSE in metres;
  - the RMSE as a percentage of the true path's length over the frames that got a pose;
  - the share of the clip's frames that got a pose.
- Our main table has one row per clip, easiest first, with the percentage and the share for each method.

**Several players in one map:** fit one transform to all of them; aligning each player separately would hide a wrong join. The estimates must all come from that one map. With evo, give each player's times a different offset in both files, then score everything together:

```bash
: > gt_all.txt; : > est_all.txt; k=0
for c in r03_T_devil110 r03_T_logga r03_T_berty; do
  awk -v k=$k '!/^#/ { $1 = sprintf("%.6f", $1 + 1000 * k); print }' m01_${c}_gt.txt >> gt_all.txt
  awk -v k=$k '!/^#/ { $1 = sprintf("%.6f", $1 + 1000 * k); print }' est_${c}.txt >> est_all.txt
  k=$((k + 1))
done
evo_ape tum gt_all.txt est_all.txt -as
```

## Pitfalls we ran into

- **Counting frames instead of using time stamps.** The first frame is at 4/60 s, and some readers pad the start (see [Timing](#timing)).
- **ffmpeg's fps filter labels frames late.** Take every k-th frame instead.
- **`trim` with bounds at half a frame** can cut one frame early or late. Put the bounds a quarter frame early.
- **Look-alike places.** CS2 reuses buildings and wall textures, so features match between different places. When we put several players into one SfM, such matches joined pieces of the map turned by 90° or 180°. Check every join against the ground truth.
- **Scoped frames** are a different, zoomed camera. They occur in round 8, for ALL GANJA MAN, {ESC}? and, briefly, berty.
- **The November clips** in `Multiple_POVs/m01_r03/` come from an older recording setup. Do not mix their frames with these.
