# Deterministic Feasible Local-Search Refinement

## Research question

Does deterministic best-improvement refinement after feasible QUBO annealing reduce estimated operational carbon without an excessive increase in scheduling decision time?

## Method

The CA-QIS hybrid first builds a feasible placement from the carbon-aware greedy policy, then runs the existing feasibility-preserving simulated annealer. An optional deterministic refinement stage follows:

1. Enumerate feasible single-workload relocations to alternative nodes.
2. Enumerate feasible pairwise exchanges in which two assigned workloads exchange nodes.
3. Recompute exact binary CPU and memory slack for affected nodes.
4. Evaluate each move using the QUBO energy difference.
5. Apply the feasible move with the largest strictly negative energy difference.
6. Repeat until no improving move remains, the iteration cap is reached, or the refinement time budget expires.

The search uses stable workload/node ordering and no random choices. It is a classical local-search heuristic, not a quantum operation. It preserves the annealer's best state when no improving move is found. The final plan is still independently validated by the scheduler.

The refinement time budget is checked during neighborhood enumeration so the search can stop partway through a scan. It is a practical stopping target, not a hard real-time guarantee. Total reported decision time includes QUBO construction, annealing, refinement, decoding and validation.

## Paired experiment

Three conditions were run over the same 100 seeds, with 24 Azure-trace-derived workloads per seed, identical workload samples and identical 2025 DE/FR carbon timestamps:

- Refinement disabled (reference).
- Refinement enabled with a 10 ms search budget.
- Refinement enabled with a 20 ms search budget.

All conditions used the same QUBO weights (carbon 0.60, latency 0.25, energy 0.15), 500 ms annealing budget, 0.01 CPU/GB quantization, and pairwise annealing swaps enabled. The existing 100-seed results were not overwritten.

### CA-QIS results

| Configuration | Mean carbon per completed workload (gCO2e) | Mean decision time (ms) | Completion rate | Fallbacks |
|---|---:|---:|---:|---:|
| Refinement disabled | 0.000208874 | 516.84 | 99.833% | 4 |
| 10 ms refinement | 0.000208784 | 529.68 | 99.833% | 4 |
| 20 ms refinement | 0.000207859 | 534.80 | 99.833% | 4 |

### Paired comparison against refinement disabled

For 20 ms refinement, the paired carbon difference (refinement enabled minus disabled) was -1.016e-6 gCO2e per completed workload. The 95% paired t confidence interval was [-1.661e-6, -0.370e-6], and the two-sided Wilcoxon signed-rank p-value was 0.000495. Across the 100 paired seeds, carbon was lower in 23, unchanged in 73, and higher in 4.

The mean estimated-carbon reduction was approximately 0.49%. Mean decision time increased by 17.97 ms (95% CI [16.03, 19.90] ms), from 516.84 to 534.80 ms. The completion rate and fallback count were unchanged. Mean p95 completion latency changed by -0.041 ms, with a 95% CI spanning zero; this is not a meaningful latency improvement.

For 10 ms refinement, the mean carbon difference was -9.05e-8 gCO2e, with a 95% CI [-6.68e-7, +4.88e-7] and Wilcoxon p=0.263. This shorter budget did not establish a carbon improvement. It added 12.85 ms of mean decision time.

The 20 ms setting is therefore the better supported trade-off in this tested setup. The effect is statistically supported in this paired experiment but modest in practical magnitude. P-values are exploratory and unadjusted for multiple experiments.

## Comparison with other policies (20 ms refinement condition)

| Policy | Completion rate | Carbon/workload (gCO2e) | Decision time (ms) |
|---|---:|---:|---:|
| Round Robin | 99.792% | 0.000644649 | 1.25 |
| Minimum Completion Time | 99.708% | 0.000560463 | 1.03 |
| Carbon-Aware Greedy | 99.792% | 0.000302256 | 0.95 |
| Genetic Algorithm | 99.833% | 0.000176967 | 249.18 |
| CA-QIS with local refinement | 99.833% | 0.000207859 | 534.80 |
| MILP reference | 99.833% | 0.000174694 | 9.69 |

Paired carbon comparisons (CA-QIS with 20 ms refinement minus comparator):

| Comparator | Mean difference (gCO2e) | 95% CI | Wilcoxon p |
|---|---:|---:|---:|
| Carbon-Aware Greedy | -0.000094397 | [-0.000122449, -0.000066345] | 3.60e-8 |
| Genetic Algorithm | +0.000030892 | [+0.000005733, +0.000056051] | 1.41e-9 |
| MILP reference | +0.000033164 | [+0.000007570, +0.000058758] | 7.62e-9 |

The refined hybrid remains better than the greedy carbon-aware baseline but worse than GA and MILP on estimated carbon. It is also slower than both in this setup. The local-search refinement is an incremental improvement to CA-QIS, not evidence that the hybrid is the best optimizer.

## Interpretation and limitations

- The 20 ms refinement stage provides a small but statistically supported carbon reduction on this paired 100-seed sample.
- The 10 ms setting did not show a statistically supported reduction, so the default is 20 ms for this experiment configuration.
- Completion and fallback rates did not improve.
- Carbon is estimated from simulated IT energy and hourly grid intensity; this is not measured device power or real-world carbon savings.
- The Azure VM trace supplies CPU/memory demand, while runtime, network latency, deadlines and power remain simulator assumptions.
- The 100 seeds reuse a finite 10,000-row trace sample and are paired scenario replications, not independent samples from the full Azure VM population.
- Statistical tests are unadjusted. Report confidence intervals and effect sizes with p-values.
- Do not claim quantum execution or quantum speedup.

## Reproduction

Reference condition (no deterministic refinement):
.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 100 --workloads 24 --carbon-weight 0.6 --latency-weight 0.25 --energy-weight 0.15 --annealing-time-budget-s 0.5 --disable-local-search --output results\trace_driven_100seed_2025_local_search_off.csv

10 ms refinement:
.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 100 --workloads 24 --carbon-weight 0.6 --latency-weight 0.25 --energy-weight 0.15 --annealing-time-budget-s 0.5 --local-search-time-budget-s 0.01 --output results\trace_driven_100seed_2025_local_search_10ms.csv

20 ms refinement:
.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 100 --workloads 24 --carbon-weight 0.6 --latency-weight 0.25 --energy-weight 0.15 --annealing-time-budget-s 0.5 --local-search-time-budget-s 0.02 --output results\trace_driven_100seed_2025_local_search_on_strictbudget.csv

CSV outputs are local and excluded from Git. Aggregate results and the protocol are documented here for reproducibility.
