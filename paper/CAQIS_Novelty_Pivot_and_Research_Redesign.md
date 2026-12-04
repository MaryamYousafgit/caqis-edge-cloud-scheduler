# CA-QIS Novelty Pivot and Research Redesign
Date: 2 December 2026
Status: Proposed research redesign; not yet implemented or experimentally validated.

## Executive decision
Do not claim novelty from carbon-aware placement, spatio-temporal shifting, deadline-aware deferral, QUBO, or simulated annealing in isolation. Recent literature already covers these ideas individually and in overlapping combinations. The defensible path is to make the paper about a narrower technical problem: feasibility-preserving QUBO scheduling for heterogeneous, capacity-constrained, non-preemptive edge-cloud batches when the optimizer must explicitly choose placement or bounded deferral, and when coarse resource encoding can otherwise create infeasible or incomplete schedules.

This is a candidate contribution, not a proven novelty claim. A targeted systematic related-work search and direct comparison are still required.

## Literature overlap discovered in the initial search

1. Asadov et al. (2025), "Carbon-Aware Spatio-Temporal Workload Shifting in Edge–Cloud Environments: A Review and Novel Algorithm," Sustainability 17(14), 6433, DOI 10.3390/su17146433. The paper reviews spatio-temporal carbon-aware scheduling and proposes a combined spatial/temporal edge-cloud approach, including operational and embodied impacts. Therefore, simultaneous spatial and temporal shifting is not a defensible novelty claim by itself. The article describes its proposed algorithm as not fully implemented. Publisher page: https://www.mdpi.com/2071-1050/17/14/6433

2. Chen, Dabas, Khuller, and Rivkin (arXiv:2610.29945, submitted 21 Oct 2026), "Pre-emptive Carbon Aware Scheduling for Edge Workloads." It studies time-varying carbon costs, deadlines, precedence, edge capacity, and cloud outsourcing/rejection penalties; provides theoretical algorithms and trace-based experiments. Therefore, deadline-aware carbon scheduling with edge/cloud outsourcing and rejection penalties is already an active and very recent research topic. Our work must distinguish its non-preemptive batch placement, heterogeneous multi-node capacity, QUBO encoding, and feasibility/repair problem carefully. Preprint: https://arxiv.org/abs/2610.29945

3. Lechowicz et al. (POMACS 2025, 9(1), Article 8, DOI 10.1145/3711701), "Learning-Augmented Competitive Algorithms for Spatiotemporal Online Allocation with Deadline Constraints" (also circulated as CarbonClipper). It studies online spatio-temporal allocation, deadlines, spatial movement costs, and learning-augmented algorithms with consistency/robustness trade-offs. Therefore, online spatio-temporal allocation under deadlines is not new. Source: https://arxiv.org/abs/2408.07831

4. Piontek, Haghshenas, and Aiello (Journal of Supercomputing 80, 549–569, 2024; DOI 10.1007/s11227-023-05506-7), "Carbon emission-aware job scheduling for Kubernetes deployments." It predicts carbon intensity and time-shifts non-critical jobs using a Kubernetes scheduler extension and real workload traces. Therefore, carbon-aware temporal shifting and Kubernetes scheduling are not new individually. Source: https://doi.org/10.1007/s11227-023-05506-7

5. Additional recent work surfaced in the search on adaptive carbon scheduling, carbon-aware federated orchestration, and multi-objective spatio-temporal shifting. These must be verified and compared before finalizing novelty language; search snippets alone are not sufficient evidence.

## What the current implementation actually contributes
The existing codebase already implements:
- A QUBO assignment model with placement and explicit defer variables.
- Conservative upward rounding of workload CPU/memory and downward rounding of node capacities.
- Binary slack variables for resource constraints.
- Warm-started classical simulated annealing.
- Feasible local search moves.
- Independent validation and a safe classical fallback.
- A common explicit rejection-cost rule shared across QUBO, GA, and MILP.
- Multi-epoch lifecycle experiments with queue aging, bounded deferrals, expiration, carbon variation, and paired seeds.

These are implemented features, but they are not automatically novel. The paper must show what is new relative to the closest papers and quantify the benefit of each mechanism.

## Recommended narrower contribution
Working concept: **Feasibility-Preserving, Deferral-Aware QUBO Repair for Heterogeneous Edge–Cloud Batch Placement**.

Research question:
Can a QUBO-based scheduler produce complete, resource-feasible placement-or-deferral decisions for heterogeneous, capacity-constrained edge-cloud batches more reliably under a fixed decision-time budget, while making the carbon/completion/latency trade-off explicit?

Potential contributions (only retain those that are implemented, compared, and supported):
1. A unified binary formulation that represents exactly one decision per eligible workload: assign to one feasible node or defer, with CPU and memory constraints encoded conservatively.
2. A deterministic feasibility-repair procedure that converts incomplete/invalid decoded states into valid assignment-or-deferral plans without silently dropping eligible jobs. The repair must be compared against the current fallback and against exact MILP where tractable.
3. A quantization-safety analysis that states and proves the direction of conservatism, then measures the capacity loss and objective impact caused by the chosen quanta.
4. A lifecycle evaluation of bounded deferral under queue aging, expiration and changing carbon signals, with the same arrival stream and accounting horizon across all policies.
5. A matched wall-clock-budget evaluation against greedy, GA and MILP, reporting quality, feasibility, completion, modeled carbon and decision overhead separately.

The novelty claim must be conditional on the literature comparison: do not say "first" or "novel" until a broader search supports it.

## Technical work required before the claim can be used

### A. Formalize the problem
Define workloads, nodes, eligible placements, CPU/memory capacities, deadline-feasible candidates, carbon/latency/energy costs, and defer decisions. Define whether the model is single-epoch or multi-epoch. Keep the main optimization problem consistent with the actual code. Explicitly separate modeled objectives from physical measurements.

### B. Formalize and prove quantization safety
For quantum q, demand units are ceil(d/q) and capacity units are floor(C/q). Therefore, if the encoded sum of rounded-up demands is no greater than the rounded-down capacity, the original continuous sum is no greater than C. Prove this for each resource and node. Then quantify conservatism: unused capacity caused by rounding, candidate/assignment loss, and objective gap versus unquantized MILP. Do not claim no feasible placement is lost unless exhaustive evidence proves it for all tested instances.

### C. Implement and test a repair operator
Proposed deterministic repair:
- Decode selected placements and defer bits.
- Resolve duplicate assignments deterministically.
- Check per-node CPU and memory using original continuous units.
- For each unassigned eligible workload, rank feasible placements by incremental objective.
- Attempt direct insertion; if blocked, evaluate bounded one- and two-workload relocation chains.
- If no feasible insertion exists, mark the workload as explicitly deferred with a recorded reason.
- Validate the final plan independently; if validation fails, reject the repaired plan and use the existing safe fallback.
Log repair attempts, moves, unresolved workloads, and time overhead.
This is only a design until coded, unit-tested, and measured.

### D. Run decisive experiments
1. Paired 100-seed baseline reproduction with current implementation.
2. Current fallback vs repair-enabled CA-QIS on identical seeds, workloads, carbon signals, and wall-clock budgets.
3. Common wall-clock budgets (e.g., 10, 50, 100, 250, 500 ms) for CA-QIS, GA, and MILP; report timeout and solver failure explicitly.
4. Ablations: no warm start; no local search; no repair; no explicit defer bit; coarse vs fine quantization.
5. Resource stress levels, workload counts, and heterogeneous node capacities.
6. Lifecycle stress with multiple carbon trajectories and queue-arrival patterns; ensure carbon signals are trace-backed or clearly synthetic.
7. Statistical analysis on paired seeds: effect sizes, confidence intervals, win/tie/loss counts, and Holm correction across predeclared comparisons.
8. Report QUBO variable count, matrix density, memory, solver time, repair time, fallback rate, and feasibility rate.

### E. Fix current evaluation weaknesses
- Existing carbon workload trace and DE/FR carbon time series are geographically unmatched.
- Current energy estimates exclude idle, network, scheduler, facility and embodied energy.
- Runtime and network latency are modeled assumptions rather than observed task execution measurements.
- Current lifecycle carbon multipliers are synthetic.
- Existing CA-QIS decision overhead is materially higher than MILP/GA in several studies.
- Private repository and unresolved carbon-data licensing constrain reproducibility.
These limitations must be addressed by new data where possible or narrowed claims where not possible.

## Proposed paper title
"Feasibility-Preserving QUBO Scheduling with Explicit Deferral for Resource-Constrained Edge–Cloud Workloads"

Alternative if lifecycle evaluation becomes the central contribution:
"Deferral-Aware QUBO Placement for Heterogeneous Edge–Cloud Workloads: Feasibility, Carbon, and Scheduling-Cost Trade-offs"

Avoid "Quantum Advantage", "Quantum Scheduler", "Optimal", "Real-Time", and "Production-Ready" in the title and claims.

## Go/no-go criteria
Do not promote this as the paper's novelty unless:
- The repair method is implemented and unit-tested.
- It improves a predeclared metric (e.g., valid assignment rate or completion under fixed budgets) without hiding carbon/latency regressions.
- It is compared fairly against the existing implementation and strong baselines.
- The quantization statement is formally correct and experimentally evaluated.
- The closest literature comparison explains the exact problem differences.
- Every result is regenerated from recorded scripts and raw outputs.

If the repair approach does not improve results, do not force it into the paper. Retain the honest negative result and reassess whether the contribution is sufficient for the target venue.

## Integrity constraints
- Do not fabricate experiments, data, references, author declarations, or performance improvements.
- Do not tune on the test seeds and report them as held-out evaluation.
- Do not call simulated carbon "measured emissions."
- Do not claim quantum hardware, quantum speedup, or quantum advantage.
- Preserve original reports and result files; create versioned experimental outputs.
- No conference acceptance can be guaranteed.
