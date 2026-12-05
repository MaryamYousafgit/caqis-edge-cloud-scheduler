"""Paired one-factor-at-a-time sensitivity study for cross-workflow refinement.

Each axis varies one environmental factor while holding the other fixed.
The same deterministic workload seeds are reused across every condition.
All results are synthetic model outputs, not physical measurements.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

try:
    from .run_multi_scenario_refinement import run_instance
except ImportError:  # Direct execution: python experiments\\run_factor_sensitivity.py
    from run_multi_scenario_refinement import run_instance

LINK_CAPACITIES = (16.0, 32.0, 64.0, 100.0)
EDGE_INTENSITIES = (90.0, 160.0, 240.0, 320.0)
FIXED_EDGE_INTENSITY = 160.0
FIXED_LINK_CAPACITY = 32.0


def build_conditions(seeds: int):
    if seeds < 1:
        raise ValueError("seeds must be at least one")
    conditions = []
    for value in LINK_CAPACITIES:
        for seed in range(seeds):
            conditions.append({
                "axis": "network_capacity",
                "condition_value": value,
                "fixed_link_capacity_mbps": "",
                "fixed_edge_intensity_gco2_kwh": FIXED_EDGE_INTENSITY,
                "seed": seed,
                "link_mbps": value,
                "edge_intensity": FIXED_EDGE_INTENSITY,
            })
    for value in EDGE_INTENSITIES:
        for seed in range(seeds):
            conditions.append({
                "axis": "edge_carbon_intensity",
                "condition_value": value,
                "fixed_link_capacity_mbps": FIXED_LINK_CAPACITY,
                "fixed_edge_intensity_gco2_kwh": "",
                "seed": seed,
                "link_mbps": FIXED_LINK_CAPACITY,
                "edge_intensity": value,
            })
    return conditions


def main(seeds: int, output: Path):
    conditions = build_conditions(seeds)
    rows = []
    for index, condition in enumerate(conditions, start=1):
        result = run_instance(
            condition["seed"],
            condition["link_mbps"],
            condition["edge_intensity"],
        )
        rows.append({
            "axis": condition["axis"],
            "condition_value": condition["condition_value"],
            "fixed_link_capacity_mbps": condition["fixed_link_capacity_mbps"],
            "fixed_edge_intensity_gco2_kwh": condition["fixed_edge_intensity_gco2_kwh"],
            **result,
        })
        print(f"[{index}/{len(conditions)}] {condition['axis']}="
              f"{condition['condition_value']:g}, seed={condition['seed']}: "
              f"carbon change={result['carbon_reduction_percent']:.2f}%, "
              f"feasible={result['refined_feasible']}")

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    feasible = sum(bool(row["refined_feasible"]) for row in rows)
    print(f"Completed {len(rows)} paired instances using {seeds} seeds per condition.")
    print(f"Refined schedules feasible: {feasible}/{len(rows)}")
    print(f"Results: {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=10)
    parser.add_argument("--output", type=Path,
                        default=Path("results/factor_sensitivity.csv"))
    args = parser.parse_args()
    main(args.seeds, args.output)
