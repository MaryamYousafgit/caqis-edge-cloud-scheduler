"""Multi-scenario synthetic evaluation of feasibility-preserving carbon refinement.

A slot-aware greedy procedure constructs a feasible seed from the QUBO options.
The same seed is then evaluated before and after deterministic carbon refinement.
All workloads and carbon signals are synthetic; this is not a physical benchmark
or a quantum-advantage test.
"""
from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path
from time import perf_counter

from caqis.models import CarbonSignal, EdgeNode, Workload
from caqis.time_qubo import (
    TimeExpandedQubo,
    TimeOption,
    build_time_expanded_qubo,
    refine_feasible_schedule,
    validate_time_schedule,
)
from caqis.workflow import NetworkLink, WorkflowTask


def make_scenario(seed: int, link_mbps: float, edge_intensity: float):
    rng = random.Random(seed)
    nodes = [
        EdgeNode("edge", "edge-region", 4, 8, 7, 42),
        EdgeNode("cloud", "cloud-region", 8, 16, 18, 95),
    ]
    carbon = CarbonSignal(
        {"edge-region": edge_intensity, "cloud-region": 420},
        source="synthetic-multi-scenario",
    )
    links = [NetworkLink("shared-backbone", link_mbps)]

    # Two three-stage workflows plus a third workflow that joins the first
    # stages of both. This creates chains and cross-workflow precedence.
    graph = [
        ("a1", "workflow-A", ()),
        ("a2", "workflow-A", ("a1",)),
        ("a3", "workflow-A", ("a2",)),
        ("b1", "workflow-B", ()),
        ("b2", "workflow-B", ("b1",)),
        ("b3", "workflow-B", ("b2",)),
        ("c1", "workflow-C", ("a1", "b1")),
        ("c2", "workflow-C", ("c1",)),
    ]
    tasks = []
    for task_id, workflow_id, dependencies in graph:
        edge_runtime = rng.randint(3, 5)
        cloud_runtime = rng.randint(2, 3)
        cpu = rng.choice((0.5, 1.0, 1.5))
        memory = rng.choice((0.5, 1.0, 1.5, 2.0))
        deadline = rng.randint(30, 36)
        data_mb = rng.choice((1.0, 1.5, 2.0, 3.0))
        workload = Workload(
            task_id,
            cpu,
            memory,
            deadline,
            {"edge": float(edge_runtime), "cloud": float(cloud_runtime)},
            {"edge": 12.0, "cloud": 28.0},
        )
        tasks.append(
            WorkflowTask(
                task_id,
                workflow_id,
                workload,
                dependencies,
                ("shared-backbone",),
                data_mb,
            )
        )
    return tasks, nodes, carbon, links


def build_slot_feasible_seed(
    model: TimeExpandedQubo,
    tasks: list[WorkflowTask],
    nodes,
    links,
) -> dict[str, TimeOption]:
    """Construct a complete feasible schedule using topological earliest finish."""
    task_map = {task.task_id: task for task in tasks}
    node_map = {node.node_id: node for node in nodes}
    link_map = {link.link_id: link for link in links}
    pending = set(task_map)
    order = []
    while pending:
        ready = sorted(
            task_id for task_id in pending
            if set(task_map[task_id].dependencies) <= set(order)
        )
        if not ready:
            raise RuntimeError("scenario dependency graph is cyclic")
        order.extend(ready)
        pending.difference_update(ready)

    by_task = {task_id: [] for task_id in task_map}
    for option in model.options:
        by_task[option.task_id].append(option)

    selected: dict[str, TimeOption] = {}
    for task_id in order:
        task = task_map[task_id]
        candidates = sorted(
            by_task[task_id],
            key=lambda option: (
                option.finish_slot,
                option.carbon_gco2,
                option.node_id,
                option.start_slot,
            ),
        )
        chosen = None
        for option in candidates:
            if any(
                option.transfer_start_slot < selected[parent].finish_slot
                for parent in task.dependencies
            ):
                continue

            link_conflict = False
            for other in selected.values():
                if set(option.network_path) & set(other.network_path) and (
                    option.transfer_start_slot < other.transfer_end_slot
                    and other.transfer_start_slot < option.transfer_end_slot
                ):
                    link_conflict = True
                    break
            if link_conflict:
                continue

            node = node_map[option.node_id]
            overloaded = False
            for slot in range(option.compute_start_slot, option.finish_slot):
                active = [
                    other for other in selected.values()
                    if other.node_id == option.node_id
                    and other.compute_start_slot <= slot < other.finish_slot
                ]
                cpu_used = option.cpu_cores + sum(item.cpu_cores for item in active)
                memory_used = option.memory_gb + sum(item.memory_gb for item in active)
                if (
                    cpu_used > node.cpu_cores + 1e-9
                    or memory_used > node.memory_gb + 1e-9
                ):
                    overloaded = True
                    break
            if overloaded:
                continue
            chosen = option
            break

        if chosen is None:
            raise RuntimeError(
                f"No slot-feasible option found for {task_id}; "
                f"link capacity={link_map['shared-backbone'].capacity_mbps} Mbps"
            )
        selected[task_id] = chosen

    violations = validate_time_schedule(model, selected, tasks, nodes, links)
    if violations:
        raise RuntimeError(f"Slot-greedy seed failed validation: {violations}")
    return selected


def deadline_misses(selected, task_map):
    return sum(
        option.finish_slot > task_map[task_id].workload.deadline_s + 1e-9
        for task_id, option in selected.items()
    )


def run_instance(seed: int, link_mbps: float, edge_intensity: float):
    tasks, nodes, carbon, links = make_scenario(seed, link_mbps, edge_intensity)
    model = build_time_expanded_qubo(
        tasks,
        nodes,
        carbon,
        links,
        slot_seconds=1.0,
        horizon_seconds=36.0,
        penalty_weight=1000.0,
    )
    baseline = build_slot_feasible_seed(model, tasks, nodes, links)
    started = perf_counter()
    refined = refine_feasible_schedule(
        model, baseline, tasks, nodes, links, max_passes=10
    )
    refinement_ms = (perf_counter() - started) * 1000.0
    refined_violations = validate_time_schedule(
        model, refined, tasks, nodes, links
    )
    if refined_violations:
        raise RuntimeError(f"Refinement broke feasibility: {refined_violations}")

    task_map = {task.task_id: task for task in tasks}
    baseline_carbon = sum(item.carbon_gco2 for item in baseline.values())
    refined_carbon = sum(item.carbon_gco2 for item in refined.values())
    baseline_makespan = max(item.finish_slot for item in baseline.values())
    refined_makespan = max(item.finish_slot for item in refined.values())
    reduction = (
        100.0 * (baseline_carbon - refined_carbon) / baseline_carbon
        if baseline_carbon > 0 else 0.0
    )
    accepted_moves = sum(
        baseline[task_id] != refined[task_id] for task_id in baseline
    )
    return {
        "seed": seed,
        "tasks": len(tasks),
        "workflows": len({task.workflow_id for task in tasks}),
        "link_capacity_mbps": link_mbps,
        "edge_carbon_intensity_gco2_kwh": edge_intensity,
        "qubo_options": len(model.options),
        "qubo_variables": len(model.labels),
        "baseline_method": "slot_feasible_earliest_finish_greedy",
        "baseline_assigned": len(baseline),
        "refined_assigned": len(refined),
        "baseline_feasible": True,
        "refined_feasible": not refined_violations,
        "baseline_deadline_misses": deadline_misses(baseline, task_map),
        "refined_deadline_misses": deadline_misses(refined, task_map),
        "baseline_carbon_gco2": baseline_carbon,
        "refined_carbon_gco2": refined_carbon,
        "carbon_reduction_percent": reduction,
        "baseline_makespan_s": baseline_makespan,
        "refined_makespan_s": refined_makespan,
        "accepted_task_moves": accepted_moves,
        "refinement_runtime_ms": refinement_ms,
    }


def main(seeds: int, output: Path):
    if seeds < 1:
        raise ValueError("--seeds must be at least one")
    profiles = ((16.0, 90.0), (32.0, 160.0), (64.0, 240.0))
    rows = [
        run_instance(seed, link_mbps, edge_intensity)
        for link_mbps, edge_intensity in profiles
        for seed in range(seeds)
    ]
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    feasible = sum(bool(row["refined_feasible"]) for row in rows)
    improvements = sum(row["carbon_reduction_percent"] > 1e-9 for row in rows)
    print(f"Instances: {len(rows)} ({seeds} seeds x {len(profiles)} profiles)")
    print(f"Refined schedules independently feasible: {feasible}/{len(rows)}")
    print(f"Cases with a strict carbon reduction: {improvements}/{len(rows)}")
    for profile in profiles:
        group = [
            row for row in rows
            if row["link_capacity_mbps"] == profile[0]
        ]
        mean_reduction = sum(
            row["carbon_reduction_percent"] for row in group
        ) / len(group)
        mean_makespan_delta = sum(
            row["refined_makespan_s"] - row["baseline_makespan_s"]
            for row in group
        ) / len(group)
        print(
            f"link={profile[0]:g} Mbps, edge intensity={profile[1]:g}: "
            f"mean carbon change={mean_reduction:.2f}%, "
            f"mean makespan change={mean_makespan_delta:.2f} s"
        )
    print(f"Results: {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=4)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("results/multi_scenario_refinement.csv"),
    )
    args = parser.parse_args()
    main(args.seeds, args.output)


