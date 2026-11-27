# CA-QIS vs MILP Gap Diagnosis (Pilot)

## Question
Does CA-QIS lose objective quality because its QUBO candidate space differs from MILP, or because the heuristic search fails to reach good feasible placements?

## Setup
This exploratory paired diagnostic uses Azure trace sample, hourly DE/FR carbon data, 24 workloads, deadline slack 2.0, the same timestamp and sampled workload set for CA-QIS and MILP per seed, trace-specific quanta (CPU 1/65 core, memory 1/1125 GB), objective weights 0.60/0.25/0.15, one annealing restart, 500 ms annealing budget, and default 100 ms local search. MILP is allowed up to 5 seconds. Ten seeds are used; this is a pilot diagnostic, not a statistically powered comparison.

## Findings

### Feasible candidate space
The QUBO and MILP both use the same candidates produced by `build_candidates`: per-workload placements filtered for individual capacity, estimated deadline, runtime, and carbon availability. MILP enforces assignment and capacity using unquantized real-valued CPU/memory; CA-QIS conservatively encodes capacity using the fine trace-specific quanta. The tested trace-scaled demands were representable under these units (the earlier 100-seed diagnostic found no MILP-plan resource exclusions for these rational quanta). Thus this pilot does not point to a candidate-filtering mismatch as the main gap.

### Ten paired seeds (0.5 s budget)

| Seed | CA-QIS objective | MILP objective | Relative gap | Placement differences |
|---:|---:|---:|---:|---:|
| 1 | 2.303242 | 2.297309 | 0.258% | 3 |
| 2 | 2.714747 | 2.714747 | 0.000% | 0 |
| 3 | 3.778533 | 3.498564 | 8.002% | 4 |
| 4 | 2.105007 | 2.105007 | 0.000% | 0 |
| 5 | 2.635520 | 2.635520 | 0.000% | 0 |
| 6 | 3.396445 | 3.396445 | 0.000% | 0 |
| 7 | 2.132346 | 2.132346 | 0.000% | 0 |
| 8 | 3.364871 | 3.364871 | 0.000% | 0 |
| 9 | 2.224232 | 2.224232 | 0.000% | fallback |
| 10 | 1.153963 | 1.153963 | 0.000% | fallback |

CA-QIS matched MILP's objective in 8/10 cases, had a small gap in seed 1, and a large 8.00% gap in seed 3. Mean relative gap was 0.826% across this small pilot, but this is skewed by seed 3. Two seeds (9 and 10) triggered the validated classical greedy fallback because CA-QIS left a workload with individually feasible candidates unassigned; the fallback happened to equal the MILP objective in those cases. This shows a separate reliability/repair issue: fallback validation is safe, but fallback can be invoked when QUBO decoding fails to assign every feasible workload.

In seed 1, three differing placements included trade-offs among regional carbon and latency, so assignment differences are not automatically all harmful. Seed 3 is the main quality outlier in this sample.

## Search-budget investigation
A paired 10-seed check compared 0.5 s and 1.0 s annealing budgets with the same workloads/timestamps and 5 s MILP reference. Mean normalized-objective gap was 0.028749 at 0.5 s and 0.028686 at 1.0 s (a negligible mean change of about 0.000063), while mean decision time increased from 578.6 ms to 1086.2 ms. Only seed 3's gap changed slightly (from about 0.281554 to 0.280932); the larger budget did not close it. The 1-second setting is not justified as a default based on this pilot.

A targeted seed-3 local-refinement sweep (single seed only) found that a 1-second annealing run could once reach the MILP objective exactly, but 2 seconds did not; enabling three-workload moves worsened that case. This variability reinforces that additional time is not a reliable remedy and these targeted results are not generalizable.

## Interpretation and next work
Evidence suggests the main issue is search quality/local minima for difficult cases, rather than the objective or candidate space being different. However, this diagnosis is not conclusive: only ten seeds were inspected and the large gap may be seed-specific. Avoid increasing runtime or enabling three-way moves based on these pilots. A better next step is a robust assignment-repair mechanism for decoded QUBO plans (or a hybrid repair seeded by MILP-like local moves), with explicit tests that it preserves feasibility and fills workloads when possible, followed by a paired multi-seed evaluation. Do not claim CA-QIS equals or outperforms MILP; MILP is the reference optimum when it finishes successfully.

## Reproduction
The scripts `experiments/diagnose_optimizer_gap.py` and `experiments/compare_annealing_budget_gap.py` reproduce the paired checks from local trace/carbon inputs. The raw Azure trace and carbon source files are not committed; follow `docs/dataset-provenance.md` and the experiment runner's input paths. Diagnostic outputs are saved locally under `results/` and are derived experiment results.

