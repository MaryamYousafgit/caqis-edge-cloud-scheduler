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
