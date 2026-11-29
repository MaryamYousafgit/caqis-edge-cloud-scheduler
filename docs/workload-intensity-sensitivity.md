# Workload-Intensity Sensitivity Study (30 Paired Seeds)

## Purpose
This study evaluates how the scheduler's behavior changes as the batch grows from 12 to 48 trace-derived VM workloads. It complements the deadline-slack study by varying workload count while keeping the model and algorithm configuration fixed.

## Design
- Four batch sizes: 12, 24, 36, and 48 workloads.
- 30 seed IDs per batch size (seed IDs 1–30).
- Six scheduling policies: Round Robin, Minimum Completion Time, Carbon-Aware Greedy, Genetic Algorithm, CA-QIS hybrid, and MILP reference.
- Each seed uses a deterministic trace sample and a common carbon timestamp for all policies within that batch size.
- The same seed IDs are reused across batch sizes. The sampled workload count changes; this is a workload-scale comparison, not a paired comparison of identical full workload sets.
- Four modeled nodes (two edge, two cloud) across DE/FR zones. Node capacities/power, network latency, execution runtime, and deadline assumptions remain simulation parameters.
- CA-QIS uses the previously established objective weights and search settings. Policy code and configuration are not altered for this sweep.

The full experiment includes 120 scenarios (30 seeds × 4 batch sizes) and 720 policy runs. Raw CSVs and the summary/statistical CSVs are local under `results/` and are ignored by Git. The runner/analyzer and paper-ready plots are version-controlled.

## Results

### Mean carbon per completed workload
<small>Carbon is model-derived, not measured.</small>

| Workload count | Round Robin | Min. completion | Carbon greedy | GA | CA-QIS | MILP |
|---:|---:|---:|---:|---:|---:|
| 12 | 0.000670 | 0.000651 | 0.000151 | 0.000151 | 0.000146 |
| 24 | 0.000674 | 0.000579 | 0.000339 | 0.000207 | 0.000206 |
| 36 | 0.000572 | 0.000544 | 0.000529 | 0.000335 | 0.000325 |
| 48 | 0.000437 | 0.000481 | 0.000485 | 0.000419 | 0.000416 |

Units: gCO2e per completed workload, in model-derived estimate units.

### CA-QIS mean completion rate and decision time

| Workload count | Completion rate | Decision time (ms) |
|---:|---:|---:|
| 12 | 100.00% | 509.67 |
| 24 | 99.58% | 565.82 |
| 36 | 99.26% | 615.25 |
| 48 | 97.08% | 598.67 |

### Statistical comparison
Paired comparisons use CA-QIS minus the named comparator, paired by seed. Negative carbon differences favor CA-QIS. Both paired t-tests and Wilcoxon signed-rank tests are reported. Holm adjustment is applied separately within each metric across the 12 size/comparator comparisons. Carbon values below are means with 95% paired t confidence intervals.

| Size | Comparator | Mean difference | 95% CI | Holm t p | Holm Wilcoxon p |
|---:|---|---:|---|---:|---:|
| 12 | Greedy | ~0 | ~0 | — | 1.000 |
| 12 | GA | ~0 | ~0 | — | 1.000 |
| 12 | MILP | +0.00000465 | [-0.00000486, +0.00001415] | 0.750 | 0.952 |
| 24 | Greedy | -0.00012188 | [-0.00018736, -0.00005641] | 0.00606 | 0.01996 |
| 24 | GA | +0.00000972 | [-0.00000825, +0.00002770] | 0.750 | 0.08751 |
| 24 | MILP | +0.00001076 | [-0.00000799, +0.00002951] | 0.750 | 0.07031 |
| 36 | Greedy | -0.00016355 | [-0.00022629, -0.00010081] | 0.000101 | 0.000147 |
| 36 | GA | +0.00002975 | [+0.00000240, +0.00005710] | 0.204 | 0.00733 |
| 36 | MILP | +0.00004030 | [+0.00001166, +0.00006895] | 0.05955 | 0.000200 |
| 48 | Greedy | -0.00004713 | [-0.00008328, -0.00001098] | 0.08681 | 0.07031 |
| 48 | GA | +0.00001831 | [-0.00000165, +0.00003828] | 0.283 | 0.01996 |
| 48 | MILP | +0.00002192 | [+0.00000099, +0.00004284] | 0.204 | 0.01996 |

Interpretation of tests: for identical results at 12 workloads, p-values for the carbon metric are not informative. The two non-identical paired tests can disagree; this is shown transparently. At 24, CA-QIS is significantly lower-carbon than greedy after Holm correction, but the evidence for a difference against GA/MILP is mixed across tests and does not survive the Holm-adjusted paired-t tests. At 36, CA-QIS is clearly lower-carbon than greedy; it is higher than GA and MILP, with Wilcoxon evidence after correction (paired t against MILP is weaker after correction). At 48, CA-QIS is lower than greedy in mean carbon but adjusted p-values are borderline/non-significant, while GA and MILP are lower in mean carbon; Wilcoxon adjusted tests indicate differences, but paired-t adjusted results do not. Interpret effect sizes and confidence intervals together, not p-values alone.

## Key finding
The carbon benefit of CA-QIS relative to the simple carbon-aware greedy baseline grows at the 24- and 36-workload conditions, but it is not a consistent win against the GA or MILP references. At all tested batch sizes, CA-QIS has substantial scheduling decision-time overhead—roughly 0.51–0.62 seconds—compared with GA (roughly 0.06–0.19 seconds) and MILP (roughly 0.002–0.014 seconds. These costs matter for an edge scheduler. This is a critical negative/limiting result: the current hybrid search is not established as the best policy at larger batch sizes, and the decision-time overhead motivates adaptive optimizer selection or bounded classical fallback rather than unconditional CA-QIS invocation.

## Figures
![Estimated carbon per completed workload across batch sizes](../figures/workload_scale_carbon.png)
![Completion rate across batch sizes](../figures/workload_scale_completion.png)
![Decision time across batch sizes](../figures/workload_scale_decision_time.png)

## Reproduction
From repository root, after required local processed trace and carbon files are available:

```powershell
.\.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 30 --workloads 12 --output results\trace_driven_workload_scale_30seed_12.csv
.\.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 30 --workloads 24 --output results\trace_driven_workload_scale_30seed_24.csv
.\.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 30 --workloads 36 --output results\trace_driven_workload_scale_30seed_36.csv
.\.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 30 --workloads 48 --output results\trace_driven_workload_scale_30seed_48.csv
.\.venv\Scripts\python.exe experiments\analyze_workload_scale.py
```

## Validity limits
- These are simulator results, not measurements from live edge/cloud hardware.
- Azure VM demands and DE/FR carbon observations are geographically unmatched.
- Carbon intensity is location-based, hourly, and does not represent marginal emissions.
- Runtime, network latency, node capacities/power and deadline behavior are modeled.
- All batch sizes reuse the same seed identifiers and finite processed trace sample. Workload samples differ by batch size; do not claim the same exact workload list across all sizes.
- The experiment samples from a fixed processed 10,000-row trace sample, not the entire Azure population.
- The six policy comparison and model assumptions limit generalization to real clusters.
