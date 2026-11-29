# Three-Workload Move-Neighborhood Ablation

## Motivation

Single-workload relocation and pairwise swaps can leave a feasible assignment trapped when improving placement requires several workloads to move together. An optional three-workload neighborhood was added to the feasible simulated annealer. It samples three distinct assigned workloads, proposes a new feasible candidate node for each, re-encodes capacity slack on all affected nodes, and accepts or rejects the coordinated move using the same Metropolis rule as the existing search.

The move is disabled by default. It is a classical heuristic over feasible assignments, not a quantum operation.

## Experimental design

The three-way neighborhood was compared with the existing annealer on the same 30 paired Azure-trace scenarios, 24 workloads per scenario, 500 ms total annealing budget, one restart, 20 ms local-search budget, and trace-specific CPU/memory quantization. All other settings were unchanged. Both runs used the same seeds and carbon snapshots.

## Results

| Configuration | Estimated carbon per completed workload (gCO2e) | Mean decision time (ms) | Completion rate |
|---|---:|---:|---:|
| Existing single + pairwise moves | 0.000220675 | 544.76 | 99.583% |
| Add optional three-workload moves | 0.000222664 | 547.84 | 99.583% |

The paired carbon difference (three-way enabled minus disabled) was +1.99e-6 gCO2e per completed workload, with a 95% paired t interval of [-0.53e-6, +4.50e-6] and Wilcoxon p=0.0995. The three-way configuration had lower/equal/higher carbon in 4/18/8 scenarios. The paired normalized-objective difference was +0.00305 (95% interval [-0.00135, +0.00746], Wilcoxon p=0.308). Mean decision time increased by about 3.1 ms, with an interval spanning zero. Completion rate and fallback count were unchanged (2 fallbacks in each configuration).

## Interpretation

This 30-seed pilot provides no evidence that the sampled three-workload neighborhood improves solution quality under the fixed time budget. The point estimate was slightly worse, although the paired difference was not statistically significant. The feature remains optional for reproducibility and further research, but is not enabled in the default CA-QIS configuration. P-values are exploratory and unadjusted for multiple comparisons.

## Reproduction

Baseline:

    .\.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 30 --workloads 24 --annealing-time-budget-s 0.5 --annealing-restarts 1 --local-search-time-budget-s 0.02 --output results\restart_sensitivity_30seed_r1.csv

Three-workload moves enabled:

    .\.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 30 --workloads 24 --annealing-time-budget-s 0.5 --annealing-restarts 1 --local-search-time-budget-s 0.02 --enable-three-way-moves --output results\three_way_moves_30seed.csv

Paired CSV outputs are retained locally under results/ and are not committed.
