[Front page](../README.md) · [Wiki](Home.md) · [Problem](Problem.md) · [Data](Data.md) · [Method](Method.md) · [Results](Results.md) · **Runs** · [Lessons](Lessons.md) · [Check](Reproduce.md) · [Glossary](Glossary.md) · [Files](Files.md)

# Run by run: how we got to the final maps

This page tells the project in the order in which it happened. For every run it says what was new, what came out, why, and what it meant for the next one.

<img src="../assets/runs.png" width="85%" alt="Our maps of round 8 and round 4 on 16, 20, 25 and 29 December, each laid on the true paths">

| Run | What was new | Round 8 | Round 4 | Why | What it meant |
|---|---|:---:|:---:|---|---|
| [15–16 December](#1516-december-the-first-maps-of-all-ten-players) | One map per player with COLMAP, then join them | **0.80 m** (80&nbsp;%) | **6.57 m** (84&nbsp;%) | In round 4, three player maps were bent, and joins with bent maps go wrong. | Joining works if the player maps are right. |
| [20 December](#20-december-only-pictures-close-in-time) | Player maps only from pictures close in time | **22.53 m** (78&nbsp;%) | **19.04 m** (36&nbsp;%) | The pieces are straighter but shorter, so more joins are needed. In each round, one wrong join turned a part by 180°. | Many matches do not prove that a join is right. |
| [25 December](#2025-december-nobody-may-jump) | Joins that make a player jump are refused | **1.4 m** (73&nbsp;%) | **0.2 m** (29&nbsp;%) | The wrong joins are gone. But in round 4 many pieces have too few links, and 5 of 10 players stay outside. | We need longer player maps. |
| [**29 December**](#29-december-the-final-run) | LoopMap for the player maps, all joins adjusted together, one last refinement | **0.16 m** (99.8&nbsp;%) | **0.25 m** (99.4&nbsp;%) | One long map per player: only 9 joins per round, and all of them right. | The goal is reached. |

*The error of the whole map, and in brackets the share of the pictures that are in it. For 25 December, both are the middle of 40 repeats; the picture above shows one map of that day (1.38 m, 74 %).*

## 21–24 November: can SLAM do it?

**The question.** SLAM systems are built for robots and cars. Can they follow a player in a video game?

| Test | Result |
|---|---|
| [21 November](../experiments/pubg_orb_slam3/README.md): ORB-SLAM3 on a clip of PUBG | It runs, but 53 % of the observations in its map lie on the minimap. |
| [21–23 November](../experiments/cs2_slam/docs/results_week1.md): six systems on a clean CS2 clip of 111 s | VGGT-SLAM 2.60 % of the path off, DPV-SLAM 4.35 %, ViPE 5.74 %, DPVO 6.10 %. ORB-SLAM3 is the most exact (0.10&nbsp;%) but follows only 31 % of the clip. MASt3R-SLAM gets lost after 69 s. |
| [23 November](../experiments/cs2_slam/docs/results_overnight.md): the same with the signs on the screen | The largest effect of all tests. In steady motion, DPV-SLAM goes from 0.11 % to 2.24 % and DPVO from 0.11 % to 5.95 %. |
| [24 November](../experiments/cs2_slam/docs/results_night2.md): a mask over the signs | In steady motion, DPVO and DPV-SLAM are as exact again as on a clean video: 0.06 to 0.17 %. In the firefight the mask helps only sometimes. |
| [24 November](../experiments/cs2_slam/docs/results_night2.md#two-players-in-one-map): the videos of two players, one after the other | ORB-SLAM3 joins the two correctly in 6 of 6 runs. But the map holds only 28 to 34 s of one player and 10 to 20 s of the other, of 111 s each. |
| [24 November](../experiments/colmap_first_map/README.md): COLMAP on 18 s, with all pictures at once | All 89 pictures fit into one map. |

**What it meant.** No SLAM system follows a player safely through a whole round, and maps of half a minute are not enough to join ten players. After this we recorded without the signs on the screen, and we looked at methods that use all pictures at once.

## 5–6 December: which pictures spoil a map?

| Test | Result |
|---|---|
| [A better mask for ORB-SLAM3](../experiments/cs2_slam/docs/results_hud_orbslam3.md) | With it, ORB-SLAM3 on a normal video is as good as on a clean one: 0.1 % instead of about 7 %. |
| [Zoom](../experiments/zoom_pose_pilot/README.md) | At 1.2×, an unknown zoom puts the camera wrong by 6.8 % of the depth of the scene. |
| [The view switches after a death](../experiments/camera_change_pilot/README.md) | One row of the wrong player made a true path 31.6 % too long. It is fixed. |

**What it meant.** Our videos end just before a player's death, and pictures seen through a scope are left out.

## 15–16 December: the first maps of all ten players

**New.** 20 clean recordings, every player of rounds 4 and 8. COLMAP makes a map of each player alone. Then we join two maps where two pairs of pieces agree, or where one pair is strong alone.

**Result.** Round 8: 0.80 m, all ten players, 80 % of the pictures. Round 4: 6.57 m, 84 %.

**Why.** Every join between two good pieces was right. All 22 wrong joins of this run had at least one bent piece. A map bends or [folds](Glossary.md#fold) when two places look alike and the computer takes them for one.

We also tried to give all ten players to one reconstruction. That failed: 33 m off. And newer features (ALIKED) found more matches than SIFT, but with them 11 of 20 player maps were more than 3 m off.

**What it meant.** Map each player alone, then join. And find out why player maps bend. [All results of this run](../experiments/cs2_slam/docs/results_night3.md)

## 17 December: three tests on the side

- **[Four methods for the player maps](../experiments/loopmap_vs_colmap/README.md).** On 37 short stretches of round 4, LoopMap never breaks: 0.07 m off in the middle, no stretch over 1 m. COLMAP has 11 of 37 over 1 m. Ten LoopMap maps of round 4, made from fewer pictures and joined by the team's first LoopMap merge, were 0.71 m off.
- **[Two players at once with OpenMVG](../experiments/openmvg_two_players/README.md).** Alone, DEVIL 110 is 0.12 m off and berty 0.07 m. Both together: 5.23 m. A second program that shows the same: map each player alone first.
- **Why do maps fold?** We looked for moments that lie close together in the map but far apart in truth. 9 of the 11 wrong ALIKED maps and 2 of the 3 wrong SIFT maps are folded by places that look alike.

## 20 December: only pictures close in time

**New.** If two pictures of one player are never compared when they are far apart in time, a place that looks alike cannot fold the map. So we made all player maps again from pictures at most about 2 seconds apart.

**Result.** The folds are almost gone. But round 8 is 22.53 m off and round 4 is 19.04 m off.

**Why.** The pieces are shorter, so more joins are needed. In each round, one of them was wrong. In round 8, a join with 111 links from 29 moments turned f0rz1k by 180°. In round 4, a join with 36 links turned half of the map.

<img src="../assets/wiki/nineteen_metres.png" width="80%" alt="The map of round 4 as a whole is 19 m off. Its two halves alone are 3.2 m and 0.5 m off.">

*What "19 m off" means. Left: the map of round 4 as one block. Right: its two halves, each laid on the truth alone. Both halves are nearly right. Only the join between them is wrong, and that spoils the whole map.*

**Both rounds in one map** came out much better in this run: 1.86 m, with 90 % of the pictures. The repeats of 25 December showed that this was luck.

**What it meant.** The number of links does not tell whether a join is right. We need another check. [All results of this run](../experiments/cs2_slam/docs/results_night4.md)

## 20–25 December: nobody may jump

**New.** The [experiment with three players](../experiments/cut_and_rejoin/README.md) had the idea: a player cannot jump. A map is cut where its player would have to, and a join that makes a player jump is refused. With this, the map of three players went from 16.06 m to 0.52 m. Then we tested the rule on all ten players, and we [repeated each merge 40 times](../experiments/cs2_slam/docs/results_joins.md), because one good result can be luck.

<img src="../assets/wiki/no_jump.png" width="85%" alt="Round 8 without and with the no-jump check">

**Result.** A map is good if it is less than 3 m off.

| Good maps, of 40 repeats | Without the check | With the check |
|---|:---:|:---:|
| Round 8 | 2 | **28** |
| Round 4 | 10 | **36**, but with 5 of 10 players |
| Both rounds in one map | 0 | 3 |

**Why.** A wrong join shows itself, because somewhere a player would have to move impossibly fast. But the check cannot add links that are not there. With short pieces, many players stay outside.

**What it meant.** Two things were missing: longer player maps, and a way to correct small errors after the joining.

## 29 December: the final run

**New.** Three things, all decided before the run:

1. LoopMap makes one map from the whole video of each player.
2. All joins are adjusted together, not one after the other.
3. One last refinement moves all cameras of all players.

**Result.** Round 8: 0.16 m, 99.8 % of the pictures. Round 4: 0.25 m, 99.4 %. Both rounds in one map: 0.17 m. All 40 repeats of each map are good.

**Why.** Nine long joins instead of 30 to 50 short ones, and every one of them is right. After that, the errors that add up from join to join are taken out again.

**What it meant.** All ten players of a round fit into one map, from their videos alone. [The results in detail](Results.md)

## The large maps in one table

| Date | Player maps | Joining | Round 8 | Round 4 | Both rounds |
|---|---|---|:---:|:---:|:---:|
| 15–16 December | COLMAP, all matches | our merge | 0.80 m (80&nbsp;%) | 6.57 m (84&nbsp;%) | |
| 20 December | COLMAP, all matches | our merge with a looser rule (10 links from 3 moments) | 0.80 m (80&nbsp;%) | 6.22 m (94&nbsp;%) | 11.98 m (92&nbsp;%), with our usual rule |
| 20 December | COLMAP, close in time | our merge | 22.53 m (78&nbsp;%) | 19.04 m (36&nbsp;%) | 1.86 m (90&nbsp;%), refined |
| 20 December | none: all ten at once in COLMAP | | 0.34 m (72&nbsp;%) | 17.98 m (68&nbsp;%) | |
| 20 December | none: all ten at once in COLMAP's global mode | | 20.26 m (100&nbsp;%) | 32.70 m (99&nbsp;%) | |
| 25 December, middle of 40 repeats | COLMAP, close in time | + no-jump check | 1.4 m (73&nbsp;%) | 0.2 m (29&nbsp;%) | 24.6 m |
| 29 December | none: LoopMap on all ten at once | | 0.40 m (100&nbsp;%) | 2.71 m (100&nbsp;%) | |
| **29 December** | **LoopMap, whole videos** | **the full method** | **0.16 m (99.8&nbsp;%)** | **0.25 m (99.4&nbsp;%)** | **0.17 m (99.6&nbsp;%)** |

*In brackets: the share of the pictures in the map.* More numbers, with their sources: [results.csv](../experiments/results.csv)

**Next: [What we learned](Lessons.md)**
