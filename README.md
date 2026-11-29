# CA-QIS Edge-Cloud Scheduler

**Carbon-aware scheduling for edge and cloud workloads, using classical and quantum-inspired methods.**

This repository contains the software and experiments for my MS Software Engineering research project at NUST. The goal is to explore whether scheduling workloads according to regional carbon intensity can reduce estimated emissions while still meeting resource and deadline requirements.

CA-QIS is a research prototype and simulator. Its quantum-inspired optimizer is a classical algorithm; this project does not claim quantum hardware or quantum speedup.

## What the project is trying to answer

- Does using carbon-intensity information reduce estimated carbon compared with carbon-agnostic scheduling?
- Does the CA-QIS optimizer improve on simpler approaches, and is any improvement worth its extra scheduling time?
- How do workload size, node differences, carbon changes, and deadlines affect the trade-offs—and when might a simpler method be a better choice?

## What is implemented

- Workload and node models, plus checks for resource and deadline feasibility.
- Round Robin, Minimum Completion Time, Carbon-Aware Greedy, Genetic Algorithm, CA-QIS hybrid, and MILP reference policies.
- QUBO formulation, simulated annealing, a feasible local-search refinement, and classical fallback.
- Trace-based experiments, analysis scripts, statistical comparisons, and figures.

The current evaluation is simulation-based. Workload CPU and memory requests are derived from a public Azure trace sample, but execution time, network delay, power, and deadline behavior are modeled. Carbon and energy numbers are estimates—not measurements from physical machines.

## Research documents

The docs folder uses shorter, easier-to-read filenames:

- [Research plan](docs/plan.md)
- [Experiment protocol](docs/experiments.md)
- [Dataset notes](docs/datasetnotes.md)
- [Carbon data notes](docs/carbondata.md)
- [Deadline study](docs/deadlinestudy.md)
- [Workload-size study](docs/workloadscalestudy.md)
- [Resource-pressure study](docs/resourcepressurestudy.md)
- [Local-search results](docs/localsearch.md)
- [Optimizer tests](docs/optimizertests.md)
- [Report outline](docs/reportoutline.md)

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

Trace-driven experiments require the processed workload and carbon files to be present locally. See the dataset and experiment notes before running them. Raw input data and most generated CSV results are excluded from Git; the edge-capacity and resource-pressure studies share their run data and analysis tables for transparency.

## Latest experiment

The edge-capacity study tests 30 paired seeds across four edge CPU and memory settings (720 policy runs). Its results and figures are in [edgecapacitystudy.md](docs/edgecapacitystudy.md). The workload-size study compares 12, 24, 36, and 48 jobs across 30 seeds and six policies; see [workloadscalestudy.md](docs/workloadscalestudy.md). The resource-pressure study scales CPU and memory requests across four demand levels (720 policy runs). It also records when optimizers switch to a classical fallback; see [resourcepressurestudy.md](docs/resourcepressurestudy.md).

The findings remain mixed. CA-QIS consistently lowers modeled carbon compared with the carbon-aware greedy policy in the edge-capacity study, but it does not reliably beat the Genetic Algorithm, and MILP has lower modeled carbon in most capacity settings. The resource-pressure study found that CA-QIS, the Genetic Algorithm, and MILP all fall back when aggregate demand exceeds cluster capacity. CA-QIS also has higher decision overhead. These limits are part of the research, not something to hide.

## Repository structure

- `src/caqis/` — scheduling code and models
- `tests/` — automated tests
- `experiments/` — experiment runners and analysis scripts
- `data/` — input data (local, not all committed)
- `results/` — generated experiment results (local)
- `figures/` — figures used in the project
- `docs/` — project notes and experiment reports

## Research integrity

- All policies receive comparable inputs in each paired scenario.
- Results must come from the versioned experiment scripts.
- Failed and incomplete workloads are included in reporting.
- Simulated and measured values are kept clearly separate.
- Negative and inconclusive findings are reported.
- The project does not claim quantum advantage.

## Status

The simulation and experiment pipeline are under active development. The resource-pressure study has exposed a need to model deliberate workload rejection consistently across the QUBO, Genetic Algorithm, and MILP formulations. The next step is to make overload handling part of each optimizer, then repeat the stress test before drawing further comparisons.
