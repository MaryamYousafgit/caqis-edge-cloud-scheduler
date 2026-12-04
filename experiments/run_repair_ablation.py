"""Paired ablation of the optional deterministic assignment-repair operator.

Uses identical Azure-derived scenarios and optimizer settings for the baseline
and repair-enabled CA-QIS. Runtime, network, and power remain modeled inputs.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "experiments"))

from run_trace_driven_benchmark import build_trace_scenario

from caqis.carbon_data import common_hourly_timestamps, load_carbon_timeseries
from caqis.engine import hybrid_schedule
from caqis.metrics import summarize_plan


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=100)
    parser.add_argument("--workloads", type=int, default=24)
    parser.add_argument("--annealing-time-budget-s", type=float, default=0.5)
    parser.add_argument("--local-search-time-budget-s", type=float, default=0.02)
    parser.add_argument("--trace", type=Path, default=ROOT / "data/processed/azure_packing_day7_machine16_sample.csv")
    parser.add_argument("--carbon", type=Path, default=ROOT / "data/processed/grid_intensity_hourly_2025.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "results/repair_ablation_100seed.csv")
    args = parser.parse_args()

    trace = pd.read_csv(args.trace)
    carbon = load_carbon_timeseries(args.carbon, zones={"DE", "FR"})
    timestamps = common_hourly_timestamps(carbon, {"DE", "FR"})
    if not timestamps:
        raise ValueError("No common DE/FR hourly carbon timestamps")
    rows: list[dict] = []

    for seed in range(1, args.seeds + 1):
        rng = np.random.default_rng(seed * 1009)
        timestamp = timestamps[int(rng.integers(0, len(timestamps)))]
        scenario = build_trace_scenario(
            trace, carbon, timestamp, seed=seed,
            workload_count=args.workloads, deadline_slack=2.0,
        )
        for method, repair_enabled in (("caqis_base", False), ("caqis_repair", True)):
            plan = hybrid_schedule(
                scenario.workloads, scenario.nodes, scenario.carbon_signal,
                seed=seed,
                time_budget_s=args.annealing_time_budget_s,
                cpu_quantum_cores=1 / 65,
                memory_quantum_gb=1 / 1125,
                carbon_weight=0.6, latency_weight=0.25, energy_weight=0.15,
                enable_pair_swaps=True, enable_three_way_moves=False,
                enable_local_search=True,
                local_search_time_budget_s=args.local_search_time_budget_s,
                annealing_restarts=1,
                enable_assignment_repair=repair_enabled,
            )
            row = summarize_plan(plan, scenario.workloads, scenario.nodes)
            row.update({
                "seed": seed,
                "method": method,
                "repair_enabled": repair_enabled,
                "timestamp_utc": scenario.timestamp_utc.isoformat(),
                "fallback": bool(plan.fallback_reason),
                "fallback_reason": plan.fallback_reason,
                "annealing_time_budget_s": args.annealing_time_budget_s,
                "local_search_time_budget_s": args.local_search_time_budget_s,
            })
            rows.append(row)
        print(f"completed seed {seed}/{args.seeds}", flush=True)

    frame = pd.DataFrame(rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.output, index=False)
    metrics = [
        "completion_rate",
        "estimated_carbon_per_completed_workload_gco2",
        "combined_normalized_objective",
        "decision_time_ms",
        "workloads_unassigned",
    ]
    print("\nMEAN METRICS")
    print(frame.groupby("method")[metrics].mean(numeric_only=True).to_string())
    paired = frame.pivot(index="seed", columns="method", values=metrics)
    print("\nPAIRED MEAN DIFFERENCE (repair - base)")
    for metric in metrics:
        diff = paired[metric]["caqis_repair"] - paired[metric]["caqis_base"]
        print(f"{metric}: mean={diff.mean():.9g}, better={int((diff < -1e-12).sum())}, "
              f"ties={int((diff.abs() <= 1e-12).sum())}, worse={int((diff > 1e-12).sum())}")
    print(f"\nSaved: {args.output}")


if __name__ == "__main__":
    main()
