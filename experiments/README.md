[Front page](../README.md) · [Wiki](../wiki/Home.md) · [Results in one table](results.csv)

# All parts of the project

The project has thirteen steps, from the first test in November to the final maps on 29 December 2026. This page lists them in order. Each step answers one question, and the next step uses the answer.

"Off" means the error of the camera positions after the whole path or map is laid on the true one ([ATE](../wiki/Glossary.md#ate)). "Placed" is the share of the pictures that have a position in the map.

<table>
<tr><th width="25%">Picture</th><th width="22%">Step</th><th width="20%">Question</th><th width="33%">Result</th></tr>
<tr>
<td><a href="pubg_orb_slam3/README.md"><img src="../assets/parts/1_pubg.jpg" alt="PUBG gameplay with ORB-SLAM3"></a></td>
<td><b>1. <a href="pubg_orb_slam3/README.md">A first test with PUBG</a></b><br>21 November</td>
<td>Does a classical SLAM system work on a video game at all?</td>
<td>It runs, but "tracking OK" says little: 53 % of the observations in its map lie on the minimap, which never moves with the world.</td>
</tr>
<tr>
<td><a href="cs2_slam/docs/results_week1.md"><img src="../assets/parts/2_benchmark.jpg" alt="Six SLAM systems on one clip"></a></td>
<td><b>2. <a href="cs2_slam/docs/results_week1.md">Six SLAM systems</a></b> and the <a href="cs2_slam/docs/results_overnight.md">test with the signs on the screen</a><br>21–23 November</td>
<td>Which SLAM system follows a player best?</td>
<td>None is safe. On a clean clip of 111 s they are 2.6 to 6.1 % of the path off, or lost. With the signs on the screen (HUD), DPVO and DPV-SLAM are 20 to 50 times worse in steady motion.</td>
</tr>
<tr>
<td><a href="colmap_first_map/README.md"><img src="../assets/parts/3_first_map.jpg" alt="The first dense 3D map"></a></td>
<td><b>3. <a href="colmap_first_map/README.md">The first 3D map</a></b><br>24 November</td>
<td>Can we get a 3D scene if we use all pictures at once, after the game?</td>
<td>Yes. COLMAP places all 89 pictures of a clip of 18 s and fills the scene with 873,159 coloured points.</td>
</tr>
<tr>
<td><a href="cs2_slam/docs/results_night2.md"><img src="../assets/parts/4_hud_mask.jpg" alt="A mask for the signs on the screen"></a></td>
<td><b>4. A mask for the signs on the screen,</b> <a href="cs2_slam/docs/results_night2.md">for DPVO and DPV-SLAM</a> and <a href="cs2_slam/docs/results_hud_orbslam3.md">for ORB-SLAM3</a><br>24 November and 5 December</td>
<td>Can SLAM ignore the HUD? And can it put two players into one map?</td>
<td>With a mask, yes. In steady motion, the error of DPVO and DPV-SLAM falls from 2–16 % to 0.06–0.17 % of the path, that of ORB-SLAM3 from about 7 % to 0.1 %. This is as good as a clean video. ORB-SLAM3 also joins two players correctly, but only for less than 35 s of each video.</td>
</tr>
<tr>
<td><a href="zoom_pose_pilot/README.md"><img src="../assets/parts/5_zoom.jpg" alt="The zoom test"></a></td>
<td><b>5. <a href="zoom_pose_pilot/README.md">Zoom</a></b><br>5 December</td>
<td>Does a zoom look like walking forward?</td>
<td>Yes, if the method does not know about it: at 1.2× the camera is wrong by 6.8 % of the scene's depth. So pictures seen through a scope are left out of all our maps.</td>
</tr>
<tr>
<td><a href="camera_change_pilot/README.md"><img src="../assets/parts/6_switch.jpg" alt="The view switches to another player"></a></td>
<td><b>6. <a href="camera_change_pilot/README.md">The view switches to another player</a></b><br>6 December</td>
<td>Is a clip cut cleanly when the view changes after a death?</td>
<td>Not at first. One row of the wrong player made a true path 31.6 % too long. It is fixed, and six checks pass.</td>
</tr>
<tr>
<td><a href="cs2_slam/docs/results_night3.md"><img src="../assets/parts/7_round_maps.jpg" alt="The first maps with all ten players"></a></td>
<td><b>7. <a href="cs2_slam/docs/results_night3.md">All ten players of a round</a></b><br>15–16 December</td>
<td>Can we map every player alone and then join the maps?</td>
<td>Round 8: yes, 0.80 m off, 80 % placed. Round 4: not yet, 6.57 m off, because three player maps were bent. All ten in one reconstruction failed (33 m off).</td>
</tr>
<tr>
<td><a href="loopmap_vs_colmap/README.md"><img src="../assets/parts/8_loopmap.jpg" alt="Ten LoopMap maps in one scene"></a></td>
<td><b>8. <a href="loopmap_vs_colmap/README.md">Four methods for the player maps</a></b><br>17 December</td>
<td>Which method makes player maps that we can rely on?</td>
<td>LoopMap. On 37 short clips it places every picture and is never more than 1 m off. COLMAP is as precise in the median but breaks on 11 of 37.</td>
</tr>
<tr>
<td><a href="openmvg_two_players/README.md"><img src="../assets/parts/9_openmvg.jpg" alt="Two players in one OpenMVG map"></a></td>
<td><b>9. <a href="openmvg_two_players/README.md">Two players in one reconstruction</a></b><br>17 December</td>
<td>Is it enough to give the pictures of two players to one classical method?</td>
<td>No. OpenMVG places 96 % of them, but the map is 5.23 m off. Each player alone is 0.07 to 0.12 m off.</td>
</tr>
<tr>
<td><a href="cs2_slam/docs/results_night4.md"><img src="../assets/parts/10_neighbours.jpg" alt="Maps from pictures close in time"></a></td>
<td><b>10. <a href="cs2_slam/docs/results_night4.md">Only pictures close in time</a></b><br>20 December</td>
<td>Do the player maps stay straight if we never compare pictures that are far apart in time?</td>
<td>Yes, but they break into short pieces. Then one wrong join turned a part of each map by 180°: 22.53 m and 19.04 m off.</td>
</tr>
<tr>
<td><a href="cut_and_rejoin/README.md"><img src="../assets/parts/11_cut.jpg" alt="Cut a broken map and join it again"></a></td>
<td><b>11. <a href="cut_and_rejoin/README.md">Cut broken maps and join them again</a></b><br>20 December</td>
<td>Can we find and repair a broken map without knowing the truth?</td>
<td>Yes, on three players: nobody can jump. We cut where a player would, and refuse joins that make a player jump. 16.06 m becomes 0.52 m.</td>
</tr>
<tr>
<td><a href="cs2_slam/docs/results_joins.md"><img src="../assets/parts/12_no_jump.jpg" alt="The no-jump check on all ten players"></a></td>
<td><b>12. <a href="cs2_slam/docs/results_joins.md">When can we trust a join?</a></b><br>24–25 December</td>
<td>Does this rule also work for all ten players, and was a good map just luck?</td>
<td>It helps. Of 40 repeats, 28 are good in round 8 (before: 2) and 36 in round 4 (before: 10). But in round 4 only 5 of the 10 players are in the map.</td>
</tr>
<tr>
<td><a href="cs2_slam/docs/results_final.md"><img src="../assets/parts/13_final.jpg" alt="The final map of round 8"></a></td>
<td><b>13. <a href="cs2_slam/docs/results_final.md">The final run</a></b><br>29 December</td>
<td>Do LoopMap's player maps and our joining give one map of all ten players?</td>
<td><b>Yes. Round 8: 0.16 m off, 99.8 % placed. Round 4: 0.25 m off, 99.4 % placed.</b> All 40 repeats of each round are good.</td>
</tr>
</table>

A map counts as "good" if it is less than 3 m off.

## How the steps led to the final method

- **Steps 1, 2 and 4** showed that the signs on the screen spoil the maps of SLAM, and that a mask helps. A clean recording needs no mask, so all recordings of December are clean.
- **Step 4** also showed that a SLAM system can join two players, but that its maps are too short for a whole round.
- **Steps 5 and 6** showed which pictures to leave out: those seen through a scope, and everything after a player's death.
- **Steps 2, 3 and 7** showed that SLAM on one video drifts, and that maps made after the game, from all pictures at once, are far more exact, as long as they do not break.
- **Step 8** gave the method for the player maps: LoopMap.
- **Steps 7, 9 and 10** showed why it is better to map every player alone first, and that the joins between players are the weak point.
- **Steps 11 and 12** gave the rule that nobody may jump, and the 40 repeats that show whether a result is luck.

The same story with the maps of every run: [Run by run](../wiki/Runs.md).

## The table with all results

[`results.csv`](results.csv) has one line for each map or test, in the order of the runs. GitHub shows it as a table with a search field.

| Column | Meaning |
|---|---|
| `date`, `step` | The day of the run (the last one, if it took several), and the number of the step in the table above |
| `run`, `data` | What was tested, and on which pictures |
| `players_in_map` | How many players are in the largest map |
| `pictures_placed_percent` | The share of the pictures that have a position in it |
| `error_m` | The error of the whole map in metres ([ATE](../wiki/Glossary.md#ate)). For the 37 short stretches it is the median of the stretches, for 25 December the median of 40 repeats. |
| `error_percent_of_path` | The error in per cent of the way that the player walks |
| `other_result` | What else is worth knowing |
| `source` | The file in this folder where the numbers come from |

## The folders

| Folder | Steps | What is in it |
|---|---|---|
| [`cs2_slam/`](cs2_slam/README.md) | 2, 4, 7, 10, 12, 13 | The main part: scripts, run books, all results and the final run |
| [`pubg_orb_slam3/`](pubg_orb_slam3/README.md) | 1 | Changes to ORB-SLAM3, scripts and measurements |
| [`colmap_first_map/`](colmap_first_map/README.md) | 3 | Four scripts and the finished reconstruction |
| [`zoom_pose_pilot/`](zoom_pose_pilot/README.md) | 5 | One script, which runs in seconds, and its tables |
| [`camera_change_pilot/`](camera_change_pilot/README.md) | 6 | The test of the cut, and a plan for videos with switches |
| [`loopmap_vs_colmap/`](loopmap_vs_colmap/README.md) | 8 | The test of four methods, the camera paths, and a merge of ten LoopMap maps |
| [`openmvg_two_players/`](openmvg_two_players/README.md) | 9 | The scripts for OpenMVG and the scores |
| [`cut_and_rejoin/`](cut_and_rejoin/README.md) | 11 | The search for breaks, the cut and the no-jump check |

Every page starts with the same three points: the question, the result, and what it meant for the project. The code of each part runs on its own and has its own list of what it needs. The parts were made on separate branches, and their history is kept in this repository.
