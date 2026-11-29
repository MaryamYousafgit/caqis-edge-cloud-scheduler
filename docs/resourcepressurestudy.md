# Resource pressure study

## Why we ran this study

The edge-capacity experiment changed the amount of hardware available at the edge, but it did not create enough competition for resources to expose a clear failure point. This study takes the opposite approach: it keeps the four-node cluster fixed and increases the CPU and memory requested by each workload.

The purpose is to find out when the current scheduling methods stop being able to place the full batch, and whether the CA-QIS implementation can keep producing a valid schedule as demand rises.

## Experimental design

We generated 30 reproducible synthetic scenarios. Each contains 24 workloads and the same four-node edge, regional, and cloud cluster used by the synthetic scenario generator. For each seed, the same workload identities, deadlines, runtime estimates, network delays, and carbon signal are reused at every demand level.

Only the CPU and memory requests are multiplied. The four settings are:

| Setting | CPU and memory request multiplier |
|---|---:|
| Normal | 1× |
| High | 2× |
| Very high | 3× |
| Extreme | 4× |

The six policies are Round Robin, Minimum Completion Time, Carbon-Aware Greedy, Genetic Algorithm, CA-QIS Hybrid, and MILP Reference. The full experiment contains 30 seeds × 4 demand levels × 6 policies = 720 policy runs.

The mean total demand relative to total cluster capacity was:

| Setting | CPU demand / capacity | Memory demand / capacity |
|---|---:|---:|
| Normal | 0.607× | 0.512× |
| High | 1.215× | 1.024× |
| Very high | 1.822× | 1.537× |
| Extreme | 2.429× | 2.049× |

A ratio above 1 means that the complete batch cannot fit on the cluster at the same time. Individual workloads remain eligible for at least one node; the pressure comes from aggregate demand.

This is a controlled synthetic stress test, not a measurement of real devices. Runtime, network delay, deadlines, node power, and carbon intensity remain model inputs. We scale resource requests without scaling execution time, so the experiment isolates placement pressure rather than modeling a new application runtime.

## Results

### Completion and fallback

| Setting | Round Robin | Minimum Completion | Greedy | Genetic Algorithm | CA-QIS | MILP |
|---|---:|---:|---:|---:|---:|---:|
| Normal | 100.0% | 99.4% | 99.4% | 100.0% | 100.0% | 100.0% |
| High | 81.5% | 76.3% | 76.3% | 76.3% | 76.3% | 76.3% |
| Very high | 58.3% | 56.3% | 56.3% | 56.3% | 56.3% | 56.3% |
| Extreme | 47.8% | 46.3% | 46.3% | 46.3% | 46.3% | 46.3% |

At normal demand, all six methods ran without invoking their classical fallback. At each overloaded setting, however, CA-QIS, the Genetic Algorithm, and the MILP reference used their classical fallback in all 30 seeds. The greedy and minimum-completion policies ran directly; Round Robin also ran directly.

This distinction matters when interpreting the results. The identical completion and carbon values for CA-QIS, Genetic Algorithm, MILP, and Greedy at the overloaded levels are not four independent optimizer solutions. They are the result of fallback behavior. These runs therefore measure the current implementations' ability to recover safely, not the comparative optimization quality of their underlying solvers under overload.

### Estimated carbon and scheduling time

Carbon is reported in micrograms (µg) of model-estimated CO2e per completed workload. The original metric is in grams. Values are estimates from the simulation, not measured emissions.

| Setting | CA-QIS | Greedy | Genetic Algorithm | MILP | Minimum Completion | Round Robin | CA-QIS decision time |
|---|---:|---:|---:|---:|---:|---:|---:|
| Normal | 263 | 326 | 264 | 263 | 326 | 474 | 580 ms |
| High | 685 | 685 | 685 | 685 | 685 | 795 | 533 ms |
| Very high | 753 | 753 | 753 | 753 | 753 | 844 | 517 ms |
| Extreme | 999 | 999 | 999 | 999 | 999 | 892 | 515 ms |

At normal demand, CA-QIS produced lower estimated carbon than Carbon-Aware Greedy. The paired Wilcoxon result remained significant after Holm adjustment (adjusted p = 6.71 × 10⁻⁸). Its carbon estimate was not significantly different from the Genetic Algorithm or MILP reference. CA-QIS took about 580 ms on average, compared with about 95 ms for the Genetic Algorithm and 4.6 ms for MILP.

At higher demand, the carbon values for these optimizers match Greedy because they all fall back to the greedy schedule. Their decision times in those settings include failed optimization work and fallback handling. They should not be read as successful optimizer runtimes.

The figures generated from the run records are [carbon](../figures/resourcepressurecarbon.png), [completion](../figures/resourcepressurecompletion.png), and [decision time](../figures/resourcepressuretime.png).

## What this tells us

The experiment exposes a limitation in the current optimization formulations.

- The CA-QIS QUBO formulation does not yet handle optional workload rejection cleanly when the full batch is infeasible. Its independent validation catches incomplete optimizer output and activates the greedy fallback.
- The Genetic Algorithm can produce an infeasible assignment under aggregate overload; validation then activates its greedy fallback.
- The MILP formulation currently requires every workload with at least one individually feasible node to be assigned. Once aggregate capacity is insufficient, the model can become infeasible and the implementation falls back to Greedy.
- The simpler greedy and minimum-completion policies can return partial schedules directly, while Round Robin completes slightly more jobs in the overloaded cases but has higher estimated carbon per completed workload in the normal case.

The central finding is not that CA-QIS wins under resource pressure. It is that the current hybrid and two comparison optimizers do not yet model deliberate job rejection as part of their optimization problem. The safety fallback prevents invalid placements, but it also means the optimizer comparison stops being meaningful once aggregate demand exceeds capacity.

## Statistical method

The analysis reports means and 95% t-based confidence intervals for each policy and demand level. CA-QIS is paired by seed against Carbon-Aware Greedy, Genetic Algorithm, and MILP. Paired t-tests and Wilcoxon signed-rank tests are reported, with Holm adjustment within each metric family.

At overloaded settings, several paired differences are exactly zero because the compared methods returned the same fallback schedule. These are reported as such; they are not evidence that the underlying optimization algorithms are equivalent.

## Reproducibility

This document describes the baseline implementation at commit 71e0dd7. The current branch contains the revised optimizer code, so rerunning the current runner does not recreate this baseline. To regenerate the original baseline in a separate worktree:

```powershell
git worktree add ..\CA-QIS-Baseline 71e0dd7
.\.venv\Scripts\python.exe ..\CA-QIS-Baseline\experiments\run_resource_pressure.py --seeds 30 --workloads 24 --output results\resource_pressure_runs.csv
```

The baseline run-level CSV, summary, paired tests, pressure ratios, and figures are retained in the main repository. The revised implementation and paired comparison are documented in [rejectionstudy.md](rejectionstudy.md).

## Limitations and next step

This experiment uses synthetic workloads and a simplified cluster model. Scaling CPU and memory requests while holding runtime and deadlines fixed isolates aggregate placement pressure, but it is not a full physical model of how larger resource reservations change execution time or power use. Carbon and energy remain modeled estimates.

This baseline limitation has since been addressed in a separate follow-up. The [explicit workload rejection study](rejectionstudy.md) adds a shared priority-aware rejection cost to QUBO, Genetic Algorithm, and MILP, repeats all 720 policy runs with the same 30 seeds, and compares the revised results with this baseline. The original run data and results in this document are retained unchanged.
