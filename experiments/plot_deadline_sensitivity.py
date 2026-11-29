"""Plot deadline-sensitivity means with 95% confidence intervals."""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parents[1]
POLICY_ORDER = [
    "round_robin",
    "minimum_completion_time",
    "carbon_aware_greedy",
    "genetic_algorithm",
    "caqis_hybrid",
    "milp_reference",
]
METRICS = {
    "estimated_carbon_per_completed_workload_gco2": (
        "Estimated carbon per completed workload",
        "Estimated gCO2e / workload",
        "deadline_sensitivity_carbon.png",
    ),
    "completion_rate": (
        "Workload completion rate",
        "Completion rate",
        "deadline_sensitivity_completion.png",
    ),
    "decision_time_ms": (
        "Scheduling decision time",
        "Decision time (ms)",
        "deadline_sensitivity_decision_time.png",
    ),
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=ROOT / "results" / "trace_driven_deadline_sensitivity_30seed_2025_summary.csv",
    )
    parser.add_argument("--output-dir", type=Path, default=ROOT / "figures")
    args = parser.parse_args()

    summary = pd.read_csv(args.input)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for metric, (title, ylabel, filename) in METRICS.items():
        subset = summary[summary["metric"] == metric]
        fig, ax = plt.subplots(figsize=(9, 5.5))
        for policy in POLICY_ORDER:
            rows = subset[subset["policy"] == policy].sort_values("deadline_slack")
            if rows.empty:
                continue
            x = rows["deadline_slack"].to_numpy(dtype=float)
            y = rows["mean"].to_numpy(dtype=float)
            lower = y - rows["ci95_lower"].to_numpy(dtype=float)
            upper = rows["ci95_upper"].to_numpy(dtype=float) - y
            ax.errorbar(x, y, yerr=[lower, upper], marker="o", capsize=3, label=policy)
        ax.set_title(title)
        ax.set_xlabel("Deadline slack multiplier")
        ax.set_ylabel(ylabel)
        ax.set_xticks(sorted(subset["deadline_slack"].unique()))
        ax.grid(True, alpha=0.3)
        if metric == "estimated_carbon_per_completed_workload_gco2":
            ax.ticklabel_format(axis="y", style="sci", scilimits=(0, 0))
        elif metric == "completion_rate":
            ax.yaxis.set_major_formatter(PercentFormatter(1.0))
            ax.set_ylim(0.95, 1.01)
        ax.legend(fontsize=8, ncol=2)
        fig.tight_layout()
        destination = args.output_dir / filename
        fig.savefig(destination, dpi=200, bbox_inches="tight")
        plt.close(fig)
        print(f"Saved {destination}")


if __name__ == "__main__":
    main()
