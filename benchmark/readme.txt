# When are repeat runs worth the cost?

The analysis behind my memo on what repeat runs buy in AI biology benchmarks. It uses LatchBio's public scBench and SpatialBench results. It is independent work and not affiliated with LatchBio.

## Run it

```
pip install numpy scipy
python analysis.py
```

The random seed is fixed at 2026, so the output matches `results.txt`. It prints every number in the memo: costs, margins of error, the break-even price of a new task, the replay of the "run once, then repeat the leaders" rule, and the check on raw runs.

## Data

| File | Source |
| --- | --- |
| `data/scbench_model_results.csv` | [latchbio/scbench](https://github.com/latchbio/scbench) at commit `106726f` |
| `data/spatialbench_model_results.csv` | [latchbio/spatialbench](https://github.com/latchbio/spatialbench) at commit `baa9841` |
| `data/runs.csv` | Pass or fail for the 1,041 raw runs in those two repos, built by `extract_runs.py` |

These are historical snapshots. scBench is labeled June 2026 in its README and covers 195 tasks and 19 setups. SpatialBench covers 159 tasks and 20 setups. The live leaderboard at benchmarks.bio uses newer models, so its scores differ.

The data is LatchBio's, shared under the Apache 2.0 license in `data/LICENSE-latchbio.txt`. The two results files are unchanged.

## What I recommend

For early screening, run every setup once, then repeat every setup within four points of sixth place. In simulation it saves about 15% and keeps all six leaders about 97% of the time or better on both benchmarks. I picked the four-point cutoff after comparing several on the same data, so test it on a new benchmark before using it. Keep all three runs for published leaderboards.

## Method

1. A pass or fail result has a known total spread, `p(1 - p)`. The published 95% margin over three runs gives the spread of task averages. The two together separate task difficulty from luck between runs.
2. Luck between runs also fixes how many tasks had mixed results. On those tasks any of the three runs could have come first, so the replay redraws the first run 100,000 times and compares the picks with the published three-run ranking.
3. The raw runs cover only 22 tasks. They check the split in step 1 and give the rough estimate for comparing two setups.

## Limits

- The replay is a simulation from published totals. It is not a backtest on held-out runs, and more draws do not remove the error in the original data.
- Tasks that share a dataset are treated as independent. If they are not, the broad-skill margins are too narrow.
- Setups picked for a strong first run will tend to look slightly too good if that run is averaged in.
- The three-run ranking has its own error, so it is a yardstick and not the truth.
- One scBench setup has no published margin. The replay gives it the median luck between runs.
- One raw run has no grade and counts as a fail.
- Costs are average AI cost per run times runs, not actual bills.
