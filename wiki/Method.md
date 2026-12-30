[Front page](../README.md) · [Wiki](Home.md) · [Problem](Problem.md) · [Data](Data.md) · **Method** · [Results](Results.md) · [Runs](Runs.md) · [Lessons](Lessons.md) · [Check](Reproduce.md) · [Glossary](Glossary.md) · [Files](Files.md)

# The method: from ten videos to one map

<img src="../assets/method/overview.png" width="85%" alt="The whole way in six pictures: ten videos, checked matches, ten maps, one map, the 3D map, the score">

The way has 19 small steps in five parts. In the pictures below,

- the numbers go from top to bottom,
- the words next to an arrow say what one step hands to the next,
- **blue boxes are our own part**, white boxes are done with tools that already exist,
- the grey words are explained in the [glossary](Glossary.md).

All settings were fixed before the final run. The true positions are used only in steps 18 and 19, for the score.

**On this page:** [Part 1](#part-1-from-the-game-to-checked-matches) · [Part 2](#part-2-one-map-for-every-player) · [Part 3](#part-3-from-ten-maps-to-one) · [Part 4](#part-4-make-the-map-exact) · [Part 5](#part-5-show-the-map-and-score-it) · [All settings](#all-settings) · [Where each step is in the code](#where-each-step-is-in-the-code)

## Part 1: from the game to checked matches

<img src="../assets/method/1_videos_to_matches.png" width="85%" alt="Steps 1 to 5: record the videos, take pictures, choose pairs, find the same spots, throw out wrong matches">

### Which pictures are compared (step 3)

The network DINOv2 turns every picture into one fingerprint. Pictures of similar places get similar fingerprints. Each picture is then compared in detail with

- its neighbours in time: the next 5 pictures, and the one 2 seconds later,
- the 10 most similar pictures of the other players in the same round,
- the 5 most similar pictures of the other round,
- the 3 most similar pictures of the same player that are more than 5 seconds away ("far matches").

This makes 116,503 pairs from 5,508 pictures, instead of 15 million.

### The check with the line (step 5)

<img src="../assets/wiki/matches.jpg" width="90%" alt="Two pictures of the same place with green and red lines between them">

*logga- and Уругвай see the same place at different times. Green: matches that fit one camera movement. Red: matches that do not.*

<img src="../assets/wiki/line_check.jpg" width="75%" alt="A line across a picture. One window lies on it, another window that looks similar is 46 pixels away.">

*A window that logga- sees must lie somewhere on logga-'s line of sight. In the picture of Уругвай, this line of sight is the orange line. The green window lies on it, so it can be the right partner. The red one is 46 pixels away, so it cannot.*

This line is called the [epipolar line](Glossary.md#epipolar-line). [RANSAC](Glossary.md#ransac) looks for the camera movement for which most matches lie on their lines, and throws out the rest.

**What this check cannot see:** two different walls with the same bricks also fit one camera movement. Every single picture pair looks right then. So we need better checks later, in steps 11, 12 and 15.

## Part 2: one map for every player

<img src="../assets/method/2_player_maps.png" width="85%" alt="Steps 6 to 8: a first map from the whole video, make it fit our matches, cut where the player would jump">

### Why LoopMap (step 6)

COLMAP adds one picture after the other. When nothing fits any more, it starts a new piece. LoopMap is a neural network that looks at all pictures of a video together, so it does not lose the thread in a short bad moment.

| Player maps of all 20 videos | Pieces | Pictures in the largest piece |
|---|---:|---:|
| **LoopMap on the whole video** | **20, one per video** | **100 %** |
| COLMAP, all matches | 67 | 61 % |
| COLMAP, only pictures close in time | 99 | 46 % |

Fewer pieces need fewer joins, and every join is a chance for a mistake.

### What a fold is, and what cutting does (step 8)

<img src="../assets/wiki/fold.jpg" width="95%" alt="Two walls with the same bricks and 172 matches, and three versions of the player's map">

*ESCO in round 4, mapped with COLMAP. (a) At 28 s and at 67 s ESCO sees two different walls with the same bricks: 172 matches, all wrong. (b) COLMAP believes them and moves a part of the path 22 m away. (c) With pictures close in time only, this fold is gone, but four single pictures are wrong. (d) After the cut, no piece is more than 0.06 m off.*

**The rule for a cut.** Nine of ten steps of a player are slower than a certain speed. If a step in the map is more than twice as fast as this speed, the map is wrong there, and we cut it. The rule needs no true position and no scale, because both speeds come from the same map.

In the final run it cut exactly three of the 20 maps: DEVIL 110 in round 8, logga- and Уругвай in round 4. These are the three maps with a mistake of several metres, all in smoke or after a flash.

## Part 3: from ten maps to one

<img src="../assets/method/3_joining.png" width="85%" alt="Steps 9 to 13: collect links, calculate the join, do we trust it, would a player jump, make the best join and look again">

### What a moment is (steps 9 and 11)

<img src="../assets/wiki/moment.jpg" width="75%" alt="Top: 64 links from one moment. Bottom: links from four different moments.">

A [link](Glossary.md#link) is a pair of pictures, one from each map, with at least 30 checked matches. A [moment](Glossary.md#moment) is two seconds of one video together with two seconds of another. When two players stand still and look at the same house, they get many links, but all of them say the same thing. So we count moments too.

### Do we trust a join? (step 11)

A join is possible if at least 3 links from 2 moments agree on the same seven numbers. We trust it if one of these is true:

- **It is strong alone.** At least 20 links from at least 4 different moments agree.
- **It has a witness.** A second pair of pieces, from the same two groups, says the same: turned by less than 5° against the first, and shifted by less than 15 % of the size of the group.

### Would a player have to jump? (step 12)

<img src="../assets/wiki/no_jump.png" width="90%" alt="Two maps of round 8 from above, without and with the no-jump check">

*Round 8 on 25 December, joined from COLMAP's pieces. Left, without the check: two walks of 76 m and 25 m are squeezed into one spot, and the map is 8.2 m off. Right, with the check: the wrong joins are refused, 1.4 m off.*

Many links are not enough. On 20 December, a join with 111 links from 29 moments turned a player by 180° between two places that look alike. But a wrong join gives itself away: somewhere, a player would have to jump.

A join can put two pieces of the same player into one map. If there are at most 5 seconds between them, we calculate how fast the player would have to go from one to the other, at the gap itself and half a second inside both pieces. If both are more than twice the player's usual top speed, the join is refused, no matter how many links it has. Here, too, we use no true position.

The idea and its numbers come from our experiment with [cutting and joining again](../experiments/cut_and_rejoin/README.md).

### The best join first (step 13)

We make the trusted join with the most links. Now two pieces are one group, which touches more pieces than before. So we look again, until nothing is left that we trust. With LoopMap's maps, 9 joins are enough for ten players, or 10 and 11 after the cuts.

## Part 4: make the map exact

<img src="../assets/method/4_making_it_exact.png" width="85%" alt="Steps 14 to 16: adjust all joins together, let the joins vote, refine everything once more">

- **Step 14 brings the most.** Until here every join was made alone and never corrected. Now each player map is divided into parts of at most 20 seconds. Every part can move, turn and change its size a little, and all links pull at the same time, until everything fits as well as possible. Round 8 goes from 0.75 m to 0.26 m, round 4 from 1.08 m to 0.46 m. This is called [pose graph optimization](Glossary.md#pose-graph-optimization); [VGGT-Long](https://arxiv.org/abs/2507.16443) does the same for long videos.
- **Step 15 is a safety net.** If clearly more of the others fit without a certain join, this join was wrong, and we take it out. In the final run it took out none. It matters when a map is made of many short pieces: with COLMAP's pieces, it raised the good repeats for both rounds from 32 % to 70 %. The idea is close to [PCM](https://par.nsf.gov/biblio/10354834), which is used for teams of robots.
- **Step 16 polishes.** All cameras of all ten players and all 3D points move together. Every camera is held loosely at its place, so that a picture with few matches cannot fly away. The maps become 1.4 to 1.9 times more exact.

## Part 5: show the map and score it

<img src="../assets/method/5_map_and_score.png" width="85%" alt="Steps 17 to 19: fill the map with colour, compare with the true paths, do it 40 times">

- **Step 17** puts the depth of every picture into the finished map. Left out are the sky, points that fewer than three pictures have seen, and everything that other pictures look through, such as people walking by and smoke.
- **Step 18** lays the whole map on the true paths, once, for all ten players together. So a player in the wrong place cannot hide. What is left is the error of each picture. The [ATE](Glossary.md#ate) is the average over all pictures, where large errors count more.
- **Step 19** asks whether the result was luck. We join the maps 40 more times, each time without a random tenth of the possible joins, and count how many maps are less than 3 m off.

## All settings

| What | Value | Option of `mpov.py` |
|---|---|---|
| Pictures per second, size | 4, 960 × 540 | `frames --fps 4` |
| Spots per picture (SIFT) | at most 4,096 | `sift --max_features` |
| A link | at least 30 checked matches | `merge --min_inliers` |
| Smallest piece | 10 pictures | `merge --min_piece` |
| Search for the seven numbers | 2,000 tries, a point may be 10 pixels off | `merge --iters --px` |
| Possible join | 3 links from 2 moments | `merge --min_links --min_moments` |
| Strong alone | 20 links from 4 moments | `merge --strong_links --strong_moments` |
| Witness | within 5° and 15 % of the group's size | `merge --agree_deg --agree_frac` |
| Cut and no-jump check | 2 × the speed that 90 % of the steps stay below; gap of at most 5 s; also 2 pictures (0.5 s) inside | `merge --speed_limit --gap --inside` |
| Parts for step 14 | at most 80 pictures (20 s), 16 of them shared with the next part | `merge --part --part_overlap` |
| Vote: a join "fits" | its error in the middle is under 15 pixels | `FIT_PX` |
| Last refinement: how loosely a camera is held | 0.1 × the usual distance to the points | `refine --prior` |
| Repeats | 40, each without a random 10 % of the possible joins | `merge --repeats --drop` |

The final merge is `mpov.py merge` with `--cut --no_jump --settle --vote`. Then comes `mpov.py refine --prior 0.1`.

## Where each step is in the code

Everything is in [`experiments/cs2_slam/scripts/`](../experiments/cs2_slam/scripts), and [`final_run/run.py`](../experiments/cs2_slam/final_run/run.py) starts the steps in the right order.

| Step | Command | Function |
|---|---|---|
| 1 Record | by hand, [run book, part A](../experiments/cs2_slam/docs/runbook.md) | |
| 2 Take pictures | `mpov.py frames` | [`cmd_frames`](../experiments/cs2_slam/scripts/mpov.py#L149) |
| 3 Choose pairs | `mpov.py retrieval`, `pairs` | [`cmd_retrieval`](../experiments/cs2_slam/scripts/mpov.py#L403), [`cmd_pairs`](../experiments/cs2_slam/scripts/mpov.py#L435) |
| 4, 5 Match and check | `mpov.py sift` | [`cmd_sift`](../experiments/cs2_slam/scripts/mpov.py#L484), with COLMAP |
| 6 First map | `loopmap_windows.py run` | [`cmd_run`](../experiments/cs2_slam/scripts/loopmap_windows.py#L82), with LoopMap |
| 7 Make it fit the matches | `mpov.py posed` | [`cmd_posed`](../experiments/cs2_slam/scripts/mpov.py#L1988), [`map_from_poses`](../experiments/cs2_slam/scripts/mpov.py#L1873) |
| 8 Cut | `mpov.py merge --cut` | [`cut_pieces`](../experiments/cs2_slam/scripts/mpov.py#L967) |
| 9 Links | `mpov.py merge` | [`merge_links`](../experiments/cs2_slam/scripts/mpov.py#L1038) |
| 10 The seven numbers | | [`merge_fit`](../experiments/cs2_slam/scripts/mpov.py#L1087), [`umeyama`](../experiments/cs2_slam/scripts/mpov.py#L109) |
| 11, 13 Trust, best join first | | [`merge_greedy`](../experiments/cs2_slam/scripts/mpov.py#L1178) |
| 12 No jump | `merge --no_jump` | [`merge_seam`](../experiments/cs2_slam/scripts/mpov.py#L1160), [`seam_verdict`](../experiments/cs2_slam/scripts/mpov.py#L1173) |
| 14 All joins together | `merge --settle` | [`split_parts`](../experiments/cs2_slam/scripts/mpov.py#L1266), [`settle`](../experiments/cs2_slam/scripts/mpov.py#L1366) |
| 15 Vote | `merge --vote` | [`merge_vote`](../experiments/cs2_slam/scripts/mpov.py#L1491) |
| 16 Refine | `mpov.py refine` | [`cmd_refine`](../experiments/cs2_slam/scripts/mpov.py#L1934) |
| 17 3D map, film, viewer | `final_map.py fuse`, `draw`, `movie`, `viewer` | [`cmd_fuse`](../experiments/cs2_slam/scripts/final_map.py#L201) |
| 18 Score | inside every command, and again in `final_checks.py` | [`evaluate_model`](../experiments/cs2_slam/scripts/mpov.py#L723), [`final_checks.py`](../experiments/cs2_slam/scripts/final_checks.py) |
| 19 Repeats | `merge --repeats 40` | [`cmd_merge`](../experiments/cs2_slam/scripts/mpov.py#L1607) |

**Next: [The results](Results.md)**
