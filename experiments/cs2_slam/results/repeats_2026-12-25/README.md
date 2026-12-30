[Front page](../../../../README.md) · [All parts](../../../README.md) · [This part](../../README.md) · [Wiki](../../../../wiki/Home.md)

# 40 repeats of the merge, 25 December

Each row is one merge of sequential SIFT solo maps, without a random tenth of the possible joins and without refinement. The solo maps were made again on 25 December from the same clips with the fourth run's settings, so they differ a little from the fourth run's own files. `r07` is round 8 and `r03` is round 4.

- `merge_*.csv`: the merge as in the fourth run
- `merge_no_jump_*.csv`: the same with the check that no player may jump

| Column | Meaning |
|---|---|
| `right`, `wrong` | frames less than 1 m, and more than 2 m, from the truth, as a share of all frames of the round. They are counted in the map with the most right frames, laid on the truth by its largest consistent part |
| `players` | players in that map |
| `ate_m_largest_map` | ATE of the largest map in metres, after one alignment of the whole map |
| `largest_map` | share of all frames that are in the largest map |

What they show is in [docs/results_joins.md](../../docs/results_joins.md).
