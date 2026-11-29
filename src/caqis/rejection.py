"""Shared workload rejection costs for the constrained placement optimizers."""

from __future__ import annotations

from .models import Workload

# The normalized placement objective is bounded to [0, 1] per candidate.
# Rejection costs are deliberately in the same scale, with class and urgency
# multipliers making critical, time-sensitive work more expensive to defer.
_CLASS_PRIORITY = {
    "safety_critical": 2.0,
    "interactive": 1.25,
    "batch": 0.65,
}


def rejection_penalty(workload: Workload) -> float:
    """Return a deterministic, dimensionless cost for deferring one workload.

    Urgency is estimated from the fastest known runtime plus network delay
    relative to the deadline. It is a scheduling preference, not a probability.
    """
    fastest = min(
        (
            runtime + workload.network_latency_ms_by_node.get(node_id, 0.0) / 1000.0
            for node_id, runtime in workload.runtime_s_by_node.items()
        ),
        default=workload.deadline_s,
    )
    urgency = min(1.0, fastest / workload.deadline_s)
    priority = _CLASS_PRIORITY.get(workload.workload_class, 1.0)
    return 0.35 + 0.45 * priority + 0.20 * urgency


def rejection_cost_for_plan(plan, workloads: list[Workload]) -> float:
    """Sum explicit optimizer deferrals, excluding hard-infeasible workloads."""
    return sum(
        rejection_penalty(workload)
        for workload in workloads
        if plan.unassigned.get(workload.workload_id, "").startswith("optimizer deferred workload")
    )
