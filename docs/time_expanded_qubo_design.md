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

With the verified feasible warm start, **5 of 5 runs remained feasible** under the same 0.25-second requested budget. The initial and final QUBO energy were both 0.0028 gCO2 in this small case; therefore, this test demonstrates feasibility preservation, not an objective improvement or a general solver advantage. Measured solver times were around 0.29â€“0.37 seconds, so the requested budget is not a hard real-time guarantee.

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
| 4 | 894 | 67.3 ms | 18.6 ms | 3.6Ã— |
| 8 | 16,552 | 269.2 ms | 74.4 ms | 3.6Ã— |
| 12 | 34,594 | 729.6 ms | 159.5 ms | 4.6Ã— |
| 16 | 55,020 | 1,475.7 ms | 140.3 ms | 10.5Ã— |
| 24 | 103,024 | 3,372.9 ms | 295.9 ms | 11.4Ã— |
| 32 | 160,564 | 6,697.0 ms | 386.2 ms | 17.3Ã— |

At 32 tasks, median model construction fell from about 6.7 seconds to 0.39 seconds while preserving the same generated conflict set. These are local microbenchmark measurements with only two repetitions per size, so the speedups should be treated as preliminary and machine-specific. They measure QUBO construction only, not annealing or schedule quality.

The before/after raw data are committed as `results/time_qubo_scaling_before_indexing.csv` and `results/time_qubo_scaling_after_indexing.csv`. The benchmark now writes to the optimized-results file by default.


## Feasibility-preserving carbon refinement (5 December 2026)

A deterministic classical coordinate-descent baseline has been added as `refine_feasible_schedule`. It starts from a complete independently validated schedule, considers alternative node/time options for one task at a time, and accepts a change only if the entire schedule remains feasible and total modeled carbon strictly decreases. It therefore preserves dependency, deadline, shared-link, and concurrent node-capacity constraints. It is a classical local-search procedure, not the simulated annealer and not evidence of quantum advantage.

The reproducible runner is `experiments/run_feasible_refinement_study.py`. It compares the cross-workflow heuristic against the refinement procedure in five deliberately constructed four-workflow cases. The shared-link transfer pattern and task runtimes are fixed while the edge-region carbon intensity varies from 55 to 75 gCO2/kWh. The heuristic initially places all four tasks on the cloud node. The refinement moves one task to the lower-carbon edge node while keeping all four tasks assigned.

| Edge carbon intensity (gCO2/kWh) | Heuristic carbon (gCO2) | Refined carbon (gCO2) | Carbon reduction | Makespan before â†’ after |
|---:|---:|---:|---:|---:|
| 55 | 0.008333 | 0.007694 | 7.68% | 6 â†’ 10 s |
| 60 | 0.008333 | 0.007825 | 6.10% | 6 â†’ 10 s |
| 65 | 0.008333 | 0.007956 | 4.53% | 6 â†’ 10 s |
| 70 | 0.008333 | 0.008088 | 2.95% | 6 â†’ 10 s |
| 75 | 0.008333 | 0.008219 | 1.38% | 6 â†’ 10 s |

Both schedules are independently validated in all five cases, all four tasks remain assigned, and there are no deadline misses. However, makespan rises from 6 seconds to 10 seconds: the carbon improvement uses the available deadline slack. This is an explicit carbon-versus-completion-time trade-off, not an unqualified improvement.

The five rows are a small parameter sweep over one synthetic scenario design, not five independent workload benchmarks. They establish that a feasible carbon-reducing move is possible in this constructed case; they do not show that the method generally beats the heuristic. All energy and carbon values are modeled estimates. Raw data: `results/feasible_refinement_study.csv`.

Reproduce with:

```powershell
python experiments\\run_feasible_refinement_study.py
```

The focused time-QUBO tests now include checks for carbon improvement, infeasible-seed rejection, and pass-limit validation. The refinement remains a baseline for broader scenario testing; it is not yet integrated into the default CA-QIS scheduler.

## Multi-scenario refinement evaluation (5 December 2026)

The first refinement sweep used five carbon-intensity values in one fixed four-task scenario. A broader follow-up now evaluates three shared-link/carbon profiles and four deterministic workload seeds per profile: 12 instances in total. Each instance contains eight tasks across three workflows: two three-stage chains and a third workflow that joins the first stage of both chains. CPU and memory requests, runtimes, deadlines, and transfer sizes vary by seed. The shared-link capacities are 16, 32, and 64 Mbps; corresponding edge-region carbon intensities are 90, 160, and 240 gCO2/kWh, while the cloud-region intensity is fixed at 420 gCO2/kWh.

The continuous-time cross-workflow heuristic cannot always be mapped directly into this time-expanded model because the QUBO rounds transfer, propagation, and compute durations conservatively to discrete slots. To avoid comparing an invalid seed, this experiment uses a separate slot-aware greedy seed builder. It selects one option per task in topological order and checks dependency completion, exclusive shared-link intervals, and node CPU/memory capacity. The same independently feasible seed is then evaluated before and after refine_feasible_schedule. This is a comparison against a slot-feasible greedy baseline, not a direct comparison against the continuous-time workflow heuristic.

All 12 baseline and refined schedules assigned all eight tasks and passed the independent validator. There were zero deadline misses in either set. Refinement accepted at least one task move and reduced modeled carbon in all 12 cases. The mean changes by profile were:

| Shared-link capacity | Edge carbon intensity | Mean carbon reduction | Mean makespan change |
|---:|---:|---:|---:|
| 16 Mbps | 90 gCO2/kWh | 28.87% | +1.25 s |
| 32 Mbps | 160 gCO2/kWh | 16.78% | +1.25 s |
| 64 Mbps | 240 gCO2/kWh | 7.88% | +0.75 s |

The results show a repeatable carbon-reducing move for these constructed instances, while makespan increases modestly on average. They do not establish global optimality, superiority over other schedulers, or generalization to real clusters. The three profiles vary both link capacity and edge carbon intensity together, so their separate effects cannot be isolated. There are only four seeds per profile, the workflow topology is fixed, carbon intensity is static, and link contention is modeled as exclusive transfer reservations rather than bandwidth sharing. Refinement runtime was approximately 1.7â€“3.7 seconds per instance on the local development machine and should be treated as machine-specific.

Reproduce the run and figures with these commands:

python experiments\run_multi_scenario_refinement.py --seeds 4
python experiments\analyze_multi_scenario_refinement.py

Raw data: results/multi_scenario_refinement.csv. Figures: figures/multi_scenario_refinement_carbon.png and figures/multi_scenario_refinement_makespan.png. These results are synthetic simulation estimates, not physical measurements or evidence of quantum advantage.
