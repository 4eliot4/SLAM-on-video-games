[Front page](../README.md) · [All parts](../experiments/README.md)

# Wiki: ten players, one map

This wiki explains the whole project in simple words: what we wanted, how it works, what came out, and how sure we are. You need no knowledge of computer vision. Every special word is in the [glossary](Glossary.md).

<img src="../assets/wiki/goal.jpg" width="90%" alt="Ten pictures of the same moment, one per player, and a plan of the city with ten numbered dots">

*One moment of round 8. Left and right: what the ten players see. Middle: where they stand. We want to find these dots from the pictures alone, for every moment of the round.*

## The project in short

- **The task.** Take the ten videos of one round of Counter-Strike 2. Find out where every player walked and looked, all in one 3D map.
- **Why it is hard.** The map of a player breaks in smoke or when the view turns too fast. The city uses the same walls many times. And nobody tells us which players are near each other.
- **What we do.** We make one map per player, join the maps only where a join can be trusted, and then adjust everything together.
- **What comes out.** One map with all ten players: 0.16 m off in round 8 and 0.25 m off in round 4. The players walk over an area of about 100 × 90 m. We use the true positions only to measure the error.
- **What we learned.** One long map per player helps more than any rule for joining. Many matches do not prove that a join is right, but a player who would have to jump proves that it is wrong. And one good result can be luck, so we repeat.

## Where to start

| You want to | Read |
|---|---|
| see the maps | the [front page](../README.md) |
| understand the project in ten minutes | [The problem](Problem.md), then [The method](Method.md). The pictures tell most of it. |
| see the numbers | [The results](Results.md) |
| know how we got there, and what failed | [Run by run](Runs.md) |
| check our numbers | [Check and make again](Reproduce.md) |
| look up a word | [Glossary](Glossary.md) |
| find a file | [Where is what](Files.md) |
| have only the facts, or you are an AI agent | [AGENTS.md](../AGENTS.md) |

## All pages

1. **[The problem](Problem.md)**: what we want, why a video game, what makes it hard, and our two questions
2. **[The data](Data.md)**: the match, the ten players, the pictures and the true positions
3. **[The method](Method.md)**: from ten videos to one map in 19 small steps, with pictures and links to the code
4. **[The results](Results.md)**: the final maps, what each step brings, every player, and where it still goes wrong
5. **[Run by run](Runs.md)**: every run in the order in which we made it, with the reason for each result
6. **[What we learned](Lessons.md)**: the answers to our two questions, what did not help, the limits, and what could come next
7. **[Check and make again](Reproduce.md)**: check the numbers in a second, or make the maps again on a GPU
8. **[Glossary](Glossary.md)**: all special words
9. **[Where is what](Files.md)**: the folders, the file names, and what is not in this repository
