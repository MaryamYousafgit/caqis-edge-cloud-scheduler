"""Summarize and visualize the deferred-work lifecycle experiment."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from scipy.stats import wilcoxon

ROOT = Path(__file__).resolve().parents[1]
METRICS = [
    "completion_rate",
    "expired_rate",
    "mean_deferrals",
    "starvation_rate",
    "mean_time_to_service_epochs",
    "total_carbon_gco2",
    "decision_time_ms_total",
]


def holm_adjust(p_values):
    ordered = sorted(enumerate(p_values), key=lambda item: item[1])
    adjusted = [0.0] * len(p_values)
    running = 0.0
    count = len(p_values)
    for rank, (index, p) in enumerate(ordered):
        running = max(running, min(1.0, (count - rank) * p))
        adjusted[index] = running
    return adjusted


def analyze(frame: pd.DataFrame, detail: pd.DataFrame | None = None):
    if detail is not None:
        starved = (
            detail.assign(starved=detail["deferrals"] >= 2)
            .groupby(["seed", "policy"], as_index=False)["starved"]
            .mean()
        )
        frame = frame.merge(starved, on=["seed", "policy"], how="left")
        frame = frame.rename(columns={"starved": "starvation_rate"})
    else:
        frame["starvation_rate"] = float("nan")
    from scipy.stats import t as student_t

    rows = []
    for policy, group in frame.groupby("policy"):
        row = {"policy": policy, "n_seeds": len(group)}
        for metric in METRICS:
            values = group[metric].dropna()
            mean = float(values.mean()) if len(values) else float("nan")
            std = float(values.std(ddof=1)) if len(values) > 1 else float("nan")
            half_width = (
                float(student_t.ppf(0.975, len(values) - 1) * std / (len(values) ** 0.5))
                if len(values) > 1
                else float("nan")
            )
            row[f"{metric}_mean"] = mean
            row[f"{metric}_std"] = std
            row[f"{metric}_ci95_low"] = mean - half_width
            row[f"{metric}_ci95_high"] = mean + half_width
        rows.append(row)
    aggregate = pd.DataFrame(rows)
    tests = []
    for metric in METRICS:
        comparisons = []
        for opponent in ("carbon_aware_greedy", "genetic_algorithm", "milp_reference"):
            paired = frame.pivot(index="seed", columns="policy", values=metric).dropna()
            if "caqis_hybrid" not in paired or opponent not in paired:
                continue
            diff = paired["caqis_hybrid"] - paired[opponent]
            if diff.abs().sum() == 0:
                p, stat = 1.0, 0.0
            else:
                stat, p = wilcoxon(diff, zero_method="wilcox", alternative="two-sided")
            comparisons.append((opponent, len(diff), float(diff.mean()), float(stat), float(p)))
        adjusted = holm_adjust([item[4] for item in comparisons])
        for item, adj in zip(comparisons, adjusted):
            tests.append(
                {
                    "metric": metric,
                    "policy_a": "caqis_hybrid",
                    "policy_b": item[0],
                    "paired_seeds": item[1],
                    "mean_difference_a_minus_b": item[2],
                    "wilcoxon_statistic": item[3],
                    "p_raw": item[4],
                    "p_holm": adj,
                }
            )
    return aggregate, pd.DataFrame(tests)


def make_plots(frame, folder: Path, detail: pd.DataFrame | None = None):
    folder.mkdir(parents=True, exist_ok=True)
    if detail is not None:
        starved = (
            detail.assign(starved=detail["deferrals"] >= 2)
            .groupby(["seed", "policy"], as_index=False)["starved"]
            .mean()
        )
        frame = frame.merge(starved, on=["seed", "policy"], how="left")
        frame = frame.rename(columns={"starved": "starvation_rate"})
    else:
        frame["starvation_rate"] = float("nan")
    specs = [
        ("total_carbon_gco2", "Total modeled carbon across epochs", "figures/lifecyclecarbon.png"),
        ("completion_rate", "Lifecycle completion rate", "figures/lifecyclecompletion.png"),
        ("mean_deferrals", "Mean deferrals per workload", "figures/lifecycledeferrals.png"),
        (
            "starvation_rate",
            "Starvation indicator (2+ deferrals)",
            "figures/lifecyclestarvation.png",
        ),
        (
            "mean_time_to_service_epochs",
            "Mean time to service (epochs)",
            "figures/lifecyclewait.png",
        ),
        (
            "decision_time_ms_total",
            "Total scheduling decision time (ms)",
            "figures/lifecycletime.png",
        ),
    ]
    for metric, title, relative in specs:
        fig, ax = plt.subplots(figsize=(8.5, 5.2))
        frame.boxplot(column=metric, by="policy", ax=ax, grid=False)
        ax.set_title(title)
        fig.suptitle("")
        ax.set_xlabel("Policy")
        ax.tick_params(axis="x", labelrotation=25)
        ax.set_ylabel(metric.replace("_", " "))
        fig.tight_layout()
        fig.savefig(ROOT / relative, dpi=180)
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "results" / "lifecycle_summary.csv")
    parser.add_argument(
        "--detail-input", type=Path, default=ROOT / "results" / "lifecycle_workloads.csv"
    )
    parser.add_argument(
        "--summary-output", type=Path, default=ROOT / "results" / "lifecycle_policy_summary.csv"
    )
    parser.add_argument(
        "--tests-output", type=Path, default=ROOT / "results" / "lifecycle_tests.csv"
    )
    args = parser.parse_args()
    frame = pd.read_csv(args.input)
    detail = pd.read_csv(args.detail_input) if args.detail_input.exists() else None
    if frame.empty:
        parser.error("Input file is empty")
    aggregate, tests = analyze(frame, detail)
    args.summary_output.parent.mkdir(parents=True, exist_ok=True)
    aggregate.to_csv(args.summary_output, index=False)
    tests.to_csv(args.tests_output, index=False)
    make_plots(frame, ROOT / "figures", detail)
    print(f"Saved policy summary ({len(aggregate)} rows), paired tests ({len(tests)} rows), plots.")


if __name__ == "__main__":
    main()
