# Deadline-Sensitivity Experiment — 2025 Trace-Driven Study

## Research question

How does deadline tightness change carbon-aware placement quality, workload completion, tail latency, and scheduling overhead across the six implemented policies?

## Design

The experiment uses 30 paired seeds, 24 Azure-trace-derived workloads per seed, and three deadline-slack multipliers (1.25, 2.0, and 4.0). This produces 90 scenarios and 540 policy-run records. The same seed IDs, sampled workload records, and hourly DE/FR carbon timestamps are reused across deadline conditions; only the deadline multiplier changes candidate eligibility.

The six policies are Round Robin, Minimum Completion Time, Carbon-Aware Greedy, Genetic Algorithm, CA-QIS hybrid QUBO annealing, and the SciPy/HiGHS MILP reference.

Fixed CA-QIS configuration: objective weights 0.60/0.25/0.15 (carbon/latency/energy), 500 ms annealing budget, one restart, initial/final temperatures 0.08/0.001, pairwise swaps enabled, three-way moves disabled, and deterministic two-workload local refinement with a 100 ms stopping target. Trace-specific resource quanta are 1/65 CPU core and 1/1125 GB memory. GA uses population 40 and 60 generations; MILP has a 5-second limit.

## Data and model boundaries

Workload CPU and memory requests come from the processed 10,000-row Azure Trace for Packing 2020 sample. The carbon inputs are hourly 2025 Grid Intensity API values for DE (Germany-Luxembourg bidding zone) and FR. The experiment uses four simulated nodes: edge and cloud tiers in each zone.

Execution duration, network latency, node power, and deadline slack are simulator assumptions. Energy and operational carbon are model-derived estimates, not measured device energy or observed emissions. The Azure trace and European grid series are geographically unmatched; this is controlled cross-region simulation evidence, not a reconstruction of an actual Azure deployment.

The raw paired records and input hashes are retained locally in:
- `results/trace_driven_deadline_sensitivity_30seed_2025.csv`
- `results/trace_driven_deadline_sensitivity_30seed_2025.json`

Summary and paired comparisons:
- `results/trace_driven_deadline_sensitivity_30seed_2025_summary.csv`
- `results/trace_driven_deadline_sensitivity_30seed_2025_paired.csv`

The CSV outputs are local research artifacts and are excluded from Git. The metadata JSON records the Git commit, seed list, experiment configuration, input SHA-256 hashes, and output row count.

## Mean results

### Estimated carbon per completed workload

| Deadline slack | Round Robin | Min. completion time | Carbon-aware greedy | Genetic algorithm | CA-QIS hybrid | MILP |
|---:|---:|---:|---:|---:|---:|---:|
| 1.25× | 0.000673919 | 0.000579329 | 0.000338794 | 0.000207187 | 0.000219636 | 0.000206148 |
| 2.0× | 0.000673919 | 0.000579329 | 0.000338794 | 0.000207187 | 0.000222644 | 0.000206148 |
| 4.0× | 0.000829801 | 0.000579329 | 0.000338780 | 0.000252575 | 0.000310198 | 0.000226416 |

Units are estimated gCO2e per completed workload. These are model-based values and should not be described as measured emissions.

### Completion rate and decision time

| Deadline slack | CA-QIS completion | GA completion | MILP completion | CA-QIS decision time | GA decision time | MILP decision time |
|---:|---:|---:|---:|---:|---:|---:|
| 1.25× | 99.583% | 99.583% | 99.583% | 586.31 ms | 247.36 ms | 9.77 ms |
| 2.0× | 99.583% | 99.583% | 99.583% | 582.68 ms | 255.20 ms | 9.83 ms |
| 4.0× | 100.000% | 100.000% | 100.000% | 615.80 ms | 255.64 ms | 16.49 ms |

CA-QIS used the validated classical fallback in 2/30 runs at 1.25×, 2/30 at 2.0×, and 0/30 at 4.0×. Decision time includes model construction, annealing, local refinement, decoding, and validation; it is not just the annealing timer.

## Paired carbon comparisons

Differences are CA-QIS minus the named comparator. Negative values favor CA-QIS. The table reports paired mean differences and 95% paired-t confidence intervals. P-values are Holm-adjusted within the carbon metric family across the nine deadline/comparator comparisons.

| Deadline slack | Comparator | Mean difference (gCO2e) | 95% CI | Holm-adjusted paired-t p | Holm-adjusted Wilcoxon p |
|---:|---|---:|---:|---:|---:|
| 1.25× | Carbon-aware greedy | -0.00011916 | [-0.00018318, -0.00005514] | 0.00562 | 0.01726 |
| 1.25× | Genetic algorithm | +0.00001245 | [-0.00000559, +0.00003049] | 0.53372 | 0.01726 |
| 1.25× | MILP | +0.00001349 | [-0.00000531, +0.00003228] | 0.53372 | 0.01726 |
| 2.0× | Carbon-aware greedy | -0.00011615 | [-0.00017808, -0.00005422] | 0.00562 | 0.01726 |
| 2.0× | Genetic algorithm | +0.00001546 | [-0.00000413, +0.00003505] | 0.53372 | 0.01726 |
| 2.0× | MILP | +0.00001650 | [-0.00000377, +0.00003676] | 0.53372 | 0.01726 |
| 4.0× | Carbon-aware greedy | -0.00002858 | [-0.00011381, +0.00005664] | 0.53372 | 0.19286 |
| 4.0× | Genetic algorithm | +0.00005762 | [+0.00002090, +0.00009435] | 0.01945 | 0.00464 |
| 4.0× | MILP | +0.00008378 | [+0.00003861, +0.00012895] | 0.00562 | 0.00524 |

At 1.25× and 2.0×, CA-QIS has a lower mean estimated carbon than carbon-aware greedy. The paired-t confidence intervals and Holm-adjusted paired-t tests support this difference. Against GA and MILP, the mean differences are positive but their paired-t confidence intervals include zero; the Wilcoxon tests indicate a rank difference among non-tied seeds. For transparency, these tests disagree and should be reported together rather than selecting the more favorable result.

At 4.0×, CA-QIS no longer shows a statistically supported carbon advantage over carbon-aware greedy. It is significantly worse in estimated carbon than both GA and MILP under both paired tests after Holm adjustment. This is consistent with the interpretation that a broader placement choice set increases the search burden on the current QUBO heuristic, while the stronger optimizers exploit the additional choices more effectively.

## Interpretation

1. Carbon-aware scheduling reduces estimated carbon relative to carbon-agnostic Round Robin and Minimum Completion Time in these scenarios.
2. CA-QIS improves on carbon-aware greedy under tight and standard deadlines, but that advantage is not established under relaxed deadlines.
3. CA-QIS does not establish superiority over GA or MILP. Under relaxed deadlines, the gap is statistically supported and materially larger.
4. CA-QIS decision time is approximately 0.58–0.62 seconds, substantially above GA (about 0.25 seconds) and MILP (about 0.01–0.02 seconds) in this experiment.
5. Completion remains high; the CA-QIS fallback count decreases as deadlines become more relaxed. This does not imply the QUBO policy becomes more carbon-efficient.
6. The results suggest deadline tightness is an important operating condition for RQ3 and should inform the controller's policy-selection/fallback discussion.

## Statistical and validity cautions

- There are 30 paired seeds per deadline condition, but all reuse one finite 10,000-row Azure sample. They are scenario replications, not independent samples from the full Azure VM population.
- The same seed IDs and timestamps are paired across conditions. The only intended scenario change is deadline slack.
- P-values are adjusted using Holm's step-down procedure within each metric family across the nine deadline/comparator comparisons. Other exploratory experiments in the wider project are not included in this adjustment family.
- Paired-t confidence intervals and Wilcoxon tests can disagree, especially where many seed-level differences are tied. Report both and the win/tie/loss counts.
- The four-node simulated cluster is fixed. This experiment does not establish performance across arbitrary cluster sizes or hardware.
- Energy and carbon values depend on modelled node power and simulated runtimes; no physical energy meter was used.
- The DE and FR carbon signals are location-based hourly estimates from the Grid Intensity API, not marginal emissions and not a flow-traced consumption signal.

## Reproduction

From the repository root:

```powershell
.\.venv\Scripts\python.exe experiments\run_deadline_sensitivity.py --seeds 30 --workloads 24 --deadline-slacks 1.25 2.0 4.0 --output results\trace_driven_deadline_sensitivity_30seed_2025.csv
.\.venv\Scripts\python.exe experiments\analyze_deadline_sensitivity.py --input results\trace_driven_deadline_sensitivity_30seed_2025.csv
```

The experiment runner writes the run-level CSV and a metadata JSON sidecar. The analyzer writes summary and paired-comparison CSVs. The input data files are local and are not committed to Git.


## Generated figures

![Estimated carbon per completed workload across deadline conditions](../figures/deadline_sensitivity_carbon.png)

![Completion rate across deadline conditions](../figures/deadline_sensitivity_completion.png)

![Scheduling decision time across deadline conditions](../figures/deadline_sensitivity_decision_time.png)
