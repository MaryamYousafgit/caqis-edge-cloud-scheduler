# CA-QIS Research Redesign v2: Adaptive-Precision Feasibility Certificates

Date: 2 December 2026
Status: research hypothesis and implementation specification; novelty is NOT established.

## 1. Decision: stop treating QUBO + annealing + repair as the contribution

The current combination is not sufficiently distinctive. Recent work already combines constrained cloud/fog QUBO scheduling, warm-started QAOA, feasibility-aware decoding and CP-SAT repair (Jha et al., 2026; DOI: 10.1007/s10791-026-10644-6). Carbon-aware scheduling with deadlines, outsourcing/deferral, uncertainty, and robust optimization is also active (Chen et al., arXiv:2610.29945; Ruparel, 2026; DOI: 10.1186/s13677-026-00904-7). General rolling-precision QUBO reformulations have also appeared (2026, Computers & Chemical Engineering; see search result for “Solving mixed-integer problems as QUBO: Encodings, reformulations, and rolling-precision algorithm”). Therefore, none of those ingredients alone can be claimed as novel.

## 2. Candidate contribution to investigate

**Adaptive-Precision, Feasibility-Certified QUBO (APFC-QUBO) for heterogeneous edge-cloud placement.**

Research question:
Can a scheduler reduce QUBO encoding size and solver effort by starting with coarse, conservative resource quantization and refining only the node-resource constraints that block promising placements, while guaranteeing that every accepted decoded placement satisfies the original continuous CPU and memory capacities?

The proposed contribution is not merely “use quantization”. It is the combination of:
1. a conservative, nested multi-resource encoding;
2. an adaptive refinement rule driven by resource-specific feasibility certificates and placement loss;
3. a formal no-false-feasible-schedule guarantee for every precision level;
4. an empirical characterization of the trade-off between QUBO size, feasible-solution retention, solver effort, and carbon/latency quality.

This is a candidate, not a verified novelty claim. A systematic search is still required, especially for adaptive discretization in multidimensional bin packing, QUBO capacity encoding, and rolling-precision integer optimization.

## 3. Core mathematical idea

For workload i, node n, resource r in {CPU, memory}, let demand be d[i,r] and node capacity be C[n,r]. At quantization step q[n,r] > 0, encode conservative integer demand and capacity:

D[i,n,r] = ceil(d[i,r] / q[n,r])
K[n,r] = floor(C[n,r] / q[n,r])

Any accepted assignment x must satisfy:

sum_i D[i,n,r] * x[i,n] <= K[n,r]   for every n,r.

**Feasibility proposition.** If the integer constraint above holds, then the original continuous constraint also holds:
sum_i d[i,r] * x[i,n] <= C[n,r].

Proof: d[i,r] <= q D[i,n,r], and q K[n,r] <= C[n,r]. Therefore
sum_i d[i,r] x[i,n] <= q sum_i D[i,n,r] x[i,n] <= q K[n,r] <= C[n,r].
This gives no false-feasible assignments. It does not guarantee that every continuously feasible assignment remains representable.

## 4. Nested precision refinement

Use a dyadic sequence q, q/2, q/4, ... for each node-resource pair. Refinement can only relax the conservative integer approximation in a nested manner: any assignment feasible at a coarser level remains feasible at the finer level, provided the integer scaling is implemented consistently. This nesting property must be formally checked for the exact implementation and tested exhaustively on small rational instances.

Proposed loop:
1. Build a coarse conservative QUBO.
2. Solve under a fixed, declared compute budget.
3. Decode and independently validate all candidates against original floating-point CPU/memory.
4. Record which node-resource constraints reject near-promising assignments and quantify the lost feasible packing opportunity.
5. Refine only those node-resource quantizers (halve q); leave non-binding dimensions coarse.
6. Rebuild/re-solve under the remaining budget; retain the best original-feasible candidate.
7. Stop when the budget is exhausted, no blocked constraint remains, or refinement no longer improves the best validated objective.
8. If no feasible candidate is produced, use the existing deterministic classical fallback.

Do not describe the procedure as globally optimal. It is a bounded heuristic with an exact feasibility check on returned assignments.

## 5. Candidate novelty claim (only if experiments support it)

“We introduce an adaptive-precision, feasibility-certified QUBO encoding for heterogeneous edge-cloud placement. Unlike a single globally fixed resource scale, the method selectively refines conservative CPU and memory encodings around binding node-resource constraints. Every accepted assignment is independently certified against original continuous capacities, while refinement controls the encoding-size/solution-quality trade-off.”

This claim must be narrowed or abandoned if prior work already presents the same combination.

## 6. Required baselines and ablations

Compare on identical workload instances, carbon signals, random seeds, and total wall-clock budgets:
- existing fixed-precision CA-QIS;
- APFC-QUBO adaptive precision;
- fixed fine precision (same finest q reached by APFC);
- fixed coarse precision;
- greedy / GA / MILP references;
- optionally a CP-SAT or MILP model with identical constraints and time limits.

Ablations:
- CPU-only refinement;
- memory-only refinement;
- both-resource refinement;
- uniform refinement of all dimensions;
- selective refinement;
- no feasibility certificate (diagnostic only; never as deployable method);
- repair disabled/enabled, reported separately.

Report:
- original-continuous feasibility violations (must be zero for accepted plans);
- fraction of continuously feasible placements lost due to coarse quantization on exact small instances;
- QUBO variable count, nonzero coefficients, matrix density and coefficient dynamic range;
- construction, solve, decode, validation and fallback time separately;
- completion/admission rate, carbon per completed workload, latency, energy assumptions;
- optimality gap on small instances with exact MILP;
- objective regret versus fixed-fine precision;
- carbon/latency trade-offs, not one composite score only;
- paired confidence intervals, effect sizes and corrected multiple comparisons.

## 7. Workload and evaluation corrections

The Azure Packing trace supplies resource requests/VM lifetime information, not measured task execution runtimes for this simulator. Keep runtime/network assumptions explicitly labeled as simulated. Add small exact instances generated from rational resource demands to verify the feasibility theorem and quantify conservative false negatives. Add larger synthetic stress cases for scale, but label them synthetic. Do not claim production deployment or quantum advantage.

The current DE/FR carbon signals and workload sample are not geographically matched. Treat carbon results as a controlled scenario study unless a defensible matching protocol/data source is established. Keep operational carbon boundaries explicit.

## 8. Go/no-go tests

Proceed only if:
- the mathematical no-false-feasible property passes exhaustive small-instance tests and property-based randomized tests;
- APFC-QUBO reduces encoding size or runtime versus fixed-fine precision at comparable quality;
- it improves a meaningful metric versus fixed-coarse precision without hiding losses in completion or latency;
- the result persists across resource heterogeneity, CPU/memory imbalance, workload scale and seed variation;
- literature review finds no prior method with the same selective refinement + certified resource feasibility combination.

If APFC does not beat fixed precision or strong classical methods, report the negative result honestly and reposition as an empirical boundary study rather than claim a new superior scheduler.

## 9. Immediate implementation sequence

1. Preserve all current results and manuscript files.
2. Inspect the existing QUBO construction and quantization interfaces before changing code.
3. Implement a standalone quantization module and exhaustive proof tests first.
4. Build a small exact benchmark generator and validate nested feasibility.
5. Add adaptive refinement as an opt-in experimental path; keep default CA-QIS unchanged.
6. Run matched-budget experiments and write a separate pilot report/CSV.
7. Only after the go/no-go tests, revise the paper and title.

## 10. Candidate title

“Adaptive-Precision, Feasibility-Certified QUBO Encoding for Heterogeneous Edge-Cloud Workload Placement”

Avoid “quantum advantage”, “optimal”, “real-time”, “production-ready”, or “novel” in the title until evidence justifies the claim.
