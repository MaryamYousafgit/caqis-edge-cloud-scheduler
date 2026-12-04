"""Summarize and plot the multi-scenario refinement experiment."""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt


def main(source: Path, figure_dir: Path):
    with source.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    groups = defaultdict(list)
    for row in rows:
        groups[float(row["link_capacity_mbps"])].append(row)

    capacities = sorted(groups)
    reductions = [
        sum(float(row["carbon_reduction_percent"]) for row in groups[value])
        / len(groups[value])
        for value in capacities
    ]
    makespan_deltas = [
        sum(
            float(row["refined_makespan_s"]) - float(row["baseline_makespan_s"])
            for row in groups[value]
        ) / len(groups[value])
        for value in capacities
    ]

    figure_dir.mkdir(parents=True, exist_ok=True)
    plt.figure()
    plt.plot(capacities, reductions, marker="o")
    plt.xlabel("Shared-link capacity (Mbps)")
    plt.ylabel("Mean modeled carbon reduction (%)")
    plt.title("Carbon reduction after feasibility-preserving refinement")
    plt.xticks(capacities)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    carbon_path = figure_dir / "multi_scenario_refinement_carbon.png"
    plt.savefig(carbon_path, dpi=180)
    plt.close()

    plt.figure()
    plt.plot(capacities, makespan_deltas, marker="o")
    plt.axhline(0, linewidth=1)
    plt.xlabel("Shared-link capacity (Mbps)")
    plt.ylabel("Mean makespan change (seconds)")
    plt.title("Completion-time change after carbon refinement")
    plt.xticks(capacities)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    makespan_path = figure_dir / "multi_scenario_refinement_makespan.png"
    plt.savefig(makespan_path, dpi=180)
    plt.close()

    for capacity, reduction, delta in zip(
        capacities, reductions, makespan_deltas, strict=True
    ):
        print(
            f"{capacity:g} Mbps: mean carbon reduction={reduction:.2f}%; "
            f"mean makespan change={delta:.2f} s"
        )
    print(f"Figures: {carbon_path}, {makespan_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input", type=Path,
        default=Path("results/multi_scenario_refinement.csv"),
    )
    parser.add_argument("--figures", type=Path, default=Path("figures"))
    args = parser.parse_args()
    main(args.input, args.figures)
