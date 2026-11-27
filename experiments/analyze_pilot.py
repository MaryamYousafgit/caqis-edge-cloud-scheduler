"""Summarize paired-seed pilot results with confidence intervals and tests."""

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


def mean_ci(values: pd.Series) -> tuple[float, float, float]:
    sample = values.dropna().astype(float).to_numpy()
    mean = float(sample.mean())
    if len(sample) < 2 or np.isclose(sample.std(ddof=1), 0.0):
        return mean, mean, mean
    margin = float(stats.t.ppf(0.975, len(sample) - 1) * stats.sem(sample))
    return mean, mean - margin, mean + margin


def paired_comparison(
    caqis: pd.DataFrame, comparator: pd.DataFrame, metric: str
) -> dict[str, float]:
    paired = pd.concat(
        [caqis[metric].rename("caqis"), comparator[metric].rename("comparator")],
        axis=1,
        join="inner",
    ).dropna()
    differences = paired["caqis"].astype(float) - paired["comparator"].astype(float)
    mean, lower, upper = mean_ci(differences)
    if len(differences) < 2:
        t_p = float("nan")
        wilcoxon_p = float("nan")
    elif np.allclose(differences.to_numpy(), 0.0):
        t_p = float("nan")
        wilcoxon_p = 1.0
    else:
        t_p = float(stats.ttest_rel(paired["caqis"], paired["comparator"]).pvalue)
        wilcoxon_p = float(stats.wilcoxon(differences).pvalue)
    return {
        "n": len(differences),
        "mean_difference": mean,
        "ci_lower": lower,
        "ci_upper": upper,
        "paired_t_p": t_p,
        "wilcoxon_p": wilcoxon_p,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=Path(__file__).resolve().parents[1]
        / "results"
        / "feasible_neighborhood_10seed_pilot_v3.csv",
    )
    args = parser.parse_args()
    frame = pd.read_csv(args.input)
    caqis_name = (
        "caqis_hybrid"
        if "caqis_hybrid" in set(frame["policy"])
        else "caqis_feasible_qubo_annealing"
    )
    caqis = frame[frame["policy"] == caqis_name].set_index("seed")
    if caqis.empty:
        raise SystemExit("No CA-QIS feasible-neighbourhood records found in input CSV.")

    print(f"Input: {args.input}")
    print(f"CA-QIS runs: {len(caqis)}")
    print(f"CA-QIS fallbacks: {caqis['fallback_reason'].notna().sum()}")
    print("\nPolicy means and standard deviations:")
    summary = frame.groupby("policy")[list(METRICS)].agg(["mean", "std"])
    print(summary.to_string())

    for comparator_name in (
        "genetic_algorithm",
        "milp_reference",
        "carbon_aware_greedy",
    ):
        comparator = frame[frame["policy"] == comparator_name].set_index("seed")
        if comparator.empty:
            continue
        print(f"\nCA-QIS minus {comparator_name} (paired by seed):")
        for metric in METRICS:
            result = paired_comparison(caqis, comparator, metric)
            print(
                f"{metric}: n={result['n']}, "
                f"mean={result['mean_difference']:.9g}, "
                f"95% CI=({result['ci_lower']:.9g}, "
                f"{result['ci_upper']:.9g}), "
                f"paired-t p={result['paired_t_p']:.5g}, "
                f"Wilcoxon p={result['wilcoxon_p']:.5g}"
            )

    print(
        "\nExploratory analysis only: p-values are unadjusted for multiple "
        "comparisons and do not establish general superiority."
    )


if __name__ == "__main__":
    main()
