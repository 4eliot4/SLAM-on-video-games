[Front page](../README.md) · [Wiki](Home.md) · [Problem](Problem.md) · **Data** · [Method](Method.md) · [Results](Results.md) · [Runs](Runs.md) · [Lessons](Lessons.md) · [Check](Reproduce.md) · [Glossary](Glossary.md) · [Files](Files.md)

# The data

We made our own data: the same two rounds of one Counter-Strike 2 match, seen through the eyes of all ten players, with the true position for every picture.

## In numbers

| | Round 4 | Round 8 | Together |
|---|---:|---:|---:|
| Players | 10 | 10 | 20 videos |
| Pictures (4 per second) | 2,607 | 2,901 | 5,508 |
| Playing time in these pictures | 10.9 min | 12.1 min | 23 min |
| Way that all players walk | 2.1 km | 2.5 km | 4.6 km |
| Pairs of pictures that we compare | | | 116,503 |

The city is de_mirage. The players use an area of about 100 × 90 m.

## The ten players

The numbers are the same in all our pictures: 1 to 5 are the attackers, 6 to 10 the defenders. In the 3D maps, every player also has their own colour. Short videos end early because the player dies.

| Number | Player | Team | Round 4 | Round 8 | Name in the files |
|:---:|---|---|---:|---:|---|
| 1 | DEVIL 110 | attackers | 92 s, 299 m | 108 s, 365 m | `T_devil110` |
| 2 | berty | attackers | 74 s, 221 m | 108 s, 371 m | `T_berty` |
| 3 | f0rz1k | attackers | 11 s, 62 m | 55 s, 143 m | `T_f0rz1k` |
| 4 | logga- | attackers | 92 s, 390 m | 108 s, 395 m | `T_logga` |
| 5 | Уругвай | attackers | 92 s, 257 m | 108 s, 369 m | `T_urugvay` |
| 6 | ALL GANJA MAN | defenders | 27 s, 125 m | 46 s, 87 m | `CT_allganja` |
| 7 | ESCO | defenders | 75 s, 209 m | 46 s, 149 m | `CT_esco` |
| 8 | Uvuvwevwe | defenders | 62 s, 212 m | 108 s, 351 m | `CT_uvuvwevwe` |
| 9 | {ESC}? | defenders | 37 s, 130 m | 52 s, 190 m | `CT_escq` |
| 10 | Vovchik | defenders | 91 s, 222 m | 36 s, 73 m | `CT_vovchik` |

**File names say `r03` for round 4 and `r07` for round 8.** They count the rounds already played, so they are one lower. `r07_T_berty` is berty in round 8.

## From the game to a picture

1. **The replay.** The game saves every match as a replay file. We play it back once for each player with CS Demo Manager and HLAE, and record it at 1920 × 1080 with 60 pictures per second. The signs on the screen, the weapon and the hands are switched off.
2. **Only the player's own view.** A video starts when the players may move, and it ends 0.1 s before the player's death. After a death the recording shows someone else's view, so we never use that part.
3. **Four pictures per second,** made smaller to 960 × 540.
4. **No scopes.** Pictures seen through the scope of a rifle are left out, because the scope zooms and hides most of the view.

The replay tells us when a video starts and ends and when a player looks through a scope. Before the score, this is all that we take from it.

## The camera

The game draws a perfect [pinhole camera](Glossary.md#pinhole-model) without distortion, 106.26° wide. For our pictures the [focal length](Glossary.md#focal-length) is 360 pixels, and the centre is at (480, 270). It is the same for all players.

## The true positions

The replay stores where the eyes of every player are, 64 times per second. This is our [ground truth](Glossary.md#ground-truth). It is in this repository, for all 20 videos: [`ground_truth.tar.gz`](../experiments/cs2_slam/final_run/ground_truth.tar.gz) (2.5 MB).

- **One unit of the game is 0.0254 m,** about an inch.
- **The time rule.** Picture number i of a recording, counted from 0, has the time (i + 4)/60 s. It shows the game 2/60 s earlier. The files of the true positions already include this shift. Without it, all precise results would look worse than they are.
- **We score positions only.** The viewing directions of the replay are not reliable in very fast turns.

## The older clips of November

For the first tests we recorded seven clips of round 4, with and without the signs on the screen. They are called A, B, B2, C, C2, D and D2. The table is in [dataset.md](../experiments/cs2_slam/docs/dataset.md). The very first test used a clip of another game, [PUBG](../experiments/pubg_orb_slam3/README.md), without true positions.

## Where the data is

| | Where |
|---|---|
| True positions, camera positions of all final maps, all scores | in this repository, see [Where is what](Files.md) |
| The 5,508 pictures (371 MB), the recordings and the replay | on the team's shared drive, because they are large |
| How to cut and use the recordings, with all times and rules | [guide to the 20 recordings](../experiments/cs2_slam/docs/dataset_multi_pov.md) |
| How to record your own | [run book, part A](../experiments/cs2_slam/docs/runbook.md) |

**Next: [The method](Method.md)**
