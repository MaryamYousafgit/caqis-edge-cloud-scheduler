# Candidate-Dominance Diagnostic (Exploratory Pilot)

## Motivation

The optimizer-gap diagnosis points to search quality as a likely limitation, but the QUBO candidate space may also contain options that are strictly inferior for the same workload. This pilot checks whether per-workload placement candidates are dominated across the three modeled criteria: estimated carbon, completion latency, and dynamic energy.

## Method

- Reused the local Azure packing trace sample and processed 2025 hourly DE/FR carbon-intensity series.
- Generated 100 paired trace-driven scenarios with the same benchmark scenario construction and 24 workloads per seed.
- Candidate filtering remained unchanged: individual resource capacity, estimated deadline, runtime availability, and carbon-data availability.
- For each workload, candidate A was marked dominated if another candidate for that same workload had no greater estimated carbon, no greater completion latency, and no greater estimated energy, with at least one metric strictly lower.
- This was a diagnostic only. No candidates were removed from the production scheduler or benchmark.

## Findings

Each scenario produced 48 placement candidates (24 workloads, two candidate nodes each), with no workload lacking an individually feasible candidate in this sample.

| Metric | Result across 100 seeds |
|---|---:|
| Candidates per scenario | 48 (constant) |
| Mean candidates dominated per scenario | 12.21 |
| Overall dominated candidate share | 25.44% |
| Mean dominated share per scenario | 25.44% |
| Minimum dominated candidates | 5 / 48 (10.42%) |
| Maximum dominated candidates | 18 / 48 (37.50%) |

## Interpretation

A substantial fraction of candidate options are dominated under the modeled metrics. This does **not** justify deleting them automatically. Even a dominated placement alternative may be required to satisfy aggregate CPU or memory capacity when the individually best node is already full. Removing alternatives without a capacity-aware feasibility proof could increase unassigned workloads or cause the optimizer to fall back. Because the current scenarios have only two nodes per workload, candidate pruning could also shrink the placement flexibility materially.

## Decision

Do not implement global dominated-candidate deletion based on this diagnostic alone. A safe future pruning method must preserve at least one capacity-feasible assignment for the workload set and demonstrate that it does not reduce completion or change the objective optimum on tractable test cases. This is a diagnostic finding and not a benchmark-performance claim.

## Reproduction notes

The pilot was run as a temporary script against the local processed trace and carbon files, then the temporary script was removed. The summary values are recorded here; raw pilot rows were not retained. The data sources, simulation assumptions, and limitations are the same as those described in `dataset-provenance.md`, `experiment-protocol.md`, and `optimizer-gap-diagnosis.md`.
