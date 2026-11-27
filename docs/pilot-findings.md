# Initial Synthetic Pilot Findings

**Status:** Development evidence only — not final research results.

## Setup

- 24 synthetic containerized workloads per scenario
- 4 heterogeneous nodes (two edge, one regional, one cloud)
- 3 paired random seeds
- Identical workload, node, and carbon inputs supplied to all six policies
- Synthetic regional carbon intensities and linear incremental-power estimates
- 0.25 CPU-core and 0.25 GiB conservative QUBO resource quanta
- One scheduling epoch per scenario

## Mean pilot metrics

| Policy | Completion rate | Estimated carbon per completed workload (gCO2e) | Mean p95 latency (ms) | Mean decision time (ms) |
|---|---:|---:|---:|---:|
| Round Robin | 100% | 0.000540 | 3994.1 | 0.90 |
| Minimum Completion Time | 100% | 0.000432 | 3655.2 | 0.76 |
| Carbon-Aware Greedy | 100% | 0.000432 | 3655.2 | 0.75 |
| Genetic Algorithm | 100% | 0.000339 | 2664.2 | 179.89 |
| CA-QIS simulated annealing | 100% | 0.000432 | 3655.2 | 507.99 |
| MILP reference | 100% | 0.000339 | 2622.1 | 10.38 |

The means and standard deviations are also available in the run-level CSV and the plotting script output. These values are estimates from the synthetic power/carbon model, not physical measurements.

## Observations

1. All six policies completed all 24 workloads in each of the three pilot scenarios. This does not establish feasibility under heavier offered load or tighter deadlines.
2. In this pilot, the GA and MILP reference produced lower estimated carbon per completed workload than the greedy and current CA-QIS policies.
3. CA-QIS returned the same placement outcome as the carbon-aware greedy warm start in these pilot scenarios. The current annealing configuration therefore did not demonstrate an improvement over its warm start.
4. CA-QIS had the largest decision overhead in this pilot (about 508 ms on average), while its placement outcome matched greedy. The current configuration is not justified by these pilot results.
5. MILP produced the lowest mean p95 latency and estimated carbon in this small synthetic pilot, but it is only intended as a reference for tractable instances.
6. Solver energy was not measured. No net-carbon or solver-energy advantage is claimed.

## Interpretation and next work

This is a useful negative development result: the present QUBO/annealing setup has not yet demonstrated value over its greedy warm start. The next engineering step is to investigate annealing neighbourhoods, temperature schedules, penalty scaling, and the effect of workload scale before deciding whether QUBO is beneficial.

The experiment must next be expanded to multiple workload scales, carbon-volatility regimes, deadline-slack settings, and paired seeds. Public traces and timestamped carbon traces must be added with documented provenance before the main study. Statistical tests and confidence intervals are not reported here because three synthetic seeds are insufficient for the intended final claims.


## Follow-up: feasibility-preserving annealing neighbourhood

**Status:** Exploratory synthetic development pilot; not final evaluation evidence.

The first implementation proposed single-bit flips. Those moves frequently leave the one-hot assignment or resource-capacity constraints, creating a large penalty barrier between valid placements. A diagnostic run confirmed that warm-started annealing remained at the greedy solution, while random-start annealing often decoded to invalid schedules.

The implementation now uses a compound workload-reassignment move: one workload changes its selected node, and binary CPU/memory slack variables are recomputed for the affected nodes. Moves that exceed quantized capacity are rejected before acceptance. The QUBO energy difference is calculated for the complete compound move, and the returned best state is independently validated by the scheduler.

A follow-up run used the same small synthetic setup (24 workloads, four heterogeneous nodes, three paired seeds, and the same six policies). The updated run-level records are in `results/feasible_neighborhood_pilot.csv`.

| Policy | Completion rate | Estimated carbon per completed workload (gCO2e) | Mean p95 latency (ms) | Mean decision time (ms) |
|---|---:|---:|---:|---:|
| Round Robin | 100% | 0.000540 | 3994.1 | 0.43 |
| Minimum Completion Time | 100% | 0.000432 | 3655.2 | 0.47 |
| Carbon-Aware Greedy | 100% | 0.000432 | 3655.2 | 0.37 |
| Genetic Algorithm | 100% | 0.000339 | 2664.2 | 93.92 |
| CA-QIS feasible-neighbourhood annealing | 100% | 0.000343 | 2711.2 | 506.80 |
| MILP reference | 100% | 0.000339 | 2622.1 | 5.10 |

The new neighbourhood changes the result: CA-QIS no longer simply reproduces the greedy placement, and its estimated carbon and p95 latency are much closer to the GA and MILP results. However, the GA and MILP remain slightly better on these three synthetic seeds, and CA-QIS still has substantially higher decision overhead. The run is too small to establish statistical significance or general superiority. The comparison is also limited to the current synthetic workload and power/carbon assumptions.

The result supports continuing the algorithm investigation, not claiming a win. Next steps are to add move/acceptance diagnostics, test more seeds and workload scales, verify the QUBO objective against exact small-instance enumeration, and introduce trace-derived workloads and documented carbon-intensity data.


## Follow-up: partial warm starts and one-step ejection repair (10-seed pilot)

**Status:** Stronger exploratory synthetic pilot; still not the final evaluation.

The first 10-seed run exposed a second issue: when the greedy warm start left a workload unassigned, the engine used an unseeded single-bit annealer. That path could produce duplicate assignments and trigger the classical fallback. The engine now keeps the (possibly partial) validated greedy state as its warm start. The feasible-neighbourhood search supports insertion moves for unassigned workloads and a one-blocker ejection move: if an unassigned workload targets a full node, one already assigned workload may be moved to an alternate node while the waiting workload is inserted. All affected node capacities and slack bits are recomputed before the move is considered.

The revised 10-seed pilot is stored in `results/feasible_neighborhood_10seed_pilot_v2.csv`. It uses 10 paired synthetic seeds, 24 workloads per seed, four heterogeneous nodes, and the same six scheduling policies. The CA-QIS policy produced a valid, complete schedule in all 10 runs; no classical fallbacks were recorded.

| Policy | Completion rate (mean) | Estimated carbon / completed workload (gCO2e, mean ± SD) | p95 latency (ms, mean) | Decision time (ms, mean) |
|---|---:|---:|---:|---:|
| Round Robin | 100% | 0.000516 ± 0.000100 | 3878.4 | 0.47 |
| Minimum Completion Time | 99.17% | 0.000374 ± 0.000076 | 3578.6 | 0.38 |
| Carbon-Aware Greedy | 99.17% | 0.000374 ± 0.000076 | 3578.6 | 0.37 |
| Genetic Algorithm | 100% | 0.000296 ± 0.000078 | 2695.8 | 94.00 |
| CA-QIS feasible-neighbourhood annealing | 100% | 0.000298 ± 0.000079 | 2709.9 | 506.62 |
| MILP reference | 100% | 0.000296 ± 0.000077 | 2683.1 | 4.74 |

### Paired comparisons (10 seeds)

The paired differences below are CA-QIS minus the named comparator. The 95% confidence intervals use paired t intervals; p-values are exploratory and unadjusted for multiple comparisons.

- **Versus Genetic Algorithm:** estimated carbon difference = +0.000002575 gCO2e/workload (95% CI +0.000000953 to +0.000004196; paired t p = 0.0058; Wilcoxon p = 0.0078). The p95 latency difference was +14.1 ms (95% CI -17.8 to +46.0; paired t p = 0.343), so this pilot does not show a statistically clear latency difference.
- **Versus MILP:** estimated carbon difference = +0.000002677 gCO2e/workload (95% CI +0.000000639 to +0.000004715; paired t p = 0.0157; Wilcoxon p = 0.0313). The p95 latency difference was +26.7 ms (95% CI -33.7 to +87.2; paired t p = 0.343).
- **Versus Carbon-Aware Greedy:** CA-QIS reduced estimated carbon by 0.000076134 gCO2e/workload (95% CI -0.000109110 to -0.000043159; paired t p = 0.00055) and p95 latency by 868.7 ms (95% CI -1097.1 to -640.3; paired t p = 0.000012). Its mean decision time was about 506.2 ms higher.

### Interpretation and limitations

The new move design allows CA-QIS to escape the greedy local placement and consistently find complete schedules in this 10-seed pilot. Its estimated carbon and p95 latency are close to the GA and MILP controls, but both controls remain slightly better on mean estimated carbon and p95 latency. The small carbon difference is statistically detectable in these paired synthetic runs, but its practical significance is not established. CA-QIS decision time is approximately 5.4 times the GA and 107 times the MILP reference in this setup. Thus, this pilot does **not** demonstrate a performance or carbon advantage over the strongest classical controls.

These results are not measurements of real device energy or grid emissions. The carbon values come from synthetic regional intensities and a simplified linear incremental-power model; idle energy and optimizer energy are excluded. The workload set is synthetic, the sample is only 10 seeds at one workload scale, and the p-values are exploratory. The one-blocker ejection move is not a complete general-purpose repair algorithm. Further work must test more workload scales and seeds, report solver status and fallback rates, and validate against trace-derived workloads and documented carbon data before any broad claim is made.


## Current code snapshot: 10-seed pilot v3

The v3 file, `results/feasible_neighborhood_10seed_pilot_v3.csv`, was regenerated after adding the one-blocker ejection move and the explicit partial-warm-start path. It supersedes the v2 values above for the current code snapshot. All 10 CA-QIS runs completed every workload and none used the classical fallback.

Current CA-QIS means were: 100% completion, 0.000298 gCO2e per completed workload, 2709.9 ms p95 latency, and 506.4 ms decision time. The GA means were 100%, 0.000296 gCO2e, 2695.8 ms, and 96.0 ms; MILP means were 100%, 0.000296 gCO2e, 2683.1 ms, and 5.8 ms.

For CA-QIS minus GA, the paired estimated-carbon difference was +0.000002524 gCO2e/workload (95% CI +0.000000882 to +0.000004167; paired t p = 0.0070; Wilcoxon p = 0.0078). For CA-QIS minus MILP, it was +0.000002627 (95% CI +0.000000571 to +0.000004682; paired t p = 0.0179; Wilcoxon p = 0.0313). The paired p95-latency differences were not statistically clear (p = 0.343 for both comparisons). CA-QIS remained about 5.3 times slower than GA and 88 times slower than MILP on decision time.

These are exploratory paired results from 10 synthetic seeds at one workload scale. They indicate a small but statistically detectable disadvantage in estimated carbon against GA and MILP, with no clear p95-latency difference and a large decision-time penalty. They do not establish practical importance or generalize beyond this synthetic setup. The p-values are unadjusted for multiple comparisons.
