"""Reproducible paired statistical audit of the primary 100-seed benchmark."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
COMPARATORS = ("carbon_aware_greedy", "genetic_algorithm", "milp_reference")
METRICS = (
    "completion_rate",
    "estimated_operational_carbon_gco2",
    "estimated_carbon_per_completed_workload_gco2",
    "p95_completion_latency_ms",
    "decision_time_ms",
    "solver_objective",
)


def holm_adjust(values: list[float]) -> list[float]:
    p = np.asarray(values, dtype=float)
    order = np.argsort(p)
    adjusted = np.empty(len(p), dtype=float)
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, (len(p) - rank) * p[index])
        adjusted[index] = min(1.0, running)
    return adjusted.tolist()


def audit(input_path: Path, bootstrap_reps: int = 30_000, seed: int = 20261201):
    frame = pd.read_csv(input_path)
    required = {"seed", "policy", "execution_mode", *METRICS}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    if frame.duplicated(["seed", "policy"]).any():
        raise ValueError("Expected exactly one row per seed and policy")
    expected = {"caqis_hybrid", *COMPARATORS}
    if not expected.issubset(set(frame["policy"])):
        raise ValueError("One or more required policies are missing")

    rng = np.random.default_rng(seed)
    summary_rows = []
    paired_rows = []
    for policy, group in frame.groupby("policy"):
        for metric in METRICS:
            values = group[metric].dropna().astype(float).to_numpy()
            summary_rows.append({
                "policy": policy,
                "metric": metric,
                "n": len(values),
                "mean": float(np.mean(values)),
                "std": float(np.std(values, ddof=1)) if len(values) > 1 else np.nan,
                "median": float(np.median(values)),
                "fallback_runs": int((group["execution_mode"] == "classical_fallback").sum()),
                "fallback_rate": float((group["execution_mode"] == "classical_fallback").mean()),
            })

    for metric in METRICS:
        p = frame.pivot(index="seed", columns="policy", values=metric)
        raw_p = []
        metric_indices = []
        for comparator in COMPARATORS:
            pair = p[["caqis_hybrid", comparator]].dropna()
            difference = (
                pair["caqis_hybrid"].astype(float) - pair[comparator].astype(float)
            ).to_numpy()
            nonzero = difference[np.abs(difference) > 1e-12]
            # Vectorized paired bootstrap: each row resamples paired seed differences.
            samples = rng.choice(difference, size=(bootstrap_reps, len(difference)), replace=True)
            boot = samples.mean(axis=1)
            if np.allclose(difference, 0.0, atol=1e-12):
                t_p = 1.0
                wilcoxon_p = 1.0
            else:
                t_p = float(stats.ttest_1samp(difference, 0.0).pvalue)
                wilcoxon_p = float(stats.wilcoxon(difference, zero_method="pratt").pvalue)
            sign_p = (
                float(stats.binomtest(int((nonzero > 0).sum()), len(nonzero), 0.5).pvalue)
                if len(nonzero) else 1.0
            )
            baseline = pair[comparator].astype(float).to_numpy()
            row = {
                "metric": metric,
                "comparison": f"caqis_hybrid_minus_{comparator}",
                "n_pairs": len(difference),
                "mean_difference": float(difference.mean()),
                "mean_relative_difference_pct": (
                    float(np.mean(difference / np.maximum(np.abs(baseline), 1e-15)) * 100)
                ),
                "median_difference": float(np.median(difference)),
                "paired_bootstrap_ci95_low": float(np.quantile(boot, 0.025)),
                "paired_bootstrap_ci95_high": float(np.quantile(boot, 0.975)),
                "paired_t_p": t_p,
                "wilcoxon_pratt_p": wilcoxon_p,
                "sign_test_p": sign_p,
                "caqis_better": int((difference < -1e-12).sum()),
                "ties": int((np.abs(difference) <= 1e-12).sum()),
                "caqis_worse": int((difference > 1e-12).sum()),
            }
            paired_rows.append(row)
            raw_p.append(wilcoxon_p)
            metric_indices.append(len(paired_rows) - 1)
        adjusted = holm_adjust(raw_p)
        for index, value in zip(metric_indices, adjusted, strict=True):
            paired_rows[index]["wilcoxon_holm_within_metric"] = value

    return pd.DataFrame(summary_rows), pd.DataFrame(paired_rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=ROOT / "results" / "trace_driven_100seed_2025_exact_quantum_stable.csv",
    )
    parser.add_argument(
        "--summary-output",
        type=Path,
        default=ROOT / "results" / "publication_primary_summary.csv",
    )
    parser.add_argument(
        "--paired-output",
        type=Path,
        default=ROOT / "results" / "publication_primary_paired_tests.csv",
    )
    parser.add_argument("--bootstrap-reps", type=int, default=30_000)
    parser.add_argument("--seed", type=int, default=20261201)
    args = parser.parse_args()
    if args.bootstrap_reps < 1:
        parser.error("--bootstrap-reps must be positive")
    summary, paired = audit(args.input, args.bootstrap_reps, args.seed)
    args.summary_output.parent.mkdir(parents=True, exist_ok=True)
    args.paired_output.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(args.summary_output, index=False)
    paired.to_csv(args.paired_output, index=False)
    print("PRIMARY BENCHMARK SUMMARY")
    print(summary[summary.metric == "estimated_carbon_per_completed_workload_gco2"].to_string(index=False))
    print("\nPAIRED CA-QIS COMPARISONS")
    print(paired[paired.metric.isin([
        "estimated_carbon_per_completed_workload_gco2", "solver_objective"
    ])].to_string(index=False))
    print(f"\nWrote {args.summary_output} and {args.paired_output}")


if __name__ == "__main__":
    main()
