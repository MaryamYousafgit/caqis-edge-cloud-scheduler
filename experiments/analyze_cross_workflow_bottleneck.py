"""Summarize the cross-workflow link-capacity pilot and render figures."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

RESULTS = Path("results")
FIGURES = Path("figures")
FILES = [
    RESULTS / f"cross_workflow_bottleneck_{capacity}mbps_10seed.csv"
    for capacity in (25, 50, 100)
]


def main() -> None:
    frames = [pd.read_csv(path) for path in FILES]
    data = pd.concat(frames, ignore_index=True)
    grouped = (
        data.groupby(["policy", "link_capacity_mbps"], dropna=False)
        .agg(
            seeds=("seed", "nunique"),
            mean_completion_rate=("completion_rate", "mean"),
            sd_completion_rate=("completion_rate", "std"),
            mean_carbon_gco2=("estimated_carbon_gco2", "mean"),
            mean_carbon_per_completed_gco2=(
                "carbon_per_completed_workload_gco2", "mean"
            ),
            mean_workflow_makespan_s=("workflow_makespan_s", "mean"),
            sd_workflow_makespan_s=("workflow_makespan_s", "std"),
            mean_decision_time_ms=("decision_time_ms", "mean"),
        )
        .reset_index()
    )
    RESULTS.mkdir(exist_ok=True)
    FIGURES.mkdir(exist_ok=True)
    grouped.to_csv(RESULTS / "cross_workflow_bottleneck_summary.csv", index=False)

    link_data = grouped[
        grouped["policy"] == "cross_workflow_shared_link_aware"
    ].sort_values("link_capacity_mbps")
    no_contention = grouped[
        grouped["policy"] == "cross_workflow_no_contention_ablation"
    ].iloc[0]

    plt.figure()
    plt.plot(
        link_data["link_capacity_mbps"],
        link_data["mean_completion_rate"],
        marker="o",
        label="Shared-link-aware",
    )
    plt.axhline(
        no_contention["mean_completion_rate"],
        linestyle="--",
        label="No-contention ablation",
    )
    plt.xlabel("Shared-link capacity (Mbps)")
    plt.ylabel("Mean workflow task completion rate")
    plt.ylim(0, 1.05)
    plt.title("Completion under shared network bottlenecks")
    plt.legend()
    plt.tight_layout()
    plt.savefig(FIGURES / "cross_workflow_completion_by_link_capacity.png", dpi=200)
    plt.close()

    plt.figure()
    plt.plot(
        link_data["link_capacity_mbps"],
        link_data["mean_workflow_makespan_s"],
        marker="o",
        label="Shared-link-aware",
    )
    plt.axhline(
        no_contention["mean_workflow_makespan_s"],
        linestyle="--",
        label="No-contention ablation",
    )
    plt.xlabel("Shared-link capacity (Mbps)")
    plt.ylabel("Mean workflow makespan (s)")
    plt.title("Workflow completion horizon under link contention")
    plt.legend()
    plt.tight_layout()
    plt.savefig(FIGURES / "cross_workflow_makespan_by_link_capacity.png", dpi=200)
    plt.close()

    plt.figure()
    plt.plot(
        link_data["link_capacity_mbps"],
        link_data["mean_carbon_per_completed_gco2"],
        marker="o",
        label="Shared-link-aware",
    )
    plt.axhline(
        no_contention["mean_carbon_per_completed_gco2"],
        linestyle="--",
        label="No-contention ablation",
    )
    plt.xlabel("Shared-link capacity (Mbps)")
    plt.ylabel("Estimated carbon per completed task (gCO2)")
    plt.title("Carbon per completed task under link contention")
    plt.legend()
    plt.tight_layout()
    plt.savefig(FIGURES / "cross_workflow_carbon_per_task_by_link_capacity.png", dpi=200)
    plt.close()
    print(grouped.to_string(index=False))
    print("Wrote summary CSV and three figures.")


if __name__ == "__main__":
    main()
