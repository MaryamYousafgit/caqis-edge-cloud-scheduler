"""Exact mixed-integer linear placement reference for tractable instances."""

from __future__ import annotations

from time import perf_counter

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from .candidates import build_candidates, normalize_candidate_costs, validate_plan
from .models import CarbonSignal, EdgeNode, SchedulePlan, Workload
from .policies import carbon_aware_greedy
from .rejection import rejection_penalty


def milp_reference(
    workloads: list[Workload],
    nodes: list[EdgeNode],
    carbon_signal: CarbonSignal,
    *,
    time_limit_s: float = 10.0,
    rejection_penalty_scale: float = 1.0,
) -> SchedulePlan:
    """Solve the binary placement model with SciPy/HiGHS.

    This is intended as an exact or time-limited reference for small instances,
    not as an assumption that MILP scales to the full edge workload.
    """
    if time_limit_s <= 0:
        raise ValueError("time_limit_s must be positive")
    if rejection_penalty_scale <= 0:
        raise ValueError("rejection_penalty_scale must be positive")

    started = perf_counter()
    candidates = normalize_candidate_costs(build_candidates(workloads, nodes, carbon_signal))
    flat = [candidate for group in candidates.values() for candidate in group]
    if not flat:
        plan = SchedulePlan(
            policy_name="milp_reference",
            unassigned={item.workload_id: "no individually feasible node" for item in workloads},
        )
        plan.decision_time_ms = (perf_counter() - started) * 1000.0
        return plan

    workload_map = {item.workload_id: item for item in workloads}
    node_map = {item.node_id: item for item in nodes}
    rejection_index = {
        workload.workload_id: len(flat) + offset
        for offset, workload in enumerate(
            item for item in workloads if candidates[item.workload_id]
        )
    }
    variable_count = len(flat) + len(rejection_index)
    row_labels: list[tuple[str, str]] = []
    for workload in workloads:
        if candidates[workload.workload_id]:
            row_labels.append(("assignment", workload.workload_id))
    for node in nodes:
        row_labels.append(("cpu", node.node_id))
        row_labels.append(("memory", node.node_id))

    matrix = np.zeros((len(row_labels), variable_count), dtype=float)
    lower = np.full(len(row_labels), -np.inf)
    upper = np.full(len(row_labels), np.inf)
    objective = np.concatenate(
        (
            np.array([candidate.normalized_cost for candidate in flat], dtype=float),
            np.array(
                [
                    rejection_penalty(workload, rejection_penalty_scale)
                    for workload in workloads
                    if candidates[workload.workload_id]
                ],
                dtype=float,
            ),
        )
    )

    for row_index, (kind, key) in enumerate(row_labels):
        if kind == "assignment":
            lower[row_index] = 1.0
            upper[row_index] = 1.0
            for column, candidate in enumerate(flat):
                if candidate.workload_id == key:
                    matrix[row_index, column] = 1.0
            matrix[row_index, rejection_index[key]] = 1.0
        else:
            node = node_map[key]
            capacity = node.cpu_cores if kind == "cpu" else node.memory_gb
            upper[row_index] = capacity
            for column, candidate in enumerate(flat):
                if candidate.node_id == key:
                    workload = workload_map[candidate.workload_id]
                    matrix[row_index, column] = (
                        workload.cpu_cores if kind == "cpu" else workload.memory_gb
                    )

    result = milp(
        c=objective,
        integrality=np.ones(variable_count, dtype=int),
        bounds=Bounds(np.zeros(variable_count), np.ones(variable_count)),
        constraints=LinearConstraint(matrix, lower, upper),
        options={"time_limit": time_limit_s},
    )
    plan = SchedulePlan(policy_name="milp_reference")
    plan.solver_time_ms = (perf_counter() - started) * 1000.0
    plan.solver_objective = float(result.fun) if result.fun is not None else None

    if result.x is not None:
        plan.placements = [candidate for candidate, value in zip(flat, result.x) if value > 0.5]
        assigned = {item.workload_id for item in plan.placements}
        plan.unassigned = {
            workload.workload_id: (
                "no individually feasible node"
                if not candidates[workload.workload_id]
                else "optimizer deferred workload (rejection penalty)"
            )
            for workload in workloads
            if workload.workload_id not in assigned
        }
        errors = validate_plan(plan, workloads, nodes, carbon_signal)
        if not errors:
            plan.decision_time_ms = (perf_counter() - started) * 1000.0
            return plan
        failure_reason = "; ".join(errors)
    else:
        failure_reason = f"MILP status {result.status}: {result.message}"

    fallback = carbon_aware_greedy(workloads, nodes, carbon_signal)
    fallback.policy_name = "milp_classical_fallback"
    fallback.fallback_reason = failure_reason
    fallback.solver_time_ms = plan.solver_time_ms
    fallback.decision_time_ms = (perf_counter() - started) * 1000.0
    return fallback
