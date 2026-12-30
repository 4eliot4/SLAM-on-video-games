[Front page](../../../README.md) · [All parts](../../README.md) · [This part](../README.md) · [Wiki](../../../wiki/Home.md)

# Dataset: CS2 replay clips with ground truth

Every clip shows round 4 of one Counter-Strike 2 matchmaking match on de_mirage (match `m01`; the score is CT 3, T 0 when the round starts), rendered from the match replay. The `r03` in the file names counts the rounds already played, so it is one lower than the round number. The replay (`.dem`) stores every player's position and view angles 64 times per second, so each frame of each clip has an exact camera pose.

The replay and the videos are not in this repository: they are large, and they show other players' names. The team keeps them in a shared folder. To record your own, follow Part A of [runbook.md](runbook.md).

This page covers the seven November clips. The 20 clips of December, every player's view of two rounds, are described in [dataset_multi_pov.md](dataset_multi_pov.md).

## How the clips were made

- **Tools:** CS Demo Manager 3.21.1 played the replay in CS2 through HLAE and encoded each clip with FFmpeg (libx264, CRF 18). All settings are in the table in runbook Part A.
- **Format:** 1920×1080 at a constant 60 fps, showing one player's first-person view. Player voices and X-Ray outlines are off.
- **Three versions of the same view:**
  - `hud`: exactly what the player sees, with the full HUD and the weapon.
  - `killfeed`: CS Demo Manager's "Show only death notices". The HUD is hidden except for the kill feed, and the weapon and crosshair stay visible.
  - `clean`: no HUD, crosshair or weapon. These commands run at the start of the sequence: `sv_cheats 1`, `cl_drawhud 0`, `r_drawviewmodel 0`.
- **One clock:** all versions of a clip use identical start and end ticks. They are frame-for-frame in sync, so they share one ground truth.

## The clips

| Clip | File | Player | Ticks (length) | What it shows |
|---|---|---|---|---|
| A | `m01_r03_A_devil110_hud.mp4` | DEVIL 110 | 19680–26784 (111 s) | The full round. About the first 19 s is freeze time. DEVIL 110 survives the round. |
| B | `m01_r03_B_devil110_killfeed.mp4` | DEVIL 110 | 19680–26784 (111 s) | Same as A, with the kill feed, weapon and crosshair only |
| B2 | `m01_r03_B2_devil110_clean.mp4` | DEVIL 110 | 19680–26784 (111 s) | Same as A, clean. **Benchmarked in week 1 as `clip1`.** |
| C | `m01_r03_C_logga_hud.mp4` | logga- | 19680–26784 (111 s) | A teammate whose path overlaps: top mid from about 0:44, the run towards B through A short from about 1:26, then B site |
| C2 | `m01_r03_C2_logga_clean.mp4` | logga- | 19680–26784 (111 s) | Same as C, clean |
| D | `m01_r03_D_switch_hud.mp4` | An enemy, then DEVIL 110 | 22919–26759 (60 s) | The death-and-switch clip: at tick 24839 (30.0 s into the clip) DEVIL 110 kills this enemy and the camera switches to DEVIL 110's view. Both sides of the cut look at the same area from opposite directions. |
| D2 | `m01_r03_D2_switch_clean.mp4` | Same as D | 22919–26759 (60 s) | Same as D, clean |

**Planned:**
- **E1, a calm walk:** 20–40 s to be cut from B2 or C2 after freeze time.
- **E2, a staged calm walk:** postponed, because CS2's `record` command froze the game.

**Ticks, seconds and frames.**
- Time into a clip = (tick − start tick) ÷ 64 seconds.
- Frame number at 60 fps = that time × 60.
- Example: D's cut at tick 24839 is (24839 − 22919) ÷ 64 = 30.0 s into clip D.

**Ground truth for D and D2** comes in two pieces. Run `gt_from_demo.py` for the enemy over ticks 22919–24839 and for DEVIL 110 over 24839–26759. Then add 30.0 s to the second file's timestamps and append it to the first:

```bash
awk '{ $1 = sprintf("%.6f", $1 + 30.0); print }' d_devil110_gt.tum >> d_enemy_gt.tum
```

Leave out the two death frames just before the cut when running SLAM. The player names must match the scoreboard exactly; if one does not, the script prints the names it found.

## Camera intrinsics

The game renders a perfect pinhole camera with no lens distortion. CS2's horizontal field of view at 16:9 is 106.26°, which gives:

| Resolution | fx = fy (pixels) | cx | cy |
|---|---|---|---|
| 1920 × 1080 (recorded) | 720 | 960 | 540 |
| 1280 × 720 | 480 | 640 | 360 |
| 960 × 540 (used for SLAM) | 360 | 480 | 270 |

ViPE estimates the camera itself. On clip B2 it found fx = 359.9 and fy = 359.9 at 960×540, within 0.04 % of ours.

## What the videos contain (checked on 23 November 2026)

We decoded every frame on a Mac with OpenCV and measured camera speed, sharpness, texture and on-screen overlays.

- **Container:** despite the `.mp4` names, all seven files are AVI containers with H.264 video. Every tool we use reads them.
- **Two empty frames at the start:** each file begins with two empty frames, so the header lists two more frames than decode. The frames we extracted therefore show the game 2/60 s (33 ms) before their timestamps. [results_week1.md](results_week1.md#timing-correction) describes how we measured and corrected this.
- **Quality:** sharp 1080p with no motion blur, even at 300°/s and more. No recording stalls, flashbangs or black frames in B2.
- **Overlays:** in the `hud` clips, the HUD and weapon cover about 25 % of the image, and about half of the image corners a tracker would follow lie on them. The `clean` clips show no HUD, crosshair or weapon. Screen-space effects stay: fire, smoke haze and the red damage tint.

| Clean clip | Duration (s) | Fast turns (over 300°/s) | Notable |
|---|---|---|---|
| B2 | 111.0 | 23 | See the timeline below. Median turning speed 17°/s. |
| C2 | 111.0 | 22 | Wall close-up at 24.5–27 s; molotov fire fills the view at 27.7–28.3 s; inside a smoke at 80.9–86.1 s (no trackable corners) |
| D2 | 60.0 | 18 | A dark, featureless view at 1.9–4.7 s; the planned cut at 29.97 s |

**B2 timeline.** These events explain most of the week 1 tracking failures.

| Time (s) | Event |
|---|---|
| 0–19.3 | Freeze time: the player only looks around, no movement |
| 27–28 | Turns at up to 550°/s next to walls |
| 29.4–30.5 | Close-up of a plain wall |
| 65.4, 66.8, 69.1, 70.1 | Flicks of 64–76° between two frames at 15 fps; only about 30 % of the view overlaps |
| 70–82 | Dim corridor with almost no texture |
| 81–102 | Firefight with flicks up to about 750°/s |

**What this means for benchmarking.**
- **B2 is a fair but hard test:** one continuous view, exact ground truth, correct intrinsics and no overlays, but with freeze time, extreme flicks and a low-texture corridor. Report the error per part of the clip as well as for the whole clip.
- **A, B and B2 make a controlled HUD test:** they are frame-synchronized and share one ground truth.
- **Variety is limited.** Everything comes from one round on one map, and only B2, C2 and D2 are independent views.
