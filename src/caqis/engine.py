"""Hybrid CA-QIS policy: QUBO search with independent validation and fallback."""

from __future__ import annotations

from collections.abc import Iterable
from math import ceil, floor
from time import perf_counter

import numpy as np

from .annealing import deterministic_feasible_local_search, feasible_simulated_annealing
from .candidates import build_candidates, validate_plan
from .models import CarbonSignal, EdgeNode, SchedulePlan, Workload
from .policies import carbon_aware_greedy
from .qubo import QuboModel, build_qubo
from .rejection import rejection_cost_for_plan
from .repair import repair_incomplete_plan


def _encode_feasible_warm_start(
    model: QuboModel,
    plan: SchedulePlan,
    workloads: list[Workload],
    nodes: list[EdgeNode],
    cpu_quantum_cores: float = 0.25,
    memory_quantum_gb: float = 0.25,
) -> np.ndarray:
    """Encode a validated classical plan, including binary capacity slack bits."""
    bits = np.zeros(len(model.labels), dtype=np.int8)
    selected = {(item.workload_id, item.node_id) for item in plan.placements}
    for workload_id, index in model.rejection_by_workload.items():
        if workload_id in plan.unassigned:
            bits[index] = 1
    for index, candidate in model.candidate_by_index.items():
        if (candidate.workload_id, candidate.node_id) in selected:
            bits[index] = 1

    workload_map = {item.workload_id: item for item in workloads}
    node_map = {item.node_id: item for item in nodes}
    for node_id, node in node_map.items():
        for resource, quantum, capacity, attribute in (
            ("cpu", cpu_quantum_cores, node.cpu_cores, "cpu_cores"),
            ("memory", memory_quantum_gb, node.memory_gb, "memory_gb"),
        ):
            capacity_units = floor(capacity / quantum + 1e-10)
            used_units = sum(
                ceil(getattr(workload_map[item.workload_id], attribute) / quantum - 1e-10)
                for item in plan.placements
                if item.node_id == node_id
            )
            slack = capacity_units - used_units
            if slack < 0:
                raise ValueError(f"warm start exceeds quantized {resource} capacity on {node_id}")
            for index, label in enumerate(model.labels):
                prefix = f"slack:{node_id}:{resource}:"
                if label.startswith(prefix):
                    bit = int(label[len(prefix) :])
                    if slack & (1 << bit):
                        bits[index] = 1
    return bits


def hybrid_schedule(
    workloads: Iterable[Workload],
    nodes: Iterable[EdgeNode],
    carbon_signal: CarbonSignal,
    *,
    seed: int = 42,
    time_budget_s: float = 0.25,
    max_sweeps: int = 2_000,
    cpu_quantum_cores: float = 0.25,
    memory_quantum_gb: float = 0.25,
    carbon_weight: float = 0.6,
    latency_weight: float = 0.25,
    energy_weight: float = 0.15,
    rejection_penalty_scale: float = 1.0,
    enable_pair_swaps: bool = True,
    enable_three_way_moves: bool = False,
    enable_local_search: bool = True,
    local_search_time_budget_s: float = 0.1,
    local_search_max_iterations: int = 20,
    annealing_restarts: int = 1,
    annealing_initial_temperature: float = 0.08,
    annealing_final_temperature: float = 0.001,
    enable_assignment_repair: bool = False,
) -> SchedulePlan:
    """Run warm-started QUBO annealing, validate independently, and fall back."""
    if rejection_penalty_scale <= 0:
        raise ValueError("rejection_penalty_scale must be positive")
    started = perf_counter()
    workload_list = list(workloads)
    node_list = list(nodes)
    candidates = build_candidates(workload_list, node_list, carbon_signal)
    greedy_plan = carbon_aware_greedy(workload_list, node_list, carbon_signal)

    try:
        model = build_qubo(
            candidates,
            workload_list,
            node_list,
            cpu_quantum_cores=cpu_quantum_cores,
            memory_quantum_gb=memory_quantum_gb,
            carbon_weight=carbon_weight,
            latency_weight=latency_weight,
            energy_weight=energy_weight,
            rejection_penalty_scale=rejection_penalty_scale,
        )
        greedy_errors = validate_plan(greedy_plan, workload_list, node_list, carbon_signal)
        if greedy_errors:
            raise ValueError("invalid greedy warm start: " + "; ".join(greedy_errors))
        initial_bits = _encode_feasible_warm_start(
            model,
            greedy_plan,
            workload_list,
            node_list,
            cpu_quantum_cores=cpu_quantum_cores,
            memory_quantum_gb=memory_quantum_gb,
        )
        if annealing_restarts < 1:
            raise ValueError("annealing_restarts must be at least one")
        bits = initial_bits.copy()
        objective = model.energy(bits)
        solver_ms = 0.0
        restart_budget = time_budget_s / annealing_restarts
        for restart in range(annealing_restarts):
            restart_bits, restart_objective, restart_ms = feasible_simulated_annealing(
                model,
                workload_list,
                node_list,
                seed=seed + restart * 104729,
                time_budget_s=restart_budget,
                max_sweeps=max_sweeps,
                initial_temperature=annealing_initial_temperature,
                final_temperature=annealing_final_temperature,
                cpu_quantum_cores=cpu_quantum_cores,
                memory_quantum_gb=memory_quantum_gb,
                enable_pair_swaps=enable_pair_swaps,
                enable_three_way_moves=enable_three_way_moves,
                initial_bits=initial_bits,
            )
            solver_ms += restart_ms
            if restart_objective < objective - 1e-12:
                bits = restart_bits
                objective = restart_objective
        if enable_local_search:
            bits, objective, refinement_ms = deterministic_feasible_local_search(
                model,
                workload_list,
                node_list,
                initial_bits=bits,
                cpu_quantum_cores=cpu_quantum_cores,
                memory_quantum_gb=memory_quantum_gb,
                max_iterations=local_search_max_iterations,
                time_budget_s=local_search_time_budget_s,
            )
            solver_ms += refinement_ms
        candidate_plan = model.decode(bits, policy_name="caqis_feasible_qubo_annealing")
        if enable_assignment_repair:
            candidate_plan = repair_incomplete_plan(
                candidate_plan,
                candidates,
                workload_list,
                node_list,
                rejection_penalty_scale=rejection_penalty_scale,
            )
        candidate_plan.solver_objective = sum(
            placement.normalized_cost for placement in candidate_plan.placements
        ) + rejection_cost_for_plan(candidate_plan, workload_list, rejection_penalty_scale)
        candidate_plan.qubo_energy = objective
        candidate_plan.solver_time_ms = solver_ms
        candidate_plan.decision_time_ms = (perf_counter() - started) * 1000.0

        errors = validate_plan(candidate_plan, workload_list, node_list, carbon_signal)
        if errors:
            reason = "; ".join(errors)
            raise ValueError(reason)

        return candidate_plan

    except (ValueError, FloatingPointError, OverflowError) as exc:
        fallback = greedy_plan
        fallback.policy_name = "caqis_classical_fallback"
        fallback.fallback_reason = str(exc)
        fallback.decision_time_ms = (perf_counter() - started) * 1000.0
        errors = validate_plan(fallback, workload_list, node_list, carbon_signal)
        if errors:
            raise RuntimeError(f"classical fallback produced an invalid plan: {errors}") from exc
        return fallback
