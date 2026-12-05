# Paired factor sensitivity experiment

## Purpose

This experiment separates the effects of shared-link capacity and edge-region
carbon intensity. It is a one-factor-at-a-time sensitivity analysis built on
the existing synthetic eight-task, three-workflow scenario and the existing
feasibility-preserving refinement routine.

## Experimental design

- Network axis: 16, 32, 64, and 100 Mbps; edge intensity fixed at
  160 gCO2/kWh.
- Carbon axis: 90, 160, 240, and 320 gCO2/kWh; shared-link capacity fixed at
  32 Mbps.
- Cloud-region intensity remains 420 gCO2/kWh.
- Each condition uses the same sequence of deterministic workload seeds.
  Consequently, comparisons across values on one axis are paired by workload.
- Each instance records feasibility, deadline misses, modeled carbon,
  makespan, accepted moves, and refinement runtime.

The common point (32 Mbps, 160 gCO2/kWh) appears once in each axis. These are
separate slices of the design and should not be pooled as independent samples.

## Reproduction

From the project root:

```powershell
python experiments\run_factor_sensitivity.py --seeds 10
python experiments\analyze_factor_sensitivity.py
pytest -q
ruff check src tests experiments
```

Outputs:
- `results/factor_sensitivity.csv`: instance-level results.
- `results/factor_sensitivity_summary.csv`: means and sample standard
  deviations by condition.
- `figures/network_capacity_sensitivity_*.png`: network-axis figures.
- `figures/carbon_intensity_sensitivity_*.png`: carbon-axis figures.

## Interpretation limits

All workloads, carbon intensities, and resource/network behavior are synthetic.
The shared link is modeled as an exclusive transfer reservation, not a
bandwidth-sharing network simulator. The refinement is a deterministic
classical coordinate-descent procedure and is not evidence of quantum
advantage. The experiment isolates these two input factors within this model;
it does not establish real-world scheduler performance or broad generality.

## Completed run (10 paired seeds)

The full run completed 80 instances: four network-capacity values and four
edge-intensity values, with ten deterministic workload seeds per value.
All 80 refined schedules passed the independent feasibility validator, and
there were zero deadline misses.

| Varied factor | Value | Mean carbon reduction | Sample SD | Mean makespan |
|---|---:|---:|---:|---:|
| Edge intensity | 90 gCO2/kWh | 27.87% | 5.69 | 17.60 s |
| Edge intensity | 160 gCO2/kWh | 16.13% | 5.14 | 17.60 s |
| Edge intensity | 240 gCO2/kWh | 6.80% | 2.77 | 16.50 s |
| Edge intensity | 320 gCO2/kWh | 1.01% | 0.76 | 16.10 s |
| Link capacity | 16 Mbps | 16.43% | 5.89 | 19.10 s |
| Link capacity | 32 Mbps | 16.13% | 5.14 | 17.60 s |
| Link capacity | 64 Mbps | 16.13% | 5.14 | 17.60 s |
| Link capacity | 100 Mbps | 16.13% | 5.14 | 17.60 s |

### Interpretation

Within this synthetic setup, the mean modeled carbon reduction decreases
monotonically as edge carbon intensity rises from 90 to 320 gCO2/kWh. This is
consistent with the shrinking carbon-intensity advantage of the edge region
relative to the fixed cloud value of 420 gCO2/kWh. It is a model-specific
observation, not a universal law.

The network sweep shows a small difference between 16 and 32 Mbps, then no
change in mean carbon reduction or makespan between 32, 64, and 100 Mbps for
these workloads. The 16 Mbps condition has a longer mean makespan (19.10 s
versus 17.60 s). This suggests a plateau in this workload/model range; it
does not show that network capacity is generally unimportant.

The carbon-reduction metric compares the greedy feasible seed against the
refined schedule. It is not a comparison against an optimal solver or a
state-of-the-art scheduler. The ten seeds share the same DAG structure and
resource model, so they provide paired workload variation but not broad
topology diversity. Treat these results as a controlled synthetic sensitivity
study and motivate future experiments with more DAG shapes, larger workloads,
bandwidth-sharing network models, and real carbon traces.
