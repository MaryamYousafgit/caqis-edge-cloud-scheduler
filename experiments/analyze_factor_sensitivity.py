"""Analyze the paired one-factor-at-a-time sensitivity experiment."""
from __future__ import annotations

import argparse
import csv
import statistics
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt

METRICS = (
    "carbon_reduction_percent",
    "refined_carbon_gco2",
    "refined_makespan_s",
    "refined_deadline_misses",
    "refinement_runtime_ms",
)


def mean_sd(values):
    values = [float(value) for value in values]
    return statistics.mean(values), (statistics.stdev(values) if len(values) > 1 else 0.0)


def main(source: Path, figure_dir: Path, summary_path: Path):
    with source.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError(f"No experiment rows found in {source}")

    groups = defaultdict(list)
    for row in rows:
        groups[(row["axis"], float(row["condition_value"]))].append(row)

    summary = []
    for (axis, value), group in sorted(groups.items()):
        record = {"axis": axis, "condition_value": value, "instances": len(group)}
        for metric in METRICS:
            mean, sd = mean_sd([row[metric] for row in group])
            record[f"{metric}_mean"] = mean
            record[f"{metric}_sd"] = sd
        record["refined_feasible_count"] = sum(
            row["refined_feasible"].strip().lower() == "true" for row in group
        )
        record["deadline_miss_total"] = sum(
            int(float(row["refined_deadline_misses"])) for row in group
        )
        summary.append(record)

    summary_path.parent.mkdir(parents=True, exist_ok=True)
    with summary_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)

    figure_dir.mkdir(parents=True, exist_ok=True)
    for axis, x_label, stem in (
        ("network_capacity", "Shared-link capacity (Mbps)", "network_capacity_sensitivity"),
        ("edge_carbon_intensity", "Edge carbon intensity (gCO2/kWh)", "carbon_intensity_sensitivity"),
    ):
        selected = [item for item in summary if item["axis"] == axis]
        selected.sort(key=lambda item: item["condition_value"])
        x = [item["condition_value"] for item in selected]
        for metric, ylabel, suffix in (
            ("carbon_reduction_percent", "Mean modeled carbon reduction (%)", "carbon_reduction"),
            ("refined_makespan_s", "Mean refined makespan (s)", "makespan"),
        ):
            y = [item[f"{metric}_mean"] for item in selected]
            err = [item[f"{metric}_sd"] for item in selected]
            plt.figure()
            plt.errorbar(x, y, yerr=err, marker="o", capsize=4)
            plt.xlabel(x_label)
            plt.ylabel(ylabel)
            plt.title(f"{ylabel} vs {x_label.split(' (')[0]}")
            plt.xticks(x)
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            path = figure_dir / f"{stem}_{suffix}.png"
            plt.savefig(path, dpi=180)
            plt.close()
            print(f"Figure: {path}")

    for item in summary:
        print(
            f"{item['axis']}={item['condition_value']:g}: "
            f"carbon reduction={item['carbon_reduction_percent_mean']:.2f}% "
            f"(SD {item['carbon_reduction_percent_sd']:.2f}), "
            f"makespan={item['refined_makespan_s_mean']:.2f}s "
            f"(SD {item['refined_makespan_s_sd']:.2f}), "
            f"feasible={item['refined_feasible_count']}/{item['instances']}, "
            f"deadline misses={item['deadline_miss_total']}"
        )
    print(f"Summary: {summary_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path("results/factor_sensitivity.csv"))
    parser.add_argument("--figures", type=Path, default=Path("figures"))
    parser.add_argument("--summary", type=Path, default=Path("results/factor_sensitivity_summary.csv"))
    args = parser.parse_args()
    main(args.input, args.figures, args.summary)
