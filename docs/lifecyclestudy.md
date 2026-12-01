# Deferred-work lifecycle study

## Why this experiment was added

The earlier scheduler experiments treated each workload batch as a one-off decision. That leaves an important gap: when capacity is unavailable, real systems often keep workloads waiting and reconsider them later. This study evaluates the scheduler over four consecutive epochs, with new jobs arriving in every epoch and previously deferred jobs staying in the queue.

The main question is whether CA-QIS's carbon-aware placement and rejection logic can manage delayed workloads better than the baselines without creating excessive wait time or scheduler overhead.

## Experimental setup

- 30 paired random seeds.
- Four scheduling epochs per scenario.
- 24 new jobs each epoch (96 workloads per lifecycle).
- Six policies: Round Robin, Minimum Completion Time, Carbon-Aware Greedy, Genetic Algorithm, CA-QIS hybrid, and MILP reference.
- Same arrival stream and carbon base per seed across policies.
- CPU and memory capacities of the four-node synthetic cluster scaled to 50% to create contention.
- Regional carbon intensity multipliers by epoch: 0.85, 1.20, 0.65, 1.05.
- Queue aging factor 0.15: the deadline used by the scheduling policy is divided by (1 + 0.15 × prior deferrals); original deadlines remain in the workload record.
- Jobs can be deferred up to three times, then expire; jobs still unserved at the last epoch expire at the horizon.
- CA-QIS fixed-work: 80 annealing sweeps and up to 12 local-search iterations. GA: population 24, 30 generations. MILP: 5-second time limit per epoch.

Each policy sees the same lifecycle rules. New workload arrivals are deterministic for a seed and epoch. The policy is run separately over each epoch's current queue. Assigned jobs are counted as completed based on modeled placement latency; there is no actual container execution. Capacity resets each epoch because the simulator assumes jobs complete within that epoch.

## Results

The main experiment contains 180 policy-lifecycle runs (30 seeds × 6 policies), representing 720 scheduling decisions. Values below are averages across the 30 seeds.

| Policy | Completion | Expired | Mean deferrals/job | Starvation proxy | Mean service time (epochs) | Total modeled carbon (g CO2e) | Total decision time (ms) |
|---|---:|---:|---:|---:|---:|---:|
| Round Robin | 83.30% | 16.70% | 0.425 | 11.53% | 0.06083 | 6.50 |
| Minimum Completion Time | 81.70% | 18.30% | 0.468 | 12.47% | 0.07004 | 6.19 |
| Carbon-Aware Greedy | 81.70% | 18.30% | 0.468 | 12.47% | 0.07004 | 5.82 |
| Genetic Algorithm | 82.99% | 17.01% | 0.435 | 11.11% | 0.06561 | 998.00 |
| CA-QIS Hybrid | 86.84% | 13.16% | 0.340 | 8.13% | 0.06278 | 10,883.18 |
| MILP Reference | 87.92% | 12.08% | 0.314 | 8.37% | 0.06041 | 1,328.98 |

The starvation proxy is the fraction of workloads that were deferred at least twice. It is a simple indicator of repeated waiting, not a guarantee that no job starves. Mean service time is calculated only for completed workloads and counts epochs from arrival through assignment.

### Confidence intervals

The CA-QIS mean completion rate was 86.84% (95% t-based CI: 85.76%–87.92%). Its total modeled carbon averaged 0.06278 g CO2e per 96-workload lifecycle (95% CI: 0.05902–0.06654 g). Its cumulative decision time averaged 10,883 ms (95% CI: 10,301–11,465 ms). Confidence intervals are calculated across seed-level results.

### Paired comparisons

Wilcoxon signed-rank tests compare CA-QIS with Carbon-Aware Greedy, GA, and MILP using paired seeds. Holm adjustment is applied across the three comparisons within each metric family.

- **Completion:** CA-QIS completed 5.14 percentage points more workloads than Carbon-Aware Greedy (adjusted p = 4.66e-6) and 3.85 points more than GA (adjusted p = 4.66e-6). It completed 1.08 points fewer than MILP (adjusted p = 5.43e-5).
- **Carbon:** CA-QIS modeled carbon was 10.36% lower than Carbon-Aware Greedy (adjusted p = 0.000332). Its 4.31% reduction relative to GA was not significant after adjustment (p = 0.0768). CA-QIS modeled carbon was 3.93% higher than MILP; this difference was not significant (p = 0.109).
- **Repeated deferrals:** CA-QIS had 0.128 fewer deferrals per job than Greedy and 0.095 fewer than GA (both adjusted p < 0.00001). It had 0.026 more than MILP (adjusted p = 0.000265).
- **Starvation proxy:** CA-QIS was lower than Greedy by 4.34 percentage points and lower than GA by 2.99 points (adjusted p < 0.00001 for both). The difference from MILP (0.24 points lower) was not significant (adjusted p = 0.237).
- **Time to service:** CA-QIS had slightly higher mean service time than Greedy (difference +0.018 epochs; adjusted p = 0.0133), no statistically significant difference from GA (p = 0.371), and was slower than MILP by +0.037 epochs (adjusted p = 0.000238).
- **Decision overhead:** CA-QIS required substantially more scheduling time than each comparator (adjusted p < 0.00000001 in the paired tests). The mean CA-QIS time was about 10.9 seconds per lifecycle, compared with roughly 1.0 seconds for GA, 1.33 seconds for MILP, and a few milliseconds for the simple baselines.

## Interpretation

CA-QIS improved the proportion of workloads served and reduced repeated deferrals compared with the carbon-aware greedy and genetic baselines in this particular overloaded lifecycle scenario. Its total modeled carbon was also lower than Greedy, while its carbon difference from GA was not statistically reliable. MILP remained the strongest reference in completion, carbon, deferral count, and mean service time, although its decision time was variable and much higher than the simple policies.

The CA-QIS results suggest a carbon/completion trade-off is not inevitable in this tested condition: it completed more jobs than Greedy and GA while producing lower modeled carbon. However, it did not outperform MILP and its decision overhead was much higher. The measured scheduling time is important for a resource-constrained system; a roughly 11-second lifecycle decision overhead could be undesirable for latency-sensitive scheduling.

The lower starvation proxy is encouraging, but it should not be interpreted as a formal starvation-prevention guarantee. The model uses aging and a finite retry horizon, and expiration is possible. Further experiments should test different aging factors, arrival rates, capacity levels, epoch durations, and explicit priority-aware admission rules.

## Figures

- [Total carbon](../figures/lifecyclecarbon.png)
- [Completion rate](../figures/lifecyclecompletion.png)
- [Deferrals](../figures/lifecycledeferrals.png)
- [Starvation proxy](../figures/lifecyclestarvation.png)
- [Mean service time](../figures/lifecyclewait.png)
- [Decision overhead](../figures/lifecycletime.png)

## Reproducibility and artifacts

Runner: `experiments/run_lifecycle_study.py`

Analyzer: `experiments/analyze_lifecycle_study.py`

Committed result tables:
- `results/lifecycle_summary.csv` — per-seed, per-policy lifecycle summaries
- `results/lifecycle_workloads.csv` — 17,280 individual workload lifecycle records
- `results/lifecycle_policy_summary.csv` — policy averages, standard deviations, and 95% confidence intervals
- `results/lifecycle_tests.csv` — paired Wilcoxon tests with Holm adjustment

Run from the repository root:

```powershell
.\.venv\Scripts\python.exe experiments\run_lifecycle_study.py --seeds 30 --epochs 4 --arrivals 24 --capacity-factor 0.5
.\.venv\Scripts\python.exe experiments\analyze_lifecycle_study.py
```

## Limitations

This is a controlled simulation, not a production orchestrator. Workloads are treated as completed after assignment using modeled latency; no persistent jobs, real execution, or node reservations are carried between epochs. The 50% capacity factor is a deliberately constrained scenario, not a claim about a real cluster. Carbon-intensity changes are synthetic multipliers rather than a real time-series replay. The results cannot establish production reliability or measured environmental benefit.
