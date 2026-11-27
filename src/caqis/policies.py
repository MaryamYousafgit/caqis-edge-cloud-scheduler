"""Classical scheduling baselines used as controls in the evaluation."""

from collections.abc import Callable, Iterable
from time import perf_counter

from .candidates import build_candidates, normalize_candidate_costs
from .models import CarbonSignal, EdgeNode, PlacementCandidate, SchedulePlan, Workload


def _fits(
    candidate: PlacementCandidate,
    workload: Workload,
    nodes_by_id: dict[str, EdgeNode],
    cpu_used: dict[str, float],
    memory_used: dict[str, float],
) -> bool:
    node = nodes_by_id[candidate.node_id]
    return (
        cpu_used[node.node_id] + workload.cpu_cores <= node.cpu_cores + 1e-9
        and memory_used[node.node_id] + workload.memory_gb <= node.memory_gb + 1e-9
    )


def _schedule(
    policy_name: str,
    workloads: Iterable[Workload],
    nodes: Iterable[EdgeNode],
    carbon_signal: CarbonSignal,
    choose: Callable[[list[PlacementCandidate], int], PlacementCandidate],
) -> SchedulePlan:
    started = perf_counter()
    workload_list = sorted(workloads, key=lambda item: (item.deadline_s, item.workload_id))
    node_list = list(nodes)
    nodes_by_id = {node.node_id: node for node in node_list}
    candidates = build_candidates(workload_list, node_list, carbon_signal)
    normalized = normalize_candidate_costs(candidates)

    plan = SchedulePlan(policy_name=policy_name)
    cpu_used = {node.node_id: 0.0 for node in node_list}
    memory_used = {node.node_id: 0.0 for node in node_list}
    rotation = 0

    for workload in workload_list:
        options = normalized[workload.workload_id]
        if not options:
            plan.unassigned[workload.workload_id] = "no individually feasible node"
            continue
        feasible = [
            item for item in options if _fits(item, workload, nodes_by_id, cpu_used, memory_used)
        ]
        if not feasible:
            plan.unassigned[workload.workload_id] = "aggregate node capacity exhausted"
            continue

        selected = choose(feasible, rotation)
        plan.placements.append(selected)
        cpu_used[selected.node_id] += workload.cpu_cores
        memory_used[selected.node_id] += workload.memory_gb
        rotation = (rotation + 1) % max(1, len(node_list))

    plan.solver_objective = sum(item.normalized_cost for item in plan.placements)
    plan.decision_time_ms = (perf_counter() - started) * 1000.0
    return plan


def round_robin(
    workloads: Iterable[Workload],
    nodes: Iterable[EdgeNode],
    carbon_signal: CarbonSignal,
) -> SchedulePlan:
    """Carbon-agnostic feasible placement, rotating through candidate nodes."""
    node_list = list(nodes)
    node_order = {node.node_id: index for index, node in enumerate(node_list)}
    return _schedule(
        "round_robin",
        workloads,
        node_list,
        carbon_signal,
        lambda options, rotation: min(
            options,
            key=lambda item: (
                (node_order[item.node_id] - rotation) % max(1, len(node_order)),
                item.node_id,
            ),
        ),
    )


def minimum_completion_time(
    workloads: Iterable[Workload],
    nodes: Iterable[EdgeNode],
    carbon_signal: CarbonSignal,
) -> SchedulePlan:
    """Carbon-agnostic baseline minimizing predicted end-to-end latency."""
    return _schedule(
        "minimum_completion_time",
        workloads,
        nodes,
        carbon_signal,
        lambda options, _: min(
            options, key=lambda item: (item.completion_latency_ms, item.node_id)
        ),
    )


def carbon_aware_greedy(
    workloads: Iterable[Workload],
    nodes: Iterable[EdgeNode],
    carbon_signal: CarbonSignal,
) -> SchedulePlan:
    """Greedy policy minimizing the normalized carbon/latency/energy objective."""
    return _schedule(
        "carbon_aware_greedy",
        workloads,
        nodes,
        carbon_signal,
        lambda options, _: min(options, key=lambda item: (item.normalized_cost, item.node_id)),
    )
