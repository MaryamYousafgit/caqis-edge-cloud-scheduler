# Trace-Driven Pilot Findings — 2025 Carbon Signals

## Status

This is an exploratory, trace-driven software pilot, not the final study. It uses 30 paired seeds and 24 Azure VM demand records per seed.

## Inputs

- Workload demand: CPU and memory requests from the deterministic 10,000-row Azure Trace for Packing 2020 sample (snapshot day 7, machineId 16, priority 0).
- Carbon signal: 2025 hourly DE (Germany-Luxembourg bidding zone) and FR Grid Intensity API observations.
- Carbon timestamps: one common UTC hour sampled per seed; every policy in a seed receives the same timestamp and signal.
- Paired policy set: Round Robin, Minimum Completion Time, Carbon-Aware Greedy, Genetic Algorithm, CA-QIS hybrid QUBO annealing with classical fallback, and MILP reference.

The trace provides VM resource requests, not application execution durations. Runtime, network delay, node power, and deadline slack are simulator assumptions. Energy and carbon are therefore model-derived estimates, not measured energy/emissions.

## Mean results (30 seeds)

| Policy | Completion rate | Estimated carbon / completed workload (gCO2e) | p95 latency (ms) | Decision time (ms) |
|---|---:|---:|---:|---:|
| Round Robin | 99.58% | 0.000674 | 4665.85 | 0.43 |
| Minimum Completion Time | 99.72% | 0.000579 | 4661.83 | 0.37 |
| Carbon-Aware Greedy | 99.58% | 0.000339 | 4665.54 | 0.37 |
| Genetic Algorithm | 99.58% | 0.000207 | 4664.68 | 100.37 |
| CA-QIS hybrid | 99.58% | 0.000224 | 4665.51 | 509.87 |
| MILP reference | 99.58% | 0.000206 | 4665.32 | 4.39 |

The hybrid used QUBO annealing in 28/30 seeds and classical fallback in 2/30 seeds. The QUBO run used a 0.01 CPU-core/GB resource quantum so that conservatively rounded Azure trace demands could be represented without the coarse-quantization warm-start failures seen at 0.25.

## Paired comparisons

For estimated carbon per completed workload, CA-QIS minus comparator:

| Comparator | Mean paired difference (gCO2e) | 95% CI | Paired t-test p | Wilcoxon p |
|---|---:|---:|---:|---:|
| Carbon-Aware Greedy | -0.0001150 | [-0.0001763, -0.0000537] | 0.000625 | 0.00247 |
| Genetic Algorithm | +0.00001660 | [-0.00000299, +0.00003619] | 0.0936 | 0.000965 |
| MILP reference | +0.00001764 | [-0.00000262, +0.00003790] | 0.0854 | 0.00147 |

The hybrid has lower mean estimated carbon than Carbon-Aware Greedy in this pilot, with both reported paired tests indicating a difference. It does **not** establish superiority over Genetic Algorithm or MILP: their mean carbon estimates are lower, and the confidence intervals for the mean paired differences include zero. The Wilcoxon results suggest the hybrid is often worse than those stronger optimizers even though the paired mean tests are inconclusive. This disagreement is a reason to report distributions and seed-level outcomes, not just means.

The hybrid's mean decision time is about 510 ms, compared with about 100 ms for GA and 4.4 ms for MILP in this small reference setting. The hybrid's added search cost is substantial. MILP is a small-instance reference and its measured decision time here is not a claim about large-scale scalability.

P-values are exploratory and unadjusted for multiple comparisons. The 30 seeds share one finite 10,000-row trace sample and are not independent draws from a global VM population. No generalization claim is warranted.

## Interpretation

1. Carbon-aware scheduling improves on the carbon-agnostic Round Robin and Minimum Completion Time baselines in this pilot.
2. The current hybrid improves on the greedy baseline's mean carbon but is slower and does not outperform GA or MILP.
3. The research contribution must be tested under larger workload counts, different deadline slack, node heterogeneity, more carbon timestamps, and ablations. A larger search budget is not automatically better.
4. The Azure trace and DE/FR electricity signals are geographically unmatched. This is a controlled cross-region simulation, not a reconstruction of a real Azure deployment.
5. The result CSV is generated locally at `results/trace_driven_30seed_2025.csv`; raw and processed provider data remain local and are not committed to Git.

## Reproduction

```powershell
.\.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 30 --workloads 24 --output results\trace_driven_30seed_2025.csv
.\.venv\Scripts\python.exe experiments\analyze_pilot.py --input results\trace_driven_30seed_2025.csv
```


## Workload-intensity sweep (exploratory)

Additional runs used 5 seeds each at 12, 36, and 48 workloads. The 24-workload row above uses the 30-seed pilot. These are not equal-sized statistical groups.

| Workloads | Seeds | CA-QIS completion | CA-QIS carbon/workload (gCO2e) | CA-QIS decision time (ms) | CA-QIS fallbacks | GA carbon/workload | MILP carbon/workload | Greedy carbon/workload |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 12 | 5 | 100% | 0.0001249 | 507.45 | 0 | 0.0001249 | 0.0001249 | 0.0001249 |
| 24 | 30 | 99.58% | 0.0002240 | 509.87 | 2 | 0.0002070 | 0.0002060 | 0.0003390 |
| 36 | 5 | 100% | 0.0003959 | 510.96 | 0 | 0.0003237 | 0.0003152 | 0.0006272 |
| 48 | 5 | 97.50% | 0.0005026 | 416.35 | 3 | 0.0004947 | 0.0004923 | 0.0005543 |

At 12 workloads, all four carbon-aware/optimization methods converged to the same mean placement result; the hybrid added decision overhead without improving the objective. At 36 workloads, CA-QIS improved on greedy but remained behind GA and MILP. At 48 workloads, the hybrid fell back in 3 of 5 seeds and had 97.5% mean completion; GA and MILP also fell back in 3 of 5 seeds. These observations indicate that the current QUBO policy is not yet the best-performing optimizer and that capacity stress and fallback behavior must be central to the final evaluation.

The workload sweep outputs are local, ignored result files:
- `results/trace_driven_5seed_12workloads_2025.csv`
- `results/trace_driven_5seed_36workloads_2025.csv`
- `results/trace_driven_5seed_48workloads_2025.csv`

All values remain model-based estimates. The 5-seed sweep cells are descriptive pilot evidence only.


For completeness, the carbon-per-completed-workload means for the two carbon-agnostic baselines in the workload sweep were:

| Workloads | Round Robin (gCO2e) | Minimum Completion Time (gCO2e) |
|---:|---:|---:|
| 12 | 0.0008221 | 0.0006488 |
| 24 | 0.0006740 | 0.0005790 |
| 36 | 0.0006319 | 0.0005567 |
| 48 | 0.0004665 | 0.0004668 |

At 48 workloads, the hybrid's mean carbon per completed workload (0.0005026 gCO2e) was higher than both Round Robin and Minimum Completion Time in this five-seed stress cell, as well as higher than GA and MILP. This reinforces that the current hybrid does not dominate all baselines as load increases.
