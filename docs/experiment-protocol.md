# Experimental Protocol

## Current pilot status

The first pilot uses synthetic scenarios generated from fixed random seeds. It is intended to test software correctness and the end-to-end experiment pipeline. It is not sufficient evidence for research claims and must not be described as a real-world workload study.

## Policies currently implemented

1. Round Robin
2. Minimum Completion Time
3. Carbon-Aware Greedy
4. Genetic Algorithm
5. CA-QIS: partial greedy warm start + QUBO + feasibility-preserving classical annealing moves (including one-blocker ejection repair) + independent validator/fallback
6. MILP reference using SciPy/HiGHS

## Shared-input protocol

For each seed, all policies receive the same workload list, node capacities, runtime estimates, network-latency estimates, and carbon-intensity snapshot. Policy-specific random seeds are derived deterministically from the scenario seed.

## Current metrics

- Workloads completed and unassigned
- Completion rate
- Estimated incremental dynamic energy (kWh)
- Estimated operational carbon (gCO2e)
- Estimated carbon per completed workload
- Mean and p95 completion latency
- Batch throughput proxy
- Mean node CPU and memory utilization
- End-to-end decision time
- Solver time where applicable
- Solver energy only when actually measured

The current batch-throughput metric is completed workloads divided by the maximum predicted completion latency in the batch. It is a simplified batch proxy and must not be equated with production throughput.

## Required future protocol

- Replace or complement synthetic inputs with documented public workload traces and time-indexed regional carbon traces.
- Use paired seeds and identical workload/cluster snapshots.
- Sweep workload scale, carbon volatility, node heterogeneity, deadline slack, and optimizer time budget.
- Include ablations: carbon signal off, QUBO off, warm start off, fallback off, and validator off only in controlled fault-injection tests.
- Report run-level data, mean/median, spread, confidence intervals, effect sizes, and appropriate paired tests.
- Report feasibility and unassigned workloads alongside carbon and latency; do not silently drop failures.
- For MILP, report optimality status and gap; distinguish proven optimal from time-limited feasible solutions.
- Keep simulation estimates distinct from hardware measurements.

## Pilot output files

- results/smoke_benchmark.csv â€” early 12-workload pilot before warm start; retained as a development trace.
- results/smoke_benchmark_warmstart.csv â€” 12-workload pilot with QUBO warm start.
- results/smoke_all_baselines.csv â€” 8-workload six-policy smoke test.
- results/pilot_synthetic_3seeds.csv â€” 24-workload, three-seed synthetic pilot.

These are software-development pilots, not final experimental evidence.


## Reproducing the current synthetic pilot

From the repository root, run:

```powershell
.\.venv\Scripts\python.exe experiments\run_benchmark.py --seeds 10 --workloads 24 --output results\feasible_neighborhood_10seed_pilot_v3.csv
.\.venv\Scripts\python.exe experiments\analyze_pilot.py
```

The analysis script pairs records by seed and reports mean/standard deviation, paired confidence intervals, paired t-tests, and Wilcoxon signed-rank tests. The current p-values are exploratory and unadjusted for multiple comparisons.

## Current follow-up pilot outputs

- results/feasible_neighborhood_pilot.csv â€” three-seed follow-up after adding feasible workload-reassignment moves; retained as an intermediate development result.
- results/feasible_neighborhood_10seed_pilot_v3.csv â€” ten-seed pilot after adding partial warm-start insertion and one-blocker ejection repair; current development comparison.

The ten-seed results remain synthetic and are not the final study. The earlier pilot outputs listed above are retained for development history.


## Trace-data preparation status

The official Microsoft Azure Trace for Packing 2020 archive has been downloaded locally and inspected. The raw archive is 53.4 MB; the SQLite database is approximately 181 MB. A deterministic 10,000-row sample was prepared from high-priority VMs active at day 7, using machineId 16 and seed 42. The selected snapshot population contains 252,647 eligible requests. The preprocessing script and data caveats are documented in `docs/dataset-provenance.md`.

The sample uses normalized CPU/memory fractions scaled to a 16-vCPU/64-GiB reference. These are simulation units, not recovered physical specifications. Remaining VM lifetime is a reservation-duration proxy, not execution time or response latency. The raw database is excluded from Git; the processed sample may be included only with the CC-BY attribution notice.

The primary carbon signal is the 2025 hourly Grid Intensity API series for DE (Germany-Luxembourg bidding zone) and FR, based on ENTSO-E generation data and IPCC AR6 lifecycle median factors. There are 8,756 common measured hours after excluding four missing FR timestamps; no gaps are imputed. The trace-driven paired runner is `experiments/run_trace_driven_benchmark.py`. Azure CPU/memory demand comes from the processed VM trace, while execution time, network delay, node power and deadline slack remain explicit simulator assumptions. The grid series and Azure trace are geographically unmatched, so results are controlled simulation evidence, not measurements of Azure deployments in Europe. Data output licensing remains to be confirmed; raw and normalized carbon files stay local and are excluded from Git. See `docs/dataset-provenance.md`.


## Trace-driven 2025 carbon-aware pilot

The first trace-driven experiment joins Azure VM CPU/memory requests from the 10,000-row processed sample with common hourly 2025 DE/FR grid-intensity observations. Each seed samples 24 Azure VM requests and one common UTC hour. Six policies receive exactly the same workload sample, node model, and timestamped carbon signal.

Run:

```powershell
.\.venv\Scripts\python.exe experiments\download_grid_intensity.py
.\.venv\Scripts\python.exe experiments\run_trace_driven_benchmark.py --seeds 30 --workloads 24 --output results\trace_driven_30seed_2025.csv
.\.venv\Scripts\python.exe experiments\analyze_pilot.py --input results\trace_driven_30seed_2025.csv
```

Azure CPU and memory demands are trace-derived. Execution-time estimates, network delay, node capacities/power, and deadline slack are simulator assumptions; they are not measured from the Azure trace. The current experiment uses a 0.01 CPU-core/GB resource quantum for the QUBO and its feasibility-preserving annealer because the coarser 0.25 quantum made some valid trace-driven greedy warm starts unrepresentable. This setting is recorded in the experiment code and must be held constant for comparisons.

The 30-seed, 24-workload run is a pilot. It is not a final performance claim. Report confidence intervals, paired tests, solver overhead, fallbacks, and the synthetic nature of runtime/network/energy models. The 2025 grid series and Azure VM trace are geographically unmatched; interpret the experiment as a controlled cross-region simulation.


### Workload-intensity sensitivity runs

The initial sensitivity sweep used 5 paired seeds at 12, 36, and 48 Azure VM requests; the 24-request primary pilot used 30 seeds. Outputs are `results/trace_driven_5seed_12workloads_2025.csv`, `results/trace_driven_5seed_36workloads_2025.csv`, and `results/trace_driven_5seed_48workloads_2025.csv`. These unequal seed counts are descriptive pilot evidence, not a balanced factorial experiment. Findings and fallback counts are recorded in `docs/trace-driven-pilot-findings.md`.

## Optimizer objective and move-set ablation

Objective-weight sensitivity and the paired 100-seed pairwise-swap ablation are documented in [docs/optimizer-ablation.md](optimizer-ablation.md). The runner exposes `--carbon-weight`, `--latency-weight`, `--energy-weight`, `--annealing-time-budget-s`, and `--disable-pair-swaps`. The default objective remains 0.60/0.25/0.15; the pair-swap move is enabled by default. The 100-seed ablation did not establish a statistically significant carbon improvement from pair swaps, so this move is retained as an experimental neighborhood rather than a proven improvement.

## Deterministic local-search refinement

The deterministic feasible local-search refinement and paired 100-seed comparison are documented in [docs/local-search-refinement.md](local-search-refinement.md). The runner exposes `--disable-local-search` and `--local-search-time-budget-s`; the default refinement budget is now 100 ms. In the paired 100-seed test, the earlier direct-swap 20 ms configuration was superseded by a generalized two-workload relocation neighborhood with a 100 ms budget. The paired 100-seed confirmation reduced mean estimated carbon per completed workload by approximately 0.49% versus the earlier configuration (Wilcoxon p=0.000140), at an average decision-time cost of about 29 ms. See docs/local-search-refinement.md for the complete analysis. CA-QIS still does not outperform GA or MILP.


## Deadline-slack sensitivity experiment

The 30-seed-per-condition trace-driven deadline study is documented in `docs/deadline-sensitivity-findings.md`. It compares six policies on 24 workloads at deadline slack multipliers 1.25, 2.0, and 4.0, using paired seed IDs and the same hourly carbon timestamps across conditions. The reproducible runner is `experiments/run_deadline_sensitivity.py`; the analyzer applies Holm correction within each metric family (`experiments/analyze_deadline_sensitivity.py`); and the paper figures are generated by `experiments/plot_deadline_sensitivity.py`. The run produced 540 policy records across 90 scenarios. Carbon and energy remain model-derived estimates; see the findings document for paired tests, effect sizes, fallback counts, and validity limitations.

## Workload-intensity sensitivity experiment

A balanced 30-seed sweep evaluates batch sizes of 12, 24, 36, and 48 trace-derived workloads, with six policies per scenario (720 policy records). Run each size using the trace-driven benchmark runner and seeds 1–30; the analysis script creates 95% confidence intervals, paired comparisons with t and Wilcoxon tests, Holm adjustment within metric families, and carbon/completion/decision-time figures. The experiment findings and caveats are documented in `docs/workload-intensity-sensitivity.md`. The exact local raw CSVs are excluded from Git; scripts, report, and figures are versioned.
