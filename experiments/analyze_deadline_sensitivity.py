"""Analyze paired CA-QIS deadline-sensitivity experiments by condition."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

METRICS = (
    "completion_rate",
    "estimated_carbon_per_completed_workload_gco2",
    "p95_completion_latency_ms",
    "decision_time_ms",
)
COMPARATORS = ("carbon_aware_greedy", "genetic_algorithm", "milp_reference")


def mean_ci(values: pd.Series) -> tuple[float, float, float]:
    sample = values.dropna().astype(float).to_numpy()
    mean = float(sample.mean())
    if len(sample) < 2 or np.isclose(sample.std(ddof=1), 0.0):
        return mean, mean, mean
    margin = float(stats.t.ppf(0.975, len(sample) - 1) * stats.sem(sample))
    return mean, mean - margin, mean + margin


def holm_adjust(values: pd.Series) -> pd.Series:
    """Holm step-down adjusted p-values, preserving missing values."""
    adjusted = pd.Series(np.nan, index=values.index, dtype=float)
    valid = values.dropna().astype(float)
    if valid.empty:
        return adjusted
    ordered = valid.sort_values()
    count = len(ordered)
    raw = (count - np.arange(count)) * ordered.to_numpy()
    monotone = np.maximum.accumulate(raw)
    adjusted.loc[ordered.index] = np.minimum(1.0, monotone)
    return adjusted


def paired_stats(left: pd.Series, right: pd.Series) -> dict[str, float | int]:
    paired = pd.concat([left.rename("caqis"), right.rename("baseline")], axis=1).dropna()
    difference = paired["caqis"].astype(float) - paired["baseline"].astype(float)
    mean, lower, upper = mean_ci(difference)
    if len(difference) < 2:
        t_p = wilcoxon_p = float("nan")
    elif np.allclose(difference.to_numpy(), 0.0):
        t_p, wilcoxon_p = float("nan"), 1.0
    else:
        t_p = float(stats.ttest_rel(paired["caqis"], paired["baseline"]).pvalue)
        wilcoxon_p = float(stats.wilcoxon(difference).pvalue)
    tolerance = 1e-12
    return {
        "n": len(difference),
        "mean_difference": mean,
        "ci_lower": lower,
        "ci_upper": upper,
        "paired_t_p": t_p,
        "wilcoxon_p": wilcoxon_p,
        "caqis_better": int((difference < -tolerance).sum()),
        "ties": int((difference.abs() <= tolerance).sum()),
        "caqis_worse": int((difference > tolerance).sum()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--summary-output", type=Path)
    parser.add_argument("--paired-output", type=Path)
    args = parser.parse_args()

    frame = pd.read_csv(args.input)
    required = {"seed", "deadline_slack", "policy", *METRICS}
    missing = required - set(frame.columns)
    if missing:
        raise SystemExit(f"Input is missing required columns: {sorted(missing)}")

    base = args.input.with_suffix("")
    summary_path = args.summary_output or base.with_name(base.name + "_summary.csv")
    paired_path = args.paired_output or base.with_name(base.name + "_paired.csv")
    summary_rows = []
    paired_rows = []

    for slack, condition in frame.groupby("deadline_slack", sort=True):
        for policy, group in condition.groupby("policy", sort=True):
            for metric in METRICS:
                mean, lower, upper = mean_ci(group[metric])
                summary_rows.append({
                    "deadline_slack": slack,
                    "policy": policy,
                    "metric": metric,
                    "n": len(group[metric].dropna()),
                    "mean": mean,
                    "std": float(group[metric].std()),
                    "ci95_lower": lower,
                    "ci95_upper": upper,
                })

        caqis = condition[condition["policy"] == "caqis_hybrid"].set_index("seed")
        if caqis.empty:
            raise SystemExit(f"No CA-QIS rows for deadline slack {slack}")
        for comparator_name in COMPARATORS:
            comparator = condition[condition["policy"] == comparator_name].set_index("seed")
            for metric in METRICS:
                values = paired_stats(caqis[metric], comparator[metric])
                paired_rows.append({
                    "deadline_slack": slack,
                    "comparison": f"caqis_hybrid_minus_{comparator_name}",
                    "metric": metric,
                    **values,
                })

    summary = pd.DataFrame(summary_rows)
    paired = pd.DataFrame(paired_rows)
    completion_mask = summary["metric"] == "completion_rate"
    summary.loc[completion_mask, "ci95_lower"] = summary.loc[
        completion_mask, "ci95_lower"
    ].clip(lower=0.0)
    summary.loc[completion_mask, "ci95_upper"] = summary.loc[
        completion_mask, "ci95_upper"
    ].clip(upper=1.0)
    # Adjust within each metric family across all slack conditions and baselines.
    for metric, indices in paired.groupby("metric").groups.items():
        for p_column in ("paired_t_p", "wilcoxon_p"):
            paired.loc[indices, f"{p_column}_holm_by_metric"] = holm_adjust(
                paired.loc[indices, p_column]
            )
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    paired_path.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(summary_path, index=False)
    paired.to_csv(paired_path, index=False)

    print(f"Input rows: {len(frame)}")
    print(f"Seeds per condition: {frame.groupby('deadline_slack')['seed'].nunique().to_dict()}")
    print("\nMean metrics by deadline slack and policy:")
    carbon = summary[summary["metric"] == "estimated_carbon_per_completed_workload_gco2"]
    print(carbon.pivot(index="deadline_slack", columns="policy", values="mean").to_string())
    print("\nPaired CA-QIS carbon comparisons:")
    carbon_pairs = paired[
        paired["metric"] == "estimated_carbon_per_completed_workload_gco2"
    ]
    print(carbon_pairs.to_string(index=False))
    if "fallback_reason" in frame.columns:
        fallbacks = (
            frame[frame["policy"] == "caqis_hybrid"]
            .groupby("deadline_slack")["fallback_reason"]
            .apply(lambda values: int(values.notna().sum()))
        )
        print("\nCA-QIS fallbacks by deadline slack:")
        print(fallbacks.to_string())
    print(f"\nSaved summary: {summary_path}")
    print(f"Saved paired comparisons: {paired_path}")
    print(
        "\nInterpretation: carbon and energy are model-derived estimates. "
        "Holm-adjusted p-values control family-wise error within each metric family; "
        "the analysis remains exploratory."
    )


if __name__ == "__main__":
    main()
