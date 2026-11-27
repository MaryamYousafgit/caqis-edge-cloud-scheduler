# Experimental Protocol

## Current pilot status

The first pilot uses synthetic scenarios generated from fixed random seeds. It is intended to test software correctness and the end-to-end experiment pipeline. It is not sufficient evidence for research claims and must not be described as a real-world workload study.

## Policies currently implemented

1. Round Robin
2. Minimum Completion Time
3. Carbon-Aware Greedy
4. Genetic Algorithm
5. CA-QIS: partial greedy warm start + QUBO + feasibility-preserving classical annealing moves (including one-blocker ejection repair) + independent validator/fallback
6. MILP reference using SciPy/HiGHS

## Shared-input protocol

For each seed, all policies receive the same workload list, node capacities, runtime estimates, network-latency estimates, and carbon-intensity snapshot. Policy-specific random seeds are derived deterministically from the scenario seed.

## Current metrics

- Workloads completed and unassigned
- Completion rate
- Estimated incremental dynamic energy (kWh)
- Estimated operational carbon (gCO2e)
- Estimated carbon per completed workload
- Mean and p95 completion latency
- Batch throughput proxy
- Mean node CPU and memory utilization
- End-to-end decision time
- Solver time where applicable
- Solver energy only when actually measured

The current batch-throughput metric is completed workloads divided by the maximum predicted completion latency in the batch. It is a simplified batch proxy and must not be equated with production throughput.

## Required future protocol

- Replace or complement synthetic inputs with documented public workload traces and time-indexed regional carbon traces.
- Use paired seeds and identical workload/cluster snapshots.
- Sweep workload scale, carbon volatility, node heterogeneity, deadline slack, and optimizer time budget.
- Include ablations: carbon signal off, QUBO off, warm start off, fallback off, and validator off only in controlled fault-injection tests.
- Report run-level data, mean/median, spread, confidence intervals, effect sizes, and appropriate paired tests.
- Report feasibility and unassigned workloads alongside carbon and latency; do not silently drop failures.
- For MILP, report optimality status and gap; distinguish proven optimal from time-limited feasible solutions.
- Keep simulation estimates distinct from hardware measurements.

## Pilot output files

- results/smoke_benchmark.csv — early 12-workload pilot before warm start; retained as a development trace.
- results/smoke_benchmark_warmstart.csv — 12-workload pilot with QUBO warm start.
- results/smoke_all_baselines.csv — 8-workload six-policy smoke test.
- results/pilot_synthetic_3seeds.csv — 24-workload, three-seed synthetic pilot.

These are software-development pilots, not final experimental evidence.


## Reproducing the current synthetic pilot

From the repository root, run:

```powershell
.\.venv\Scripts\python.exe experiments\run_benchmark.py --seeds 10 --workloads 24 --output results\feasible_neighborhood_10seed_pilot_v3.csv
.\.venv\Scripts\python.exe experiments\analyze_pilot.py
```

The analysis script pairs records by seed and reports mean/standard deviation, paired confidence intervals, paired t-tests, and Wilcoxon signed-rank tests. The current p-values are exploratory and unadjusted for multiple comparisons.

## Current follow-up pilot outputs

- results/feasible_neighborhood_pilot.csv — three-seed follow-up after adding feasible workload-reassignment moves; retained as an intermediate development result.
- results/feasible_neighborhood_10seed_pilot_v3.csv — ten-seed pilot after adding partial warm-start insertion and one-blocker ejection repair; current development comparison.

The ten-seed results remain synthetic and are not the final study. The earlier pilot outputs listed above are retained for development history.
