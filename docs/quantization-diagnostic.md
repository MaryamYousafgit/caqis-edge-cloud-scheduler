# Resource Quantization and Numerical Stability

## Problem identified

The QUBO capacity constraints conservatively round each workload's CPU and memory demand upward and each node's capacity downward. This is safe against false-feasible placements, but a coarse quantum can exclude assignments that satisfy the original continuous-valued capacity limits used by the independent validator, GA, and MILP.

A diagnostic replayed the 100 paired Azure-trace scenarios used by the optimizer comparison. With the earlier 0.01-core / 0.01-GB quantization, 29 of the 100 MILP-reference plans exceeded at least one quantized node-resource limit even though the plans passed the original continuous capacity constraints. The maximum observed quantization overage was 0.16 resource units.

## Trace-specific exact units

The processed Azure sample stores CPU and memory requests on rational grids. For this dataset, the following resource units represented the sampled values without rounding loss in the 100-scenario diagnostic:

- CPU: 1/65 core
- Memory: 1/1125 GB

With these separate quanta, none of the 100 reference plans violated the encoded CPU or memory limits. This is a dataset-specific choice, not a universal default for arbitrary traces. The experiment runner exposes both values as command-line options and records them in every result row.

The independent continuous-valued validator remains mandatory. Quantization is not a substitute for validation.

## Numerical stability correction

Fine resource units increase integer capacity values and therefore increase the magnitude of expanded QUBO penalty coefficients. The previous matrix-dot-product energy calculation could subtract very large, nearly equal terms when comparing feasible placements.

The energy evaluator now computes the placement objective and squared constraint residuals directly. It restores the omitted constant terms mathematically, so the minimizer is unchanged while feasible-state energy comparisons avoid catastrophic cancellation. Feasible annealing and local-search moves compare these stable energy values rather than relying on cancellation-prone incremental matrix deltas.

Regression tests verify that the stable energy differs from the stored matrix quadratic form only by the expected constant offset, and that a feasible warm start using the trace-specific resource units has zero constraint penalty.

## Reproduction

Run the diagnostic and 100-seed benchmark with the following commands from the project root:

    .\.venv\Scripts\python.exe experiments\diagnose_quantization_gap.py
    .\.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 100 --workloads 24 --annealing-time-budget-s 0.5 --local-search-time-budget-s 0.02 --output results\trace_driven_100seed_2025_exact_quantum_stable.csv

The runner defaults to the trace-specific units above. To reproduce a coarser-quantization comparison, pass --cpu-quantum-cores 0.01 --memory-quantum-gb 0.01.

## Interpretation limits

The diagnostic establishes that coarse quantization excluded some reference placements in this sampled experiment. It does not establish that quantization explains the entire CA-QIS versus MILP/GA objective gap. The stable-energy 100-seed benchmark is required to measure the effect on scheduler quality and runtime. The result remains a simulation using trace-derived requests and modelled execution, network, and power values.


## Paired 100-seed benchmark after the correction

Both quantization settings were rerun with the same stable-energy implementation, 100 paired seeds, 24 workloads per scenario, a 500 ms annealing budget, and a 20 ms local-search budget. All other model settings were held constant.

| CA-QIS setting | Estimated carbon per completed workload | Normalized placement objective | Decision time | Completion rate |
|---|---:|---:|---:|---:|
| Coarse: 0.01 CPU / 0.01 GB | 0.000209076 gCO2e | 2.39770 | 541.05 ms | 99.833% |
| Trace-specific: 1/65 CPU / 1/1125 GB | **0.000203449 gCO2e** | **2.38269** | 551.07 ms | 99.833% |

The trace-specific setting reduced estimated carbon by about 2.69% relative to coarse quantization. The paired mean carbon difference (trace-specific minus coarse) was -5.63e-6 gCO2e per completed workload, with a 95% paired t interval of [-9.81e-6, -1.45e-6] and Wilcoxon signed-rank p=0.000297. Across paired seeds, trace-specific quantization improved carbon in 26, tied in 67, and worsened it in 7. Completion rate was unchanged.

The paired normalized-objective mean difference was -0.0150 (95% paired t interval [-0.0307, 0.00072]; Wilcoxon p=0.000415). Mean decision time increased by approximately 10 ms; its paired t interval included zero. CA-QIS used the optimizer in 97/100 scenarios and classical fallback in 3/100.

### Remaining optimizer gap

With trace-specific quantization, CA-QIS still did not outperform the stronger references:

| Policy | Estimated carbon per completed workload | Mean decision time |
|---|---:|---:|
| MILP reference | 0.000174694 gCO2e | 11.17 ms |
| Genetic Algorithm | 0.000176967 gCO2e | 289.28 ms |
| CA-QIS, trace-specific quantization | 0.000203449 gCO2e | 551.07 ms |
| Carbon-aware Greedy | 0.000302256 gCO2e | 1.14 ms |

CA-QIS was better than greedy, but its mean carbon remained higher than both MILP and GA. The paired CA-QIS-minus-GA carbon difference was +2.65e-5 gCO2e (95% paired t interval [+1.67e-6, +5.13e-5], Wilcoxon p=1.76e-9). Against MILP, the difference was +2.88e-5 gCO2e (95% paired t interval [+3.70e-6, +5.38e-5], Wilcoxon p=3.51e-8).

On normalized placement objective, CA-QIS matched MILP in 56/100 scenarios and was worse in 44; it did not beat MILP in this sample. It matched GA in 57/100, was worse in 42, and better in one. Thus, correcting quantization improves the fairness and representability of the QUBO search but does not close the optimizer-quality or runtime gap. P-values are exploratory and unadjusted for multiple comparisons.

The paired CSV outputs are local under results/ and are not committed: trace_driven_100seed_2025_exact_quantum_stable.csv and trace_driven_100seed_2025_coarse_quantum_stable.csv.
