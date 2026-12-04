# Optional assignment-repair ablation

Date: 4 December 2026
Status: completed paired simulation; exploratory result, not a performance claim.

## Question

Does enabling the optional post-decoding assignment-repair operator improve CA-QIS outcomes compared with the same scheduler configuration without repair?

## Protocol

- 100 paired seeds, numbered 1–100.
- Each pair uses the same sampled Azure-derived 24-workload scenario and the same selected DE/FR carbon timestamp.
- Four simulated nodes: two edge and two cloud nodes.
- Same CA-QIS seed and optimizer settings for both methods.
- Annealing budget: 0.5 seconds.
- Local-search budget: 0.02 seconds.
- Trace-specific resource quanta: CPU 1/65 core and memory 1/1125 GB.
- Compared methods: default CA-QIS (repair disabled) and repair-enabled CA-QIS.
- The experiment uses modeled runtime, network delay, energy and carbon. It is not a physical deployment measurement.
- Paired mean-difference confidence intervals use 30,000 bootstrap resamples. Paired Wilcoxon signed-rank tests use the Pratt zero method. Ties are differences within 10^-12.

The first pre-fix run exposed a bookkeeping defect in the repair routine: a failed trial relocation could remove a workload's deferral record. That run is not used for any reported result. The defect was fixed, a regression test was added, and the complete 100-seed experiment was rerun. The fixed run had zero fallback events in both methods.

## Results

| Metric | CA-QIS base mean | Repair-enabled mean | Paired difference (repair − base) | 95% paired bootstrap CI | Wilcoxon p |
|---|---:|---:|---:|---:|---:|
| Completion rate | 99.625% | 99.667% | +0.0417 percentage points | −0.0833 to +0.2083 pp | 0.5637 |
| Modeled carbon per completed workload (gCO₂e) | 0.000160745 | 0.000163880 | +0.000003135 | −0.000003580 to +0.000012372 | 0.9815 |
| Combined normalized objective | 2.408361 | 2.403792 | −0.004569 | −0.014268 to +0.002635 | 0.5341 |
| Decision time (ms) | 559.65 | 562.19 | +2.54 | −1.25 to +6.37 | 0.3007 |
| Unassigned workloads per batch | 0.09 | 0.08 | −0.01 | −0.05 to +0.02 | 0.5637 |

For modeled carbon per completed workload, repair was better in 9 seeds, tied in 83, and worse in 8. For the combined normalized objective, repair was better in 9, tied in 83, and worse in 8. Completion improved in 1 seed, tied in 97, and worsened in 2. Neither method used the classical fallback in this corrected run.

## Interpretation

The repair operator did not produce a statistically reliable improvement in completion, modeled carbon, or the combined normalized objective in this 100-seed experiment. The mean modeled carbon per completed workload was approximately 5.73% higher with repair, although the paired confidence interval includes zero and the tie-heavy Wilcoxon test is not significant. The mean combined objective was slightly lower with repair, but its confidence interval also includes zero.

The operator therefore remains an optional experimental mechanism, not a demonstrated contribution or an established improvement. It stays disabled by default. Do not use this result to claim that repair improves CA-QIS.

## Reproducibility

Run from the repository root in PowerShell:

```powershell
.\.venv\Scripts\python.exe experiments\run_repair_ablation.py --seeds 100 --workloads 24 --annealing-time-budget-s 0.5 --local-search-time-budget-s 0.02 --output results\repair_ablation_100seed_fixed.csv
```

The run-level file is available locally at results/repair_ablation_100seed_fixed.csv. It is excluded from Git by the results-directory ignore rule; the derived carbon values remain subject to third-party data terms that have not yet been clarified. The runner and regression test are maintained in the repository. The raw workload and carbon inputs remain subject to their original third-party access and reuse terms.

## Limitations

This is one simulated four-node topology, one workload-count setting, one set of objective weights and one optimizer-budget configuration. It does not establish general performance under other workloads or deployment conditions. More extensive ablation would be needed before retaining repair as a central research contribution.
