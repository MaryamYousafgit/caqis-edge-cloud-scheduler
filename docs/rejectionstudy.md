# Explicit workload rejection study

## Why this follow-up was needed

The original [resource-pressure study](resourcepressurestudy.md) showed that CA-QIS, the Genetic Algorithm, and MILP all switched to a Carbon-Aware Greedy fallback when aggregate CPU or memory demand exceeded cluster capacity. Their overloaded results therefore did not show how the three optimizers would behave if they could decide which workloads to defer.

This follow-up adds an explicit defer/reject decision to all three optimization formulations. The earlier experiment and its raw results are preserved as the baseline.

## Shared rejection cost

Each workload with at least one individually feasible placement now has two kinds of decision available: place it on exactly one feasible node, or defer it. A deferred workload incurs the same dimensionless penalty in QUBO, Genetic Algorithm, and MILP.

The implemented penalty is:

\[
P_{reject}(w) = 0.35 + 0.45\,p(w) + 0.20\,u(w)
\]

The class weight \(p(w)\) is 2.0 for safety_critical, 1.25 for interactive, and 0.65 for batch. Unrecognized classes use 1.0. Urgency \(u(w)\) is the fastest known runtime-plus-network estimate divided by the deadline, capped at 1.0. It is a scheduling preference, not a probability or an SLA guarantee.

This rule gives critical work a higher rejection cost than interactive work, and interactive work a higher rejection cost than batch work. It also makes a workload with a tighter estimated deadline more expensive to defer. The values are explicit design parameters and need calibration against a real service's priorities before deployment.

The placement objective remains the normalized weighted carbon, latency, and energy cost. The rejection cost is added to that objective. Hard CPU and memory constraints remain hard constraints; the penalty does not permit resource overcommitment. Workloads with no individually feasible node remain marked as individually infeasible rather than being treated as optimizer rejections.

### Optimizer changes

- **QUBO / CA-QIS:** a rejection bit is added for each workload with placement candidates. The one-hot constraint covers all feasible node choices plus the reject choice. The feasible annealer can change a placement into a rejection, restore a rejected workload, and exchange an assigned workload with a rejected one. Independent validation and the safe fallback remain enabled.
- **Genetic Algorithm:** a genome can use a rejection state. Its fitness includes the shared rejection cost as well as a separate large penalty for capacity violations.
- **MILP:** each eligible workload receives a binary rejection variable. The assignment constraint requires exactly one feasible node placement or one rejection decision.

The run metrics now report the number of unassigned workloads, explicit rejection penalty cost, and combined normalized objective separately. This avoids hiding a rejection decision inside the carbon metric.

## Experimental design

The revised run repeats the same 30 seeds, 24 workloads per scenario, four resource-demand multipliers, and six scheduling policies used in the baseline:

| Setting | CPU and memory request multiplier |
|---|---:|
| Normal | 1× |
| High | 2× |
| Very high | 3× |
| Extreme | 4× |

This gives 30 × 4 × 6 = 720 policy runs. Each revised scenario is paired with the baseline scenario using the same seed and demand level. The workload, deadline, runtime, network, node, and carbon inputs are therefore held constant between the two versions.

The revised run-level data is results/resource_pressure_rejection_runs.csv. The baseline is results/resource_pressure_runs.csv. The analysis creates resource_pressure_rejection_summary.csv, resource_pressure_rejection_tests.csv, and resource_pressure_baseline_comparison.csv, plus three figures. The run scripts are:

- experiments/run_resource_pressure.py
- experiments/analyze_resource_pressure_rejection.py
- experiments/compare_resource_pressure_baseline.py

## Results

### Completion, modeled carbon, and decision time

The table reports the mean over 30 seeds. Carbon is shown in micrograms (µg) of model-estimated CO2e per completed workload; the stored metric is in grams. Decision time is the end-to-end scheduling decision time.

| Demand | Policy | Completion | Carbon (µg / completed workload) | Decision time |
|---|---|---:|---:|---:|
| Normal | CA-QIS | 100.00% | 265 | 618 ms |
| Normal | Genetic Algorithm | 100.00% | 270 | 441 ms |
| Normal | MILP | 100.00% | 263 | 15 ms |
| High | CA-QIS | 84.58% | 743 | 591 ms |
| High | Genetic Algorithm | 81.81% | 710 | 487 ms |
| High | MILP | 84.44% | 698 | 111 ms |
| Very high | CA-QIS | 62.64% | 780 | 552 ms |
| Very high | Genetic Algorithm | 60.42% | 726 | 508 ms |
| Very high | MILP | 63.61% | 747 | 130 ms |
| Extreme | CA-QIS | 52.36% | 924 | 543 ms |
| Extreme | Genetic Algorithm | 50.56% | 863 | 563 ms |
| Extreme | MILP | 53.06% | 865 | 160 ms |

No optimizer invoked its classical fallback in any of the 120 runs per optimizer (360 runs total across CA-QIS, Genetic Algorithm, and MILP). All three now produced valid schedules with explicit deferrals at overloaded demand levels. The other three baseline policies continued to produce partial schedules directly.

### Comparison with the original CA-QIS fallback

The most direct comparison is the old CA-QIS implementation against the revised CA-QIS implementation, paired by the same 30 seeds:

| Demand | Baseline completion | Revised completion | Improvement | Holm-adjusted Wilcoxon p |
|---|---:|---:|---:|---:|
| Normal | 100.00% | 100.00% | 0.00 pp | 1.000 |
| High | 76.25% | 84.58% | +8.33 pp | 0.000149 |
| Very high | 56.25% | 62.64% | +6.39 pp | 0.000053 |
| Extreme | 46.25% | 52.36% | +6.11 pp | 0.000309 |

The completion improvement is consistent across the paired seeds: no seed had a lower CA-QIS completion rate after the change. The adjusted tests support a real improvement in this simulated workload set. At the overloaded levels, the earlier CA-QIS result was the greedy fallback, whereas the revised result comes from the QUBO-based optimizer with explicit rejection decisions.

The carbon result is less conclusive. The revised CA-QIS mean carbon per completed workload was higher at high and very high demand, and lower at extreme demand, but none of these paired carbon differences was statistically significant after Holm adjustment. The change therefore supports a completion improvement, not a demonstrated carbon reduction. Decision time increased by approximately 28–58 ms relative to the old CA-QIS path, which was already spending time on optimization before falling back.

### Comparison with the other optimizers

Against the revised Genetic Algorithm, CA-QIS had a higher mean completion rate by 2.78 percentage points at high demand, 2.22 points at very high demand, and 1.81 points at extreme demand. These differences remained significant after Holm adjustment in this experiment.

Against MILP, CA-QIS and MILP had similar completion at high and extreme demand. At very high demand, CA-QIS was lower by about 0.97 percentage points; the unadjusted Wilcoxon result did not remain significant after Holm adjustment. MILP had the highest mean completion at very high and extreme demand.

The carbon comparison does not show a CA-QIS advantage over the two optimizers. At normal demand, MILP's modeled carbon was slightly lower than CA-QIS, and the paired difference remained significant after Holm adjustment. At overloaded demand, the carbon differences between CA-QIS, GA, and MILP were not significant after adjustment. CA-QIS also retained higher decision overhead than MILP and, in most settings, the Genetic Algorithm.

These findings do not establish that CA-QIS is the best optimizer. They show that explicit rejection removes the earlier fallback bottleneck and improves completion relative to the old CA-QIS behavior, while MILP remains a strong reference and carbon benefits remain unproven.

## Figures

- [Modeled carbon per completed workload](../figures/resourcepressurerejectioncarbon.png)
- [Workload completion rate](../figures/resourcepressurerejectioncompletion.png)
- [Scheduling decision time](../figures/resourcepressurerejectiontime.png)

## Statistical analysis

The revised study reports means and 95% t-based confidence intervals. CA-QIS is paired by seed against Carbon-Aware Greedy, Genetic Algorithm, and MILP for each resource-pressure level. Paired t-tests and Wilcoxon signed-rank tests are included, with Holm adjustment within each metric family.

The baseline comparison pairs each revised run with the original run having the same seed, demand level, and policy. It reports paired differences, 95% confidence intervals, paired tests, and Holm-adjusted p-values. A zero or non-significant difference is not presented as proof of equivalence.

## Limitations and interpretation

This remains a simulation study. CPU and memory demands are scaled while runtime and deadlines are held fixed. Node power, runtime, network delay, and carbon intensity are modeled inputs. Carbon values are estimates, not measurements from physical devices. The workload and carbon datasets are not a geographically matched live deployment.

The rejection-cost weights are explicit experimental design choices. They are not learned from service-level agreements or validated against operator preferences. There is no retry queue, deferred-job aging, multi-epoch admission control, or preemption model yet. A production scheduler would need to define what happens after a job is deferred and how long it may wait.

The result should therefore be read narrowly: in this simulator, explicit priority-aware rejection lets the three optimizers return valid partial schedules instead of falling back under aggregate overload. CA-QIS completion improves relative to its earlier fallback behavior, but MILP remains competitive, carbon improvements are inconclusive, and CA-QIS scheduling overhead remains substantial.

## Reproduction

From the project root in PowerShell:

~~~powershell
.\\.venv\\Scripts\\python.exe -m pytest -q
.\\.venv\\Scripts\\ruff.exe check src tests experiments
.\\.venv\\Scripts\\python.exe experiments\\run_resource_pressure.py --seeds 30 --output results\\resource_pressure_rejection_runs.csv
.\\.venv\\Scripts\\python.exe experiments\\analyze_resource_pressure_rejection.py
.\\.venv\\Scripts\\python.exe experiments\\compare_resource_pressure_baseline.py
~~~

The baseline run and its original report are retained unchanged so the before-and-after comparison can be reproduced.
