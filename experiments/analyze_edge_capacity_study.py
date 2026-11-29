"""Summarize edge-capacity sensitivity runs with confidence intervals and paired tests."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
LEVELS = ["very_low", "low", "baseline", "high"]
POLICIES = ["round_robin", "minimum_completion_time", "carbon_aware_greedy", "genetic_algorithm", "caqis_hybrid", "milp_reference"]
METRICS = ["completion_rate", "estimated_carbon_per_completed_workload_gco2", "p95_completion_latency_ms", "decision_time_ms"]


def ci95(values):
    x = pd.Series(values).dropna().astype(float).to_numpy()
    mean = float(np.mean(x))
    if len(x) < 2 or np.isclose(np.std(x, ddof=1), 0):
        return mean, mean, mean
    margin = float(stats.t.ppf(0.975, len(x) - 1) * stats.sem(x))
    return mean, mean - margin, mean + margin


def holm_adjust(p_values):
    p = np.asarray(p_values, dtype=float)
    valid = np.flatnonzero(np.isfinite(p))
    out = np.full(p.shape, np.nan)
    if not len(valid):
        return out
    ordered = valid[np.argsort(p[valid])]
    running = 0.0
    for rank, idx in enumerate(ordered):
        running = max(running, (len(ordered) - rank) * p[idx])
        out[idx] = min(1.0, running)
    return out


def main():
    path = ROOT / "results" / "edge_capacity_sensitivity.csv"
    if not path.exists():
        raise SystemExit(f"Missing experiment results: {path}")
    data = pd.read_csv(path)
    extra = ROOT / "results" / "edge_capacity_very_low.csv"
    if extra.exists():
        data = pd.concat([data, pd.read_csv(extra)], ignore_index=True)
    data["policy"] = data["policy"].replace({"caqis_feasible_qubo_annealing": "caqis_hybrid", "caqis_classical_fallback": "caqis_hybrid", "genetic_algorithm_classical_fallback": "genetic_algorithm", "milp_classical_fallback": "milp_reference"})
    summary = []
    for (level, policy), group in data.groupby(["edge_capacity_level", "policy"]):
        row = {"edge_capacity_level": level, "policy": policy, "n_runs": len(group)}
        for metric in METRICS:
            mean, lo, hi = ci95(group[metric])
            row.update({f"{metric}_mean": mean, f"{metric}_ci95_low": lo, f"{metric}_ci95_high": hi, f"{metric}_std": group[metric].std(ddof=1)})
        summary.append(row)
    summary_df = pd.DataFrame(summary)
    summary_df["edge_capacity_level"] = pd.Categorical(summary_df.edge_capacity_level, LEVELS, ordered=True)
    summary_df = summary_df.sort_values(["edge_capacity_level", "policy"])
    summary_df.to_csv(ROOT / "results" / "edge_capacity_summary.csv", index=False)

    comparisons = []
    for level in LEVELS:
        sub = data[data.edge_capacity_level == level]
        ca = sub[sub.policy == "caqis_hybrid"].set_index("seed")
        for comparator in ["carbon_aware_greedy", "genetic_algorithm", "milp_reference"]:
            other = sub[sub.policy == comparator].set_index("seed")
            for metric in METRICS:
                paired = pd.concat([ca[metric].rename("ca"), other[metric].rename("other")], axis=1).dropna()
                diff = paired.ca.astype(float) - paired.other.astype(float)
                if len(diff) >= 2 and not np.allclose(diff.to_numpy(), 0):
                    tp = float(stats.ttest_rel(paired.ca, paired.other).pvalue)
                    try:
                        wp = float(stats.wilcoxon(diff).pvalue)
                    except ValueError:
                        wp = np.nan
                else:
                    tp, wp = np.nan, (1.0 if len(diff) and np.allclose(diff, 0) else np.nan)
                mean, low, high = ci95(diff)
                comparisons.append({
                    "capacity_level": level, "comparator": comparator, "metric": metric, "n_pairs": len(diff),
                    "mean_difference_caqis_minus_comparator": mean, "ci95_low": low, "ci95_high": high,
                    "paired_t_p": tp, "wilcoxon_p": wp,
                })
    tests = pd.DataFrame(comparisons)
    for col in ["paired_t_p", "wilcoxon_p"]:
        tests[f"{col}_holm_by_metric"] = np.nan
        for metric, idx in tests.groupby("metric").groups.items():
            tests.loc[idx, f"{col}_holm_by_metric"] = holm_adjust(tests.loc[idx, col].to_numpy())
    tests.to_csv(ROOT / "results" / "edge_capacity_paired_tests.csv", index=False)

    for metric, title, ylabel, filename in [
        ("estimated_carbon_per_completed_workload_gco2_mean", "Estimated carbon per completed workload under edge capacity changes", "Estimated gCO2e / completed workload", "edge_capacity_carbon.png"),
        ("completion_rate_mean", "Completion rate under edge capacity changes", "Completion rate", "edge_capacity_completion.png"),
        ("decision_time_ms_mean", "Scheduling decision time under edge capacity changes", "Decision time (ms)", "edge_capacity_decision_time.png"),
    ]:
        fig, ax = plt.subplots(figsize=(9, 5.5))
        for policy in POLICIES:
            s = summary_df[summary_df.policy == policy].sort_values("edge_capacity_level")
            if s.empty:
                continue
            mean = s[f"{metric}"].to_numpy()
            lo = s[f"{metric.replace('_mean', '_ci95_low')}"].to_numpy()
            hi = s[f"{metric.replace('_mean', '_ci95_high')}"].to_numpy()
            ax.errorbar(range(len(s)), mean, yerr=[mean-lo, hi-mean], marker="o", capsize=3, label=policy)
        ax.set_xticks(range(4), ["Very low (0.25×)", "Low (0.5×)", "Baseline (1.0×)", "High (1.5×)"])
        ax.set_title(title)
        ax.set_ylabel(ylabel)
        ax.grid(True, alpha=0.25)
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(ROOT / "figures" / filename, dpi=180)
        plt.close(fig)
    print("Wrote edge-capacity summaries, paired tests and figures.")
    print(summary_df[["edge_capacity_level", "policy", "completion_rate_mean", "estimated_carbon_per_completed_workload_gco2_mean", "decision_time_ms_mean"]].to_string(index=False))
    print(f"Paired comparisons: {len(tests)}")


if __name__ == "__main__":
    main()
