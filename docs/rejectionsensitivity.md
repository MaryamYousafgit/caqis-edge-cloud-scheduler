# Rejection-cost sensitivity study

## Research question

Does optimizer behavior change when the shared workload-rejection penalty is made cheaper or more expensive? This study tests whether the explicit-rejection results depend materially on the penalty magnitude.

## Experimental change

The priority-aware base rule is unchanged:

\[
P_{reject}(w) = 0.35 + 0.45\,p(w) + 0.20\,u(w)
\]

A positive multiplier is applied to the entire rule:

\[
P_{reject}^{(\lambda)}(w) = \lambda P_{reject}(w)
\]

The tested values are \(\lambda \in \{0.5, 1.0, 2.0\}\). The 1.0 setting is the reference within this experiment. A lower multiplier makes deferral cheaper relative to placement cost; a higher multiplier makes deferral more expensive. The ordering of workload classes and urgency values is unchanged.

This is a sensitivity analysis, not parameter learning. The multipliers are deliberate perturbations around the reference value; none is fitted to the results.

## Design

- 30 deterministic scenario seeds.
- 24 workloads per scenario.
- Four resource-demand levels: 1×, 2×, 3×, and 4× CPU and memory requests.
- Three rejection-penalty multipliers: 0.5×, 1×, and 2×.
- Three optimizers: CA-QIS (QUBO with classical simulated annealing), Genetic Algorithm, and MILP reference.
- Same generated workloads, nodes, and carbon inputs are reused across penalty settings for each seed and demand level.
- CA-QIS uses 100 annealing sweeps and up to 20 deterministic local-search iterations. A 60-second safety ceiling is retained; the fixed work limits determine stopping under the tested scenarios.

The full design contains 30 × 4 × 3 × 3 = 1,080 optimizer runs. Comparisons are paired by seed, demand level, and optimizer.

The earlier explicit-rejection experiment used a 0.5-second CA-QIS wall-clock budget. This sensitivity experiment uses fixed work to avoid machine-speed-dependent annealing stopping. Its 1.0× results are therefore the internal reference for this experiment, not an exact reproduction of the earlier time-limited CA-QIS run.

## Measures and interpretation

The primary outcomes are completion rate, explicit deferrals, total modeled operational carbon, and modeled carbon per completed workload. Decision time, p95 completion latency, modeled energy, and the workload classes selected for deferral are also recorded.

It is important to read total carbon and carbon per completed workload together. Rejecting more workloads can reduce total operational carbon simply because fewer workloads are executed. A lower carbon-per-completed-workload value is also not, by itself, evidence that the scheduler is more efficient: it may be selecting a smaller or easier subset of jobs. Completion and rejection counts must accompany carbon results.

The combined normalized objective includes the multiplier-dependent rejection penalty. Its values are not directly comparable across different multipliers as if they were the same fixed objective. The analysis therefore emphasizes operational outcomes rather than ranking penalty settings by the combined objective.

Carbon and energy remain simulator estimates based on modeled node power, runtime, and location-based carbon-intensity inputs. They are not physical measurements.

## Results

### CA-QIS outcomes by resource pressure

Means over 30 seeds are shown. Carbon per completed workload is in micrograms (µg) of estimated CO2e; total operational carbon is in milligrams (mg) per scenario.

| Demand | Penalty | Completion | Carbon per completed workload (µg) | Total carbon (mg/scenario) | Explicit deferrals |
|---|---:|---:|---:|---:|---:|
| Normal | 0.5× | 98.33% | 246 | 5.805 | 0.40 |
| Normal | 1× | 100.00% | 264 | 6.347 | 0.00 |
| Normal | 2× | 100.00% | 264 | 6.344 | 0.00 |
| High | 0.5× | 81.25% | 567 | 10.973 | 4.50 |
| High | 1× | 84.03% | 710 | 14.170 | 3.83 |
| High | 2× | 85.28% | 807 | 16.419 | 3.53 |
| Very high | 0.5× | 59.86% | 613 | 8.792 | 9.63 |
| Very high | 1× | 62.08% | 762 | 11.370 | 9.10 |
| Very high | 2× | 62.64% | 814 | 12.269 | 8.97 |
| Extreme | 0.5× | 50.00% | 740 | 8.903 | 12.00 |
| Extreme | 1× | 51.39% | 868 | 10.709 | 11.67 |
| Extreme | 2× | 51.94% | 1,018 | 12.669 | 11.53 |

At every demand level, the 0.5× setting produced lower total modeled carbon and lower carbon per completed workload than the 1× setting, but it also completed fewer workloads. At high demand, for example, total modeled carbon was about 22.6% lower than at 1×, while completion fell by 2.78 percentage points. This is a workload-admission trade-off, not a free carbon reduction.

The 2× setting generally completed slightly more work and produced fewer explicit deferrals than 1×, but its carbon estimates were higher. At high demand, completion increased by 1.25 percentage points and total modeled carbon increased by about 15.9%. The completion increase was not statistically significant after adjustment, while the total-carbon increase was.

### Average across the four demand levels

The following figures are unweighted averages across the four pressure levels and 30 seeds. They summarize this experiment's balanced design; they should not be interpreted as a deployment-wide expected value.

| Optimizer | Penalty | Completion | Carbon per completed workload (µg) | Decision time |
|---|---:|---:|---:|---:|
| CA-QIS | 0.5× | 72.36% | 542 | 1,601 ms |
| CA-QIS | 1× | 74.38% | 651 | 1,554 ms |
| CA-QIS | 2× | 74.97% | 726 | 1,546 ms |
| Genetic Algorithm | 0.5× | 69.90% | 485 | 476 ms |
| Genetic Algorithm | 1× | 73.19% | 642 | 466 ms |
| Genetic Algorithm | 2× | 73.89% | 750 | 469 ms |
| MILP | 0.5× | 71.32% | 463 | 59 ms |
| MILP | 1× | 75.28% | 643 | 99 ms |
| MILP | 2× | 76.28% | 730 | 147 ms |

The same broad trade-off appears across all three optimizers: lowering the rejection penalty tends to reduce completion and modeled carbon, while increasing it tends to increase completion and carbon. MILP remains the fastest optimizer in this experiment. CA-QIS has the highest decision overhead because the sensitivity run uses a fixed 100-sweep annealing budget.

No classical fallback was invoked in any of the 1,080 runs.

### Paired statistical findings for CA-QIS

Each alternative multiplier is paired with the 1× reference over the same 30 seeds. The following p-values are Wilcoxon signed-rank tests adjusted using Holm's method within each metric family.

**At 0.5× versus 1×:**

- Completion was lower by 1.67 percentage points at normal demand (adjusted p = 0.0089), 2.78 points at high demand (p = 0.0089), and 2.22 points at very high demand (p = 0.0075). The 1.39-point decrease at extreme demand was not significant after adjustment (p = 0.239).
- Total modeled operational carbon was lower at all four levels. The paired mean differences were −0.542 mg, −3.197 mg, −2.578 mg, and −1.807 mg per scenario, respectively. The adjusted p-values were 0.0265, 0.0010, 0.0005, and 0.0444.
- Carbon per completed workload was also lower at all four levels, with adjusted p-values of 0.0265, 0.0010, 0.0005, and 0.0403.
- Explicit deferrals increased significantly at normal, high, and very high demand. The difference at extreme demand was not significant after adjustment.

**At 2× versus 1×:**

- CA-QIS completion increased by 1.25 percentage points at high demand, but this did not meet the 0.05 threshold after adjustment (p = 0.0575). Differences at very high and extreme demand were also not significant.
- Total modeled operational carbon increased by 2.249 mg per scenario at high demand (adjusted p = 0.0137). The increases at very high and extreme demand were not significant after adjustment.
- Carbon per completed workload increased significantly at high demand (adjusted p = 0.0123) and extreme demand (p = 0.0403). The very-high-demand difference was not significant.
- Explicit deferrals decreased significantly at high demand (adjusted p = 0.0324), but not at the other two overloaded levels.

The statistical results support a real sensitivity to the penalty magnitude, especially at normal and high demand. They do not establish a single best penalty: lower values favor lower modeled carbon at the cost of rejecting more work, while higher values favor completion at the cost of higher modeled carbon.

### Which workloads were deferred?

The class-aware penalty biases the optimizer against rejecting higher-priority work, but it does not guarantee that safety-critical workloads will always be accepted. At high demand, CA-QIS deferred an average of 0.87 safety-critical workloads per scenario at 0.5×, 0.80 at 1×, and 0.80 at 2×. Capacity limits can still force the rejection of critical work. These weights are preferences in the objective, not hard priority guarantees.

## Figures

- [Completion rate](../figures/rejectionsensitivitycompletion.png)
- [Modeled carbon per completed workload](../figures/rejectionsensitivitycarbon.png)
- [Explicit deferrals](../figures/rejectionsensitivitydeferrals.png)
- [Decision time](../figures/rejectionsensitivitytime.png)

## Statistical method

The analysis reports means and 95% t-based confidence intervals. For each optimizer and demand level, the 0.5× and 2× settings are paired against the 1× reference by seed. Paired t-tests and Wilcoxon signed-rank tests are calculated; Holm adjustment is applied within each metric family. Non-significant results are not treated as proof of equivalence.

## Limitations

This remains a simulation study with synthetic scaled resource requests. Workload runtime and deadlines are not recalibrated as CPU and memory requests increase. The rejection multipliers are design choices, not weights learned from service-level agreements or operator preferences. There is no retry queue, deferred-job aging, repeated scheduling epoch, or preemption model. Those behaviors would be necessary to understand the long-term consequences of deferral.

The CA-QIS search uses a fixed number of sweeps for this sensitivity experiment, improving repeatability but increasing its decision time relative to the earlier 0.5-second wall-clock experiment. The 60-second safety ceiling is not intended as a real-time service guarantee.

## Reproduction

From the project root in PowerShell:

~~~powershell
.\\.venv\\Scripts\\python.exe experiments\\run_rejection_sensitivity.py --seeds 30 --workloads 24 --levels normal high very_high extreme --scales 0.5 1.0 2.0 --output results\\rejection_sensitivity_runs.csv
.\\.venv\\Scripts\\python.exe experiments\\analyze_rejection_sensitivity.py
.\\.venv\\Scripts\\ruff.exe check src tests experiments
.\\.venv\\Scripts\\python.exe -m pytest -q
~~~

The run-level data is results/rejection_sensitivity_runs.csv. The summary and paired statistical comparisons are results/rejection_sensitivity_summary.csv and results/rejection_sensitivity_tests.csv.
