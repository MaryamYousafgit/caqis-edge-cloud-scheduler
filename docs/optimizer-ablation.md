# Optimizer Objective and Pair-Swap Ablation

## Purpose

This experiment investigates two potential CA-QIS improvements without changing the workload sample, hourly carbon timestamps, simulated nodes, or competing policy implementations:

1. Increase the carbon term's weight in the QUBO objective.
2. Add pairwise workload/node swap moves to the feasibility-preserving simulated annealer.

All results use the 2025 trace-driven setup described in the experiment protocol. Azure CPU/memory requests are trace-derived; execution time, network delay, power, and deadlines remain simulator assumptions. Carbon and energy are model estimates, not physical measurements.

## 1. Objective-weight sensitivity

Thirty paired seeds and 24 workloads per seed were used. Each run used a 500 ms annealing budget and the original single-workload move set (pair swaps disabled for this sensitivity test).

| Carbon / latency / energy weights | Mean CA-QIS carbon per completed workload (gCO2e) | Mean decision time (ms) | Fallbacks |
|---|---:|---:|---:|
| 0.60 / 0.25 / 0.15 | 0.000223791 | 509.87 | 2 |
| 0.80 / 0.15 / 0.05 | 0.000222582 | 509.05 | 2 |
| 0.90 / 0.08 / 0.02 | 0.000222464 | 509.25 | 2 |
| 1.00 / 0.00 / 0.00 | 0.000222195 | 509.77 | 2 |

Relative to 0.60/0.25/0.15, the 0.90/0.08/0.02 configuration had a paired mean carbon difference of -1.327e-6 gCO2e (9 wins, 18 ties, 3 losses; unadjusted Wilcoxon p=0.0499). The 0.80 configuration did not meet the conventional 0.05 threshold (p=0.0640), and the carbon-only configuration also did not (p=0.0995). These are exploratory comparisons with multiple tested configurations and no multiplicity correction. The borderline 0.90 result is not sufficient to establish a robust objective-weight improvement.

### Annealing time budget

At weights 0.90/0.08/0.02:

| Time budget | Mean carbon/workload (gCO2e) | Mean decision time (ms) | Fallbacks |
|---:|---:|---:|---:|
| 500 ms | 0.000222464 | 509.25 | 2 |
| 250 ms | 0.000224157 | 259.74 | 2 |
| 100 ms | 0.000228974 | 110.77 | 2 |

Reducing the budget lowered decision time but did not preserve the best carbon result. The 100 ms configuration was worse in mean carbon than the 500 ms configuration. The configured budget is a stopping target, not a hard real-time guarantee.

## 2. Pairwise-swap ablation

A paired 100-seed experiment compared the same 0.90/0.08/0.02 objective and 500 ms budget with pair swaps disabled versus enabled. Every seed used the same sampled workloads and carbon timestamp in both conditions.

| Metric | Pair swaps disabled | Pair swaps enabled |
|---|---:|---:|
| Mean carbon/workload (gCO2e) | 0.000209165 | 0.000205211 |
| Completion rate | 99.833% | 99.833% |
| Mean decision time (ms) | 504.27 | 503.61 |
| Classical fallbacks | 4 | 4 |

For carbon per completed workload, the paired difference (swaps enabled minus disabled) was -3.954e-6 gCO2e. The 95% confidence interval was [-9.084e-6, +1.175e-6], Wilcoxon p=0.879; there were 19 seeds favoring swaps, 62 ties, and 19 favoring no swaps. Thus the lower sample mean is **not statistically established**. Completion was identical. The decision-time difference was -0.66 ms (p=0.003), too small to be practically meaningful relative to approximately 504 ms.

Pairwise swaps are retained as an optional classical search neighborhood. They are not a quantum operation and this experiment does not establish that they improve solution quality.

## 3. Comparison against other policies (100-seed pair-swap condition)

| Policy | Completion rate | Carbon/workload (gCO2e) | Decision time (ms) |
|---|---:|---:|---:|
| Round Robin | 99.792% | 0.000644649 | 0.42 |
| Minimum Completion Time | 99.708% | 0.000560463 | 0.37 |
| Carbon-Aware Greedy | 99.792% | 0.000302256 | 0.36 |
| Genetic Algorithm | 99.833% | 0.000176967 | 97.73 |
| CA-QIS hybrid with pair swaps | 99.833% | 0.000205211 | 503.61 |
| MILP reference | 99.833% | 0.000174694 | 3.82 |

Paired CA-QIS minus comparator carbon differences:

| Comparator | Mean difference (gCO2e) | 95% CI | Wilcoxon p |
|---|---:|---:|---:|
| Carbon-Aware Greedy | -0.00009705 | [-0.00012591, -0.00006818] | 9.16e-9 |
| Genetic Algorithm | +0.00002824 | [+0.00000321, +0.00005328] | 9.44e-9 |
| MILP reference | +0.00003052 | [+0.00000506, +0.00005598] | 5.23e-9 |

The hybrid is better than greedy in this experiment but significantly worse in mean carbon than GA and MILP. Its approximately 504 ms mean decision time is also much higher. MILP is a tractable-instance reference, not a claim about large-scale solver scalability. P-values are unadjusted; report effect sizes and confidence intervals alongside them.

## 4. Interpretation and decision

- Keep the original 0.60/0.25/0.15 objective as the reproducible baseline. Expose alternative weights through CLI flags for sensitivity analysis; do not silently retune the primary policy to the observed dataset.
- Keep pair swaps available and enabled as an experimental search neighborhood, but describe the 100-seed result as inconclusive.
- Do not claim quantum execution, quantum speedup, or superiority over GA/MILP.
- The current contribution is a validated hybrid QUBO scheduling prototype with carbon-aware behavior and an honest comparison against classical baselines. Its optimization quality and decision overhead remain open research problems.
- The next algorithmic investigation should examine objective alignment, candidate dominance, move acceptance/temperature schedule, and solver overhead. Any change must be compared on the same paired seeds and must preserve independent feasibility validation.

## Reproduction

```powershell
# 100 paired seeds, no pairwise swaps
.\.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 100 --workloads 24 --carbon-weight 0.9 --latency-weight 0.08 --energy-weight 0.02 --annealing-time-budget-s 0.5 --disable-pair-swaps --output results\trace_driven_100seed_2025_w90_no_swaps.csv

# Same 100 seeds, pairwise swaps enabled
.\.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 100 --workloads 24 --carbon-weight 0.9 --latency-weight 0.08 --energy-weight 0.02 --annealing-time-budget-s 0.5 --output results\trace_driven_100seed_2025_w90_pair_swaps.csv
```

The generated CSVs are local result artifacts and are excluded from Git by the repository's results ignore rules. The report documents the aggregate values above; retain local CSVs for independent re-analysis.


## Implementation note: incremental QUBO field update

The feasible annealer now updates its local QUBO field using only columns corresponding to changed binary variables, rather than multiplying the full QUBO matrix by the complete move vector. This is an algebraically equivalent update because the state change is sparse. The existing objective/feasibility tests pass. A repeated 100-seed run produced effectively the same aggregate results and decision time, so this is a computational implementation cleanup, not a claimed research-performance gain.
