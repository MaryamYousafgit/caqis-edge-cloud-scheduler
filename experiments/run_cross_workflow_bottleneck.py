"""Paired CA-QIS and cross-workflow bottleneck experiments.

Synthetic inputs are for algorithm development and are not physical measurements.
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import replace
from pathlib import Path

from caqis.engine import hybrid_schedule
from caqis.metrics import summarize_plan
from caqis.scenarios import generate_scenario
from caqis.workflow import NetworkLink, WorkflowTask, schedule_cross_workflows


def build_workflow_tasks(workloads, *, include_network: bool) -> list[WorkflowTask]:
    tasks: list[WorkflowTask] = []
    previous_by_workflow: dict[str, str] = {}
    for index, workload in enumerate(workloads):
        workflow_id = f"workflow-{index % 4 + 1}"
        dependencies = (
            (previous_by_workflow[workflow_id],)
            if workflow_id in previous_by_workflow else ()
        )
        previous_by_workflow[workflow_id] = workload.workload_id
        tasks.append(
            WorkflowTask(
                task_id=workload.workload_id,
                workflow_id=workflow_id,
                workload=workload,
                dependencies=dependencies,
                network_path=("shared-backbone",) if include_network else (),
                input_data_mb=2.0 if include_network else 0.0,
            )
        )
    return tasks


def run_experiment(
    seeds: int, workloads_count: int, output: Path, link_capacity_mbps: float
) -> None:
    rows: list[dict[str, float | int | str]] = []
    for seed in range(seeds):
        scenario = generate_scenario(
            workload_count=workloads_count, seed=seed, deadline_slack=2.0
        )
        workloads = [
            replace(item, deadline_s=item.deadline_s * 8.0)
            for item in scenario.workloads
        ]
        baseline = hybrid_schedule(
            workloads, scenario.nodes, scenario.carbon_signal,
            seed=seed, time_budget_s=0.05, max_sweeps=800,
            local_search_time_budget_s=0.02,
        )
        base_metrics = summarize_plan(baseline, workloads, scenario.nodes)
        rows.append({
            "seed": seed,
            "link_capacity_mbps": "",
            "policy": "original_caqis_hybrid",
            "completed": base_metrics["workloads_completed"],
            "completion_rate": base_metrics["completion_rate"],
            "estimated_carbon_gco2": base_metrics["estimated_operational_carbon_gco2"],
            "carbon_per_completed_workload_gco2": (
                base_metrics["estimated_operational_carbon_gco2"]
                / base_metrics["workloads_completed"]
                if base_metrics["workloads_completed"] else ""
            ),
            "max_predicted_task_latency_s": max(
                (item.completion_latency_ms / 1000.0 for item in baseline.placements),
                default=0.0,
            ),
            "workflow_makespan_s": "",
            "decision_time_ms": baseline.decision_time_ms,
        })

        link = NetworkLink("shared-backbone", link_capacity_mbps)
        for label, include_network in (
            ("cross_workflow_no_contention_ablation", False),
            ("cross_workflow_shared_link_aware", True),
        ):
            plan = schedule_cross_workflows(
                build_workflow_tasks(workloads, include_network=include_network),
                scenario.nodes,
                scenario.carbon_signal,
                [link] if include_network else [],
            )
            count = len(plan.scheduled)
            rows.append({
                "seed": seed,
                "link_capacity_mbps": link_capacity_mbps if include_network else "",
                "policy": label,
                "completed": count,
                "completion_rate": count / len(workloads) if workloads else 0.0,
                "estimated_carbon_gco2": plan.total_carbon_gco2,
                "carbon_per_completed_workload_gco2": (
                    plan.total_carbon_gco2 / count if count else ""
                ),
                "max_predicted_task_latency_s": "",
                "workflow_makespan_s": plan.makespan_s,
                "decision_time_ms": plan.decision_time_ms,
            })

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} policy-seed rows to {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--workloads", type=int, default=24)
    parser.add_argument("--link-capacity-mbps", type=float, default=50.0)
    parser.add_argument(
        "--output", type=Path,
        default=Path("results/cross_workflow_bottleneck_pilot.csv"),
    )
    args = parser.parse_args()
    run_experiment(args.seeds, args.workloads, args.output, args.link_capacity_mbps)
