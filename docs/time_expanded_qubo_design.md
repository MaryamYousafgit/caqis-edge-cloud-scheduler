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

Five additional regression tests cover duplicate identifiers, dependency cycles, altered options, and mismatched task sets. The focused QUBO test module now passes 20 tests; the full repository suite passes 79 tests. These checks improve implementation integrity but do not yet establish solver quality or research novelty.


## Synthetic model-construction scaling study (4 December 2026)

The reproducible runner `experiments/benchmark_time_qubo_scaling.py` measures model construction over increasing task counts. It uses four dependent workflows, two nodes, one shared link, a 40-slot horizon, two repetitions per size, and the median build time. All workload, network, power, and carbon inputs are synthetic.

| Tasks | Task options | Binary variables | Pairwise conflicts | Median build time | Heuristic tasks assigned |
|---:|---:|---:|---:|---:|---:|
| 4 | 300 | 1,260 | 894 | 67 ms | 4/4 |
| 8 | 600 | 1,560 | 16,552 | 269 ms | 8/8 |
| 12 | 900 | 1,860 | 34,594 | 730 ms | 12/12 |
| 16 | 1,200 | 2,160 | 55,020 | 1,476 ms | 16/16 |
| 24 | 1,800 | 2,760 | 103,024 | 3,373 ms | 24/24 |
| 32 | 2,400 | 3,360 | 160,564 | 6,697 ms | 32/32 |

The heuristic assigned every task in these constructed cases. Model-construction time increased from about 67 ms at four tasks to about 6.7 seconds at 32 tasks. The number of pairwise conflicts grew substantially faster than the number of binary variables. This is an implementation-level scalability warning: the current all-pairs conflict-generation approach is a bottleneck and should be optimized before attempting much larger instances.

The benchmark does **not** run the QUBO optimizer and does not establish that the QUBO improves carbon, makespan, or feasibility over the heuristic. The heuristic columns are contextual feasibility checks only. Raw rows are committed in `results/time_qubo_scaling.csv`. Reproduce with:

```powershell
python experiments\benchmark_time_qubo_scaling.py --sizes 4 8 12 16 24 32 --horizon 40 --repeats 2
```

These results are specific to the connected PC and this synthetic scenario generator; report them as a local model-construction microbenchmark, not a general hardware-independent complexity result.
