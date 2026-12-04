# Time-expanded QUBO design note

## Purpose
Add a separate time-expanded QUBO formulation for cross-workflow scheduling while preserving the existing single-epoch `build_qubo` model and its tests. This is an implementation design, not a novelty or performance claim.

## Decision representation
For each task, node, and discrete start slot that passes individual feasibility checks, create a binary decision variable `x(task,node,start)`. A selected variable assigns the task to that node and start time. The slot size and scheduling horizon are explicit experiment parameters; task runtime and transfer duration are rounded conservatively to slots.

## Constraints to encode
1. Exactly one feasible option per task, with an explicit reject option only if the experiment permits task rejection.
2. Precedence: any child option starting before a selected parent finishes is incompatible. For each such pair, add a quadratic conflict penalty.
3. Shared-link contention: two transfer options using the same link during overlapping slots are incompatible. A transfer's route and duration are part of its option.
4. Node capacity: for every node and time slot, selected tasks' CPU and memory demand must not exceed capacity. This requires a bounded binary slack encoding for each resource/time constraint; do not approximate cumulative capacity using pairwise-only conflicts.
5. Deadline/horizon: discard options that cannot finish by their deadline or within the modeled horizon.

## Objective
Use normalized estimated carbon as the primary placement cost, with explicit completion/deadline terms and documented weights. The model uses a fixed carbon-intensity snapshot unless a time-varying signal is supplied; results must state this limitation. The objective and penalties must be tested against direct constraint residual evaluation, not only the Q matrix.

## Validation gates
- Tiny instances: enumerate all binary states and compare the QUBO minimum with a brute-force feasible schedule.
- Independently validate decoded schedules for exactly-one assignment, precedence, shared-link non-overlap, node CPU/memory capacity, and deadlines.
- Test infeasible instances, empty candidate sets, slot rounding, and deterministic decoding.
- Preserve the current QUBO API and its tests.
- Only after these pass, run matched experiments against the workflow heuristic and clearly label synthetic estimates. Do not describe the formulation as novel until literature review and comparison substantiate that claim.

## Implementation order
1. Add option-generation and schedule-validation primitives.
2. Add a separate `build_time_expanded_qubo` model.
3. Add exhaustive small-instance tests.
4. Add solver integration and experiment runner.
5. Report scaling limits and compare on matched workloads.

## Initial solver validation (synthetic, 4 tasks)

A reproducible runner is available at `experiments/run_time_qubo_validation.py`. It creates two two-stage workflows that share one network link, two heterogeneous nodes, and a fixed synthetic carbon signal. The runner first obtains a schedule from the independent cross-workflow heuristic, maps that schedule into time-indexed QUBO options, and independently validates it before using it as the annealer's initial state.

The first random-initialization experiment produced **0 feasible schedules in 5 runs** on a 300-variable instance. This exposed a practical limitation of single-bit-flip simulated annealing: a random state begins far from the exactly-one and resource constraints, and the short search budget did not reliably reach the feasible region.

With the verified feasible warm start, **5 of 5 runs remained feasible** under the same 0.25-second requested budget. The initial and final QUBO energy were both 0.0028 gCO2 in this small case; therefore, this test demonstrates feasibility preservation, not an objective improvement or a general solver advantage. Measured solver times were around 0.29–0.37 seconds, so the requested budget is not a hard real-time guarantee.

The CSV output is `results/time_qubo_validation.csv`. All values are synthetic estimates. The heuristic is currently used to construct a feasible initial state; comparisons must not present this as an independent QUBO-only solution. Further work should test larger and more varied instances, compare multiple initialization strategies, report feasibility rate and objective value separately, and assess scalability.


## Validator hardening (4 December 2026)

The implementation audit added input checks for duplicate node and link IDs and rejects cyclic workflow dependency graphs before generating options. The independent schedule validator now verifies that every selected option is an unchanged candidate from the supplied QUBO, that the model task set matches the supplied task set, and that transfer, propagation, compute, deadline, and resource details are consistent with the workload and link metadata. This prevents a modified or fabricated option from being accepted as a valid schedule.

Five additional regression tests cover duplicate identifiers, dependency cycles, altered options, and mismatched task sets. The focused QUBO test module now passes 20 tests; this count was later increased by additional regression coverage. These checks improve implementation integrity but do not yet establish solver quality or research novelty.


## Conflict-generation optimization and matched rerun (4 December 2026)

The first scaling profile identified the all-pairs option comparison as the main model-construction bottleneck. It has been replaced with two targeted procedures: precedence conflicts are generated only between options belonging to directly dependent tasks, and shared-link conflicts are generated by sorting transfer intervals separately for each link and checking only potentially overlapping intervals. Options belonging to the same task are excluded because exactly-one assignment already makes those alternatives mutually exclusive.

The optimized implementation was checked against a pairwise reference calculation. A regression test verifies that the indexed implementation produces the same conflict set for a linked, dependent test case; another test verifies that alternative node placements for the same task do not conflict with one another. A separate exhaustive pairwise comparison on the 32-task scaling case confirmed exact equality: both methods generated the same 160,564 conflict pairs. The focused time-QUBO tests now pass 25 tests after the feasibility-preserving refinement additions. The full repository suite passes 84 tests.

A matched rerun used the same synthetic scenario generator, task counts, 40-slot horizon, and two repetitions per size. The conflict counts, task options, and variable counts are identical before and after optimization:

| Tasks | Pairwise conflicts | Build before indexing | Build after indexing | Approx. speedup |
|---:|---:|---:|---:|---:|
| 4 | 894 | 67.3 ms | 18.6 ms | 3.6× |
| 8 | 16,552 | 269.2 ms | 74.4 ms | 3.6× |
| 12 | 34,594 | 729.6 ms | 159.5 ms | 4.6× |
| 16 | 55,020 | 1,475.7 ms | 140.3 ms | 10.5× |
| 24 | 103,024 | 3,372.9 ms | 295.9 ms | 11.4× |
| 32 | 160,564 | 6,697.0 ms | 386.2 ms | 17.3× |

At 32 tasks, median model construction fell from about 6.7 seconds to 0.39 seconds while preserving the same generated conflict set. These are local microbenchmark measurements with only two repetitions per size, so the speedups should be treated as preliminary and machine-specific. They measure QUBO construction only, not annealing or schedule quality.

The before/after raw data are committed as `results/time_qubo_scaling_before_indexing.csv` and `results/time_qubo_scaling_after_indexing.csv`. The benchmark now writes to the optimized-results file by default.


## Feasibility-preserving carbon refinement (5 December 2026)

A deterministic classical coordinate-descent baseline has been added as `refine_feasible_schedule`. It starts from a complete independently validated schedule, considers alternative node/time options for one task at a time, and accepts a change only if the entire schedule remains feasible and total modeled carbon strictly decreases. It therefore preserves dependency, deadline, shared-link, and concurrent node-capacity constraints. It is a classical local-search procedure, not the simulated annealer and not evidence of quantum advantage.

The reproducible runner is `experiments/run_feasible_refinement_study.py`. It compares the cross-workflow heuristic against the refinement procedure in five deliberately constructed four-workflow cases. The shared-link transfer pattern and task runtimes are fixed while the edge-region carbon intensity varies from 55 to 75 gCO2/kWh. The heuristic initially places all four tasks on the cloud node. The refinement moves one task to the lower-carbon edge node while keeping all four tasks assigned.

| Edge carbon intensity (gCO2/kWh) | Heuristic carbon (gCO2) | Refined carbon (gCO2) | Carbon reduction | Makespan before → after |
|---:|---:|---:|---:|---:|
| 55 | 0.008333 | 0.007694 | 7.68% | 6 → 10 s |
| 60 | 0.008333 | 0.007825 | 6.10% | 6 → 10 s |
| 65 | 0.008333 | 0.007956 | 4.53% | 6 → 10 s |
| 70 | 0.008333 | 0.008088 | 2.95% | 6 → 10 s |
| 75 | 0.008333 | 0.008219 | 1.38% | 6 → 10 s |

Both schedules are independently validated in all five cases, all four tasks remain assigned, and there are no deadline misses. However, makespan rises from 6 seconds to 10 seconds: the carbon improvement uses the available deadline slack. This is an explicit carbon-versus-completion-time trade-off, not an unqualified improvement.

The five rows are a small parameter sweep over one synthetic scenario design, not five independent workload benchmarks. They establish that a feasible carbon-reducing move is possible in this constructed case; they do not show that the method generally beats the heuristic. All energy and carbon values are modeled estimates. Raw data: `results/feasible_refinement_study.csv`.

Reproduce with:

```powershell
python experiments\\run_feasible_refinement_study.py
```

The focused time-QUBO tests now include checks for carbon improvement, infeasible-seed rejection, and pass-limit validation. The refinement remains a baseline for broader scenario testing; it is not yet integrated into the default CA-QIS scheduler.
