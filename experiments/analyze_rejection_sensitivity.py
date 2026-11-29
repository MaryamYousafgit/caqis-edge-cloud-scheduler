"""Analyze rejection-cost sensitivity with paired seed-level comparisons."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
LEVELS = ["normal", "high", "very_high", "extreme"]
POLICIES = ["caqis_hybrid", "genetic_algorithm", "milp_reference"]
METRICS = [
    "completion_rate",
    "estimated_operational_carbon_gco2",
    "estimated_energy_kwh",
    "estimated_carbon_per_completed_workload_gco2",
    "p95_completion_latency_ms",
    "decision_time_ms",
    "explicit_rejections",
    "rejection_penalty_cost",
    "combined_normalized_objective",
]


def ci95(values):
    values = pd.Series(values).dropna().astype(float).to_numpy()
    if not len(values):
        return np.nan, np.nan, np.nan
    mean = float(values.mean())
    if len(values) < 2 or np.isclose(np.std(values, ddof=1), 0):
        return mean, mean, mean
    margin = float(stats.t.ppf(0.975, len(values) - 1) * stats.sem(values))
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
    source = ROOT / "results" / "rejection_sensitivity_runs.csv"
    if not source.exists():
        raise SystemExit(f"Missing experiment results: {source}")
    data = pd.read_csv(source)
    data["policy"] = data["policy"].replace({"caqis": "caqis_hybrid", "milp": "milp_reference"})
    if not set(POLICIES).issubset(set(data.policy.unique())):
        raise SystemExit("The run file is missing one or more expected optimizers.")
    scales = sorted(data.rejection_penalty_scale.unique())
    if 1.0 not in scales:
        raise SystemExit("A scale of 1.0 is required as the reference condition.")

    summary_rows = []
    for (level, scale, policy), group in data.groupby(
        ["load_level", "rejection_penalty_scale", "policy"]
    ):
        row = {
            "load_level": level,
            "rejection_penalty_scale": scale,
            "policy": policy,
            "n_runs": len(group),
            "fallback_rate": float((group.execution_mode == "classical_fallback").mean()),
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
        for column in [c for c in group.columns if c.startswith("deferred_")]:
            row[f"{column}_mean"] = float(group[column].mean())
        summary_rows.append(row)
    summary = pd.DataFrame(summary_rows)
    summary["load_level"] = pd.Categorical(summary.load_level, LEVELS, ordered=True)
    summary = summary.sort_values(["load_level", "policy", "rejection_penalty_scale"])
    summary.to_csv(ROOT / "results" / "rejection_sensitivity_summary.csv", index=False)

    comparisons = []
    for level in LEVELS:
        for policy in POLICIES:
            subset = data[(data.load_level == level) & (data.policy == policy)]
            reference = subset[subset.rejection_penalty_scale == 1.0].set_index("seed")
            for scale in scales:
                if scale == 1.0:
                    continue
                alternative = subset[subset.rejection_penalty_scale == scale].set_index("seed")
                for metric in METRICS:
                    pair = pd.concat(
                        [
                            reference[metric].rename("reference"),
                            alternative[metric].rename("alternative"),
                        ],
                        axis=1,
                    ).dropna()
                    difference = pair.alternative.astype(float) - pair.reference.astype(float)
                    if len(difference) >= 2 and not np.allclose(difference, 0):
                        t_p = float(stats.ttest_rel(pair.alternative, pair.reference).pvalue)
                        try:
                            w_p = float(stats.wilcoxon(difference).pvalue)
                        except ValueError:
                            w_p = np.nan
                    else:
                        t_p = np.nan
                        w_p = 1.0 if len(difference) else np.nan
                    mean, low, high = ci95(difference)
                    comparisons.append(
                        {
                            "load_level": level,
                            "policy": policy,
                            "reference_scale": 1.0,
                            "comparison_scale": scale,
                            "metric": metric,
                            "n_pairs": len(difference),
                            "mean_difference_alternative_minus_reference": mean,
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
    tests.to_csv(ROOT / "results" / "rejection_sensitivity_tests.csv", index=False)

    figure_specs = [
        (
            "completion_rate",
            "Completion rate as rejection penalty changes",
            "Completion rate",
            "rejectionsensitivitycompletion.png",
        ),
        (
            "estimated_carbon_per_completed_workload_gco2",
            "Modeled carbon as rejection penalty changes",
            "Estimated gCO2e per completed workload",
            "rejectionsensitivitycarbon.png",
        ),
        (
            "explicit_rejections",
            "Explicit deferrals as rejection penalty changes",
            "Number of deferred workloads per scenario",
            "rejectionsensitivitydeferrals.png",
        ),
        (
            "decision_time_ms",
            "Decision time as rejection penalty changes",
            "Decision time (ms)",
            "rejectionsensitivitytime.png",
        ),
    ]
    for metric, title, ylabel, filename in figure_specs:
        fig, axes = plt.subplots(1, 4, figsize=(16, 4.5), sharey=False)
        for axis, level in zip(axes, LEVELS):
            for policy in POLICIES:
                group = summary[
                    (summary.load_level == level) & (summary.policy == policy)
                ].sort_values("rejection_penalty_scale")
                if group.empty:
                    continue
                axis.errorbar(
                    group.rejection_penalty_scale,
                    group[f"{metric}_mean"],
                    yerr=[
                        group[f"{metric}_mean"] - group[f"{metric}_ci95_low"],
                        group[f"{metric}_ci95_high"] - group[f"{metric}_mean"],
                    ],
                    marker="o",
                    capsize=3,
                    label=policy,
                )
            axis.set_title(level.replace("_", " ").title())
            axis.set_xlabel("Penalty multiplier")
            axis.set_xticks(scales)
            axis.grid(True, alpha=0.25)
        axes[0].set_ylabel(ylabel)
        axes[-1].legend(fontsize=7, loc="best")
        fig.suptitle(title)
        fig.tight_layout()
        fig.savefig(ROOT / "figures" / filename, dpi=180)
        plt.close(fig)

    focus = summary[summary.policy.isin(POLICIES)][
        [
            "load_level",
            "rejection_penalty_scale",
            "policy",
            "completion_rate_mean",
            "estimated_carbon_per_completed_workload_gco2_mean",
            "explicit_rejections_mean",
            "decision_time_ms_mean",
            "fallback_rate",
        ]
    ]
    print(f"Saved {len(summary)} summary rows and {len(tests)} paired comparisons.")
    print(focus.to_string(index=False))
    print("\nFallback rate across all runs:")
    print(
        data.groupby("policy")
        .execution_mode.apply(lambda values: (values == "classical_fallback").mean())
        .to_string()
    )


if __name__ == "__main__":
    main()
