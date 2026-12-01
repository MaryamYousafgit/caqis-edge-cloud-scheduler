# Experiment notes

## How we test the scheduler

Our first experiments use synthetic workloads to check that the simulator and scheduling policies behave as expected. These early runs helped us debug the code; they should not be treated as real-world performance evidence.

## Policies in the simulator

We compare six approaches:

1. Round Robin
2. Minimum Completion Time
3. Carbon-Aware Greedy
4. Genetic Algorithm
5. CA-QIS hybrid, which uses a QUBO model, classical simulated annealing, explicit workload rejection, independent feasibility checks, and a safe fallback
6. MILP reference using SciPy/HiGHS

## Fair comparison setup

Within a scenario, all policies are given the same workload, node information, runtime and network estimates, and carbon signal. Randomness is controlled by seeds so that comparisons can be repeated. The simulator checks whether placements are feasible and records jobs that cannot be scheduled.

## Metrics we record

- Number of jobs completed and left unscheduled
- Completion rate
- Estimated energy and carbon
- Estimated carbon per completed job
- Mean and 95th-percentile completion latency
- A batch throughput measure
- CPU and memory utilization
- Scheduling decision time
- Solver time, where applicable

The throughput value is a simplified batch-level measure, not a claim about production throughput. Energy and carbon are model estimates unless measured on hardware.

## Public data used

We prepared a 10,000-row sample from the Azure Trace for Packing 2020. The original sample selection used high-priority virtual machines active on day seven. CPU and memory requests are normalized against a reference machine; they are not interpreted as exact hardware specifications.

The carbon data comes from hourly 2025 Grid Intensity API records for Germany-Luxembourg (DE) and France (FR). The data contains missing hours that are excluded rather than filled in. Azure workload data and European grid data are not geographically matched, so these runs are controlled simulation experiments, not a replay of a real Azure deployment.

For source details, data handling, and limitations, see [datasetnotes.md](datasetnotes.md) and [carbondata.md](carbondata.md).

## Trace-based experiment

The trace-based runner uses Azure-derived CPU and memory demands, while runtime, network delay, node power, and deadlines remain simulator assumptions. Six policies receive the same sample and carbon timestamp within each scenario. The 30-seed run is exploratory; we report uncertainty, failed workloads, decision overhead, and fallback behavior instead of only carbon values.

## Experiments completed so far

- [Trace study](tracestudy.md): initial trace-based results and fallback behavior.
- [Optimizer tests](optimizertests.md): objective weights and pairwise moves.
- [Local search](localsearch.md): feasible refinement and its measured trade-off.
- [Deadline study](deadlinestudy.md): 30 seeds, three deadline settings, 24 jobs per scenario.
- [Workload-size study](workloadscalestudy.md): 30 seeds each at 12, 24, 36, and 48 jobs.
- [Restart tests](restarttests.md): tests of annealing restarts.
- [Temperature tests](temperaturetests.md): tests of annealing temperature.
- [Quantization](quantization.md): checks on the resource representation used by the QUBO.
- [Edge capacity study](edgecapacitystudy.md): 30 paired seeds across very low, low, baseline, and high edge CPU and memory capacity.
- [Resource-pressure baseline](resourcepressurestudy.md): the original overload experiment, where optimizer fallbacks obscured the comparison.
- [Explicit rejection study](rejectionstudy.md): shared priority-aware rejection in QUBO, Genetic Algorithm, and MILP, followed by a paired 30-seed rerun.
- [Rejection-cost sensitivity](rejectionsensitivity.md): 1,080 paired optimizer runs across three penalty multipliers and four demand levels, using fixed-work CA-QIS annealing.
- [Deferred-work lifecycle](lifecyclestudy.md): four epochs, 24 new jobs per epoch, 50% node-capacity contention, retry/aging rules, and carbon-intensity variation; the pilot confirmed deferred jobs occur under this load setting.

## Reproducing the trace runs

The trace examples below require local processed data files. Most generated outputs are written to `results/` and remain local; the resource-pressure baseline, explicit-rejection, and rejection-sensitivity runs, their summary tables, paired tests, and comparison table are intentionally committed so those findings can be inspected.

```powershell
python experiments/download_grid_intensity.py
python experiments/run_trace_driven_benchmark.py --seeds 30 --workloads 24 --output results/trace-pilot.csv
python experiments/analyze_pilot.py --input results/trace-pilot.csv
```

The workload-size study has its own analysis script: `experiments/analyze_workload_scale.py`. It creates summary tables, paired tests, and figures from the four run-level CSVs.

## What we still need to test

Beyond the studies listed above, we still need to examine node capacity balance, carbon-signal variability, search budget, and when a classical fallback is a better choice than spending time in the CA-QIS search. The lifecycle study now models queued work over multiple epochs, so future work can examine starvation prevention and carbon-aware deferral under alternative queue policies.

## Limits of the current evidence

- We have not run the scheduler on a live Kubernetes or K3s cluster.
- Runtime, network, power, and deadlines are modeled.
- Carbon data is hourly and location-based; it is not a marginal-emissions signal.
- The workload trace and carbon series come from different geographic contexts.
- We use a finite sample of public workload data.
- Results from this simulator cannot establish guarantees for production systems.
