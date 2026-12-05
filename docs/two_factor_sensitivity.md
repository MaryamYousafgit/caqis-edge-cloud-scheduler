# Two-factor cross-workflow sensitivity experiment

## Design

A 4 × 4 factorial study varies shared-link capacity (16, 32, 64, 100 Mbps)
and edge carbon intensity (60, 120, 180, 240 gCO2/kWh). Four deterministic
workload seeds are reused across all 16 combinations, producing 64 paired
synthetic instances. Cloud intensity remains fixed at 420 gCO2/kWh.

Each workload contains eight tasks across three workflows. For each instance,
the slot-feasible earliest-finish greedy schedule is refined by deterministic
classical coordinate descent. An independent validator checks the final
schedule. The carbon-reduction percentage is relative to that greedy seed.

## Results

All 64 refined schedules passed independent feasibility validation, with
zero deadline misses.

Mean carbon reduction (%) by link capacity and edge carbon intensity:

| Edge intensity | 16 Mbps | 32 Mbps | 64 Mbps | 100 Mbps |
|---:|---:|---:|---:|---:|
| 60 gCO2/kWh | 33.80 | 31.99 | 31.99 | 31.99 |
| 120 gCO2/kWh | 23.98 | 22.81 | 22.81 | 22.81 |
| 180 gCO2/kWh | 14.32 | 13.78 | 13.78 | 13.78 |
| 240 gCO2/kWh | 7.88 | 7.88 | 7.88 | 7.88 |

The reduction declines as edge carbon intensity rises. At each tested edge
intensity, the 16 Mbps condition has a greater mean reduction than 32 Mbps
and above. The 32, 64 and 100 Mbps conditions are identical in this scenario
family, indicating a plateau above 32 Mbps for these generated workloads.

## Interpretation limits

This is exploratory evidence based on four paired seeds and one DAG structure
family, not broad generalization. All workload, power, runtime and carbon
inputs are synthetic. The network uses exclusive transfer reservations, not
packet-level bandwidth sharing. Carbon reduction is measured against a
feasible greedy seed, not an optimal solver or state-of-the-art baseline.
The coordinate-descent refinement is classical; no quantum advantage is
claimed. The workflow heuristic and time-expanded QUBO remain separate
prototypes rather than one integrated dependency-aware optimizer.

## Reproduction

```powershell
python experiments\run_two_factor_sensitivity.py --seeds 4
python experiments\analyze_two_factor_sensitivity.py
```

Outputs: `results/two_factor_sensitivity.csv`,
`results/two_factor_sensitivity_summary.csv`, and the three figures
`figures/two_factor_carbon_reduction.png`,
`figures/two_factor_makespan.png`, and
`figures/two_factor_runtime.png`.
