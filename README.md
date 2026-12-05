# CA-QIS Edge-Cloud Scheduler

**Carbon-aware scheduling for edge and cloud workloads, using classical and quantum-inspired methods.**

This repository contains the software and experiments for my MS Software Engineering research project at NUST. The goal is to explore whether scheduling workloads according to regional carbon intensity can reduce estimated emissions while still meeting resource and deadline requirements.

CA-QIS is a research prototype and simulator. Its quantum-inspired optimizer is a classical algorithm; this project does not claim quantum hardware or quantum speedup.

## What the project is trying to answer

- Does using carbon-intensity information reduce estimated carbon compared with carbon-agnostic scheduling?
- Does the CA-QIS optimizer improve on simpler approaches, and is any improvement worth its extra scheduling time?
- How do workload size, node differences, carbon changes, and deadlines affect the trade-offsâ€”and when might a simpler method be a better choice?

## What is implemented

- Workload and node models, plus checks for resource and deadline feasibility.
- Round Robin, Minimum Completion Time, Carbon-Aware Greedy, Genetic Algorithm, CA-QIS hybrid, and MILP reference policies.
- QUBO formulation, simulated annealing, feasible local-search refinement, explicit priority-aware workload rejection, and validated classical fallback.
- An optional deterministic assignment-repair operator (disabled by default); its 100-seed paired ablation did not show a statistically reliable performance improvement.
- Standalone conservative-quantization certificates and selective-refinement diagnostics; these are not yet integrated into the default scheduler loop.
- Trace-based experiments, analysis scripts, statistical comparisons, and figures.
- An initial cross-workflow scheduler prototype with task dependencies, shared-link reservations, and network-capacity sensitivity experiments; see [cross-workflow pilot](docs/crossworkflowstudy.md).
- A time-expanded QUBO prototype with independent schedule validation and multi-scenario feasibility-preserving carbon refinement; see [time-expanded QUBO design and validation](docs/time_expanded_qubo_design.md).

The current evaluation is simulation-based. Workload CPU and memory requests are derived from a public Azure trace sample, but execution time, network delay, power, and deadline behavior are modeled. Carbon and energy numbers are estimatesâ€”not measurements from physical machines.

## Research documents

The docs folder uses shorter, easier-to-read filenames:

- [Research plan](docs/plan.md)
- [Experiment protocol](docs/experiments.md)
- [Dataset notes](docs/datasetnotes.md)
- [Carbon data notes](docs/carbondata.md)
- [Deadline study](docs/deadlinestudy.md)
- [Workload-size study](docs/workloadscalestudy.md)
- [Resource-pressure baseline study](docs/resourcepressurestudy.md)
- [Explicit workload rejection study](docs/rejectionstudy.md)
- [Rejection-cost sensitivity study](docs/rejectionsensitivity.md)
- [Deferred-work lifecycle study](docs/lifecyclestudy.md)
- [Local-search results](docs/localsearch.md)
- [Optimizer tests](docs/optimizertests.md)
- [Report outline](docs/reportoutline.md)
- [Cross-workflow bottleneck pilot](docs/crossworkflowstudy.md)
- [Paired network and carbon factor sensitivity study](docs/factor_sensitivity_design.md)

## Running the project

From the project folder in Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
pytest -q
ruff check src tests experiments
```

A small synthetic benchmark can be run with:

```powershell
python experiments\run_benchmark.py --seeds 3 --workloads 24
```

Trace-driven experiments require the processed workload and carbon files to be present locally. See the dataset and experiment notes before running them. Raw input data and most generated CSV results are excluded from Git; the edge-capacity, resource-pressure, rejection-sensitivity, and deferred-work lifecycle studies include their run data and analysis tables for transparency.

## Latest experiment

The edge-capacity study tests 30 paired seeds across four edge CPU and memory settings (720 policy runs). Its results and figures are in [edgecapacitystudy.md](docs/edgecapacitystudy.md). The workload-size study compares 12, 24, 36, and 48 jobs across 30 seeds and six policies; see [workloadscalestudy.md](docs/workloadscalestudy.md). The resource-pressure study scales CPU and memory requests across four demand levels (720 policy runs). It also records when optimizers switch to a classical fallback; see [resourcepressurestudy.md](docs/resourcepressurestudy.md).

The findings remain mixed. The original resource-pressure experiment showed that the optimizers fell back under overload. A follow-up added a shared, priority-aware rejection decision to QUBO, Genetic Algorithm, and MILP, then repeated the 720-run stress test. The revised CA-QIS avoided fallback and improved completion over its earlier fallback behavior, but did not demonstrate a statistically reliable carbon reduction. A further 1,080-run sensitivity study varied the rejection penalty from 0.5Ã— to 2Ã—. Lower penalties reduced modeled carbon but also reduced completion; higher penalties generally favored completion at higher modeled carbon. These results show that admission-policy weights materially shape the trade-off, and do not establish one universally best setting. The separate 30-seed lifecycle study then tested four epochs with 24 arrivals per epoch and reduced capacity. CA-QIS completed 86.84% of workloads versus 81.70% for carbon-aware greedy and 82.99% for GA, but 87.92% for MILP. Its modeled carbon was 10.36% lower than greedy (significant), but not significantly different from GA or MILP; decision time averaged about 10.9 seconds per lifecycle. See [rejectionstudy.md](docs/rejectionstudy.md), [rejectionsensitivity.md](docs/rejectionsensitivity.md), and [lifecyclestudy.md](docs/lifecyclestudy.md).

The optional assignment-repair operator was evaluated in a separate 100-seed paired ablation using identical scenarios and optimizer budgets. It did not produce a statistically reliable change in completion, modeled carbon, combined objective, or decision time, so it remains disabled by default. See [repair_ablation.md](docs/repair_ablation.md). The separate quantization helper is currently diagnostic only and does not rerun or alter the QUBO optimizer.

## Repository structure

- `src/caqis/` â€” scheduling code and models
- `tests/` â€” automated tests
- `experiments/` â€” experiment runners and analysis scripts
- `data/` â€” input data (local, not all committed)
- `results/` â€” generated experiment results (local)
- `figures/` â€” figures used in the project
- `docs/` â€” project notes and experiment reports

## Research integrity

- All policies receive comparable inputs in each paired scenario.
- Results must come from the versioned experiment scripts.
- Failed and incomplete workloads are included in reporting.
- Simulated and measured values are kept clearly separate.
- Negative and inconclusive findings are reported.
- The project does not claim quantum advantage.

## Status

The shared rejection objective is implemented in the QUBO, Genetic Algorithm, and MILP formulations. The 30-seed rejection study and 1,080-run penalty-sensitivity experiment are complete. The multi-epoch deferred-work lifecycle study is now implemented separately, modeling queue aging, retries, expiration, and carbon variation; see [lifecyclestudy.md](docs/lifecyclestudy.md).

As of 5 December 2026, 86 automated tests pass, and `ruff check src tests experiments` passes repository-wide. The initial cross-workflow pilot covers 10 seeds, 24 tasks, four dependent workflows, and 25/50/100 Mbps shared-link conditions. Its results are documented as simulation evidence, not as a proven carbon reduction or a completed QUBO integration. The publication-oriented manuscript is maintained as versioned Word/PDF files in the paper folder; it remains a research draft, not a camera-ready or accepted paper.


## Time-expanded QUBO validation

The experimental time-indexed QUBO extends the scheduler to task start times, workflow dependencies, shared-link transfer conflicts, and concurrent node CPU/memory limits. It remains separate from the original single-epoch QUBO. Its decoded schedules are checked by an independent validator, and a synthetic four-task experiment tests a verified heuristic warm start with the existing simulated annealer. See [time-expanded QUBO design and validation](docs/time_expanded_qubo_design.md) and run:

```powershell
python experiments\run_time_qubo_validation.py --seeds 5 --time-budget 0.25
```

The initial random-start test found 0/5 feasible results; the verified warm-start test retained feasibility in 5/5 runs but did not improve the objective in this small scenario. These are preliminary synthetic results, not evidence of superiority or scalability.


The time-expanded model-construction benchmark now uses indexed conflict generation; at 32 tasks, construction fell from 6.7 seconds to 0.39 seconds with the same conflict set. Reproduce the benchmark with `python experiments\benchmark_time_qubo_scaling.py --sizes 4 8 12 16 24 32 --horizon 40 --repeats 2`. It records candidate options, variables, conflicts, model-build time, and heuristic feasibility checks; results are synthetic and do not measure QUBO solver quality.


The time-expanded QUBO prototype now includes a separate feasibility-preserving classical refinement baseline. It accepts only carbon-reducing single-task changes that pass the independent workflow, link, deadline, and node-capacity validator. Reproduce its five-case synthetic carbon-intensity sweep with python experiments\run_feasible_refinement_study.py; the results show a carbon-versus-makespan trade-off and are not evidence of general superiority. See the time-expanded QUBO design note at docs/time_expanded_qubo_design.md.


The multi-scenario refinement study evaluates 12 synthetic instances with eight dependent tasks across three workflows, varying shared-link capacity and edge-region carbon intensity. All 12 refined schedules remained feasible with no deadline misses, and all 12 reduced modeled carbon relative to the same slot-feasible greedy seed. Mean carbon reduction ranged from 7.88% to 28.87% across the three combined link/carbon profiles, with a mean makespan increase of 0.75–1.25 seconds. This is preliminary synthetic evidence for a carbon/completion-time trade-off, not proof of general scheduler superiority. Reproduce with python experiments\run_multi_scenario_refinement.py --seeds 4 and python experiments\analyze_multi_scenario_refinement.py.

## Paired cross-workflow factor sensitivity

A separate one-factor-at-a-time study evaluates 80 synthetic instances: ten
paired workload seeds at each of four shared-link capacities and four edge
carbon-intensity values. All 80 refined schedules passed independent
feasibility validation, with zero deadline misses. Mean modeled carbon
reduction declined from 27.87% to 1.01% as edge intensity rose from 90 to
320 gCO2/kWh. In the network sweep, the mean reduction was 16.43% at 16 Mbps
and 16.13% at 32, 64, and 100 Mbps; mean makespan was higher at 16 Mbps.
These results are specific to the synthetic workload and exclusive-link
reservation model. They compare refinement with a feasible greedy seed, not
with an optimal scheduler. See [factor sensitivity design and results](docs/factor_sensitivity_design.md).

Reproduce from the project root:

```powershell
python experiments\run_factor_sensitivity.py --seeds 10
python experiments\analyze_factor_sensitivity.py
```

## Two-factor cross-workflow sensitivity

A 4 × 4 factorial sensitivity study evaluates 64 synthetic instances across
16 combinations of shared-link capacity (16, 32, 64, 100 Mbps) and edge
carbon intensity (60, 120, 180, 240 gCO2/kWh), using four paired workload
seeds. All 64 refined schedules passed independent feasibility validation
with zero deadline misses. Mean carbon reduction ranged from 7.88% to 33.80%
across the tested conditions. Above 32 Mbps, the network-capacity results
plateaued for this workload family. This is exploratory model-specific
evidence, not a general performance claim or an optimality comparison.
See [two-factor sensitivity study](docs/two_factor_sensitivity.md).

## Submission deliverables

A consolidated project package is available at
`deliverables/CAQIS_Submission_Package.zip`. It contains the updated technical
report (DOCX/PDF), 12-slide presentation (PPTX/PDF), supplementary
cross-workflow extension report, and key sensitivity datasets and figures.
The technical report appends the verified cross-workflow experiments to the
previous report revision. Review the accompanying
`deliverables/README_Submission.txt` for scope and research-integrity notes.
