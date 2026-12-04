"""Small reproducible time-expanded QUBO feasibility experiment.

All inputs are synthetic. This is an algorithm validation, not a physical benchmark.
"""
from __future__ import annotations

import argparse
import csv
from math import ceil
from pathlib import Path

from caqis.annealing import simulated_annealing
from caqis.models import CarbonSignal, EdgeNode, Workload
from caqis.time_qubo import (
    build_time_expanded_qubo,
    encode_time_schedule,
    validate_time_schedule,
)
from caqis.workflow import NetworkLink, WorkflowTask, schedule_cross_workflows


def scenario():
    nodes = [
        EdgeNode("edge", "low-carbon", 4, 8, 8, 50),
        EdgeNode("cloud", "high-carbon", 8, 16, 25, 100),
    ]
    carbon = CarbonSignal({"low-carbon": 120, "high-carbon": 420}, source="synthetic")
    link = NetworkLink("shared-backbone", 16)
    specs = [
        ("A1", "workflow-A", ()),
        ("A2", "workflow-A", ("A1",)),
        ("B1", "workflow-B", ()),
        ("B2", "workflow-B", ("B1",)),
    ]
    tasks = []
    for task_id, workflow_id, dependencies in specs:
        workload = Workload(
            task_id, 1.0, 1.0, 10.0,
            {"edge": 2.0, "cloud": 1.0},
            {"edge": 20.0, "cloud": 35.0},
        )
        tasks.append(WorkflowTask(
            task_id, workflow_id, workload, dependencies,
            ("shared-backbone",), 2.0,
        ))
    return tasks, nodes, carbon, [link]


def main(seeds: int, time_budget: float, output: Path):
    tasks, nodes, carbon, links = scenario()
    model = build_time_expanded_qubo(
        tasks, nodes, carbon, links, slot_seconds=1.0,
        horizon_seconds=10.0, penalty_weight=1000.0,
    )
    heuristic = schedule_cross_workflows(tasks, nodes, carbon, links)
    heuristic_selected = {}
    for scheduled in heuristic.scheduled:
        start_slot = ceil(scheduled.transfer_start_s - 1e-12)
        matches = [
            option for option in model.options
            if option.task_id == scheduled.task_id
            and option.node_id == scheduled.node_id
            and option.start_slot == start_slot
        ]
        if len(matches) != 1:
            raise RuntimeError(
                f"Could not map heuristic task {scheduled.task_id} to one QUBO option"
            )
        heuristic_selected[scheduled.task_id] = matches[0]
    heuristic_violations = validate_time_schedule(
        model, heuristic_selected, tasks, nodes, links
    )
    if heuristic.unassigned or heuristic_violations:
        raise RuntimeError(
            f"Heuristic seed is not feasible: {heuristic.unassigned}; "
            f"{heuristic_violations}"
        )
    initial_bits = encode_time_schedule(
        model, heuristic_selected, tasks, nodes, links
    )
    initial_energy = model.energy(initial_bits)

    rows = []
    for seed in range(seeds):
        bits, energy, elapsed = simulated_annealing(
            model, seed=seed, time_budget_s=time_budget, max_sweeps=500,
            initial_bits=initial_bits,
        )
        try:
            selected = model.decode(bits)
            violations = validate_time_schedule(model, selected, tasks, nodes, links)
        except ValueError as exc:
            selected = {}
            violations = (str(exc),)
        rows.append({
            "seed": seed,
            "variables": len(model.labels),
            "task_options": len(model.options),
            "assigned": len(selected),
            "feasible": not violations and len(selected) == len(tasks),
            "violations": " | ".join(violations),
            "initial_feasible_energy": initial_energy,
            "qubo_energy": energy,
            "solver_time_ms": elapsed,
            "estimated_carbon_gco2": sum(x.carbon_gco2 for x in selected.values()),
            "heuristic_assigned": len(heuristic.scheduled),
            "heuristic_makespan_s": heuristic.makespan_s,
            "heuristic_carbon_gco2": heuristic.total_carbon_gco2,
        })
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    feasible_count = sum(bool(row["feasible"]) for row in rows)
    print(f"Variables: {len(model.labels)} (task options: {len(model.options)})")
    print(f"Feasible warm-start energy: {initial_energy:.9g}")
    print(f"Annealer feasible runs: {feasible_count}/{seeds}")
    print(f"Verified heuristic schedule: {len(heuristic.scheduled)}/{len(tasks)} tasks")
    print(f"Results: {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--time-budget", type=float, default=0.25)
    parser.add_argument(
        "--output", type=Path,
        default=Path("results/time_qubo_validation.csv"),
    )
    args = parser.parse_args()
    main(args.seeds, args.time_budget, args.output)
