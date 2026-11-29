"""Run a paired-seed study of edge capacity levels in synthetic scenarios."""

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

EDGE_LEVELS = {"very_low": 0.25, "low": 0.5, "baseline": 1.0, "high": 1.5}


def run_study(seeds: list[int], workloads_count: int, levels: list[str]) -> pd.DataFrame:
    records = []
    for seed in seeds:
        base = generate_scenario(
            workload_count=workloads_count,
            seed=seed,
            carbon_volatility=0.25,
            deadline_slack=1.6,
        )
        for level in levels:
            factor = EDGE_LEVELS[level]
            nodes = [
                replace(node, cpu_cores=node.cpu_cores * factor, memory_gb=node.memory_gb * factor)
                if node.node_id.startswith("edge-")
                else node
                for node in base.nodes
            ]
            policies = [
                round_robin(base.workloads, nodes, base.carbon_signal),
                minimum_completion_time(base.workloads, nodes, base.carbon_signal),
                carbon_aware_greedy(base.workloads, nodes, base.carbon_signal),
                genetic_algorithm(
                    base.workloads, nodes, base.carbon_signal,
                    seed=seed, population_size=40, generations=60,
            ),
                hybrid_schedule(
                    base.workloads, nodes, base.carbon_signal, seed=seed, time_budget_s=0.5,
            ),
                milp_reference(base.workloads, nodes, base.carbon_signal, time_limit_s=5.0),
            ]
            for plan in policies:
                row = summarize_plan(plan, base.workloads, nodes)
                row.update({
                    "seed": seed,
                    "edge_capacity_level": level,
                    "edge_capacity_factor": factor,
                    "workloads_count": workloads_count,
                    "scenario_type": "synthetic",
                    "carbon_source": base.carbon_signal.source,
                })
                records.append(row)
            print(f"seed={seed} edge_level={level} capacity_factor={factor:g}", flush=True)
    return pd.DataFrame(records)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=30)
    parser.add_argument("--workloads", type=int, default=24)
    parser.add_argument("--levels", nargs="+", choices=EDGE_LEVELS, default=list(EDGE_LEVELS))
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "edge_capacity_sensitivity.csv")
    args = parser.parse_args()
    df = run_study(list(range(1, args.seeds + 1)), args.workloads, args.levels)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.output, index=False)
    print("\nMean results by edge-capacity profile and policy:")
    cols = ["completion_rate", "estimated_carbon_per_completed_workload_gco2", "p95_completion_latency_ms", "decision_time_ms"]
    print(df.groupby(["edge_capacity_level", "policy"])[cols].mean().to_string())
    print(f"Saved paired run records: {args.output}")


if __name__ == "__main__":
    main()
