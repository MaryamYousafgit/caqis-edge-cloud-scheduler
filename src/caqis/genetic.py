"""Genetic-algorithm baseline for constrained workload placement."""

from __future__ import annotations

from time import perf_counter

import numpy as np

from .candidates import build_candidates, normalize_candidate_costs, validate_plan
from .models import CarbonSignal, EdgeNode, SchedulePlan, Workload
from .policies import carbon_aware_greedy
from .rejection import rejection_cost_for_plan, rejection_penalty


def genetic_algorithm(
    workloads: list[Workload],
    nodes: list[EdgeNode],
    carbon_signal: CarbonSignal,
    *,
    seed: int = 42,
    population_size: int = 40,
    generations: int = 100,
    mutation_rate: float = 0.12,
    rejection_penalty_scale: float = 1.0,
) -> SchedulePlan:
    """Minimize normalized placement cost with capacity penalties."""
    if population_size < 4 or generations < 1:
        raise ValueError("population_size must be >= 4 and generations >= 1")
    if not 0 <= mutation_rate <= 1:
        raise ValueError("mutation_rate must be between zero and one")
    if rejection_penalty_scale <= 0:
        raise ValueError("rejection_penalty_scale must be positive")

    started = perf_counter()
    rng = np.random.default_rng(seed)
    ordered_workloads = sorted(workloads, key=lambda item: (item.deadline_s, item.workload_id))
    candidates = normalize_candidate_costs(
        build_candidates(ordered_workloads, nodes, carbon_signal)
    )
    options = [candidates[item.workload_id] for item in ordered_workloads]
    if not any(options):
        plan = SchedulePlan(
            policy_name="genetic_algorithm",
            unassigned={
                item.workload_id: "no individually feasible node" for item in ordered_workloads
            },
        )
        plan.decision_time_ms = (perf_counter() - started) * 1000.0
        return plan

    node_map = {node.node_id: node for node in nodes}
    capacity_penalty = max(1_000_000.0, sum(len(group) for group in options) * 10_000.0)

    def score(genome: np.ndarray) -> float:
        total = 0.0
        cpu_used = {node.node_id: 0.0 for node in nodes}
        memory_used = {node.node_id: 0.0 for node in nodes}
        for index, choice in enumerate(genome):
            if choice < 0:
                total += rejection_penalty(ordered_workloads[index], rejection_penalty_scale)
                continue
            candidate = options[index][int(choice)]
            workload = ordered_workloads[index]
            total += candidate.normalized_cost
            cpu_used[candidate.node_id] += workload.cpu_cores
            memory_used[candidate.node_id] += workload.memory_gb
        for node_id, node in node_map.items():
            cpu_over = max(0.0, cpu_used[node_id] - node.cpu_cores)
            memory_over = max(0.0, memory_used[node_id] - node.memory_gb)
            total += capacity_penalty * (cpu_over / node.cpu_cores + memory_over / node.memory_gb)
        return total

    def decode(genome: np.ndarray) -> SchedulePlan:
        plan = SchedulePlan(policy_name="genetic_algorithm")
        for index, choice in enumerate(genome):
            workload = ordered_workloads[index]
            if choice < 0:
                plan.unassigned[workload.workload_id] = (
                    "no individually feasible node"
                    if not options[index]
                    else "optimizer deferred workload (rejection penalty)"
                )
            else:
                plan.placements.append(options[index][int(choice)])
        return plan

    greedy = carbon_aware_greedy(ordered_workloads, nodes, carbon_signal)
    greedy_choices = []
    for workload in ordered_workloads:
        chosen = next(
            (
                index
                for index, candidate in enumerate(options[ordered_workloads.index(workload)])
                if any(
                    placement.workload_id == workload.workload_id
                    and placement.node_id == candidate.node_id
                    for placement in greedy.placements
                )
            ),
            -1,
        )
        greedy_choices.append(chosen)

    population = [np.asarray(greedy_choices, dtype=int)]
    while len(population) < population_size:
        population.append(
            np.asarray(
                [rng.integers(0, len(group)) if group else -1 for group in options],
                dtype=int,
            )
        )

    elite_count = max(2, population_size // 5)
    for _ in range(generations):
        ranked = sorted(population, key=score)
        next_population = [item.copy() for item in ranked[:elite_count]]
        while len(next_population) < population_size:
            parent_a = ranked[int(rng.integers(0, max(2, population_size // 2)))]
            parent_b = ranked[int(rng.integers(0, max(2, population_size // 2)))]
            mask = rng.random(len(ordered_workloads)) < 0.5
            child = np.where(mask, parent_a, parent_b).copy()
            for gene_index, group in enumerate(options):
                if group and rng.random() < mutation_rate:
                    choices = np.asarray([-1, *range(len(group))], dtype=int)
                    child[gene_index] = int(rng.choice(choices))
            next_population.append(child)
        population = next_population

    best = min(population, key=score)
    plan = decode(best)
    errors = validate_plan(plan, ordered_workloads, nodes, carbon_signal)
    if errors:
        fallback = greedy
        fallback.policy_name = "genetic_algorithm_classical_fallback"
        fallback.fallback_reason = "; ".join(errors)
        plan = fallback
    plan.solver_objective = sum(
        item.normalized_cost for item in plan.placements
    ) + rejection_cost_for_plan(plan, ordered_workloads, rejection_penalty_scale)
    plan.decision_time_ms = (perf_counter() - started) * 1000.0
    return plan
