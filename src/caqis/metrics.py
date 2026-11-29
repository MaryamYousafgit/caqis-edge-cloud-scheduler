"""Run-level metrics with explicit distinction between estimates and measurements."""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np

from .models import EdgeNode, SchedulePlan, Workload
from .rejection import rejection_cost_for_plan


def summarize_plan(
    plan: SchedulePlan,
    workloads: Iterable[Workload],
    nodes: Iterable[EdgeNode],
    *,
    rejection_penalty_scale: float = 1.0,
) -> dict[str, float | int | str | None]:
    if rejection_penalty_scale <= 0:
        raise ValueError("rejection_penalty_scale must be positive")
    workload_list = list(workloads)
    node_list = list(nodes)
    workload_map = {item.workload_id: item for item in workload_list}
    node_map = {item.node_id: item for item in node_list}
    completed = len(plan.placements)
    latencies = np.array([item.completion_latency_ms for item in plan.placements], dtype=float)
    max_completion_s = float(latencies.max() / 1000.0) if len(latencies) else 0.0
    cpu_utilization = []
    memory_utilization = []

    for node_id, node in node_map.items():
        assigned = [
            workload_map[item.workload_id]
            for item in plan.placements
            if item.node_id == node_id and item.workload_id in workload_map
        ]
        cpu_utilization.append(sum(item.cpu_cores for item in assigned) / node.cpu_cores)
        memory_utilization.append(sum(item.memory_gb for item in assigned) / node.memory_gb)

    return {
        "policy": plan.policy_name,
        "workloads_total": len(workload_list),
        "workloads_completed": completed,
        "workloads_unassigned": len(plan.unassigned),
        "completion_rate": completed / len(workload_list) if workload_list else 0.0,
        "estimated_energy_kwh": plan.total_energy_kwh,
        "estimated_operational_carbon_gco2": plan.total_carbon_gco2,
        "estimated_carbon_per_completed_workload_gco2": (
            plan.total_carbon_gco2 / completed if completed else None
        ),
        "mean_completion_latency_ms": float(latencies.mean()) if len(latencies) else None,
        "p95_completion_latency_ms": (
            float(np.percentile(latencies, 95)) if len(latencies) else None
        ),
        "batch_throughput_workloads_per_s": (
            completed / max_completion_s if max_completion_s > 0 else 0.0
        ),
        "mean_node_cpu_utilization": (float(np.mean(cpu_utilization)) if cpu_utilization else 0.0),
        "mean_node_memory_utilization": (
            float(np.mean(memory_utilization)) if memory_utilization else 0.0
        ),
        "decision_time_ms": plan.decision_time_ms,
        "solver_objective": plan.solver_objective,
        "normalized_placement_objective": sum(item.normalized_cost for item in plan.placements),
        "rejection_penalty_cost": rejection_cost_for_plan(
            plan, workload_list, rejection_penalty_scale
        ),
        "combined_normalized_objective": (
            sum(item.normalized_cost for item in plan.placements)
            + rejection_cost_for_plan(plan, workload_list, rejection_penalty_scale)
        ),
        "qubo_energy": plan.qubo_energy,
        "solver_time_ms": plan.solver_time_ms,
        "solver_energy_j_measured": plan.solver_energy_j,
        "fallback_reason": plan.fallback_reason,
    }
