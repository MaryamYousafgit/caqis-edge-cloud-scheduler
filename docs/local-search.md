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


## Extended neighborhood and 100-seed confirmation

The refinement neighborhood was extended beyond direct pairwise swaps. For each pair of assigned workloads currently placed on different source nodes, it now considers feasible coordinated relocations to any pair of candidate destination nodes. This includes ejection-chain-style moves in which one workload vacates a node for another without requiring the two workloads to exchange nodes directly. Capacity slack is rebuilt exactly for the affected nodes, and the final scheduler validation remains independent.

A 30-seed pilot compared the generalized neighborhood at 20 ms and 100 ms. The 100 ms budget reduced mean estimated carbon per completed workload from 0.000224577 to 0.000222000 gCO2e (paired mean difference -2.576e-6; 95% CI [-4.788e-6, -0.365e-6]; Wilcoxon p=0.0109) and reduced the normalized placement objective by 0.00574. Mean decision time increased by 37.69 ms. This pilot motivated a larger paired confirmation.

### Paired 100-seed confirmation

The generalized two-workload neighborhood with a 100 ms refinement budget was compared against the earlier direct-swap neighborhood with a 20 ms budget. Both used the same 100 seeds, workloads, carbon snapshots, 500 ms annealing budget, objective weights and trace sample.

| Configuration | Mean estimated carbon/workload (gCO2e) | Mean normalized placement objective | Mean decision time (ms) | Completion |
|---|---:|---:|---:|---:|
| Earlier direct-swap, 20 ms | 0.000207859 | ? | 534.80 | 99.833% |
| Generalized two-workload relocation, 100 ms | 0.000206833 | 2.392608 | 563.34 | 99.833% |

The paired carbon difference (new minus earlier) was -1.025e-6 gCO2e per completed workload, approximately a 0.49% reduction. Its 95% paired t confidence interval was [-1.731e-6, -0.319e-6], and the two-sided Wilcoxon p-value was 0.000140. Across the 100 seeds, carbon was lower in 18, unchanged in 80, and higher in 2.

Mean decision time increased by 28.54 ms (95% CI [20.61, 36.47] ms). Completion rate was unchanged. Mean p95 completion latency changed by -0.029 ms (95% CI [-0.087, +0.029] ms), which is not a meaningful latency effect. The 100 ms budget is a stopping target, not a hard real-time guarantee.

### Remaining gap against GA and MILP

In the same 100-seed run, the mean normalized placement objectives were:

| Policy | Mean normalized placement objective | Estimated carbon/workload (gCO2e) | Decision time (ms) |
|---|---:|---:|---:|
| MILP reference | 2.355012 | 0.000174694 | 9.53 |
| Genetic Algorithm | 2.358681 | 0.000176967 | 233.60 |
| CA-QIS, generalized local refinement | 2.392608 | 0.000206833 | 563.34 |
| Carbon-Aware Greedy | 2.594261 | 0.000302256 | 0.93 |

The paired normalized-objective gap for CA-QIS was +0.033927 versus GA (95% CI [+0.011802, +0.056052], Wilcoxon p=3.38e-7) and +0.037596 versus MILP (95% CI [+0.014412, +0.060780], Wilcoxon p=1.65e-8). CA-QIS remained better than the greedy policy but did not catch GA or MILP. The new refinement is an incremental improvement, not a claim of optimizer superiority.

### Multiple-restart control

A separate 30-seed test divided the same 500 ms annealing budget across three independent 166.7 ms restarts, each initialized from the same validated greedy assignment, and retained the best feasible QUBO state. Compared with one 500 ms restart, the carbon difference was -7.67e-7 gCO2e/workload (95% CI [-2.229e-6, +0.695e-6], Wilcoxon p=0.374); decision time increased by 8.04 ms. This did not establish a benefit, so the default remains one restart.

### Objective reporting correction

The QUBO energy includes penalty terms whose constant offsets are omitted during QUBO construction. Its raw value can therefore be negative and is not directly comparable with the MILP objective. The implementation now reports:
- normalized placement objective / solver objective: sum of normalized candidate costs for the actual selected placements, comparable across policies.
- QUBO energy: raw QUBO energy, useful only for comparing states under the same QUBO model.

This distinction prevents an invalid comparison between a QUBO energy value and a MILP linear objective.

### Updated recommended configuration

The benchmark runner and hybrid scheduler now default to a 100 ms local-refinement budget and one annealing restart. Reproduce the extended 100-seed run with:

.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 100 --workloads 24 --carbon-weight 0.6 --latency-weight 0.25 --energy-weight 0.15 --annealing-time-budget-s 0.5 --local-search-time-budget-s 0.1 --annealing-restarts 1 --output results\trace_driven_100seed_2025_two_relocation_100ms.csv
