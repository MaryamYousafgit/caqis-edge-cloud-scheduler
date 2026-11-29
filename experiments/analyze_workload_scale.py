"""Analyze the paired 30-seed workload-intensity sweep."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
SIZES = [12, 24, 36, 48]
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
]


def holm_adjust(p_values):
    """Holm step-down adjustment, preserving NaN entries."""
    p = np.asarray(p_values, dtype=float)
    valid = np.flatnonzero(np.isfinite(p))
    adjusted = np.full(p.shape, np.nan, dtype=float)
    if not len(valid):
        return adjusted
    order = valid[np.argsort(p[valid])]
    m = len(order)
    running = 0.0
    for rank, idx in enumerate(order):
        running = max(running, (m - rank) * p[idx])
        adjusted[idx] = min(1.0, running)
    return adjusted


def ci95(values):
    a = pd.Series(values).dropna().astype(float).to_numpy()
    mean = float(np.mean(a))
    if len(a) < 2 or np.isclose(np.std(a, ddof=1), 0):
        return mean, mean, mean
    margin = float(stats.t.ppf(0.975, len(a) - 1) * stats.sem(a))
    return mean, mean - margin, mean + margin


def main():
    frames = []
    for n in SIZES:
        path = ROOT / "results" / f"trace_driven_workload_scale_30seed_{n}.csv"
        if not path.exists():
            raise SystemExit(f"Missing required completed run: {path}")
        df = pd.read_csv(path)
        df["workload_count"] = n
        frames.append(df)
    all_df = pd.concat(frames, ignore_index=True)
    summary = []
    for (n, policy), group in all_df.groupby(["workload_count", "policy"]):
        row = {"workload_count": int(n), "policy": policy, "n_runs": len(group)}
        for metric in METRICS:
            m, lo, hi = ci95(group[metric])
            row[f"{metric}_mean"] = m
            row[f"{metric}_ci95_low"] = lo
            row[f"{metric}_ci95_high"] = hi
            row[f"{metric}_std"] = float(group[metric].std(ddof=1))
        summary.append(row)
    summary_df = pd.DataFrame(summary).sort_values(["workload_count", "policy"])
    summary_df.to_csv(ROOT / "results" / "workload_scale_summary_30seed.csv", index=False)

    comparisons = []
    for n in SIZES:
        subset = all_df[all_df.workload_count == n]
        caqis = subset[subset.policy == "caqis_hybrid"].set_index("seed")
        for comparator in ["carbon_aware_greedy", "genetic_algorithm", "milp_reference"]:
            comp = subset[subset.policy == comparator].set_index("seed")
            for metric in METRICS:
                paired = pd.concat(
                    [caqis[metric].rename("ca"), comp[metric].rename("other")], axis=1
                ).dropna()
                diff = paired.ca.astype(float) - paired.other.astype(float)
                if len(diff) < 2 or np.allclose(diff.to_numpy(), 0):
                    t_p = np.nan
                    w_p = 1.0 if np.allclose(diff.to_numpy(), 0) else np.nan
                else:
                    t_p = float(stats.ttest_rel(paired.ca, paired.other).pvalue)
                    try:
                        w_p = float(stats.wilcoxon(diff).pvalue)
                    except ValueError:
                        w_p = np.nan
                m, lo, hi = ci95(diff)
                comparisons.append(
                    {
                        "workload_count": n,
                        "comparator": comparator,
                        "metric": metric,
                        "n_pairs": len(diff),
                        "mean_difference_caqis_minus_comparator": m,
                        "ci95_low": lo,
                        "ci95_high": hi,
                        "paired_t_p": t_p,
                        "wilcoxon_p": w_p,
                    }
                )
    cmp_df = pd.DataFrame(comparisons)
    for col in ["paired_t_p", "wilcoxon_p"]:
        cmp_df[col + "_holm_by_metric"] = np.nan
        for metric, idx in cmp_df.groupby("metric").groups.items():
            cmp_df.loc[idx, col + "_holm_by_metric"] = holm_adjust(cmp_df.loc[idx, col].to_numpy())
    cmp_df.to_csv(ROOT / "results" / "workload_scale_paired_tests_30seed.csv", index=False)

    # Mean carbon and completion plots; error bars are 95% CIs, not SD.
    for metric, title, ylabel, file in [
        (
            "estimated_carbon_per_completed_workload_gco2",
            "Estimated carbon per completed workload by workload scale",
            "gCO2e / completed workload",
            "workload_scale_carbon.png",
        ),
        (
            "completion_rate",
            "Completion rate by workload scale",
            "Completion rate",
            "workload_scale_completion.png",
        ),
        (
            "decision_time_ms",
            "Scheduling decision time by workload scale",
            "Decision time (ms)",
            "workload_scale_decision_time.png",
        ),
    ]:
        fig, ax = plt.subplots(figsize=(9, 5.5))
        for policy in POLICIES:
            s = summary_df[summary_df.policy == policy].sort_values("workload_count")
            if s.empty:
                continue
            mean = s[f"{metric}_mean"].to_numpy()
            low = s[f"{metric}_ci95_low"].to_numpy()
            high = s[f"{metric}_ci95_high"].to_numpy()
            ax.errorbar(
                s.workload_count,
                mean,
                yerr=[mean - low, high - mean],
                marker="o",
                capsize=3,
                label=policy,
            )
        ax.set_title(title)
        ax.set_xlabel("Number of workloads in batch")
        ax.set_ylabel(ylabel)
        ax.grid(True, alpha=0.25)
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(ROOT / "figures" / file, dpi=180)
        plt.close(fig)
    print("Saved workload scale summary, paired tests and plots.")
    print(
        summary_df[
            [
                "workload_count",
                "policy",
                "completion_rate_mean",
                "estimated_carbon_per_completed_workload_gco2_mean",
                "decision_time_ms_mean",
            ]
        ].to_string(index=False)
    )
    print(f"Comparison rows: {len(cmp_df)}")


if __name__ == "__main__":
    main()
