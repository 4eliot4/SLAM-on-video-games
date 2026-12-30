[Front page](../README.md) · [Wiki](Home.md) · [Problem](Problem.md) · [Data](Data.md) · [Method](Method.md) · [Results](Results.md) · [Runs](Runs.md) · **Lessons** · [Check](Reproduce.md) · [Glossary](Glossary.md) · [Files](Files.md)

# What we learned

- **A player's map breaks where there is nothing to see, and it folds where two places look alike.** One map from the whole video at once stops most of this. The rest gives itself away, because the player would have to jump.
- **Many matches do not prove that a join is right.** We trust a join if several moments agree on it, if nobody has to jump, and if it fits together with all other joins.
- **The largest step forward was one long map per player.** Nine joins can go wrong far less often than thirty or fifty.

**On this page:** [Question 1](#question-1-why-does-a-players-map-break-or-fold-and-how-can-we-stop-it) · [Question 2](#question-2-when-can-we-trust-a-join-between-two-players) · [What helped, in numbers](#what-helped-in-numbers) · [What did not help](#what-did-not-help) · [Small things that cost us a lot](#small-things-that-cost-us-a-lot) · [What we cannot say](#what-we-cannot-say) · [What could come next](#what-could-come-next)

## Question 1: why does a player's map break or fold, and how can we stop it?

<img src="../assets/wiki/fold.jpg" width="90%" alt="Two walls with the same bricks and 172 matches, and three versions of the player's map: folded, not folded, and cut">

*ESCO in round 4, mapped with COLMAP. (a) Two different walls with the same bricks give 172 wrong matches. (b) They pull a part of the path 22 m away: the map is folded. (c) Without matches between moments far apart in time, the fold is gone, but four pictures are wrong. (d) After the cut, no piece is more than 0.06 m off.*

**Why it breaks.** Two pictures in a row share too few spots. We watched eleven breaks of COLMAP's maps in the videos of round 4. Eight of them are close to a wall, in a corner or in a doorway. The other three are in smoke, in a very fast turn, and behind an object that blocks the view ([list](../experiments/cut_and_rejoin/watch_sheet.csv)).

**Why it folds.** Two different places look alike, and the computer takes them for one. Then it pulls them together, and everything between them bends. We found such folds in 9 of the 11 wrong maps with ALIKED features and in 2 of the 3 wrong maps with SIFT ([analysis of 17 December](../experiments/cs2_slam/docs/results_night3.md#a-closer-look-17-december-folded-pieces-the-same-frames-the-frames-left-out)).

**What we tried against it:**

| Idea | What it brings | What it costs |
|---|---|---|
| Compare only pictures that are close in time (20 December) | The folds are gone. ESCO's map goes from 7.10 m to 0.05 m. | The pieces are shorter, so more joins are needed. |
| Look at the whole video at once, with LoopMap (29 December) | One piece per video. 19 of the 20 maps are less than 1 m off, the worst is 1.19 m off. | A GPU with 24 GB, and a licence for research only |
| Cut where the player would have to jump (20 and 29 December) | It finds the last mistakes without the truth: exactly the three LoopMap maps with a mistake of several metres. | 21 of the 5,508 pictures are left out. |

> **Our answer:** Make one long map from the whole video. Then check it with the one thing that we know about every player: nobody can jump.

## Question 2: when can we trust a join between two players?

<img src="../assets/wiki/no_jump.png" width="90%" alt="Two maps of round 8 from above, without and with the no-jump check">

*Round 8 on 25 December. Left, without the check: two walks are squeezed into one spot, 8.2 m off. Right, with the check: 1.4 m off.*

1. **Both maps have to be right.** On 20 December, only 6 of 257 joins between two good pieces were wrong. With a bad piece, it was 88 of 157. No rule for joining can repair a piece that is wrong in itself.
2. **Many links prove little.** The two worst joins had 111 and 36 links, and both turned a player by 180°. All these links had passed every check of the single pictures. But they connect two places that look alike.
3. **Moments count more than links.** Two players who stand still and look at the same house give many links that all say the same. So we ask for 20 links from at least 4 moments, or for a second pair of pieces that says the same.
4. **A wrong join gives itself away.** With the rule that nobody may jump, the good repeats went from 2 to 28 of 40 in round 8, and from 10 to 36 of 40 in round 4.
5. **All joins have to fit together.** After the joining, all joins are adjusted at the same time, and a join that does not fit to the others is taken out.
6. **The fewer joins, the better.** Say that 6 of 257 joins are wrong, as in point 1. Then all 9 joins of a map are right in about 8 of 10 cases. With 48 joins, it is only 3 of 10.

> **Our answer:** We trust a join if at least 20 links from 4 moments agree on it, or if a second pair of pieces confirms it. It must not make anybody jump. And at the end, it has to fit with all the others.

## What helped, in numbers

| Step | What changed | Seen on |
|---|---|---|
| No signs on the screen, or a mask over them | In steady motion, DPVO and DPV-SLAM go from 2–16 % to 0.06–0.17 % of the path. ORB-SLAM3 goes from about 7 % to 0.1 %. | 24 November, 5 December |
| No join may make a player jump | Good repeats of round 8: from 2 to 28 of 40 | 25 December |
| **One long map per player** (LoopMap instead of COLMAP) | 20 pieces instead of 67 or 99. For one round, 9 joins instead of 26 to 48. | 29 December |
| **All joins adjusted together** | Round 8: from 0.75 to 0.26 m. Round 4: from 1.08 to 0.46 m. | 29 December |
| The last refinement, with every camera held loosely | Round 8: from 0.26 to 0.16 m. Round 4: from 0.46 to 0.25 m. | 29 December |
| The vote | With COLMAP's short pieces, the good repeats for both rounds go from 32 % to 70 %. With LoopMap's maps it changes nothing. | 29 December |

## What did not help

| We tried | What came out | Why |
|---|---|---|
| **All ten players in one COLMAP reconstruction** | Round 8: 0.34 m, but 28 % of the pictures are missing. Round 4: 17.98 m. In the global mode, 20.26 and 32.70 m. | Look-alike places are glued together, and nothing takes them apart again. |
| **Newer features** (ALIKED with LightGlue) | 11 of 20 player maps are more than 3 m off, and the joined maps 14 to 30 m. | They match too much: 16 to 32 % of the pairs of pictures that were taken more than 25 m apart. With SIFT it is about 1 %. |
| **Only pictures that are close in time** | No folds, but wrong joins: 22.53 and 19.04 m | More and shorter pieces need more joins. |
| **Only cutting,** without refusing joins | None of 40 repeats of round 8 is good. | Cutting makes more pieces, and nothing stops a wrong join. |
| **A smooth walk as a proof for a join** | Round 8: 18 % good repeats instead of 70 %. Round 4: 45 % instead of 90 %. | A wrong join can look smooth too. So a jump is a proof against a join, but a smooth walk is no proof for it. |
| **LoopMap on stretches of 20 s** instead of whole videos | 1.50 and 0.93 m, whole videos 0.26 and 0.46 m (all before the last refinement) | More joins again |
| **LoopMap on all ten players at once** | As exact as our map for most pictures, but 29 pictures of round 4 are more than 2 m off, one of them 76 m | Nothing checks the single pictures. |
| **A mask over the other players** for SLAM | No clear change on three clips | They are in view in only 14 to 46 % of the pictures, and they are small. |
| **30 instead of 15 pictures per second** for SLAM | Better in the firefight, worse on the whole clip. DPV-SLAM: 9.35 % instead of 3.70 to 5.47 % (one run) | It breaks near the start, in fast turns next to walls. |

## Small things that cost us a lot

- **Time.** A picture of a recording shows the game 2/60 s before its time stamp. Without this correction, our most exact results of November looked a third worse. And ffmpeg's `fps` filter labels the pictures late. That alone added 0.42 m to our maps ([time rules](../experiments/cs2_slam/docs/dataset_multi_pov.md#timing)).
- **Whose eyes are these?** After a player's death, the recording shows someone else's view. One single row of the wrong player made a true path 31.6 % too long.
- **"Tracking OK" says little.** On PUBG, more than half of what ORB-SLAM3 followed was the minimap.
- **One good map can be luck.** On 20 December, the map of both rounds was 1.86 m off, our best until then. On 25 December we joined such maps 40 times, each time without a random tenth of the possible joins, and not one result was good.
- **One number is not enough.** On 20 December, the maps of the two rounds were about 21 m off as a whole. On stretches of 20 seconds, they were only 0.08 m off in the middle. The parts were right, and one join was wrong. So we always look at both, and at how many pictures are missing.

## What we cannot say

- **How good it is elsewhere.** We have one match, one city and two rounds, and we built the method on them.
- **How much LoopMap changes from run to run.** LoopMap, the matches and the last refinement ran once. Only the joining was repeated.
- **Whether LoopMap has seen this city before.** Its paper does not name the training data.
- **Whether our method works with signs on the screen.** All recordings of December are clean. We tested masks only with SLAM systems, not with LoopMap and our joining.

## What could come next

1. **Another match in another city, with the same settings.** This is the most important test.
2. **Run everything several times,** LoopMap and the last refinement too.
3. **A network that tells look-alike places apart,** such as [Doppelgangers](https://arxiv.org/abs/2309.02420) (Cai et al., 2023) or [Doppelgangers++](https://arxiv.org/abs/2412.05826) (Xiangli et al., 2024). It could throw out wrong links before the joining.
4. **Normal game videos,** with a mask over the signs.
5. **Real videos.** Our method never uses that the ten videos run at the same time, so they would not have to. But every phone has its own lens, and the limit for a jump would have to be set again.

**Next: [Check and make again](Reproduce.md)**
