<p align="center">
<img src="assets/round8.webp" width="100%" alt="Left: the videos of the ten players of round 8. Right: the 3D map made from them. The city lights up where the players come by, and each player leaves a coloured path. At the end the picture shows the error of the whole map, 0.16 m.">
</p>

# Ten players, one map

**SLAM on video games** · mini project for the course [Vision Algorithms for Mobile Robotics (VAMR)](https://rpg.ifi.uzh.ch/teaching.html), ETH Zürich and University of Zürich, Fall 2026

Ten people play the same round of Counter-Strike 2. Each of them sees only a small part of the city. We take their ten videos and build **one 3D map** from them. It shows the city, and where all ten players walked and looked.

| Map (final run, 29 December 2026) | Players in the map | Pictures placed | Error of the whole map (ATE) |
|---|:---:|:---:|:---:|
| **Round 8** | 10 of 10 | 99.8 % | **0.16 m** |
| **Round 4** | 10 of 10 | 99.4 % | **0.25 m** |
| Both rounds in one map (an extra) | 20 of 20 | 99.6 % | 0.17 m |

The players walk over an area of about 100 × 90 m. The error says how far a player's place in our map is from the true place, over all pictures (root mean square). The true places come from the replay that the game saves. We use them only to score the finished map, never to build it.

**[Turn the map yourself](#turn-the-map-yourself)** · **[Wiki](wiki/Home.md)** · **[Method](wiki/Method.md)** · **[Results](wiki/Results.md)** · **[All parts of the project](experiments/README.md)** · **[Check the numbers](#check-the-numbers)**

## The maps

<table>
<tr>
<td width="50%"><img src="assets/map_round8.jpg" alt="3D map of round 8 with the paths of its ten players, 0.16 m off"></td>
<td width="50%"><img src="assets/map_round4.jpg" alt="3D map of round 4 with the paths of its ten players, 0.25 m off"></td>
</tr>
<tr>
<td><img src="assets/map_both_rounds.jpg" alt="3D map of both rounds with the paths of 20 players, 0.17 m off"></td>
<td><img src="assets/map_true_paths.jpg" alt="The map of round 8 from above. The true paths, drawn in black, lie inside our coloured paths."></td>
</tr>
</table>

*Every coloured point of the city comes from a pixel of a video, and every line is the path of one player. The numbers mark where the players start. Bottom right: round 8 from above. The true paths, in black, lie inside ours.*

**Films:** the [ten videos of round 8 next to the growing map](assets/film_round8.mp4) and [the same for round 4](assets/film_round4.mp4), 38 seconds each. (Click "View raw" if GitHub does not play them.)

## Look inside

<img src="assets/walk.webp" width="100%" alt="Left: what a player sees in the game. Right: our 3D map from the camera position that we calculated for the same picture.">

*A walk of 24 seconds in round 8. Left: what the player Uvuvwevwe sees in the game. Right: our 3D map, seen from the camera position that we calculated.*

<img src="assets/game_and_map.jpg" width="100%" alt="Three places in round 8. Top: the game. Bottom: the same views in our 3D map.">

*Three places in round 8. Top: the game. Bottom: our 3D map from the same position. The map is made from the videos of all ten players, and these pictures are part of it. Black means that we have no depth there, for example in the sky.*

## Turn the map yourself

<a href="https://raw.githack.com/4eliot4/SLAM-on-video-games/main/assets/viewer/round8.html"><img src="assets/map_viewer.jpg" width="100%" alt="The interactive 3D map of round 8 in the browser, with a list of the ten players and a play button"></a>

**Open it in the browser: [round 8](https://raw.githack.com/4eliot4/SLAM-on-video-games/main/assets/viewer/round8.html) · [round 4](https://raw.githack.com/4eliot4/SLAM-on-video-games/main/assets/viewer/round4.html)** (8 MB each; a page that asks you to confirm comes first). You can turn the map, zoom in, play the round, and click a player to look through their eyes.

If the links do not work, download [round8.html](assets/viewer/round8.html) or [round4.html](assets/viewer/round4.html) and open the file. It needs no internet and nothing to install.

## How it works

<img src="assets/method/overview.png" width="85%" alt="The whole way in six pictures: ten videos, checked matches, ten maps, one map, the 3D map, the score">

1. **Ten videos.** We play the round back once through the eyes of each player and take 4 pictures per second.
2. **Checked matches.** SIFT finds the same spots in two pictures. RANSAC throws out the matches that do not fit one camera movement.
3. **Ten maps.** The neural network LoopMap looks at the whole video of one player at once and makes a map from it. Where a map would make its player jump, we cut it.
4. **One map.** We join the maps one by one, with a check for every join. Then we adjust all joins together and refine the whole map once more.
5. **The 3D map.** The depth of all pictures is put into this one map.
6. **The score.** Only now do we compare the map with the true paths.

The core of our own work is step 4: which joins can be trusted, and how a joined map becomes exact. SIFT, LoopMap and the refinement (bundle adjustment with COLMAP) are tools that already exist. **[The method in 19 small steps, with pictures](wiki/Method.md)**

## Two questions, two answers

**1. Why does a player's map break or fold, and how can we stop it?**
It breaks where there is nothing to see (smoke, a flash, a wall right in front of the eyes) or where the view turns too fast. It folds where two places look alike, because the game uses the same bricks and windows many times. Making one map from the whole video stops most of this. The rest we find without knowing the truth: where a player would have to move much faster than they ever run, the map is wrong, and we cut it there.

**2. When can we trust a join between two players?**
Many matches are not enough. A join with 111 matching pairs of pictures once turned a player around by 180°. We trust a join if at least 20 pairs from 4 different moments agree on it, or if a second pair of maps says the same. And never if it makes a player jump. At the end, all joins have to fit together.

## Run by run

| Run | What was new | Round 8 | Round 4 | What it meant |
|---|---|:---:|:---:|---|
| 15–16 December | Every player gets a map of their own, made with COLMAP. Then the maps are joined. | 0.80&nbsp;m<br>80&nbsp;% placed | 6.57&nbsp;m<br>84&nbsp;% placed | It can work. But in round 4, three bent player maps spoiled the whole map. |
| 20 December | The player maps use only pictures that are close in time, so that look-alike places cannot bend them. | 22.53&nbsp;m<br>78&nbsp;% placed | 19.04&nbsp;m<br>36&nbsp;% placed | The pieces are better but shorter. They need more joins, and one wrong join in each round turned a part of the map by 180°. |
| 25 December | A join that makes a player jump is refused. | 1.4&nbsp;m<br>73&nbsp;% placed | 0.2&nbsp;m<br>29&nbsp;% placed | The wrong joins are gone. But the pieces are still short, and half of the players of round 4 stay outside. |
| **29 December** | **LoopMap makes one long map per player, all joins are adjusted together, and one last refinement follows.** | **0.16&nbsp;m<br>99.8&nbsp;% placed** | **0.25&nbsp;m<br>99.4&nbsp;% placed** | **All ten players are in, and everything fits.** |

**[All runs with their maps, from November to the final run](wiki/Runs.md)**

## The way to this map

Twelve steps by the four of us came before the final run. Click a picture to open its page.

<table>
<tr>
<td width="25%" valign="top"><a href="experiments/pubg_orb_slam3/README.md"><img src="assets/parts/1_pubg.jpg" alt="PUBG gameplay with ORB-SLAM3"></a><br><b>1. A first test</b>, 21 November<br>Classical SLAM runs on a game. But half of what it follows is the minimap.</td>
<td width="25%" valign="top"><a href="experiments/cs2_slam/docs/results_week1.md"><img src="assets/parts/2_benchmark.jpg" alt="Six SLAM systems on one clip"></a><br><b>2. Six SLAM systems</b>, 21–23 November<br>None follows a player safely: 2.6 to 6.1 % of the path off, or lost.</td>
<td width="25%" valign="top"><a href="experiments/colmap_first_map/README.md"><img src="assets/parts/3_first_map.jpg" alt="The first dense 3D map"></a><br><b>3. The first 3D map</b>, 24 November<br>All pictures at once: COLMAP places all 89 pictures of 18 seconds.</td>
<td width="25%" valign="top"><a href="experiments/cs2_slam/docs/results_hud_orbslam3.md"><img src="assets/parts/4_hud_mask.jpg" alt="A mask for the signs on the screen"></a><br><b>4. Hide the signs on the screen</b>, <a href="experiments/cs2_slam/docs/results_night2.md">24 November</a> and <a href="experiments/cs2_slam/docs/results_hud_orbslam3.md">5 December</a><br>With a mask over them, SLAM is as exact in steady motion as on a clean video.</td>
</tr>
<tr>
<td valign="top"><a href="experiments/zoom_pose_pilot/README.md"><img src="assets/parts/5_zoom.jpg" alt="The zoom test"></a><br><b>5. Zoom</b>, 5 December<br>A zoom looks like walking forward. So we leave out pictures seen through a scope.</td>
<td valign="top"><a href="experiments/camera_change_pilot/README.md"><img src="assets/parts/6_switch.jpg" alt="The view switches to another player"></a><br><b>6. The view switches</b>, 6 December<br>One wrong row made a true path 32 % too long. Now every cut is checked.</td>
<td valign="top"><a href="experiments/cs2_slam/docs/results_night3.md"><img src="assets/parts/7_round_maps.jpg" alt="The first maps with all ten players"></a><br><b>7. All ten players</b>, 15–16 December<br>Map each player alone, then join. Round 8 works, round 4 not yet.</td>
<td valign="top"><a href="experiments/loopmap_vs_colmap/README.md"><img src="assets/parts/8_loopmap.jpg" alt="Ten LoopMap maps in one scene"></a><br><b>8. Four methods</b>, 17 December<br>LoopMap is the only one that never breaks on 37 short clips.</td>
</tr>
<tr>
<td valign="top"><a href="experiments/openmvg_two_players/README.md"><img src="assets/parts/9_openmvg.jpg" alt="Two players in one OpenMVG map"></a><br><b>9. Two players at once</b>, 17 December<br>OpenMVG puts both into one map, but 5.23 m off. Better map each alone first.</td>
<td valign="top"><a href="experiments/cs2_slam/docs/results_night4.md"><img src="assets/parts/10_neighbours.jpg" alt="Maps from pictures close in time"></a><br><b>10. Only close pictures</b>, 20 December<br>Shorter pieces, more joins. One wrong join turns half a map around.</td>
<td valign="top"><a href="experiments/cut_and_rejoin/README.md"><img src="assets/parts/11_cut.jpg" alt="Cut a broken map and join it again"></a><br><b>11. Cut and join again</b>, 20 December<br>Nobody can jump. With this rule, a map of three players goes from 16.06 to 0.52 m.</td>
<td valign="top"><a href="experiments/cs2_slam/docs/results_joins.md"><img src="assets/parts/12_no_jump.jpg" alt="The no-jump check on all ten players"></a><br><b>12. When to trust a join</b>, 24–25 December<br>With the rule for all ten players, 28 of 40 repeats of round 8 are good, before only 2.</td>
</tr>
</table>

**13. [The final run](experiments/cs2_slam/docs/results_final.md)**, 29 December: the maps at the top of this page. **[All parts with their questions and results](experiments/README.md)**

## Check the numbers

This needs only Python with numpy and takes about a second. It reads our camera positions and the true paths, and it shares no code with the programs that made the maps.

```bash
git clone https://github.com/4eliot4/SLAM-on-video-games.git
cd SLAM-on-video-games/experiments/cs2_slam
python scripts/final_checks.py maps final_run/ground_truth.tar.gz results/final_2026-12-29/poses/*.csv
```

The lines `refined_r07` (round 8), `refined_r03` (round 4) and `refined_all` (both) show 0.161, 0.250 and 0.170 m. `r07` and `r03` count the rounds already played, so they are one lower than the round.

**[More checks, and how to make the maps again](wiki/Reproduce.md)**

## What is where

| Folder or file | What it is |
|---|---|
| [`wiki/`](wiki/Home.md) | The project explained: problem, data, method, results, all words. **Start here if you are new.** |
| [`experiments/`](experiments/README.md) | All code and all results, one folder for each part |
| [`experiments/cs2_slam/`](experiments/cs2_slam/README.md) | The main part: the SLAM test, the merge of all ten players and the final run |
| [`experiments/results.csv`](experiments/results.csv) | The main results of all parts in one table, each with its source |
| [`assets/`](assets) | The pictures, films and 3D maps of these pages |
| [`AGENTS.md`](AGENTS.md) | A short guide for AI agents and for everyone who wants only the facts |

## Limits

- **One match, one city, two rounds.** We built the method on the same two rounds, so we do not know how good it is elsewhere.
- **LoopMap may know the city already.** [Its paper](https://arxiv.org/abs/2612.10865) does not name the training data.
- **LoopMap and the last refinement ran once.** We repeated only the joining, 40 times, each time without a random tenth of the possible joins. The worst map was 0.37 m off in round 8 and 1.50 m in round 4.
- **Smoke and flashes stay hard.** 21 of the 5,508 pictures are left out there, and one picture in the map is 4 m off.
- **The replay chooses the pictures.** It tells us when each video starts and ends (from the first step to just before the player's death) and when a player looks through a scope.

## Course, data and licences

- **Course:** Vision Algorithms for Mobile Robotics, Fall 2026. Hand-in of the project: 4 January 2027.
- **Data:** the recordings and the replay are not in this repository, because they are large. They are on the team's shared drive. [What we recorded, and how](wiki/Data.md)
- **Licences:** [LoopMap](https://github.com/facebookresearch/loopmap) is for non-commercial research only. The [PUBG part](experiments/pubg_orb_slam3) is under the GPL-3.0. All other tools and their licences are [listed here](experiments/cs2_slam/README.md#systems-used).
- **Counter-Strike 2**, its city and its pictures belong to Valve, and PUBG belongs to its makers. We use them for teaching and research only.

**Main references:** [ORB-SLAM3](https://arxiv.org/abs/2007.11898) (Campos et al., 2021) · [COLMAP](https://colmap.github.io/), Structure-from-Motion Revisited (Schönberger and Frahm, 2016) · [DPV-SLAM](https://arxiv.org/abs/2408.01654), Deep Patch Visual SLAM (Lipson et al., 2024) · [VGGT-Long](https://arxiv.org/abs/2507.16443) (Deng et al., 2025) · [PCM](https://par.nsf.gov/biblio/10354834), Robust Multi-Robot Map Merging (Mangelson et al., 2018) · [LoopMap](https://arxiv.org/abs/2612.10865), Structure-from-Motion by Looping a Feedforward Transformer (Pan et al., 2026) · [Playing for Data](https://arxiv.org/abs/1608.02192) (Richter et al., 2016)
