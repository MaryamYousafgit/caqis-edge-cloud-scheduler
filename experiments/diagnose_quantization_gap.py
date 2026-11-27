import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "experiments")]
from run_trace_driven_benchmark import build_trace_scenario

from caqis.carbon_data import common_hourly_timestamps, load_carbon_timeseries
from caqis.milp import milp_reference


def main():
    trace = pd.read_csv(ROOT / "data/processed/azure_packing_day7_machine16_sample.csv")
    carbon = load_carbon_timeseries(
        ROOT / "data/processed/grid_intensity_hourly_2025.csv", zones={"DE", "FR"}
    )
    timestamps = common_hourly_timestamps(carbon, {"DE", "FR"})
    settings = [("current", 0.01, 0.01), ("rational_candidate", 1 / 65, 1 / 1125)]
    counts = {name: 0 for name, _, _ in settings}
    affected = {name: set() for name, _, _ in settings}
    for seed in range(1, 101):
        rng = np.random.default_rng(seed * 1009)
        timestamp = timestamps[int(rng.integers(0, len(timestamps)))]
        s = build_trace_scenario(
            trace, carbon, timestamp, seed=seed, workload_count=24, deadline_slack=2.0
        )
        plan = milp_reference(s.workloads, s.nodes, s.carbon_signal, time_limit_s=5.0)
        wm = {w.workload_id: w for w in s.workloads}
        for name, cpu_q, mem_q in settings:
            for node in s.nodes:
                assigned = [p for p in plan.placements if p.node_id == node.node_id]
                for capacity, attr, q in (
                    (node.cpu_cores, "cpu_cores", cpu_q),
                    (node.memory_gb, "memory_gb", mem_q),
                ):
                    used = sum(
                        int(np.ceil(getattr(wm[p.workload_id], attr) / q - 1e-8)) for p in assigned
                    )
                    cap_units = int(np.floor(capacity / q + 1e-8))
                    if used > cap_units:
                        counts[name] += 1
                        affected[name].add(seed)
        if seed % 20 == 0:
            print(f"completed {seed}/100")
    print("SETTING, VIOLATIONS, AFFECTED_SEEDS")
    for name, _, _ in settings:
        print(name, counts[name], len(affected[name]))


if __name__ == "__main__":
    main()
