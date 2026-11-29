# Annealing Restart Sensitivity

## Research question

Does dividing a fixed 500 ms simulated-annealing budget among multiple independently seeded runs improve the quality of the CA-QIS placement?

## Experimental design

A paired 30-seed trace-driven experiment was conducted with 24 workloads per scenario. Each configuration used the same workload sample, carbon snapshot, objective weights (0.60 carbon, 0.25 latency, 0.15 energy), trace-specific resource quanta (1/65 CPU core and 1/1125 GB), pairwise swaps enabled, and 20 ms deterministic local-search refinement. The total annealing budget remained 500 ms; only the number of restarts changed. Each restart began from the same validated greedy feasible assignment, with a distinct deterministic random seed. The benchmark also ran the same GA and MILP reference policies for paired context.

## Results

| Restarts | Mean estimated carbon per completed workload (gCO2e) | Mean decision time (ms) | Completion rate | Classical fallbacks |
|---:|---:|---:|---:|---:|
| 1 | 0.000220675 | 544.76 | 99.583% | 2/30 |
| 2 | 0.000224151 | 548.14 | 99.583% | 2/30 |
| 4 | 0.000224366 | 555.91 | 99.583% | 2/30 |
| 8 | 0.000221267 | 572.26 | 99.583% | 2/30 |

Paired comparisons against one restart did not show a statistically significant carbon improvement:

| Restarts | Mean paired carbon difference vs. 1 restart | 95% paired t interval | Wilcoxon signed-rank p |
|---:|---:|---:|---:|
| 2 | +3.48e-6 | [-3.18e-6, +1.01e-5] | 0.237 |
| 4 | +3.69e-6 | [-3.09e-6, +1.05e-5] | 0.445 |
| 8 | +0.59e-6 | [-2.10e-6, +3.28e-6] | 0.929 |

Positive differences mean more carbon than the one-restart configuration. The number of paired scenarios with lower/equal/higher carbon than one restart was 3/23/4 for two restarts, 4/20/6 for four restarts, and 6/19/5 for eight restarts. Decision time increased as restart count increased, while completion and fallback counts remained unchanged.

## Interpretation

Under this implementation and fixed total annealing budget, simply splitting the budget into more restarts did not improve placement quality. Eight restarts were statistically indistinguishable from one restart and required about 27.5 ms more mean decision time. The one-restart configuration is retained as the default.

This is a bounded pilot (30 paired scenarios), not evidence that restarts never help. The result motivates investigating the move neighborhood and warm-start diversity rather than increasing restart count alone. P-values are exploratory and unadjusted for multiple comparisons.

## Reproduction

From the project root:

    .\.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 30 --workloads 24 --annealing-time-budget-s 0.5 --annealing-restarts 1 --local-search-time-budget-s 0.02 --output results\restart_sensitivity_30seed_r1.csv

Repeat with --annealing-restarts 2, 4, or 8 and a distinct output filename. The paired result CSVs are local experiment outputs and are not committed to the repository.
