# Workload-size experiment

## Why we ran this test

We wanted to see how the scheduler behaves when it has more jobs to place. A small batch may be easy to schedule, but a larger batch can create more competition for CPU, memory, deadlines, and lower-carbon nodes. We tested four batch sizes while keeping the scheduler settings the same.

## How the experiment was set up

- Batch sizes: 12, 24, 36, and 48 workloads.
- 30 random seeds at each size (120 scenarios in total).
- Six policies per scenario, making 720 policy runs.
- The same seed numbers were reused for each batch size. The actual workload sets grow with batch size, so this is not a comparison of identical job lists across all four sizes.
- Four simulated nodes across the Germany (DE) and France (FR) carbon regions: two edge and two cloud nodes.
- Workload CPU and memory requests came from the Azure trace sample. Execution times, network delays, power, and deadlines were simulated.

## Results

Carbon is estimated by the simulator. These figures are not measured emissions.

### Carbon estimate per completed workload

| Batch size | Round Robin | Min. completion | Greedy | GA | CA-QIS | MILP |
|---:|---:|---:|---:|---:|---:|---:|
| 12 | 0.000670 | 0.000651 | 0.000151 | 0.000151 | 0.000151 | 0.000146 |
| 24 | 0.000674 | 0.000579 | 0.000339 | 0.000207 | 0.000217 | 0.000206 |
| 36 | 0.000572 | 0.000544 | 0.000529 | 0.000335 | 0.000365 | 0.000325 |
| 48 | 0.000437 | 0.000481 | 0.000485 | 0.000419 | 0.000438 | 0.000416 |

*Estimated gCO2e per completed workload; values depend on the simulation's power and runtime assumptions.*

### CA-QIS completion and decision time

| Batch size | Completion | Average decision time |
|---:|---:|---:|
| 12 | 100.00% | 510 ms |
| 24 | 99.58% | 566 ms |
| 36 | 99.26% | 615 ms |
| 48 | 97.08% | 599 ms |

## What the results tell us

CA-QIS and the other carbon-aware approaches generally have lower estimated carbon than the simple scheduling baselines in these runs. CA-QIS performs better than carbon-aware greedy at the 24- and 36-workload sizes, but it does not consistently beat GA or MILP.

The main downside is how long CA-QIS takes to make a decision: roughly half a second or more in these tests. GA and especially MILP were faster in this configuration. A scheduler for edge environments cannot ignore this overhead.

We also ran paired statistical tests (paired t-test and Wilcoxon) and adjusted the p-values using Holm's method within each metric. Results from the tests are not always in agreement, so the report includes both rather than relying on one test to support a preferred conclusion. At 12 jobs, some policies produce identical carbon results; tests on tied results provide little useful evidence.

**Takeaway:** CA-QIS has promise against a simple greedy baseline under some workload sizes, but the current version is not the best overall optimizer. A practical next step is to explore an adaptive controller that chooses a faster method when the CA-QIS search is not worth its extra time.

## Figures

![Carbon estimate across batch sizes](../figures/workload_scale_carbon.png)

![Completion rate across batch sizes](../figures/workload_scale_completion.png)

![Scheduling decision time across batch sizes](../figures/workload_scale_decision_time.png)

## Re-running the study

Run these commands from the project folder, after the local dataset files are prepared:

```powershell
.\.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 30 --workloads 12 --output results\scale_12.csv
.\.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 30 --workloads 24 --output results\scale_24.csv
.\.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 30 --workloads 36 --output results\scale_36.csv
.\.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 30 --workloads 48 --output results\scale_48.csv
.\.venv\Scripts\python.exe experiments\analyze_workload_scale.py
```

## Limitations to keep in mind

- This is a simulation, not a test on a live cluster.
- The Azure trace sample and European carbon data are from different regions; this is a controlled cross-region experiment, not a recreation of an Azure deployment.
- Carbon intensity is hourly and location-based. It is not a marginal-emissions estimate.
- Runtime, network latency, node power, and deadlines are assumptions in the simulator.
- The experiment uses a finite 10,000-row processed trace sample, not the entire Azure dataset.
- The findings should not be generalized to all edge-cloud systems without further testing.
