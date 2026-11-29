"""Measure how the shared rejection-cost scale affects optimizer decisions."""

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
from caqis.scenarios import generate_scenario

LOAD_LEVELS = {"normal": 1.0, "high": 2.0, "very_high": 3.0, "extreme": 4.0}
OPTIMIZERS = ("caqis_hybrid", "genetic_algorithm", "milp_reference")


def run_study(
    seeds: list[int],
    workloads_count: int,
    levels: list[str],
    scales: list[float],
) -> pd.DataFrame:
    records = []
    for seed in seeds:
        base = generate_scenario(
            workload_count=workloads_count,
            seed=seed,
            carbon_volatility=0.25,
            deadline_slack=1.6,
        )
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
            for scale in scales:
                policies = [
                    hybrid_schedule(
                        workloads,
                        base.nodes,
                        base.carbon_signal,
                        seed=seed,
                        time_budget_s=60.0,
                        max_sweeps=100,
                        local_search_time_budget_s=60.0,
                        local_search_max_iterations=20,
                        rejection_penalty_scale=scale,
                    ),
                    genetic_algorithm(
                        workloads,
                        base.nodes,
                        base.carbon_signal,
                        seed=seed,
                        population_size=40,
                        generations=60,
                        rejection_penalty_scale=scale,
                    ),
                    milp_reference(
                        workloads,
                        base.nodes,
                        base.carbon_signal,
                        time_limit_s=5.0,
                        rejection_penalty_scale=scale,
                    ),
                ]
                for plan in policies:
                    row = summarize_plan(
                        plan,
                        workloads,
                        base.nodes,
                        rejection_penalty_scale=scale,
                    )
                    deferred_ids = {
                        workload_id
                        for workload_id, reason in plan.unassigned.items()
                        if reason.startswith("optimizer deferred workload")
                    }
                    deferred_classes = {
                        workload_class: sum(
                            item.workload_id in deferred_ids
                            and item.workload_class == workload_class
                            for item in workloads
                        )
                        for workload_class in sorted({item.workload_class for item in workloads})
                    }
                    canonical_policy = {
                        "caqis_feasible_qubo_annealing": "caqis_hybrid",
                        "caqis_classical_fallback": "caqis_hybrid",
                        "genetic_algorithm_classical_fallback": "genetic_algorithm",
                        "milp_classical_fallback": "milp_reference",
                    }.get(plan.policy_name, plan.policy_name)
                    row.update(
                        {
                            "explicit_rejections": len(deferred_ids),
                            "individually_infeasible": sum(
                                reason == "no individually feasible node"
                                for reason in plan.unassigned.values()
                            ),
                            **{f"deferred_{key}": value for key, value in deferred_classes.items()},
                            "policy_implementation": plan.policy_name,
                            "policy": canonical_policy,
                            "execution_mode": (
                                "classical_fallback" if plan.fallback_reason else "optimizer"
                            ),
                            "seed": seed,
                            "load_level": level,
                            "demand_multiplier": factor,
                            "rejection_penalty_scale": scale,
                            "workloads_count": workloads_count,
                            "scenario_type": "synthetic_scaled_resource_demands",
                            "carbon_source": base.carbon_signal.source,
                        }
                    )
                    records.append(row)
                print(
                    f"seed={seed} load={level} rejection_scale={scale:g} complete",
                    flush=True,
                )
    return pd.DataFrame(records)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=30)
    parser.add_argument("--workloads", type=int, default=24)
    parser.add_argument("--levels", nargs="+", choices=LOAD_LEVELS, default=list(LOAD_LEVELS))
    parser.add_argument("--scales", nargs="+", type=float, default=[0.5, 1.0, 2.0])
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "results" / "rejection_sensitivity_runs.csv",
    )
    args = parser.parse_args()
    if args.seeds < 1 or args.workloads < 1:
        parser.error("--seeds and --workloads must be positive")
    if any(scale <= 0 for scale in args.scales):
        parser.error("all rejection penalty scales must be positive")
    if len(set(args.scales)) != len(args.scales):
        parser.error("rejection penalty scales must be unique")

    frame = run_study(
        list(range(1, args.seeds + 1)),
        args.workloads,
        args.levels,
        args.scales,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.output, index=False)
    print(f"Saved {len(frame)} run records: {args.output}")


if __name__ == "__main__":
    main()
