"""Selective conservative quantization and feasibility certificates.

This module is an experimental foundation for APFC-QUBO. It does not run an
optimizer; it identifies which node/resource scales are too coarse for a
continuously feasible candidate and refines only those scales.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from math import ceil, floor

from .models import EdgeNode, Workload

ResourceKey = tuple[str, str]


def conservative_units(demand: float, capacity: float, quantum: float) -> tuple[int, int]:
    """Return (rounded-up demand units, rounded-down capacity units)."""
    if demand < 0 or capacity < 0 or quantum <= 0:
        raise ValueError("demand/capacity must be nonnegative and quantum positive")
    return ceil(demand / quantum - 1e-10), floor(capacity / quantum + 1e-10)


def certify_quantized_placement(
    workloads: Sequence[Workload],
    nodes: Sequence[EdgeNode],
    placements: Mapping[str, str],
    quanta: Mapping[ResourceKey, float],
) -> list[str]:
    """Return violations of conservative integer CPU/memory capacity limits."""
    workload_map = {item.workload_id: item for item in workloads}
    node_map = {item.node_id: item for item in nodes}
    errors: list[str] = []
    for node_id, node in node_map.items():
        for resource, capacity, attribute in (
            ("cpu", node.cpu_cores, "cpu_cores"),
            ("memory", node.memory_gb, "memory_gb"),
        ):
            quantum = quanta[(node_id, resource)]
            used = sum(
                conservative_units(getattr(workload_map[wid], attribute), capacity, quantum)[0]
                for wid, assigned_node in placements.items()
                if assigned_node == node_id
            )
            capacity_units = conservative_units(0.0, capacity, quantum)[1]
            if used > capacity_units:
                errors.append(
                    f"{node_id}/{resource}: {used} demand units exceed "
                    f"{capacity_units} capacity units"
                )
    return errors


def selectively_refine_blocked_resources(
    workloads: Sequence[Workload],
    nodes: Sequence[EdgeNode],
    placements: Mapping[str, str],
    quanta: Mapping[ResourceKey, float],
    *,
    refinement_factor: float = 2.0,
) -> tuple[dict[ResourceKey, float], list[ResourceKey]]:
    """Halve only coarse scales blocking a placement that is feasible in real units.

    A continuously infeasible placement is not 'fixed' by changing precision.
    Returned keys are the node/resource constraints selectively refined.
    """
    if refinement_factor <= 1.0:
        raise ValueError("refinement_factor must be greater than one")
    workload_map = {item.workload_id: item for item in workloads}
    node_map = {item.node_id: item for item in nodes}
    loads: dict[ResourceKey, float] = defaultdict(float)
    for workload_id, node_id in placements.items():
        if workload_id not in workload_map or node_id not in node_map:
            raise ValueError("placements contain an unknown workload or node")
        workload = workload_map[workload_id]
        loads[(node_id, "cpu")] += workload.cpu_cores
        loads[(node_id, "memory")] += workload.memory_gb

    refined = dict(quanta)
    blocked: list[ResourceKey] = []
    for node_id, node in node_map.items():
        for resource, capacity, attribute in (
            ("cpu", node.cpu_cores, "cpu_cores"),
            ("memory", node.memory_gb, "memory_gb"),
        ):
            key = (node_id, resource)
            if key not in quanta or quanta[key] <= 0:
                raise ValueError(f"missing or invalid quantum for {node_id}/{resource}")
            actual_load = loads[key]
            if actual_load > capacity + 1e-9:
                continue
            quantum = quanta[key]
            demand_units = sum(
                conservative_units(
                    getattr(workload_map[workload_id], attribute), capacity, quantum
                )[0]
                for workload_id, assigned_node in placements.items()
                if assigned_node == node_id
            )
            capacity_units = conservative_units(0.0, capacity, quantum)[1]
            if demand_units > capacity_units:
                refined[key] = quantum / refinement_factor
                blocked.append(key)
    return refined, blocked
