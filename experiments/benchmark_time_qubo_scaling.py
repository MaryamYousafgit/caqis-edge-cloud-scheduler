"""Measure time-expanded QUBO construction cost as workflow size grows.

All workloads and infrastructure are synthetic. This is a model-scaling
microbenchmark, not a solver-performance or physical-system benchmark.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
from statistics import median
from time import perf_counter

from caqis.models import CarbonSignal, EdgeNode, Workload
from caqis.time_qubo import build_time_expanded_qubo
from caqis.workflow import NetworkLink, WorkflowTask, schedule_cross_workflows


def make_scenario(task_count: int, horizon: float):
    if task_count < 1:
        raise ValueError("task_count must be positive")
    nodes = [
        EdgeNode("edge", "region-low", 4, 8, 8, 55),
        EdgeNode("cloud", "region-high", 12, 24, 30, 130),
    ]
    carbon = CarbonSignal(
        {"region-low": 110, "region-high": 390}, source="synthetic-scaling"
    )
    links = [NetworkLink("shared-backbone", 50)]
    workflow_count = min(4, task_count)
    tasks = []
    for index in range(task_count):
        workflow_index = index % workflow_count
        position = index // workflow_count
        task_id = f"wf{workflow_index:02d}-task{position:03d}"
        dependencies = (
            (f"wf{workflow_index:02d}-task{position - 1:03d}",)
            if position else ()
        )
        workload = Workload(
            task_id,
            1.0,
            1.0,
            horizon,
            {"edge": 2.0, "cloud": 1.0},
            {"edge": 15.0, "cloud": 30.0},
        )
        tasks.append(
            WorkflowTask(
                task_id,
                f"workflow-{workflow_index:02d}",
                workload,
                dependencies,
                ("shared-backbone",),
                0.5,
            )
        )
    return tasks, nodes, carbon, links


def measure(task_count: int, horizon: float, repeats: int) -> dict[str, object]:
    tasks, nodes, carbon, links = make_scenario(task_count, horizon)
    durations = []
    model = None
    for _ in range(repeats):
        started = perf_counter()
        model = build_time_expanded_qubo(
            tasks,
            nodes,
            carbon,
            links,
            slot_seconds=1.0,
            horizon_seconds=horizon,
            penalty_weight=1000.0,
        )
        durations.append((perf_counter() - started) * 1000.0)
    assert model is not None
    heuristic = schedule_cross_workflows(tasks, nodes, carbon, links)
    return {
        "tasks": task_count,
        "workflows": len({task.workflow_id for task in tasks}),
        "horizon_slots": model.horizon_slots,
        "task_options": len(model.options),
        "binary_variables": len(model.labels),
        "constraints": len(model.constraints),
        "pairwise_conflicts": len(model.conflicts),
        "build_ms_median": round(median(durations), 3),
        "heuristic_assigned": len(heuristic.scheduled),
        "heuristic_unassigned": len(heuristic.unassigned),
        "heuristic_carbon_gco2": round(heuristic.total_carbon_gco2, 9),
        "heuristic_makespan_s": round(heuristic.makespan_s, 3),
    }


def main(sizes: list[int], horizon: float, repeats: int, output: Path) -> None:
    rows = [measure(size, horizon, repeats) for size in sizes]
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Synthetic model-scaling results: {output}")
    for row in rows:
        print(
            f"{row['tasks']:>3} tasks | {row['task_options']:>6} options | "
            f"{row['binary_variables']:>6} variables | "
            f"{row['pairwise_conflicts']:>8} conflicts | "
            f"{row['build_ms_median']:>9} ms median | "
            f"heuristic {row['heuristic_assigned']}/{row['tasks']} assigned"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", nargs="+", type=int, default=[4, 8, 12, 16, 24])
    parser.add_argument("--horizon", type=float, default=20.0)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("results/time_qubo_scaling_after_indexing.csv"),
    )
    args = parser.parse_args()
    main(args.sizes, args.horizon, args.repeats, args.output)
