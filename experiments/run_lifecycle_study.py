"""Run a multi-epoch deferred-work scheduling study."""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from caqis.engine import hybrid_schedule
from caqis.genetic import genetic_algorithm
from caqis.lifecycle import run_lifecycle
from caqis.milp import milp_reference
from caqis.policies import carbon_aware_greedy, minimum_completion_time, round_robin
from caqis.scenarios import generate_scenario

POLICIES = (
    "round_robin",
    "minimum_completion_time",
    "carbon_aware_greedy",
    "genetic_algorithm",
    "caqis_hybrid",
    "milp_reference",
)


def prefix_workload(workload, prefix):
    return replace(workload, workload_id=f"{prefix}-{workload.workload_id}")


def run_study(seeds: list[int], epochs: int, arrivals_per_epoch: int, capacity_factor: float):
    summary_rows, detail_rows = [], []
    for seed in seeds:
        arrivals, nodes, carbon = [], None, None
        for epoch in range(epochs):
            scenario = generate_scenario(
                workload_count=arrivals_per_epoch,
                seed=seed + epoch * 1009,
                carbon_volatility=0.25,
                deadline_slack=1.8,
            )
            if nodes is None:
                nodes = [
                    replace(
                        n,
                        cpu_cores=n.cpu_cores * capacity_factor,
                        memory_gb=n.memory_gb * capacity_factor,
                    )
                    for n in scenario.nodes
                ]
                carbon = scenario.carbon_signal
            arrivals.append(
                [prefix_workload(w, f"seed{seed}-epoch{epoch}") for w in scenario.workloads]
            )
        for policy in POLICIES:

            def dispatch(workloads, node_list, signal, epoch, policy_name=policy, seed_id=seed):
                s = seed_id * 100 + epoch
                if policy_name == "round_robin":
                    return round_robin(workloads, node_list, signal)
                if policy_name == "minimum_completion_time":
                    return minimum_completion_time(workloads, node_list, signal)
                if policy_name == "carbon_aware_greedy":
                    return carbon_aware_greedy(workloads, node_list, signal)
                if policy_name == "genetic_algorithm":
                    return genetic_algorithm(
                        workloads, node_list, signal, seed=s, population_size=24, generations=30
                    )
                if policy_name == "caqis_hybrid":
                    return hybrid_schedule(
                        workloads,
                        node_list,
                        signal,
                        seed=s,
                        time_budget_s=30.0,
                        max_sweeps=80,
                        local_search_time_budget_s=30.0,
                        local_search_max_iterations=12,
                    )
                return milp_reference(workloads, node_list, signal, time_limit_s=5.0)

            life = run_lifecycle(
                policy_name=policy,
                scheduler=dispatch,
                nodes=nodes,
                carbon_base=carbon,
                arrivals_by_epoch=arrivals,
                max_epochs=epochs,
                max_deferrals=max(0, epochs - 1),
                aging_factor=0.15,
            )
            row = life.summary()
            row.update(
                {
                    "seed": seed,
                    "arrivals_per_epoch": arrivals_per_epoch,
                    "max_epochs": epochs,
                    "capacity_factor": capacity_factor,
                    "policy": policy,
                }
            )
            summary_rows.append(row)
            for rec in life.records:
                detail_rows.append(
                    {
                        "seed": seed,
                        "policy": policy,
                        "workload_id": rec.workload.workload_id,
                        "workload_class": rec.workload.workload_class,
                        "arrival_epoch": rec.arrival_epoch,
                        "status": rec.status,
                        "attempts": rec.attempts,
                        "deferrals": rec.deferrals,
                        "completed_epoch": rec.completed_epoch,
                        "expired_epoch": rec.expired_epoch,
                        "time_to_service_epochs": rec.time_to_service_epochs,
                        "modeled_carbon_gco2": rec.carbon_gco2,
                    }
                )
            print(f"seed={seed} policy={policy} complete", flush=True)
    return pd.DataFrame(summary_rows), pd.DataFrame(detail_rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=30)
    parser.add_argument("--epochs", type=int, default=4)
    parser.add_argument("--arrivals", type=int, default=24)
    parser.add_argument("--capacity-factor", type=float, default=0.5)
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "lifecycle_summary.csv")
    parser.add_argument(
        "--detail-output", type=Path, default=ROOT / "results" / "lifecycle_workloads.csv"
    )
    args = parser.parse_args()
    if min(args.seeds, args.epochs, args.arrivals) < 1 or args.capacity_factor <= 0:
        parser.error("seeds, epochs, arrivals, and capacity factor must be positive")
    summaries, details = run_study(
        list(range(1, args.seeds + 1)), args.epochs, args.arrivals, args.capacity_factor
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    summaries.to_csv(args.output, index=False)
    details.to_csv(args.detail_output, index=False)
    print(f"Saved {len(summaries)} summaries and {len(details)} workload records")


if __name__ == "__main__":
    main()
