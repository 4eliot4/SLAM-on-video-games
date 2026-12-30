[Front page](../README.md) · [Wiki](Home.md) · [Problem](Problem.md) · [Data](Data.md) · [Method](Method.md) · [Results](Results.md) · [Runs](Runs.md) · [Lessons](Lessons.md) · [Check](Reproduce.md) · **Glossary** · [Files](Files.md)

# Glossary

All special words of this project, from A to W. The grey words in the pictures of [the method](Method.md) are here too.

**The six words you meet most often:** [piece](#piece) · [link](#link) · [moment](#moment) · [join](#join) · [Sim(3)](#sim3) · [ATE](#ate)

### Alignment

Before the score, the whole finished map is stretched, turned and moved once, so that it lies on the true paths as well as possible. This is allowed, because videos alone cannot tell the size, the direction and the starting point of a map. All ten players move together. So a player in the wrong place stays in the wrong place.

### ALIKED

A small neural network that finds [features](#feature). Its partner LightGlue matches them. Together they find more matches than SIFT, but also many more between places that only look alike. The final method does not use them.

### ATE

Absolute trajectory error: how far the map is from the truth, in one number. After the [alignment](#alignment), we take the distance between our position and the true position for every picture. We square all distances, take the average, and then the root. So large errors count more than in a normal average. To compare long and short videos, we also give it in per cent of the path.

### Bundle adjustment

All cameras and all 3D points move a little, at the same time, until every point lands as close as possible to the pixels where it was seen. It makes a good map better, but it cannot repair a wrong join.

### Camera pose

Where the camera is (three numbers) and how it is turned (three numbers). We want one for every picture.

### Clean

In file names, `clean` means a recording without signs on the screen, weapon and hands. In the tables of 15 to 20 December, a clean *picture* is one without smoke, flash, fire or a hit.

### COLMAP

The standard program for [structure from motion](#structure-from-motion). It starts with two pictures and adds one after the other. Very exact, but when nothing fits any more, it starts a new piece. We use it for our matches and for the [bundle adjustment](#bundle-adjustment).

### Cut

To split a map where its player would have to [jump](#no-jump-check). Both sides are usually right in themselves.

### Depth

How far away the thing in a pixel is. LoopMap calculates it for every pixel. With it, we fill the 3D map.

### Descriptor

The fingerprint of a [feature](#feature): a list of numbers that says what the small window around it looks like. Windows that look the same have nearly the same numbers.

### DINOv2

A neural network that turns a whole picture into one fingerprint. We use it for the [picture search](#picture-search).

### DPV-SLAM

The [SLAM](#slam) system that we mainly compare with. It follows small patches of the picture with a neural network.

### Drift

Small errors that add up along a path. After 100 m, a SLAM system can be 1 m off, and later much more. [Picture](Problem.md#small-errors-add-up)

### Epipolar line

A spot that camera A sees lies somewhere on a line of sight. Seen from camera B, this line of sight is a line in picture B. The same spot has to lie on this line. If it does not, the match is wrong. [Picture](Method.md#the-check-with-the-line-step-5)

### Far matches

Matches between two pictures of the same player that are more than 5 seconds apart. They help when the player comes back to a place. They [fold](#fold) the map when two places only look alike.

### Feature

A small spot that is easy to find again, such as the corner of a window. Also called keypoint.

### Focal length

How strongly a camera zooms, in pixels. Ours is 360 pixels, for pictures of 960 × 540 pixels.

### Fold

Two different places lie on the same spot of the map, as when you fold a sheet of paper. It happens when two places look alike. [Picture](Method.md#what-a-fold-is-and-what-cutting-does-step-8)

### Frame

One picture of a video. We use 4 per second.

### Good

A joined map counts as good if it is less than 3 m off.

### Ground truth

The true positions of the players, from the [replay](#replay). We use them only for the score.

### Group

Pieces that are already joined. A group grows with every join.

### HUD

"Head-up display": everything that the game draws on top of the picture, such as the minimap, the score and the ammunition. We also say "the signs on the screen". [Picture](Problem.md#the-signs-on-the-screen)

### Inlier and outlier

An inlier is a match that fits the camera movement. An outlier is a match that does not.

### Join

To lay one piece on another, with one [Sim(3)](#sim3). A join is wrong if it turns a piece by more than 10° or shifts it by more than half of its size.

### Link

A pair of pictures, one from each of two pieces, with at least 30 checked matches. A link says: these two pictures show the same place.

### Loop closure

To notice "I have been here before", and to correct the path with it.

### LoopMap

[A neural network of December 2026](https://arxiv.org/abs/2612.10865) that looks at all pictures of a video at once. It gives the [camera pose](#camera-pose) and the [depth](#depth) of each picture. We use it for the first map of every player.

### Matching

To find spots in two pictures that have nearly the same [descriptor](#descriptor).

### Median

The value in the middle when all values are sorted. In these pages we often say "in the middle".

### Merge

All joins together: from many pieces to one map.

### Moment

Two seconds of one video together with two seconds of another. Many links from one moment say the same thing again and again. Links from different moments are real proof. [Picture](Method.md#what-a-moment-is-steps-9-and-11)

### Neighbours

Pictures of the same player that follow each other: the next five, and the one two seconds later.

### No-jump check

Nobody can jump from one place to another. If a join makes a player move more than twice as fast as their usual top speed, it is refused, no matter how many links it has. We measure this twice: at the gap between the two pieces, and half a second inside both of them. [Picture](Method.md#would-a-player-have-to-jump-step-12)

### Offline and online

Online means while the video is running. Offline means afterwards, with all pictures. Our final method works offline.

### ORB-SLAM3

A classical [SLAM](#slam) system without neural networks. It is very exact until it gets lost.

### Picture search

To find pictures that could show the same place, before comparing them in detail. This saves most of the work: we compare 116,503 pairs instead of 15 million.

### Piece

An unbroken part of the map of one player, with at least 10 pictures. With LoopMap, the map of a player is one piece. With COLMAP it is often several.

### Pinhole model

The simplest camera: every ray of light goes straight through one point. The game draws exactly such pictures, without the distortion of a real lens.

### Placed

A picture is placed if it has a position in the map. We always give the share of the pictures that are placed, because a map that leaves out all hard pictures looks better than it is.

### Player map

The map made from the video of one player alone. Some files say "solo map".

### Pose graph optimization

To adjust all joins at the same time, so that small errors do not add up from join to join. In our method: step 14, the option `--settle`.

### Possible join

At least 3 links from 2 moments agree on the same [Sim(3)](#sim3). That is not enough to trust it.

### RANSAC

Guess a camera movement from a few matches, count how many other matches agree, and do this many times. The guess with the most votes wins, and the matches that do not fit are thrown out. We use the same idea to find the [Sim(3)](#sim3) between two pieces.

### Refinement

The last [bundle adjustment](#bundle-adjustment), with all ten players together. Every camera is held loosely at its place, so that a picture with few matches cannot fly away.

### Relative error

The error on short stretches, for example of 20 seconds, each laid on the truth alone. It shows how exact the parts are, even if a wrong join spoils the whole map.

### Repeats

We join the same player maps 40 times, each time without a random tenth of the [possible joins](#possible-join), and count how many maps are [good](#good). This shows whether one result was luck.

### Replay

The file in which the game saves a match: where every player was, 64 times per second.

### Reprojection error

How many pixels a 3D point lands away from the spot where the picture shows it.

### Rounds 4 and 8

A match has many short rounds. We use the fourth and the eighth. File names say `r03` and `r07` for them, because they count the rounds already played.

### Scale

The size of a map. Videos alone cannot tell whether a street is 5 m or 50 m long. So every player map has its own scale.

### SIFT

The classical way to find [features](#feature) and their [descriptors](#descriptor) (Lowe, 2004). We use it.

### Sim(3)

The seven numbers that lay one map on another: one for the size, three for the turn and three for the shift. Also called similarity transform.

### SLAM

Simultaneous localization and mapping: to find your own position and to build the map at the same time, while the video is running.

### Strong alone

A join on which at least 20 links from at least 4 moments agree. It needs no [witness](#witness).

### Structure from motion

To find all cameras and a 3D map from many pictures, after they were taken. Short: SfM.

### Trajectory

The path of a camera: all its positions, one after the other.

### Triangulation

Two cameras see the same spot. Their lines of sight cross there, so we know where it is in 3D.

### VGGT

A neural network that calculates cameras and depth directly from the pictures. In our [test of 17 December](../experiments/loopmap_vs_colmap/README.md) it was 1.41 m off in the middle, LoopMap 0.07 m.

### Vote

After all joins are adjusted together, a join is taken out if clearly more of the others fit without it.

### Witness

A second pair of pieces from the same two [groups](#group) that says the same as the first: turned by less than 5° against it, and shifted by less than 15 % of the size of the group.

**Next: [Where is what](Files.md)**
