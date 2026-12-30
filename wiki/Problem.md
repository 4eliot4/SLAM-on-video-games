[Front page](../README.md) · [Wiki](Home.md) · **Problem** · [Data](Data.md) · [Method](Method.md) · [Results](Results.md) · [Runs](Runs.md) · [Lessons](Lessons.md) · [Check](Reproduce.md) · [Glossary](Glossary.md) · [Files](Files.md)

# The problem

Imagine ten friends who walk through the same town and film with their phones, without GPS. Can you draw all ten walks into one map, just from the ten films? We do this with ten players of a video game.

## What we want

<img src="../assets/wiki/goal.jpg" width="90%" alt="Ten pictures of the same moment, one per player, and a plan of the city with ten numbered dots">

*One moment of round 8, 37.75 seconds after the start of the recording. Left and right: what the ten players see. Middle: where they stand, in grey where they walk during the round.*

- **We have** the videos of all ten players of one round. We also know how wide the camera of the game sees. It is the same for everyone.
- **We want** two things for every picture: where the player stood, and where they looked (the [camera pose](Glossary.md#camera-pose)). And we want a 3D map of the city around them. All ten players have to be in the same map.
- **We do not use** the true positions, the plan of the city, the places where the players start, or any hint about who is near whom.

## Why a video game?

- **We know the truth.** The game saves a replay with the exact position of every player, 64 times per second. So we can measure how wrong we are, for every single picture. For ten real phone videos nobody has this.
- **Ten cameras at the same time.** Ten people move through the same city, and nobody planned their ways.
- **It is a hard test.** Players turn very fast. They throw smoke and flash grenades. The city uses the same crates, doors and bricks many times.

## What makes it hard

### The signs on the screen

<img src="../assets/wiki/hud_and_clean.jpg" width="90%" alt="Left: a picture with minimap, score, weapon and hands. Right: the same moment, only the scene.">

*Left: what the player sees. Right: the same moment, recorded without the signs, the weapon and the hands.*

The game draws a minimap, the score, the ammunition and the weapon over the picture ([HUD](Glossary.md#hud)). They stay in the same place while the player walks. In steady motion, this made the SLAM systems DPVO and DPV-SLAM 20 to 50 times worse ([test of 23 November](../experiments/cs2_slam/docs/results_overnight.md#the-hud-test)). So all recordings of December are clean.

A mask helps too. The computer then ignores the parts of the picture where the signs are. In steady motion, DPVO, DPV-SLAM ([24 November](../experiments/cs2_slam/docs/results_night2.md)) and ORB-SLAM3 ([5 December](../experiments/cs2_slam/docs/results_hud_orbslam3.md)) are then as exact as on a clean recording.

<img src="../assets/wiki/mask.jpg" width="90%" alt="Left: a picture with a red mask over minimap, score and weapon. Right: with the mask, the errors of DPVO and DPV-SLAM fall from 2 to 16 percent to about 0.1 percent, the same as for clean recordings.">

*Left: the mask. Right: the error in three videos. Orange: with the signs. Blue: with the mask. Diamonds: recorded without the signs.*

### Small errors add up

<img src="../assets/wiki/drift.png" width="90%" alt="Left: the path that DPV-SLAM calculates leaves the true path more and more. Right: the error grows to 73 m.">

*The SLAM system DPV-SLAM follows berty in round 8. We laid its path (blue) on the true path (grey) at the start only. After 100 m it is 1 m off, at the end 73 m.*

A SLAM system calculates each position from the one before. Every step has a tiny error, and the errors add up. This is called [drift](Glossary.md#drift).

### Places that look alike

<img src="../assets/wiki/lookalike.jpg" width="90%" alt="Two pairs of pictures with many matches between brick walls. Small maps show that the cameras are 18 m and 48 m apart.">

*The green lines connect spots that look the same and pass every geometric check. But they are different walls. The small maps show where the players really stand and look.*

To connect two players, the computer looks for a place that both have seen. But the city repeats itself. If the computer believes such a pair, it glues two different places together, and everything that hangs on them lands in the wrong spot. This is our biggest enemy.

### Moments with nothing to see

In smoke, after a flash or right in front of a wall, there is nothing that the computer could recognise. Then the map of the player breaks into [pieces](Glossary.md#piece), or a few pictures land somewhere else. These are also the only moments where our final maps have gaps ([see the pictures](Results.md#where-it-still-goes-wrong)).

### Every map has its own size and direction

From one video alone, nobody can tell whether a street is 5 m or 50 m long. So the map of every player has its own [scale](Glossary.md#scale), its own direction and its own starting point. To lay one map on another, we have to find [seven numbers](Glossary.md#sim3) for every join. If they are wrong once, a whole player is in the wrong place.

## Our two questions

The task has two halves: make a map for each player, then join the ten maps. Each half has its own question.

1. **Why does the map of a player break or fold, and how can we stop it?** "Fold" means that two different places lie on the same spot of the map, like a sheet of paper that is folded over.
2. **When can we trust a join between two players?** What proof do we need before we glue two maps together?

The answers are on the page [What we learned](Lessons.md).

## SLAM, or everything at once?

- **SLAM** works while the video is running. It follows the camera and builds the map at the same time. A robot needs this.
- **Offline methods** wait until the video is over and use all pictures at once. This is called structure from motion.

We tried both. On stretches of 20 seconds, DPV-SLAM is about 1 m off, and the good offline methods are less than 0.1 m off ([table](Results.md#slam-against-offline-methods)). Nobody needs our map during the game, so the final method works offline.

**Next: [The data](Data.md)**
