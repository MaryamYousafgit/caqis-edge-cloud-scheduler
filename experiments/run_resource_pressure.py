"""Test scheduling policies as workload CPU and memory demands increase."""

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
from caqis.metrics import summarize_plan
from caqis.milp import milp_reference
from caqis.policies import carbon_aware_greedy, minimum_completion_time, round_robin
from caqis.scenarios import generate_scenario

LOAD_LEVELS = {"normal": 1.0, "high": 2.0, "very_high": 3.0, "extreme": 4.0}


def run_study(seeds: list[int], workloads_count: int, levels: list[str]) -> pd.DataFrame:
    records = []
    for seed in seeds:
        base = generate_scenario(
            workload_count=workloads_count,
            seed=seed,
            carbon_volatility=0.25,
            deadline_slack=1.6,
        )
        total_cpu_capacity = sum(node.cpu_cores for node in base.nodes)
        total_memory_capacity = sum(node.memory_gb for node in base.nodes)
        for level in levels:
            factor = LOAD_LEVELS[level]
            workloads = [
                replace(
                    workload,
                    cpu_cores=workload.cpu_cores * factor,
                    memory_gb=workload.memory_gb * factor,
                )
                for workload in base.workloads
            ]
            cpu_pressure = sum(item.cpu_cores for item in workloads) / total_cpu_capacity
            memory_pressure = sum(item.memory_gb for item in workloads) / total_memory_capacity
            policies = [
                round_robin(workloads, base.nodes, base.carbon_signal),
                minimum_completion_time(workloads, base.nodes, base.carbon_signal),
                carbon_aware_greedy(workloads, base.nodes, base.carbon_signal),
                genetic_algorithm(
                    workloads, base.nodes, base.carbon_signal,
                    seed=seed, population_size=40, generations=60,
                ),
                hybrid_schedule(
                    workloads, base.nodes, base.carbon_signal,
                    seed=seed, time_budget_s=0.5,
                ),
                milp_reference(workloads, base.nodes, base.carbon_signal, time_limit_s=5.0),
            ]
            for plan in policies:
                row = summarize_plan(plan, workloads, base.nodes)
                implementation = plan.policy_name
                canonical = {
                    "caqis_feasible_qubo_annealing": "caqis_hybrid",
                    "caqis_classical_fallback": "caqis_hybrid",
                    "genetic_algorithm_classical_fallback": "genetic_algorithm",
                    "milp_classical_fallback": "milp_reference",
                }.get(implementation, implementation)
                row.update({
                    "policy_implementation": implementation,
                    "policy": canonical,
                    "execution_mode": "classical_fallback" if plan.fallback_reason else "optimizer",
                    "seed": seed,
                    "load_level": level,
                    "demand_multiplier": factor,
                    "workloads_count": workloads_count,
                    "total_cpu_demand_capacity_ratio": cpu_pressure,
                    "total_memory_demand_capacity_ratio": memory_pressure,
                    "scenario_type": "synthetic_scaled_resource_demands",
                    "carbon_source": base.carbon_signal.source,
                })
                records.append(row)
            print(
                f"seed={seed} load={level} multiplier={factor:g} "
                f"cpu_pressure={cpu_pressure:.3f} memory_pressure={memory_pressure:.3f}",
                flush=True,
            )
    return pd.DataFrame(records)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=30)
    parser.add_argument("--workloads", type=int, default=24)
    parser.add_argument("--levels", nargs="+", choices=LOAD_LEVELS, default=list(LOAD_LEVELS))
    parser.add_argument(
        "--output", type=Path,
        default=ROOT / "results" / "resource_pressure_runs.csv",
    )
    args = parser.parse_args()
    frame = run_study(list(range(1, args.seeds + 1)), args.workloads, args.levels)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.output, index=False)
    metrics = [
        "completion_rate",
        "estimated_carbon_per_completed_workload_gco2",
        "p95_completion_latency_ms",
        "decision_time_ms",
        "mean_node_cpu_utilization",
        "mean_node_memory_utilization",
    ]
    print("\nMean results by load and policy:")
    print(frame.groupby(["load_level", "policy"])[metrics].mean().to_string())
    print(f"Saved run records: {args.output}")


if __name__ == "__main__":
    main()
