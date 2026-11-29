"""Compare the original overload fallback study with explicit rejection optimization."""

from __future__ import annotations

from pathlib import Path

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
    "decision_time_ms",
    "workloads_unassigned",
]


def holm_adjust(values: list[float]) -> list[float]:
    p_values = np.asarray(values, dtype=float)
    valid = np.flatnonzero(np.isfinite(p_values))
    adjusted = np.full(p_values.shape, np.nan)
    order = valid[np.argsort(p_values[valid])]
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, (len(order) - rank) * p_values[index])
        adjusted[index] = min(1.0, running)
    return adjusted.tolist()


def main() -> None:
    baseline = pd.read_csv(ROOT / "results" / "resource_pressure_runs.csv")
    revised = pd.read_csv(ROOT / "results" / "resource_pressure_rejection_runs.csv")
    rows = []
    for level in LEVELS:
        for policy in POLICIES:
            before = baseline[
                (baseline.load_level == level) & (baseline.policy == policy)
            ].set_index("seed")
            after = revised[(revised.load_level == level) & (revised.policy == policy)].set_index(
                "seed"
            )
            for metric in METRICS:
                paired = pd.concat(
                    [before[metric].rename("baseline"), after[metric].rename("revised")],
                    axis=1,
                ).dropna()
                difference = paired.revised.astype(float) - paired.baseline.astype(float)
                if len(difference) >= 2 and not np.allclose(difference, 0):
                    t_p = float(stats.ttest_rel(paired.revised, paired.baseline).pvalue)
                    try:
                        w_p = float(stats.wilcoxon(difference).pvalue)
                    except ValueError:
                        w_p = np.nan
                    margin = float(stats.t.ppf(0.975, len(difference) - 1) * stats.sem(difference))
                    low, high = float(difference.mean() - margin), float(difference.mean() + margin)
                else:
                    t_p = np.nan
                    w_p = 1.0 if len(difference) else np.nan
                    low = high = float(difference.mean()) if len(difference) else np.nan
                rows.append(
                    {
                        "load_level": level,
                        "policy": policy,
                        "metric": metric,
                        "n_pairs": len(difference),
                        "baseline_mean": float(paired.baseline.mean()),
                        "revised_mean": float(paired.revised.mean()),
                        "mean_difference_revised_minus_baseline": float(difference.mean()),
                        "ci95_low": low,
                        "ci95_high": high,
                        "paired_t_p": t_p,
                        "wilcoxon_p": w_p,
                    }
                )

    result = pd.DataFrame(rows)
    for column in ["paired_t_p", "wilcoxon_p"]:
        result[f"{column}_holm_by_metric"] = np.nan
        for indices in result.groupby("metric").groups.values():
            result.loc[indices, f"{column}_holm_by_metric"] = holm_adjust(
                result.loc[indices, column].tolist()
            )
    output = ROOT / "results" / "resource_pressure_baseline_comparison.csv"
    result.to_csv(output, index=False)
    print(f"Saved paired baseline comparison: {output}")
    focus = result[
        (result.policy == "caqis_hybrid")
        & result.metric.isin(
            [
                "completion_rate",
                "estimated_carbon_per_completed_workload_gco2",
                "decision_time_ms",
            ]
        )
    ]
    print(focus.to_string(index=False))


if __name__ == "__main__":
    main()
