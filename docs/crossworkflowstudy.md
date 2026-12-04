# Cross-Workflow Bottleneck-Aware Carbon Scheduling: Initial Pilot

## Purpose

This study extends the CA-QIS research prototype from independent workload placement in one scheduling epoch to a set of dependent workflows that share network resources. The pilot explicitly represents task dependencies, input-transfer volume, shared-link capacity, node CPU/memory reservations, deadlines, and estimated operational carbon.

The extension is an additional deterministic scheduling heuristic that uses the existing CA-QIS workload, node, and carbon models. It is not yet a dependency-aware QUBO formulation and does not replace the original hybrid optimizer.

## Research question

How does shared network-link contention affect workflow completion, makespan, and estimated carbon per completed task when multiple dependent workflows compete for edge-cloud resources?

## Prototype design

- 24 tasks are divided into four workflows, with six tasks in each workflow.
- Each workflow is a linear chain: each task after the first depends on its immediate predecessor.
- Every task transfers 2 MB over one shared backbone link.
- The link-capacity conditions are 25, 50, and 100 Mbps.
- Ten deterministic synthetic seeds are evaluated per condition.
- The same task, node, runtime, power, and carbon inputs are used in the shared-link and no-contention workflow conditions.
- The workflow deadlines are set to eight times the generated per-task deadline to create a longer workflow scheduling horizon for this initial stress test.
- Transfers using the same link are serialized. Node compute tasks may overlap when aggregate CPU and memory reservations remain within the node capacities.
- A task is marked unassigned if no candidate node and resource schedule can meet its deadline. Its dependent tasks are then marked blocked.

The no-contention ablation retains workflow dependencies and node resource reservations but removes the network transfer path. This isolates the effect of the modeled shared link.

The original CA-QIS hybrid policy is also recorded as a contextual baseline. It schedules a batch of workloads without workflow-DAG or shared-link semantics, so its makespan and completion results are **not a directly equivalent comparison** with the workflow simulator.

## Initial results

Ten seeds × 24 tasks per condition; values below are means across seeds.

| Condition | Completion rate | Workflow makespan (s) | Carbon per completed task (gCO2) |
|---|---:|---:|---:|
| No-contention workflow ablation | 100.0% | 10.61 | 0.000252 |
| Shared link, 25 Mbps | 75.4% | 17.30 | 0.000267 |
| Shared link, 50 Mbps | 97.1% | 15.00 | 0.000257 |
| Shared link, 100 Mbps | 98.3% | 12.19 | 0.000254 |

The pilot indicates that a constrained shared link can materially delay dependent workflows and cause deadline misses. At 25 Mbps, mean completion falls to 75.4%, while mean workflow makespan rises to 17.30 seconds. Higher link capacity improves completion and reduces the workflow completion horizon.

The estimated carbon per completed task is slightly higher under the shared-link conditions than in the no-contention ablation. Total estimated carbon is lower in some constrained conditions because fewer tasks complete; this must not be described as a carbon-efficiency improvement. The appropriate interpretation is a service-versus-carbon trade-off under network pressure.

The original CA-QIS hybrid batch baseline completed all tasks in this pilot and reported mean estimated carbon of approximately 0.007821 gCO2 per 24-task batch. Its scheduling semantics differ from the workflow simulation, so the number is contextual only.

## Figures and data

- results/cross_workflow_bottleneck_25mbps_10seed.csv
- results/cross_workflow_bottleneck_50mbps_10seed.csv
- results/cross_workflow_bottleneck_100mbps_10seed.csv
- results/cross_workflow_bottleneck_summary.csv
- figures/cross_workflow_completion_by_link_capacity.png
- figures/cross_workflow_makespan_by_link_capacity.png
- figures/cross_workflow_carbon_per_task_by_link_capacity.png

Reproduce the pilot from the repository root:

```powershell
python experiments\run_cross_workflow_bottleneck.py --seeds 10 --workloads 24 --link-capacity-mbps 25 --output results\cross_workflow_bottleneck_25mbps_10seed.csv
python experiments\run_cross_workflow_bottleneck.py --seeds 10 --workloads 24 --link-capacity-mbps 50 --output results\cross_workflow_bottleneck_50mbps_10seed.csv
python experiments\run_cross_workflow_bottleneck.py --seeds 10 --workloads 24 --link-capacity-mbps 100 --output results\cross_workflow_bottleneck_100mbps_10seed.csv
python experiments\analyze_cross_workflow_bottleneck.py
```

## Limitations and next experiments

This is an initial simulation pilot, not evidence of a universally optimal scheduler or a proven novel optimization method. The workloads, runtimes, power values, and carbon signals are synthetic; the model does not measure a physical network or data-center energy. The topology uses one shared link and linear workflow chains. Transfer reservation is a simplified single-lane model and does not yet represent packet-level queuing, full-duplex directions, retransmissions, or bandwidth sharing among simultaneous flows.

The next research steps are:

1. Test branching and joining DAGs, heterogeneous data volumes, multiple shared links, and more realistic workflow arrival patterns.
2. Compare several link capacities and network topologies over a larger paired seed set.
3. Add a network-aware objective and dependency/link-conflict terms to the existing QUBO formulation, rather than relying only on the new heuristic.
4. Compare against a matched dependency-aware baseline and a tractable MILP reference where feasible.
5. Report paired uncertainty and statistical tests, including completion, makespan, carbon per completed task, and scheduling overhead.

All results must remain clearly labeled as simulated estimates until validated against measured infrastructure.
