"""Synthetic study of feasibility-preserving carbon refinement.

The classical heuristic creates the initial feasible schedule. A deterministic
coordinate-descent pass then tests lower-carbon time/node options, accepting a
move only when the independent validator confirms all constraints.
"""
from __future__ import annotations

import argparse
import csv
from math import ceil
from pathlib import Path

from caqis.models import CarbonSignal, EdgeNode, Workload
from caqis.time_qubo import (
    build_time_expanded_qubo,
    encode_time_schedule,
    refine_feasible_schedule,
    validate_time_schedule,
)
from caqis.workflow import NetworkLink, WorkflowTask, schedule_cross_workflows


def make_case(edge_intensity: float):
    nodes = [
        EdgeNode("edge", "low-carbon", 4, 8, 8, 50),
        EdgeNode("cloud", "high-carbon", 8, 16, 25, 100),
    ]
    carbon = CarbonSignal(
        {"low-carbon": edge_intensity, "high-carbon": 400},
        source="synthetic-refinement-study",
    )
    links = [NetworkLink("shared-backbone", 16)]
    tasks = []
    for index in range(4):
        task_id = f"task-{index + 1}"
        workload = Workload(
            task_id, 1, 1, 10,
            {"edge": 9, "cloud": 2},
            {"edge": 0, "cloud": 0},
        )
        tasks.append(
            WorkflowTask(
                task_id, f"workflow-{index + 1}", workload,
                network_path=("shared-backbone",), input_data_mb=2,
            )
        )
    return tasks, nodes, carbon, links


def map_heuristic_to_options(model, plan):
    selected = {}
    for scheduled in plan.scheduled:
        start = ceil(scheduled.transfer_start_s - 1e-12)
        matches = [
            option for option in model.options
            if option.task_id == scheduled.task_id
            and option.node_id == scheduled.node_id
            and option.start_slot == start
        ]
        if len(matches) != 1:
            raise RuntimeError(
                f"Could not map {scheduled.task_id} to one time-expanded option"
            )
        selected[scheduled.task_id] = matches[0]
    return selected


def run_case(edge_intensity: float) -> dict[str, object]:
    tasks, nodes, carbon, links = make_case(edge_intensity)
    model = build_time_expanded_qubo(
        tasks, nodes, carbon, links,
        slot_seconds=1, horizon_seconds=10, penalty_weight=1000,
    )
    heuristic = schedule_cross_workflows(tasks, nodes, carbon, links)
    baseline = map_heuristic_to_options(model, heuristic)
    baseline_violations = validate_time_schedule(
        model, baseline, tasks, nodes, links
    )
    if heuristic.unassigned or baseline_violations:
        raise RuntimeError(
            f"Baseline infeasible: {heuristic.unassigned}; {baseline_violations}"
        )

    refined = refine_feasible_schedule(
        model, baseline, tasks, nodes, links, max_passes=10
    )
    refined_violations = validate_time_schedule(
        model, refined, tasks, nodes, links
    )
    if refined_violations:
        raise RuntimeError(f"Refined schedule infeasible: {refined_violations}")

    encode_time_schedule(model, baseline, tasks, nodes, links)
    encode_time_schedule(model, refined, tasks, nodes, links)
    baseline_carbon = sum(item.carbon_gco2 for item in baseline.values())
    refined_carbon = sum(item.carbon_gco2 for item in refined.values())
    baseline_makespan = max(item.finish_slot for item in baseline.values())
    refined_makespan = max(item.finish_slot for item in refined.values())
    reduction = (
        (baseline_carbon - refined_carbon) / baseline_carbon * 100
        if baseline_carbon else 0.0
    )
    return {
        "edge_carbon_intensity": edge_intensity,
        "tasks": len(tasks),
        "baseline_feasible": not baseline_violations,
        "refined_feasible": not refined_violations,
        "baseline_cloud_tasks": sum(x.node_id == "cloud" for x in baseline.values()),
        "refined_edge_tasks": sum(x.node_id == "edge" for x in refined.values()),
        "baseline_carbon_gco2": baseline_carbon,
        "refined_carbon_gco2": refined_carbon,
        "carbon_reduction_percent": reduction,
        "baseline_makespan_s": baseline_makespan,
        "refined_makespan_s": refined_makespan,
        "deadline_misses": 0,
    }


def main(output: Path) -> None:
    rows = [run_case(value) for value in (55, 60, 65, 70, 75)]
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(
            f"edge intensity {row['edge_carbon_intensity']:>2}: "
            f"carbon {row['baseline_carbon_gco2']:.7f} -> "
            f"{row['refined_carbon_gco2']:.7f} gCO2 "
            f"({row['carbon_reduction_percent']:.2f}% reduction), "
            f"feasible={row['refined_feasible']}, "
            f"makespan {row['baseline_makespan_s']} -> "
            f"{row['refined_makespan_s']} slots"
        )
    print(f"Results: {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", type=Path,
        default=Path("results/feasible_refinement_study.csv"),
    )
    main(parser.parse_args().output)
