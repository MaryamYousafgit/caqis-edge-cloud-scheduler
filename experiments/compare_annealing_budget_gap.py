import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "experiments")]
from run_trace_driven_benchmark import build_trace_scenario

from caqis.candidates import build_candidates, normalize_candidate_costs
from caqis.carbon_data import common_hourly_timestamps, load_carbon_timeseries
from caqis.engine import hybrid_schedule
from caqis.milp import milp_reference

tr = pd.read_csv(ROOT / "data/processed/azure_packing_day7_machine16_sample.csv")
c = load_carbon_timeseries(
    ROOT / "data/processed/grid_intensity_hourly_2025.csv", zones={"DE", "FR"}
)
ts = common_hourly_timestamps(c, {"DE", "FR"})
records = []
for seed in range(1, 11):
    rng = np.random.default_rng(seed * 1009)
    stamp = ts[int(rng.integers(0, len(ts)))]
    s = build_trace_scenario(tr, c, stamp, seed=seed, workload_count=24, deadline_slack=2)
    nc = normalize_candidate_costs(build_candidates(s.workloads, s.nodes, s.carbon_signal))
    milp = milp_reference(s.workloads, s.nodes, s.carbon_signal, time_limit_s=5)
    ref = sum(
        next(x.normalized_cost for x in nc[p.workload_id] if x.node_id == p.node_id)
        for p in milp.placements
    )
    for sec in [0.5, 1.0]:
        p = hybrid_schedule(
            s.workloads,
            s.nodes,
            s.carbon_signal,
            seed=seed,
            time_budget_s=sec,
            cpu_quantum_cores=1 / 65,
            memory_quantum_gb=1 / 1125,
        )
        obj = sum(
            next(x.normalized_cost for x in nc[p.workload_id] if x.node_id == p.node_id)
            for p in p.placements
        )
        rec = {
            "seed": seed,
            "time_budget": sec,
            "caqis_obj": obj,
            "milp_obj": ref,
            "gap": obj - ref,
            "gap_pct": 100 * (obj - ref) / ref if ref else 0,
            "fallback": bool(p.fallback_reason),
            "runtime_ms": p.decision_time_ms,
        }
        records.append(rec)
        print(
            f"{seed=} {sec=} CAQIS {obj:.6f} MILP {ref:.6f} GAP {obj - ref:.6f} pct={rec['gap_pct']:.3f}% fallback={rec['fallback']} runtime={rec['runtime_ms']:.1f}"
        )
df = pd.DataFrame(records)
df.to_csv(ROOT / "results" / "annealing_budget_gap_10seed.csv", index=False)
print(
    "\nMEANS\n",
    df.groupby("time_budget")[["gap", "gap_pct", "runtime_ms", "fallback"]].mean().to_string(),
)
