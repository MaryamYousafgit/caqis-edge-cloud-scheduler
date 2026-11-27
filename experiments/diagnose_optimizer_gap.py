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

trace = pd.read_csv(ROOT / "data/processed/azure_packing_day7_machine16_sample.csv")
carbon = load_carbon_timeseries(
    ROOT / "data/processed/grid_intensity_hourly_2025.csv", zones={"DE", "FR"}
)
ts = common_hourly_timestamps(carbon, {"DE", "FR"})
rows = []
for seed in range(1, 11):
    rng = np.random.default_rng(seed * 1009)
    stamp = ts[int(rng.integers(0, len(ts)))]
    sc = build_trace_scenario(
        trace, carbon, stamp, seed=seed, workload_count=24, deadline_slack=2.0
    )
    opts = build_candidates(sc.workloads, sc.nodes, sc.carbon_signal)
    norm = normalize_candidate_costs(opts)
    ca = hybrid_schedule(
        sc.workloads,
        sc.nodes,
        sc.carbon_signal,
        seed=seed,
        time_budget_s=0.5,
        cpu_quantum_cores=1 / 65,
        memory_quantum_gb=1 / 1125,
    )
    mi = milp_reference(sc.workloads, sc.nodes, sc.carbon_signal, time_limit_s=5)

    def cost(plan, candidates_norm=norm):
        return sum(
            next(
                i for i in candidates_norm[p.workload_id] if i.node_id == p.node_id
            ).normalized_cost
            for p in plan.placements
        )

    caobj, miobj = cost(ca), cost(mi)
    amap = {p.workload_id: p.node_id for p in ca.placements}
    mmap = {p.workload_id: p.node_id for p in mi.placements}
    diffs = [w for w in amap if amap[w] != mmap.get(w)]
    row = {
        "seed": seed,
        "timestamp": str(stamp),
        "caqis_obj": caobj,
        "milp_obj": miobj,
        "gap": caobj - miobj,
        "gap_pct": (caobj - miobj) / miobj * 100 if miobj else 0,
        "diff_assignments": len(diffs),
        "fallback": bool(ca.fallback_reason),
        "caqis_time_ms": ca.decision_time_ms,
        "milp_time_ms": mi.decision_time_ms,
    }
    rows.append(row)
    print(
        f"SEED {seed} CAQIS={caobj:.6f} MILP={miobj:.6f} GAP={caobj - miobj:.6f} ({row['gap_pct']:.2f}%) assignment_diff={len(diffs)} fallback={row['fallback']}"
    )
    if seed == 1:
        print("SEED1 DIFFS:")
        for w in diffs:
            c1 = next(x for x in norm[w] if x.node_id == amap[w])
            c2 = next(x for x in norm[w] if x.node_id == mmap[w])
            print(
                f" {w}: {amap[w]} cost={c1.normalized_cost:.4f} vs {mmap[w]} cost={c2.normalized_cost:.4f}; carbon={c1.estimated_carbon_gco2:.5g} vs {c2.estimated_carbon_gco2:.5g}; latency={c1.completion_latency_ms:.1f} vs {c2.completion_latency_ms:.1f}"
            )
df = pd.DataFrame(rows)
df.to_csv(ROOT / "results" / "gap_diagnostic_10seed.csv", index=False)
print("\nAGGREGATE\n", df.describe().to_string())
