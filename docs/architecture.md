# CA-QIS Software Architecture

## System boundary

The first deliverable is a reproducible placement-policy prototype for one scheduling epoch. It models containerized workloads, heterogeneous edge/cloud nodes, regional carbon-intensity snapshots, and node power estimates. It does not yet control a production cluster.

## Data flow

1. Workload adapter supplies CPU/memory requests, runtime profile, network latency, service class, and deadline.
2. Carbon adapter supplies a timestamped intensity value for each region. The current synthetic adapter is explicitly labelled.
3. Candidate filter removes placements that cannot meet an individual workload's deadline or a node's individual capacity.
4. Policy engine compares carbon-agnostic and carbon-aware policies.
5. QUBO builder creates placement variables, one-of-N assignment penalties, and conservatively quantized CPU/memory capacity penalties with binary slack variables.
6. Classical simulated annealing searches the QUBO under a bounded wall-clock budget. It is warm-started from a validated carbon-aware greedy placement.
7. Independent validator checks uniqueness, deadline feasibility, and aggregate CPU/memory capacity.
8. The hybrid engine accepts only a valid plan; otherwise it returns the classical greedy plan and records the fallback reason.
9. Metrics writer records run-level estimates and solver overhead. Solver energy remains null until measured.

## Current modules

- models.py — domain dataclasses
- candidates.py — placement estimates, filtering, cost normalization, independent validation
- policies.py — Round Robin, Minimum Completion Time, Carbon-Aware Greedy
- qubo.py — QUBO matrix and binary slack encoding
- annealing.py — classical Metropolis simulated annealing
- engine.py — warm-started hybrid policy and safe fallback
- genetic.py — genetic-algorithm baseline
- milp.py — SciPy/HiGHS MILP reference for tractable instances
- scenarios.py — deterministic synthetic test scenarios
- metrics.py — run-level metrics and explicit estimate labels

## Important modelling choices

### Placement objective

Each candidate receives a normalized weighted cost combining estimated operational carbon, completion latency, and incremental dynamic energy. Weights and normalization must be versioned in experiment configuration.

### Power estimate

The current power model estimates incremental dynamic energy as (Pmax - Pidle) multiplied by CPU utilization fraction and runtime. Idle energy is excluded and must not be described as total facility energy. Hardware-backed calibration is a later stage.

### QUBO resource quantization

CPU and memory demands are rounded upward to 0.25-unit quanta; capacities are rounded downward. This is conservative and can reject borderline feasible placements. The report must disclose the quantization and test it against the original continuous constraints.

### Deadline semantics

The current prototype filters candidate placements using predicted runtime plus network latency against a per-workload relative deadline. This is a batch placement approximation, not a real-time scheduling guarantee.

## Cross-workflow extension (initial prototype)

The additional workflow.py module represents task dependencies, input data volume, shared network links, transfer reservations, and time-varying CPU/memory reservations. It currently uses a deterministic carbon/deadline heuristic and is evaluated separately from the existing QUBO engine. It does not yet encode workflow dependencies or link contention directly into the QUBO. See [crossworkflowstudy.md](crossworkflowstudy.md) for the pilot design, results, and limitations.

## Planned integration boundary

A later adapter may read Kubernetes Pod/Node state and submit validated placements through a Kubernetes-compatible scheduler interface. It must remain disabled by default in simulation runs and must never execute a placement before independent validation.
