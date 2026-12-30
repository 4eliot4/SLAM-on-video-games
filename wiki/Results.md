[Front page](../README.md) · [Wiki](Home.md) · [Problem](Problem.md) · [Data](Data.md) · [Method](Method.md) · **Results** · [Runs](Runs.md) · [Lessons](Lessons.md) · [Check](Reproduce.md) · [Glossary](Glossary.md) · [Files](Files.md)

# The results

The final run of 29 December 2026 puts all ten players of a round into one map, from their videos alone.

| Map | Players | Pictures placed | Error of the whole map ([ATE](Glossary.md#ate)) | One picture: in the middle / 99 of 100 are below / worst |
|---|:---:|:---:|:---:|:---:|
| **Round 8** | 10&nbsp;of&nbsp;10 | 99.8 % | **0.16 m** | 0.12 / 0.37 / 0.95 m |
| **Round 4** | 10&nbsp;of&nbsp;10 | 99.4 % | **0.25 m** | 0.16 / 0.65 / 4.02 m |
| Both rounds in one map (an extra) | 20&nbsp;of&nbsp;20 | 99.6 % | 0.17 m | 0.11 / 0.49 / 4.02 m |

**How to read this.** The finished map is laid on the true paths once, with all ten players together. Then we measure for every picture how far its place in our map is from the true place. The players walk over an area of about 100 × 90 m, so 0.16 m is very little: about the length of a hand. The main result is one map per round. The map of both rounds is an extra.

**On this page:** [The maps](#the-maps) · [What each step brings](#what-each-step-brings) · [Every player](#every-player) · [Where it still goes wrong](#where-it-still-goes-wrong) · [Do we need the joining at all?](#do-we-need-the-joining-at-all) · [Why LoopMap for the player maps](#why-loopmap-for-the-player-maps) · [SLAM against offline methods](#slam-against-offline-methods) · [How sure are we?](#how-sure-are-we) · [Time and computer](#time-and-computer)

All numbers with their files are in [results_final.md](../experiments/cs2_slam/docs/results_final.md).

## The maps

<table>
<tr>
<td width="50%"><img src="../assets/map_round8.jpg" alt="3D map of round 8 with the paths of its ten players"></td>
<td width="50%"><img src="../assets/map_round4.jpg" alt="3D map of round 4 with the paths of its ten players"></td>
</tr>
<tr>
<td><img src="../assets/map_both_rounds.jpg" alt="3D map of both rounds with the paths of 20 players"></td>
<td><img src="../assets/map_true_paths.jpg" alt="Round 8 from above, with the true paths in black inside our coloured paths"></td>
</tr>
</table>

To turn the maps yourself, open them in the browser: [round 8](https://raw.githack.com/4eliot4/SLAM-on-video-games/main/assets/viewer/round8.html) · [round 4](https://raw.githack.com/4eliot4/SLAM-on-video-games/main/assets/viewer/round4.html), or download [round8.html](../assets/viewer/round8.html) or [round4.html](../assets/viewer/round4.html) and open the file.

## What each step brings

<img src="../assets/wiki/steps.png" width="85%" alt="The maps of both rounds after each of four steps. Blue is less than 1 m off, orange more.">

| After this step | Round 8 | Round 4 | Both rounds |
|---|:---:|:---:|:---:|
| The player maps are joined, without checks | 1.06 m | 0.97 m | 1.16 m |
| + cut, and no player may jump | 0.75 m | 1.08 m | 1.04 m |
| + all joins adjusted together (the vote after it changes nothing) | 0.26 m | 0.46 m | 0.24 m |
| **+ last refinement** | **0.16 m** | **0.25 m** | **0.17 m** |

- **Every join was right, even without the checks:** 9 of 9 in each round and 19 of 19 for both. The first maps are not wrong anywhere. They only collect small errors from join to join.
- **Adjusting all joins together brings the most.**
- **The cut helps in round 8 and not in round 4.** The no-jump check had nothing to refuse, and the vote took out nothing. With LoopMap's long maps, these checks are a safety net. With COLMAP's short pieces they decide everything ([see below](#why-loopmap-for-the-player-maps)).

## Every player

<img src="../assets/wiki/players.png" width="85%" alt="The error of every player: our final map in blue, DPV-SLAM in orange">

- **Our error is lower than that of DPV-SLAM for 19 of the 20 videos,** about 60 times lower in the middle. Per player it is 0.08 % of the way in the middle, against 4.4 to 4.7 % for the three runs of DPV-SLAM.
- **Our test is the harder one.** DPV-SLAM sees one video and is laid on the truth for each player alone. Our map is laid on the truth once, for all ten.
- **The one exception** is f0rz1k in round 4, a video of only 11 seconds. There DPV-SLAM is 0.10 m off and our map 0.29 m.
- **It is not a fair race in one point:** DPV-SLAM works while the video is running, our method afterwards, with all pictures of all players.

## Where it still goes wrong

<img src="../assets/wiki/smoke_and_flash.jpg" width="85%" alt="What three players see in smoke and after a flash, with the error of each picture">

There are three such moments in both rounds. In two of them, the check of step 8 noticed that the player would have to jump, and 21 of the 5,508 pictures were left out: 5 of DEVIL 110 in round 8 and 16 of logga- in round 4. In the third, Уругвай stands in smoke in round 4. These pictures stay in the map, and one of them is 4.02 m off, the largest error of all.

## Do we need the joining at all?

LoopMap can also take all pictures of a round at once: 2,901 for round 8 and 2,607 for round 4. Then nothing has to be joined.

| | Round 8 | Round 4 | Memory of the GPU |
|---|:---:|:---:|:---:|
| **Our joined map** | **0.16 m** | **0.25 m** | 16.9 GiB |
| LoopMap on all ten players at once | 0.40 m | 2.71 m | up to 37.9 GiB |
| *The same pictures only: ours* | *0.161 m* | *0.250 m* | |
| *The same pictures only: LoopMap at once* | *0.166 m* | *2.125 m* | |

- **A usual picture is as exact as in our map.** On round 8, the two are equal when we compare the same pictures.
- **Its weak point is single pictures.** In round 4, 29 pictures are more than 2 m off, one of them 76 m, in smoke, after a flash or right in front of a wall. Nothing warns us about them.
- **So our joining does not make the map finer. It makes the map safe,** and it needs less than half of the memory.

## Why LoopMap for the player maps

| Player maps of all 20 videos | Pieces | Pictures in the largest piece | Joins for round 8 / round 4 / both |
|---|:---:|:---:|:---:|
| **LoopMap, whole video** | **20** | **100 %** | **9 / 9 / 19** |
| COLMAP, all matches | 67 | 61 % | 31 / 26 / not run |
| COLMAP, only pictures close in time | 99 | 46 % | 48 / 34 / 92 |

With COLMAP's short pieces, many joins are needed, and some of them are wrong. Then our checks matter. This table shows how many of 40 repeats are good (less than 3 m off), with pieces from pictures close in time:

| Rule for joining | Round 8 | Both rounds | Round 4 |
|---|:---:|:---:|---|
| No checks | 50 % | 8 % | 98 %, but only 8 of 10 players |
| + cut, and no player may jump | 85 % | 20 % | 100 %, but only 6 of 10 players |
| + all joins adjusted together | 85 % | 32 % | the same |
| **+ vote: the full method** | **98 %** | **70 %** | the same |
| Only the cut | 0 % | 5 % | the same as with both checks |
| Only the no-jump check | 80 % | 18 % | the same as without checks |

Even with the full method, these maps stay behind: round 8 is then 2.17 m off, with 86 % of the pictures. **Long player maps are worth more than any rule for joining.**

## SLAM against offline methods

The ten videos of round 4 were cut into 37 stretches of at most 20 seconds. Each method is scored on exactly these stretches.

| Method | Works | Sees | Pictures placed | Error in the middle | Stretches over 1 m off |
|---|---|---|:---:|:---:|:---:|
| **Our final map of both rounds** | offline | whole videos, 20 players | 99.0 % | **0.064 m** | **0 of 37** |
| LoopMap | offline | one stretch | 100 % | 0.074 m | **0 of 37** |
| **Our final map of round 4** | offline | whole videos, 10 players | 99.0 % | 0.086 m | **0 of 37** |
| COLMAP | offline | one stretch | 88 % | 0.089 m | 11 of 37 |
| ORB-SLAM3 | SLAM | the videos in a row | 11 % | 0.174 m | 0 of the 6 it follows |
| DPV-SLAM, three runs | SLAM | one video | 100 % | 0.69 to 1.18 m | 17 to 20 of 37 |
| VGGT | offline | one stretch | 100 % | 1.41 m | 21 of 37 |

SLAM either drifts or gets lost. COLMAP is very exact, but when it fails, it fails badly. LoopMap is the only method that never fails here. That is why it makes the player maps.

## How sure are we?

- **The joining is stable.** All 40 repeats of each map are good. The worst is 0.37 m off in round 8, 1.50 m in round 4 and 0.63 m for both. (The repeats are measured before the last refinement.)
- **LoopMap, the matches and the last refinement ran once.** We do not know how much they change from run to run.
- **One match, one city, two rounds.** We also built the method on these two rounds. We do not know how good it is elsewhere.
- **LoopMap may know the city.** [Its paper](https://arxiv.org/abs/2612.10865) does not name the training data.
- **An independent check** gives the same numbers: [`final_checks.py`](Reproduce.md#the-final-maps) shares no code with the programs that made the maps.

## Time and computer

On a rented computer with an NVIDIA RTX A6000 (48 GB), 8 processor cores and 50 GB of memory, the maps of both rounds were ready after 77 minutes. Everything, with all comparisons and repeats, took 6 hours and 51 minutes. The two maps need a GPU with 24 GB. [How to make them again](Reproduce.md#make-the-final-maps-again)

**Next: [Run by run](Runs.md)**
