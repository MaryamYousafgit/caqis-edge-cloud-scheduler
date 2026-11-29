# Edge capacity study

## Why this experiment matters

The previous experiments changed the number of jobs and the amount of time available to schedule them. This study changes the edge nodes themselves. Edge resources are often much smaller than cloud resources, so the same workload can be feasible in one setting and difficult to place in another.

## Research question

How does reducing or increasing edge node CPU and memory capacity affect scheduling quality, workload completion, and the time each policy spends making a decision?

## Design

We use 30 paired seeds and 24 workloads per scenario. Each seed produces one base synthetic scenario; its workloads and carbon signal are reused across capacity settings. Only the CPU and memory capacity of the two edge nodes are changed.

| Setting | Edge CPU and memory capacity |
|---|---:|
| Very low | 0.25 times baseline |
| Low | 0.5 times baseline |
| Baseline | 1.0 times baseline |
| High | 1.5 times baseline |

Regional and cloud node capacities remain unchanged. Workload requests, simulated runtime, network estimates, carbon signal, deadline rules, and policy settings are held constant within each seed.

Six policies are compared: Round Robin, Minimum Completion Time, Carbon-Aware Greedy, Genetic Algorithm, CA-QIS Hybrid, and MILP Reference. The hybrid uses a 0.5-second annealing budget. The genetic algorithm uses 40 individuals and 60 generations; the MILP reference has a five-second limit.

The full study contains 30 seeds x 4 capacity settings x 6 policies = 720 policy runs.

## Results

Carbon is shown in micrograms (µg) of model-estimated CO2e per completed workload. The original metric is in grams; the conversion is only for easier reading. All energy and carbon values are simulation estimates.

### Mean estimated carbon

Figures: [carbon comparison](../figures/edge_capacity_carbon.png), [completion rate](../figures/edge_capacity_completion.png), and [decision time](../figures/edge_capacity_decision_time.png).

| Edge capacity | CA-QIS | Genetic algorithm | MILP | Greedy | Round Robin |
|---|---:|---:|---:|---:|---:|
| Very low (0.25x) | 272.1 | 271.9 | 271.2 | 318.8 | 526.4 |
| Low (0.5x) | 269.5 | 268.2 | 265.8 | 334.4 | 543.7 |
| Baseline (1.0x) | 264.5 | 264.0 | 262.7 | 326.3 | 473.9 |
| High (1.5x) | 264.2 | 263.7 | 261.5 | 323.6 | 421.3 |

### CA-QIS completion and decision time

| Edge capacity | Completion | Mean decision time |
|---|---:|---:|
| Very low | 100% | 545 ms |
| Low | 100% | 612 ms |
| Baseline | 100% | 611 ms |
| High | 100% | 606 ms |

CA-QIS completed all workloads in every capacity setting. The carbon-aware greedy policy averaged 99.31% completion in the very-low-capacity setting and 99.44% in the other three settings. Genetic Algorithm and MILP also completed all workloads in these scenarios.

The CA-QIS carbon estimate rose from 264.5 µg at baseline capacity to 272.1 µg at the very-low setting (about 2.9%). The result was not a large change. Increasing edge capacity from baseline to 1.5x changed its average only slightly. The Round Robin estimate varied more substantially, but it also did not move in a simple monotonic pattern across the profiles.

### Statistical comparisons

CA-QIS was consistently lower in estimated carbon than Carbon-Aware Greedy. After Holm adjustment, the paired Wilcoxon comparison was statistically significant at the low, baseline, and high settings. At very-low capacity, the adjusted p-value was about 0.00011, which also passed the 0.05 significance threshold.

The carbon difference between CA-QIS and the Genetic Algorithm was not statistically significant in any capacity setting. CA-QIS was higher than MILP in the low, baseline, and high settings after Holm adjustment, but not in the very-low setting. These findings do not support a claim that CA-QIS is the best carbon optimizer.

### Scheduling overhead

Mean CA-QIS decision time was around 545 to 612 ms. This was about 2.5 times the genetic algorithm's decision time in the low, baseline, and high settings, and about 5.8 times in the very-low setting. Compared with MILP, CA-QIS took substantially longer: approximately 10 to 18 ms for MILP versus 545 to 612 ms for CA-QIS.

This overhead matters. In a real edge scheduler, the time spent searching for a placement would itself need to be justified by the carbon or quality improvement.

## Interpretation

The results are more useful as a limitation than as a victory claim. Under these workloads, even a severe reduction in edge capacity did not change CA-QIS completion rate, and its carbon estimate moved only modestly. The workload mix may not be difficult enough to expose a strong capacity-related effect. CA-QIS also did not clearly beat the Genetic Algorithm, and MILP remained slightly better in estimated carbon in most settings.

The next experiment should make resource pressure more explicit, for example by testing larger batches, memory-heavy workloads, or workloads whose individual resource demands are close to edge capacity. We should not make the present results stand in for those harsher conditions.

## Statistical method

Each seed is paired across capacity settings and policies. We report mean estimates and 95% t-based confidence intervals. CA-QIS is compared with carbon-aware greedy, genetic algorithm, and MILP using paired t-tests and Wilcoxon signed-rank tests. Holm adjustment is applied across the comparison family for each metric.

## Reproducibility

From the project root, run:

```powershell
python experiments/run_edge_capacity_study.py --seeds 30 --workloads 24
python experiments/run_edge_capacity_study.py --seeds 30 --workloads 24 --levels very_low --output results/edge_capacity_very_low.csv
python experiments/analyze_edge_capacity_study.py
```

Run-level data and summaries are saved under `results/`; figures are saved under `figures/`. To make this experiment inspectable, its two run-level CSV files, summary table, and paired-test table are committed to the repository. Other experiment outputs remain local unless selected for sharing.

## Limitations

These are controlled synthetic scenarios. The capacity factors are experimental settings rather than measurements of real devices. Carbon and energy metrics remain estimates, and the experiment cannot establish production performance or quantum advantage. The small carbon differences should be interpreted with their confidence intervals and paired tests, not as universal improvements.
