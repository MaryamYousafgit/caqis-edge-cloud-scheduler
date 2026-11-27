# Simulated-Annealing Temperature Sensitivity

## Research question

Does changing the initial temperature improve CA-QIS solution quality when the total annealing budget and all other experiment settings remain fixed?

## Experimental design

Five initial temperatures (0.02, 0.08, 0.2, 0.5, and 1.0) were tested on the same 30 paired Azure-trace scenarios, with 24 workloads per scenario. The final temperature remained 0.001, total annealing budget 500 ms, one restart, trace-specific resource quanta, pairwise swaps enabled, three-workload moves disabled, and local-search budget 20 ms. The 0.08 configuration is the existing default and was used as the paired reference.

## Results

| Initial temperature | Mean estimated carbon per completed workload (gCO2e) | Mean decision time (ms) | Fallbacks |
|---:|---:|---:|---:|
| 0.02 | 0.000231286 | 548.76 | 2/30 |
| **0.08 (default)** | **0.000220675** | **544.76** | **2/30** |
| 0.2 | 0.000224775 | 553.62 | 2/30 |
| 0.5 | 0.000223401 | 549.10 | 2/30 |
| 1.0 | 0.000226892 | 544.89 | 2/30 |

Paired carbon differences versus 0.08 (alternative minus default):

| Initial temperature | Mean paired difference (gCO2e) | 95% paired t interval | Wilcoxon p |
|---:|---:|---:|---:|
| 0.02 | +1.06e-5 | [-8.03e-6, +2.93e-5] | 0.929 |
| 0.2 | +4.10e-6 | [+0.40e-6, +7.80e-6] | 0.015 |
| 0.5 | +2.73e-6 | [-0.28e-6, +5.73e-6] | 0.034 |
| 1.0 | +6.22e-6 | [-0.88e-6, +13.31e-6] | 0.023 |

Positive differences indicate higher estimated carbon than the default. The default had the lowest sample mean. The 0.2, 0.5, and 1.0 alternatives had higher mean carbon; their unadjusted Wilcoxon p-values are below 0.05, but none remains below 0.05 after Holm correction across the four comparisons. The 0.02 alternative was also worse by point estimate but was not statistically distinguishable from the default. Fallback count and completion rate did not change.

## Interpretation

The pilot does not support increasing or decreasing the initial temperature from 0.08. The existing default is retained. These are exploratory results from 30 paired scenarios, not a universal temperature optimum. A larger independent evaluation would be required before making a strong general claim.

## Reproduction

Use the same command and change the initial-temperature option:

    .\.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 30 --workloads 24 --annealing-time-budget-s 0.5 --annealing-restarts 1 --annealing-initial-temperature 0.08 --annealing-final-temperature 0.001 --local-search-time-budget-s 0.02 --output results\temperature_sensitivity_30seed_t0p08.csv

Other tested values: 0.02, 0.2, 0.5, and 1.0. Paired CSV outputs are retained locally under results/ and are not committed.
