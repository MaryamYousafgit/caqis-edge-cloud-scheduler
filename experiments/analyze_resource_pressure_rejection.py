"""Summarize the resource-pressure experiment with paired tests and figures."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
LEVELS = ["normal", "high", "very_high", "extreme"]
POLICIES = [
    "round_robin",
    "minimum_completion_time",
    "carbon_aware_greedy",
    "genetic_algorithm",
    "caqis_hybrid",
    "milp_reference",
]
METRICS = [
    "completion_rate",
    "estimated_carbon_per_completed_workload_gco2",
    "p95_completion_latency_ms",
    "decision_time_ms",
    "mean_node_cpu_utilization",
    "mean_node_memory_utilization",
    "workloads_unassigned",
    "rejection_penalty_cost",
    "combined_normalized_objective",
]


def ci95(values):
    x = pd.Series(values).dropna().astype(float).to_numpy()
    if not len(x):
        return np.nan, np.nan, np.nan
    mean = float(np.mean(x))
    if len(x) < 2 or np.isclose(np.std(x, ddof=1), 0):
        return mean, mean, mean
    margin = float(stats.t.ppf(0.975, len(x) - 1) * stats.sem(x))
    return mean, mean - margin, mean + margin


def holm_adjust(values):
    p = np.asarray(values, dtype=float)
    valid = np.flatnonzero(np.isfinite(p))
    adjusted = np.full(p.shape, np.nan)
    order = valid[np.argsort(p[valid])]
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, (len(order) - rank) * p[index])
        adjusted[index] = min(1.0, running)
    return adjusted


def main():
    source = ROOT / "results" / "resource_pressure_rejection_runs.csv"
    if not source.exists():
        raise SystemExit(f"Missing experiment results: {source}")
    data = pd.read_csv(source)
    summary = []
    for (level, policy), group in data.groupby(["load_level", "policy"]):
        row = {
            "load_level": level,
            "policy": policy,
            "n_runs": len(group),
            "fallback_rate": float((group["execution_mode"] == "classical_fallback").mean()),
        }
        for metric in METRICS:
            mean, low, high = ci95(group[metric])
            row.update(
                {
                    f"{metric}_mean": mean,
                    f"{metric}_ci95_low": low,
                    f"{metric}_ci95_high": high,
                }
            )
        summary.append(row)
    summary_df = pd.DataFrame(summary)
    summary_df["load_level"] = pd.Categorical(summary_df.load_level, LEVELS, ordered=True)
    summary_df = summary_df.sort_values(["load_level", "policy"])
    summary_df.to_csv(ROOT / "results" / "resource_pressure_rejection_summary.csv", index=False)

    comparisons = []
    for level in LEVELS:
        subset = data[data.load_level == level]
        ca = subset[subset.policy == "caqis_hybrid"].set_index("seed")
        for comparator in ["carbon_aware_greedy", "genetic_algorithm", "milp_reference"]:
            other = subset[subset.policy == comparator].set_index("seed")
            for metric in METRICS:
                pair = pd.concat(
                    [ca[metric].rename("ca"), other[metric].rename("other")], axis=1
                ).dropna()
                difference = pair.ca.astype(float) - pair.other.astype(float)
                if len(difference) >= 2 and not np.allclose(difference, 0):
                    t_p = float(stats.ttest_rel(pair.ca, pair.other).pvalue)
                    try:
                        w_p = float(stats.wilcoxon(difference).pvalue)
                    except ValueError:
                        w_p = np.nan
                else:
                    t_p = np.nan
                    w_p = 1.0 if len(difference) and np.allclose(difference, 0) else np.nan
                mean, low, high = ci95(difference)
                comparisons.append(
                    {
                        "load_level": level,
                        "comparator": comparator,
                        "metric": metric,
                        "n_pairs": len(difference),
                        "mean_difference_caqis_minus_comparator": mean,
                        "ci95_low": low,
                        "ci95_high": high,
                        "paired_t_p": t_p,
                        "wilcoxon_p": w_p,
                    }
                )
    tests = pd.DataFrame(comparisons)
    for column in ["paired_t_p", "wilcoxon_p"]:
        tests[f"{column}_holm_by_metric"] = np.nan
        for indices in tests.groupby("metric").groups.values():
            tests.loc[indices, f"{column}_holm_by_metric"] = holm_adjust(tests.loc[indices, column])
    tests.to_csv(ROOT / "results" / "resource_pressure_rejection_tests.csv", index=False)

    for metric, title, ylabel, filename in [
        (
            "estimated_carbon_per_completed_workload_gco2",
            "Estimated carbon as workload resource demand rises",
            "Estimated gCO2e per completed workload",
            "resourcepressurerejectioncarbon.png",
        ),
        (
            "completion_rate",
            "Workload completion under increasing resource pressure",
            "Completion rate",
            "resourcepressurerejectioncompletion.png",
        ),
        (
            "decision_time_ms",
            "Scheduling time under increasing resource pressure",
            "Decision time (ms)",
            "resourcepressurerejectiontime.png",
        ),
    ]:
        fig, axis = plt.subplots(figsize=(9, 5.5))
        for policy in POLICIES:
            subset = summary_df[summary_df.policy == policy].sort_values("load_level")
            if subset.empty:
                continue
            mean = subset[f"{metric}_mean"].to_numpy()
            low = subset[f"{metric}_ci95_low"].to_numpy()
            high = subset[f"{metric}_ci95_high"].to_numpy()
            axis.errorbar(
                range(len(subset)),
                mean,
                yerr=[mean - low, high - mean],
                marker="o",
                capsize=3,
                label=policy,
            )
        axis.set_xticks(
            range(4), ["Normal (1Ã—)", "High (2Ã—)", "Very high (3Ã—)", "Extreme (4Ã—)"]
        )
        axis.set_title(title)
        axis.set_ylabel(ylabel)
        axis.grid(True, alpha=0.25)
        axis.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(ROOT / "figures" / filename, dpi=180)
        plt.close(fig)

    pressure = (
        data.groupby(["load_level", "seed"])[
            ["total_cpu_demand_capacity_ratio", "total_memory_demand_capacity_ratio"]
        ]
        .first()
        .groupby("load_level")
        .mean()
    )
    pressure.to_csv(ROOT / "results" / "resource_pressure_rejection_load_levels.csv")
    print("Wrote resource-pressure summaries, paired tests, pressure ratios and figures.")
    print(
        summary_df[
            [
                "load_level",
                "policy",
                "completion_rate_mean",
                "estimated_carbon_per_completed_workload_gco2_mean",
                "decision_time_ms_mean",
            ]
        ].to_string(index=False)
    )
    print("\nMean aggregate demand / total cluster capacity:")
    print(pressure.to_string())
    print(f"Paired comparisons: {len(tests)}")


if __name__ == "__main__":
    main()
