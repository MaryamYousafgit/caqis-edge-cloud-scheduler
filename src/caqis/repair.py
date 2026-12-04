
"""Experimental deterministic repair for incomplete QUBO placement plans.

The operator attempts direct insertion and one-relocation exchanges while
preserving original CPU/memory feasibility. It is a heuristic, not an optimizer
or a guarantee of finding a globally best assignment.
"""

from __future__ import annotations

from collections.abc import Mapping

from .candidates import normalize_candidate_costs
from .models import EdgeNode, PlacementCandidate, SchedulePlan, Workload
from .rejection import rejection_penalty


def repair_incomplete_plan(
    plan: SchedulePlan,
    candidates_by_workload: Mapping[str, list[PlacementCandidate]],
    workloads: list[Workload],
    nodes: list[EdgeNode],
    *,
    rejection_penalty_scale: float = 1.0,
) -> SchedulePlan:
    """Try to replace explicit deferrals with feasible insertions or one-move exchanges.

    A repair is accepted only when it lowers the same normalized placement plus
    rejection-cost objective. Existing assignments are never silently dropped.
    The returned plan is a new object; the input plan is left unchanged.
    """
    if rejection_penalty_scale <= 0:
        raise ValueError("rejection_penalty_scale must be positive")

    workload_map = {item.workload_id: item for item in workloads}
    node_map = {item.node_id: item for item in nodes}
    normalized = normalize_candidate_costs(candidates_by_workload)

    placements = {item.workload_id: item for item in plan.placements}
    unassigned = dict(plan.unassigned)
    cpu_used = {node_id: 0.0 for node_id in node_map}
    memory_used = {node_id: 0.0 for node_id in node_map}

    for placement in placements.values():
        workload = workload_map[placement.workload_id]
        cpu_used[placement.node_id] += workload.cpu_cores
        memory_used[placement.node_id] += workload.memory_gb

    penalties = {
        workload_id: rejection_penalty(workload, rejection_penalty_scale)
        for workload_id, workload in workload_map.items()
    }

    def fits(workload: Workload, node_id: str) -> bool:
        node = node_map[node_id]
        return (
            cpu_used[node_id] + workload.cpu_cores <= node.cpu_cores + 1e-9
            and memory_used[node_id] + workload.memory_gb <= node.memory_gb + 1e-9
        )

    def add(placement: PlacementCandidate, workload: Workload) -> None:
        placements[workload.workload_id] = placement
        cpu_used[placement.node_id] += workload.cpu_cores
        memory_used[placement.node_id] += workload.memory_gb
        unassigned.pop(workload.workload_id, None)

    def remove(placement: PlacementCandidate, workload: Workload) -> None:
        placements.pop(workload.workload_id)
        cpu_used[placement.node_id] -= workload.cpu_cores
        memory_used[placement.node_id] -= workload.memory_gb

    eligible_unassigned = [
        workload_map[workload_id]
        for workload_id in unassigned
        if workload_id in workload_map and normalized.get(workload_id)
    ]
    eligible_unassigned.sort(key=lambda item: (-penalties[item.workload_id], item.workload_id))

    for target in eligible_unassigned:
        target_id = target.workload_id
        target_reason = unassigned[target_id]
        old_rejection_cost = penalties[target_id]
        options = sorted(
            normalized.get(target_id, []),
            key=lambda item: (item.normalized_cost, item.node_id),
        )
        best_direct = next(
            (
                option
                for option in options
                if option.normalized_cost < old_rejection_cost and fits(target, option.node_id)
            ),
            None,
        )
        if best_direct is not None:
            add(best_direct, target)
            continue

        best_exchange = None
        best_delta = 0.0
        for target_option in options:
            if target_option.normalized_cost >= old_rejection_cost:
                continue
            occupants = sorted(
                (
                    placement
                    for placement in placements.values()
                    if placement.node_id == target_option.node_id
                ),
                key=lambda item: (-item.normalized_cost, item.workload_id),
            )
            for incumbent in occupants:
                incumbent_workload = workload_map[incumbent.workload_id]
                remove(incumbent, incumbent_workload)
                target_fits = fits(target, target_option.node_id)
                if target_fits:
                    alternatives = sorted(
                        (
                            option
                            for option in normalized.get(incumbent.workload_id, [])
                            if option.node_id != target_option.node_id
                        ),
                        key=lambda item: (item.normalized_cost, item.node_id),
                    )
                    for alternative in alternatives:
                        if fits(target, target_option.node_id):
                            add(target_option, target)
                            if fits(incumbent_workload, alternative.node_id):
                                delta = (
                                    target_option.normalized_cost
                                    + alternative.normalized_cost
                                    - incumbent.normalized_cost
                                    - old_rejection_cost
                                )
                                if delta < best_delta:
                                    best_delta = delta
                                    best_exchange = (target, target_option, incumbent_workload,
                                                     incumbent, alternative)
                            remove(target_option, target)
                            # A trial insertion must not silently consume the
                            # target's explicit deferral record.
                            unassigned[target_id] = target_reason
                add(incumbent, incumbent_workload)

        if best_exchange is not None:
            target_workload, target_option, incumbent_workload, incumbent, alternative = (
                best_exchange
            )
            remove(incumbent, incumbent_workload)
            add(target_option, target_workload)
            add(alternative, incumbent_workload)

    result = SchedulePlan(
        policy_name=f"{plan.policy_name}_repaired",
        placements=list(placements.values()),
        unassigned=unassigned,
        decision_time_ms=plan.decision_time_ms,
        solver_energy_j=plan.solver_energy_j,
        solver_objective=plan.solver_objective,
        qubo_energy=plan.qubo_energy,
        solver_time_ms=plan.solver_time_ms,
        fallback_reason=plan.fallback_reason,
    )
    return result
