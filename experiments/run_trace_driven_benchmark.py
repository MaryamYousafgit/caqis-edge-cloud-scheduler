"""Run paired scheduling policies on Azure VM demands and 2025 grid-carbon hours.

VM CPU/memory requests come from the processed Azure Packing trace sample.
Execution-time and network-delay estimates remain explicit simulator assumptions.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from caqis.carbon_data import (
    carbon_signal_for_hour,
    common_hourly_timestamps,
    load_carbon_timeseries,
)
from caqis.engine import hybrid_schedule
from caqis.genetic import genetic_algorithm
from caqis.metrics import summarize_plan
from caqis.milp import milp_reference
from caqis.models import CarbonSignal, EdgeNode, Workload
from caqis.policies import (
    carbon_aware_greedy,
    minimum_completion_time,
    round_robin,
)


@dataclass(frozen=True)
class TraceScenario:
    workloads: list[Workload]
    nodes: list[EdgeNode]
    carbon_signal: CarbonSignal
    seed: int
    timestamp_utc: datetime


def build_trace_scenario(
    trace: pd.DataFrame,
    carbon: pd.DataFrame,
    timestamp: datetime,
    *,
    seed: int,
    workload_count: int,
    deadline_slack: float,
) -> TraceScenario:
    rng = np.random.default_rng(seed)
    sample = trace.sample(
        n=workload_count,
        replace=False,
        random_state=seed,
    ).reset_index(drop=True)

    nodes = [
        EdgeNode("edge-de", "DE", 4.0, 16.0, 8.0, 28.0),
        EdgeNode("edge-fr", "FR", 4.0, 16.0, 8.0, 28.0),
        EdgeNode("cloud-de", "DE", 16.0, 64.0, 45.0, 135.0),
        EdgeNode("cloud-fr", "FR", 16.0, 64.0, 45.0, 135.0),
    ]
    speed = {
        "edge-de": 1.0,
        "edge-fr": 1.0,
        "cloud-de": 3.0,
        "cloud-fr": 3.0,
    }
    network_ranges = {
        "edge-de": (4.0, 12.0),
        "edge-fr": (4.0, 12.0),
        "cloud-de": (45.0, 95.0),
        "cloud-fr": (45.0, 95.0),
    }

    workloads: list[Workload] = []
    for row in sample.itertuples(index=False):
        cpu = float(row.cpu_cores_reference)
        memory = float(row.memory_gb_reference)
        base_runtime = 5.0 + 4.0 * cpu + 0.2 * memory
        runtime_by_node = {node.node_id: base_runtime / speed[node.node_id] for node in nodes}
        network_by_node = {
            node.node_id: float(rng.uniform(*network_ranges[node.node_id])) for node in nodes
        }
        fastest = min(
            runtime_by_node[node.node_id] + network_by_node[node.node_id] / 1000.0 for node in nodes
        )
        workloads.append(
            Workload(
                workload_id=str(row.workload_id),
                cpu_cores=cpu,
                memory_gb=memory,
                deadline_s=fastest * deadline_slack,
                runtime_s_by_node=runtime_by_node,
                network_latency_ms_by_node=network_by_node,
                workload_class=f"azure_priority_{int(row.priority)}",
            )
        )

    signal = carbon_signal_for_hour(
        carbon,
        timestamp,
        region_to_zone={"DE": "DE", "FR": "FR"},
        source="Grid Intensity API",
    )
    return TraceScenario(workloads, nodes, signal, seed, timestamp)


def run_trace_benchmark(
    *,
    seeds: list[int],
    workload_count: int,
    deadline_slack: float,
    carbon_weight: float,
    latency_weight: float,
    energy_weight: float,
    annealing_time_budget_s: float,
    enable_pair_swaps: bool,
    enable_three_way_moves: bool,
    enable_local_search: bool,
    local_search_time_budget_s: float,
    annealing_restarts: int,
    annealing_initial_temperature: float,
    annealing_final_temperature: float,
    cpu_quantum_cores: float,
    memory_quantum_gb: float,
    trace_path: Path,
    carbon_path: Path,
) -> pd.DataFrame:
    trace = pd.read_csv(trace_path)
    required_trace = {"workload_id", "priority", "cpu_cores_reference", "memory_gb_reference"}
    missing = required_trace - set(trace.columns)
    if missing:
        raise ValueError(f"Azure trace sample missing columns: {sorted(missing)}")
    if workload_count > len(trace):
        raise ValueError("workload_count exceeds the available Azure trace sample.")

    carbon = load_carbon_timeseries(carbon_path, zones={"DE", "FR"})
    timestamps = common_hourly_timestamps(carbon, {"DE", "FR"})
    if not timestamps:
        raise ValueError("No common measured hourly carbon timestamps are available.")

    rows: list[dict] = []
    for seed in seeds:
        rng = np.random.default_rng(seed * 1009)
        timestamp = timestamps[int(rng.integers(0, len(timestamps)))]
        scenario = build_trace_scenario(
            trace,
            carbon,
            timestamp,
            seed=seed,
            workload_count=workload_count,
            deadline_slack=deadline_slack,
        )
        workloads, nodes, signal = (
            scenario.workloads,
            scenario.nodes,
            scenario.carbon_signal,
        )
        policies = [
            round_robin(workloads, nodes, signal),
            minimum_completion_time(workloads, nodes, signal),
            carbon_aware_greedy(workloads, nodes, signal),
            genetic_algorithm(
                workloads,
                nodes,
                signal,
                seed=seed,
                population_size=40,
                generations=60,
            ),
            hybrid_schedule(
                workloads,
                nodes,
                signal,
                seed=seed,
                time_budget_s=annealing_time_budget_s,
                cpu_quantum_cores=cpu_quantum_cores,
                memory_quantum_gb=memory_quantum_gb,
                carbon_weight=carbon_weight,
                latency_weight=latency_weight,
                energy_weight=energy_weight,
                enable_pair_swaps=enable_pair_swaps,
                enable_three_way_moves=enable_three_way_moves,
                enable_local_search=enable_local_search,
                local_search_time_budget_s=local_search_time_budget_s,
                annealing_restarts=annealing_restarts,
                annealing_initial_temperature=annealing_initial_temperature,
                annealing_final_temperature=annealing_final_temperature,
            ),
            milp_reference(
                workloads,
                nodes,
                signal,
                time_limit_s=5.0,
            ),
        ]
        carbon_values = signal.intensity_gco2_kwh_by_region
        for plan in policies:
            row = summarize_plan(plan, workloads, nodes)
            implementation_policy = plan.policy_name
            canonical_policy = {
                "caqis_feasible_qubo_annealing": "caqis_hybrid",
                "caqis_classical_fallback": "caqis_hybrid",
                "genetic_algorithm_classical_fallback": "genetic_algorithm",
                "milp_classical_fallback": "milp_reference",
            }.get(implementation_policy, implementation_policy)
            row["policy_implementation"] = implementation_policy
            row["execution_mode"] = "classical_fallback" if plan.fallback_reason else "optimizer"
            row["policy"] = canonical_policy
            row.update(
                {
                    "seed": seed,
                    "carbon_source": signal.source,
                    "carbon_timestamp_utc": signal.timestamp_utc.isoformat(),
                    "carbon_intensity_DE_gco2_kwh": carbon_values["DE"],
                    "carbon_intensity_FR_gco2_kwh": carbon_values["FR"],
                    "workload_source": "Azure Trace for Packing 2020, processed 10k sample",
                    "runtime_model": "simulated: (5 + 4*CPU_cores + 0.2*memory_GB) / node_speed",
                    "network_model": "simulated node-specific latency ranges",
                    "deadline_slack": deadline_slack,
                    "objective_carbon_weight": carbon_weight,
                    "objective_latency_weight": latency_weight,
                    "objective_energy_weight": energy_weight,
                    "annealing_time_budget_s": annealing_time_budget_s,
                    "pair_swaps_enabled": enable_pair_swaps,
                    "three_way_moves_enabled": enable_three_way_moves,
                    "local_search_enabled": enable_local_search,
                    "local_search_time_budget_s": local_search_time_budget_s,
                    "annealing_restarts": annealing_restarts,
                    "annealing_initial_temperature": annealing_initial_temperature,
                    "annealing_final_temperature": annealing_final_temperature,
                    "cpu_quantum_cores": cpu_quantum_cores,
                    "memory_quantum_gb": memory_quantum_gb,
                    "workloads_sampled": workload_count,
                }
            )
            rows.append(row)
        print(
            f"seed={seed} timestamp={signal.timestamp_utc.isoformat()} "
            f"DE={carbon_values['DE']:.1f} FR={carbon_values['FR']:.1f}"
        )
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--workloads", type=int, default=24)
    parser.add_argument("--deadline-slack", type=float, default=2.0)
    parser.add_argument("--carbon-weight", type=float, default=0.6)
    parser.add_argument("--latency-weight", type=float, default=0.25)
    parser.add_argument("--energy-weight", type=float, default=0.15)
    parser.add_argument("--annealing-time-budget-s", type=float, default=0.5)
    parser.add_argument("--disable-pair-swaps", action="store_true")
    parser.add_argument("--enable-three-way-moves", action="store_true")
    parser.add_argument("--disable-local-search", action="store_true")
    parser.add_argument("--local-search-time-budget-s", type=float, default=0.1)
    parser.add_argument("--annealing-restarts", type=int, default=1)
    parser.add_argument("--annealing-initial-temperature", type=float, default=0.08)
    parser.add_argument("--annealing-final-temperature", type=float, default=0.001)
    # Exact rational units for the Azure trace's scaled CPU/memory values.
    parser.add_argument("--cpu-quantum-cores", type=float, default=1 / 65)
    parser.add_argument("--memory-quantum-gb", type=float, default=1 / 1125)
    parser.add_argument(
        "--trace",
        type=Path,
        default=ROOT / "data" / "processed" / "azure_packing_day7_machine16_sample.csv",
    )
    parser.add_argument(
        "--carbon",
        type=Path,
        default=ROOT / "data" / "processed" / "grid_intensity_hourly_2025.csv",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "results" / "trace_driven_5seed_2025.csv",
    )
    args = parser.parse_args()
    frame = run_trace_benchmark(
        seeds=list(range(1, args.seeds + 1)),
        workload_count=args.workloads,
        deadline_slack=args.deadline_slack,
        carbon_weight=args.carbon_weight,
        latency_weight=args.latency_weight,
        energy_weight=args.energy_weight,
        annealing_time_budget_s=args.annealing_time_budget_s,
        enable_pair_swaps=not args.disable_pair_swaps,
        enable_three_way_moves=args.enable_three_way_moves,
        enable_local_search=not args.disable_local_search,
        local_search_time_budget_s=args.local_search_time_budget_s,
        annealing_restarts=args.annealing_restarts,
        annealing_initial_temperature=args.annealing_initial_temperature,
        annealing_final_temperature=args.annealing_final_temperature,
        cpu_quantum_cores=args.cpu_quantum_cores,
        memory_quantum_gb=args.memory_quantum_gb,
        trace_path=args.trace,
        carbon_path=args.carbon,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.output, index=False)
    columns = [
        "completion_rate",
        "estimated_operational_carbon_gco2",
        "estimated_carbon_per_completed_workload_gco2",
        "p95_completion_latency_ms",
        "decision_time_ms",
    ]
    print("\nMEAN METRICS BY POLICY")
    print(frame.groupby("policy")[columns].mean(numeric_only=True).to_string())
    print(f"\nSaved paired run records to: {args.output}")


if __name__ == "__main__":
    main()
