"""Candidate generation, cost normalization, and independent validation."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

import numpy as np

from .models import CarbonSignal, EdgeNode, PlacementCandidate, SchedulePlan, Workload


def estimate_candidate(
    workload: Workload, node: EdgeNode, carbon_signal: CarbonSignal
) -> PlacementCandidate | None:
    """Return a deadline- and individual-capacity-feasible placement estimate.

    Energy is the incremental dynamic component of the node's linear power
    model. It deliberately excludes idle energy, which must be accounted for
    separately at cluster level in a hardware-calibrated study.
    """
    if workload.cpu_cores > node.cpu_cores or workload.memory_gb > node.memory_gb:
        return None
    runtime_s = workload.runtime_s_by_node.get(node.node_id)
    intensity = carbon_signal.intensity_gco2_kwh_by_region.get(node.region)
    if runtime_s is None or intensity is None:
        return None

    network_ms = workload.network_latency_ms_by_node.get(node.node_id, 0.0)
    completion_ms = runtime_s * 1000.0 + network_ms
    if completion_ms > workload.deadline_s * 1000.0:
        return None

    utilization_fraction = min(workload.cpu_cores / node.cpu_cores, 1.0)
    dynamic_power_w = (node.max_power_w - node.idle_power_w) * utilization_fraction
    energy_kwh = dynamic_power_w * runtime_s / 3_600_000.0
    carbon_gco2 = energy_kwh * intensity
    return PlacementCandidate(
        workload_id=workload.workload_id,
        node_id=node.node_id,
        estimated_energy_kwh=energy_kwh,
        estimated_carbon_gco2=carbon_gco2,
        completion_latency_ms=completion_ms,
    )


def build_candidates(
    workloads: Iterable[Workload],
    nodes: Iterable[EdgeNode],
    carbon_signal: CarbonSignal,
) -> dict[str, list[PlacementCandidate]]:
    """Build per-workload candidates after hard deadline and single-node filters."""
    node_list = list(nodes)
    result: dict[str, list[PlacementCandidate]] = {}
    for workload in workloads:
        candidates = [
            candidate
            for node in node_list
            if (candidate := estimate_candidate(workload, node, carbon_signal))
            is not None
        ]
        result[workload.workload_id] = candidates
    return result


def normalize_candidate_costs(
    candidates: Mapping[str, list[PlacementCandidate]],
    carbon_weight: float = 0.6,
    latency_weight: float = 0.25,
    energy_weight: float = 0.15,
) -> dict[str, list[PlacementCandidate]]:
    """Attach a stable [0, 1]-scaled weighted objective to each candidate."""
    weights = (carbon_weight, latency_weight, energy_weight)
    if any(weight < 0 for weight in weights) or sum(weights) <= 0:
        raise ValueError("objective weights must be non-negative and not all zero")

    flat = [candidate for group in candidates.values() for candidate in group]
    if not flat:
        return {key: [] for key in candidates}

    arrays = {
        "carbon": np.array([item.estimated_carbon_gco2 for item in flat]),
        "latency": np.array([item.completion_latency_ms for item in flat]),
        "energy": np.array([item.estimated_energy_kwh for item in flat]),
    }

    def scale(values: np.ndarray) -> np.ndarray:
        low, high = float(values.min()), float(values.max())
        return np.zeros_like(values) if high == low else (values - low) / (high - low)

    normalized = (
        carbon_weight * scale(arrays["carbon"])
        + latency_weight * scale(arrays["latency"])
        + energy_weight * scale(arrays["energy"])
    )
    costs = {id(candidate): float(value) for candidate, value in zip(flat, normalized)}
    return {
        workload_id: [
            PlacementCandidate(
                workload_id=item.workload_id,
                node_id=item.node_id,
                estimated_energy_kwh=item.estimated_energy_kwh,
                estimated_carbon_gco2=item.estimated_carbon_gco2,
                completion_latency_ms=item.completion_latency_ms,
                normalized_cost=costs[id(item)],
            )
            for item in group
        ]
        for workload_id, group in candidates.items()
    }


def validate_plan(
    plan: SchedulePlan,
    workloads: Iterable[Workload],
    nodes: Iterable[EdgeNode],
    carbon_signal: CarbonSignal,
) -> list[str]:
    """Independently validate assignment uniqueness, feasibility, and capacity."""
    workload_map = {item.workload_id: item for item in workloads}
    node_map = {item.node_id: item for item in nodes}
    errors: list[str] = []
    seen: set[str] = set()
    cpu_used: dict[str, float] = {node_id: 0.0 for node_id in node_map}
    memory_used: dict[str, float] = {node_id: 0.0 for node_id in node_map}

    for placement in plan.placements:
        workload = workload_map.get(placement.workload_id)
        node = node_map.get(placement.node_id)
        if workload is None:
            errors.append(f"unknown workload: {placement.workload_id}")
            continue
        if node is None:
            errors.append(f"unknown node: {placement.node_id}")
            continue
        if workload.workload_id in seen:
            errors.append(f"duplicate assignment: {workload.workload_id}")
            continue
        seen.add(workload.workload_id)

        expected = estimate_candidate(workload, node, carbon_signal)
        if expected is None:
            errors.append(f"hard constraint violation: {workload.workload_id} -> {node.node_id}")
            continue
        cpu_used[node.node_id] += workload.cpu_cores
        memory_used[node.node_id] += workload.memory_gb

    for node_id, node in node_map.items():
        if cpu_used[node_id] > node.cpu_cores + 1e-9:
            errors.append(f"CPU capacity exceeded on {node_id}")
        if memory_used[node_id] > node.memory_gb + 1e-9:
            errors.append(f"memory capacity exceeded on {node_id}")

    overlap = seen.intersection(plan.unassigned)
    if overlap:
        errors.append(f"workloads both assigned and unassigned: {sorted(overlap)}")
    unknown = (seen | set(plan.unassigned)) - set(workload_map)
    if unknown:
        errors.append(f"plan references unknown workloads: {sorted(unknown)}")
    missing = set(workload_map) - (seen | set(plan.unassigned))
    if missing:
        errors.append(f"workloads missing from plan: {sorted(missing)}")
    return errors
