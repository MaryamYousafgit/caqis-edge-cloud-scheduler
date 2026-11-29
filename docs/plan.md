# CA-QIS Research and Engineering Plan

## Baseline source

The current implementation baseline is the user's latest R3 paper, **Carbon-Aware Hybrid Classical and Quantum-Inspired Scheduling for Containerized Edge–Cloud Workloads**. Earlier R1/R2 materials are retained as research history and feedback context; they are not silently treated as the current system specification.

## Research questions

1. **RQ1:** Under identical workloads and cluster states, how does adding time- and region-aware carbon telemetry change operational carbon per successfully completed workload relative to carbon-agnostic scheduling, while preserving deadline and SLA constraints?
2. **RQ2:** Compared with carbon-aware greedy and genetic-algorithm policies, what solution-quality improvement, if any, does simulated-annealing QUBO search provide, and what additional scheduling time and CPU/memory overhead does it incur?
3. **RQ3:** How do workload intensity, node heterogeneity, and carbon-intensity variation affect the trade-off among carbon, tail latency, throughput, and SLA compliance, and when should the controller use classical fallback?

## Scope and staged delivery

### Stage A — Reproducible simulator
- Define typed workload, node, placement, and schedule models.
- Implement deadline/resource candidate filtering.
- Implement independent feasibility validation.
- Implement baseline policies: resource-fit/round-robin, minimum-completion-time, and carbon-aware greedy.
- Implement QUBO construction with assignment and resource-capacity penalties.
- Implement classical simulated annealing with a fixed compute budget and deterministic seeds.
- Implement genetic search and an exact MILP reference for tractable instances.
- Implement classical fallback and record all fallback reasons.

### Stage B — Evaluation
- Use versioned synthetic workloads first; add public traces only after provenance and licensing are checked.
- Replay identical workloads and node states for each policy.
- Record operational carbon, estimated/measured energy, mean and p95 latency, throughput, deadline misses, utilization, decision time, memory, and optimizer energy where measurable.
- Use paired seeds, confidence intervals, effect sizes, and suitable statistical tests.
- Preserve raw run-level data and scripts that regenerate tables and figures.

### Stage C — Software integration
- Expose a policy API and adapter boundary.
- Add a Kubernetes-compatible integration only after simulator validation.
- Validate proposed placements independently before any orchestration action.
- Keep real cluster deployment opt-in and separate from simulation mode.

### Stage D — Paper and presentation
- Align claims, architecture, algorithms, and metrics with the actual implementation.
- Include limitations, negative findings, reproducibility details, and a clear distinction between simulated and measured values.
- Expand the paper toward the requested approximately 45 pages only with substantive methodology, analysis, diagrams, and results—not padding.

## Non-negotiable validity rules

- Do not claim quantum speedup: simulated annealing is a classical heuristic.
- Do not claim measured energy when using a power model.
- Do not claim hard real-time guarantees from a simulator alone.
- Do not compare algorithms with unequal workloads, hardware budgets, or stopping rules without explaining the difference.
- Do not present target improvements as observed results.
- Validate QUBO penalty/slack encoding against the original constraints using small exhaustive test cases.
