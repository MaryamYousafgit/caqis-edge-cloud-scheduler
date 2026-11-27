"""Run a paired-seed comparison of the initial CA-QIS policies."""

from __future__ import annotations

import argparse
import sys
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


def run_benchmark(
    seeds: list[int],
    workload_count: int,
    carbon_volatility: float,
    deadline_slack: float,
) -> pd.DataFrame:
    rows = []
    for seed in seeds:
        scenario = generate_scenario(
            workload_count=workload_count,
            seed=seed,
            carbon_volatility=carbon_volatility,
            deadline_slack=deadline_slack,
        )
        policies = [
            round_robin(scenario.workloads, scenario.nodes, scenario.carbon_signal),
            minimum_completion_time(
                scenario.workloads, scenario.nodes, scenario.carbon_signal
            ),
            carbon_aware_greedy(
                scenario.workloads, scenario.nodes, scenario.carbon_signal
            ),
            genetic_algorithm(
                scenario.workloads,
                scenario.nodes,
                scenario.carbon_signal,
                seed=seed,
                population_size=40,
                generations=60,
            ),
            hybrid_schedule(
                scenario.workloads,
                scenario.nodes,
                scenario.carbon_signal,
                seed=seed,
                time_budget_s=0.5,
            ),
            milp_reference(
                scenario.workloads,
                scenario.nodes,
                scenario.carbon_signal,
                time_limit_s=5.0,
            ),
        ]
        for plan in policies:
            row = summarize_plan(plan, scenario.workloads, scenario.nodes)
            row["seed"] = seed
            row["carbon_source"] = scenario.carbon_signal.source
            row["carbon_volatility"] = carbon_volatility
            row["deadline_slack"] = deadline_slack
            rows.append(row)
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=3, help="number of paired seeds")
    parser.add_argument("--workloads", type=int, default=24)
    parser.add_argument("--carbon-volatility", type=float, default=0.25)
    parser.add_argument("--deadline-slack", type=float, default=1.6)
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "initial_benchmark.csv")
    args = parser.parse_args()

    frame = run_benchmark(
        seeds=list(range(1, args.seeds + 1)),
        workload_count=args.workloads,
        carbon_volatility=args.carbon_volatility,
        deadline_slack=args.deadline_slack,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.output, index=False)
    summary = frame.groupby("policy")[
        ["completion_rate", "estimated_operational_carbon_gco2",
         "estimated_carbon_per_completed_workload_gco2",
         "p95_completion_latency_ms", "decision_time_ms"]
    ].mean(numeric_only=True)
    print(summary.to_string())
    print(f"\nSaved run-level records to: {args.output}")


if __name__ == "__main__":
    main()
