"""Generate labelled development-pilot plots from run-level CSV records."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "results" / "pilot_synthetic_3seeds_v2.csv",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "figures",
    )
    args = parser.parse_args()

    frame = pd.read_csv(args.input)
    summary = frame.groupby("policy", sort=False).agg(
        carbon=("estimated_carbon_per_completed_workload_gco2", "mean"),
        carbon_sd=("estimated_carbon_per_completed_workload_gco2", "std"),
        p95_latency=("p95_completion_latency_ms", "mean"),
        decision_ms=("decision_time_ms", "mean"),
        completion=("completion_rate", "mean"),
    )
    args.output_dir.mkdir(parents=True, exist_ok=True)
    suffix = "synthetic_pilot_not_final"

    fig, ax = plt.subplots(figsize=(9, 6))
    ax.scatter(summary["p95_latency"], summary["carbon"])
    for policy, row in summary.iterrows():
        ax.annotate(policy.replace("_", "\n"), (row["p95_latency"], row["carbon"]))
    ax.set_xlabel("Mean p95 completion latency (ms)")
    ax.set_ylabel("Mean estimated operational carbon per completed workload (gCO2e)")
    ax.set_title("CA-QIS development pilot: carbon–latency trade-off\nSynthetic scenarios, 3 paired seeds")
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(args.output_dir / f"carbon_latency_{suffix}.png", dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 6))
    summary["decision_ms"].plot(kind="bar", ax=ax)
    ax.set_ylabel("Mean end-to-end policy decision time (ms)")
    ax.set_xlabel("Scheduling policy")
    ax.set_title("CA-QIS development pilot: decision overhead\nSynthetic scenarios, 3 paired seeds")
    ax.tick_params(axis="x", rotation=25)
    ax.grid(True, axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(args.output_dir / f"decision_overhead_{suffix}.png", dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 6))
    summary["completion"].plot(kind="bar", ax=ax)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Completed workloads / total workloads")
    ax.set_xlabel("Scheduling policy")
    ax.set_title("CA-QIS development pilot: completion rate\nSynthetic scenarios, 3 paired seeds")
    ax.tick_params(axis="x", rotation=25)
    ax.grid(True, axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(args.output_dir / f"completion_rate_{suffix}.png", dpi=180)
    plt.close(fig)

    print(summary.to_string())
    print(f"Saved pilot figures in {args.output_dir}")


if __name__ == "__main__":
    main()
