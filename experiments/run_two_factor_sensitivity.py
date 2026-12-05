"""Factorial sensitivity study separating network capacity and carbon intensity.

Each seed generates one fixed workload/DAG; the same seed is reused across
all parameter combinations. Only shared-link capacity and edge carbon intensity
change. Inputs and results are synthetic simulation estimates.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

from run_multi_scenario_refinement import run_instance

LINK_CAPACITIES_MBPS = (16.0, 32.0, 64.0, 100.0)
EDGE_INTENSITIES_GCO2_KWH = (60.0, 120.0, 180.0, 240.0)


def main(seeds: int, output: Path) -> None:
    if seeds < 1:
        raise ValueError("--seeds must be at least one")

    rows = []
    for seed in range(seeds):
        for capacity in LINK_CAPACITIES_MBPS:
            for intensity in EDGE_INTENSITIES_GCO2_KWH:
                row = run_instance(seed, capacity, intensity)
                row["experiment"] = "independent_two_factor_sensitivity"
                rows.append(row)

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    expected = seeds * len(LINK_CAPACITIES_MBPS) * len(EDGE_INTENSITIES_GCO2_KWH)
    feasible = sum(bool(row["refined_feasible"]) for row in rows)
    improvements = sum(float(row["carbon_reduction_percent"]) > 1e-9 for row in rows)
    print(f"Instances: {len(rows)} (expected {expected})")
    print(f"Refined schedules independently feasible: {feasible}/{len(rows)}")
    print(f"Cases with strict modeled carbon reduction: {improvements}/{len(rows)}")
    print("Factor levels:")
    print(f"  Link capacity (Mbps): {LINK_CAPACITIES_MBPS}")
    print(f"  Edge intensity (gCO2/kWh): {EDGE_INTENSITIES_GCO2_KWH}")
    print("Each seed's task graph and workload attributes are held constant across its 16 conditions.")
    print(f"Results: {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=4)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("results/two_factor_sensitivity.csv"),
    )
    args = parser.parse_args()
    main(args.seeds, args.output)
