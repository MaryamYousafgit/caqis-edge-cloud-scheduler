"""Run a paired deadline-slack sensitivity study on the Azure/2025 carbon trace.

All policies receive identical per-seed workloads and carbon timestamps within
each deadline condition. The same seed IDs are reused across conditions.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "experiments"))

from run_trace_driven_benchmark import run_trace_benchmark


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=30)
    parser.add_argument("--workloads", type=int, default=24)
    parser.add_argument(
        "--deadline-slacks",
        type=float,
        nargs="+",
        default=[1.25, 2.0, 4.0],
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "results" / "trace_driven_deadline_sensitivity_30seed_2025.csv",
    )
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
    args = parser.parse_args()

    if args.seeds < 1 or args.workloads < 1:
        parser.error("--seeds and --workloads must be positive")
    if not args.deadline_slacks or any(value <= 0 for value in args.deadline_slacks):
        parser.error("all deadline slack values must be positive")
    if len(set(args.deadline_slacks)) != len(args.deadline_slacks):
        parser.error("deadline slack values must be unique")

    seed_ids = list(range(1, args.seeds + 1))
    frames = []
    for slack in args.deadline_slacks:
        print(f"\n=== Deadline slack {slack:g}x; {args.seeds} paired seeds ===", flush=True)
        frame = run_trace_benchmark(
            seeds=seed_ids,
            workload_count=args.workloads,
            deadline_slack=slack,
            carbon_weight=0.60,
            latency_weight=0.25,
            energy_weight=0.15,
            annealing_time_budget_s=0.5,
            enable_pair_swaps=True,
            enable_three_way_moves=False,
            enable_local_search=True,
            local_search_time_budget_s=0.1,
            annealing_restarts=1,
            annealing_initial_temperature=0.08,
            annealing_final_temperature=0.001,
            cpu_quantum_cores=1 / 65,
            memory_quantum_gb=1 / 1125,
            trace_path=args.trace,
            carbon_path=args.carbon,
        )
        frames.append(frame)

    combined = pd.concat(frames, ignore_index=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    combined.to_csv(args.output, index=False)

    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    ).stdout.strip() or None
    metadata = {
        "experiment": "trace-driven deadline-slack sensitivity",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "git_commit": commit,
        "seeds": seed_ids,
        "workloads_per_seed": args.workloads,
        "deadline_slack_multipliers": args.deadline_slacks,
        "policies": [
            "round_robin",
            "minimum_completion_time",
            "carbon_aware_greedy",
            "genetic_algorithm",
            "caqis_hybrid",
            "milp_reference",
        ],
        "fixed_configuration": {
            "carbon_latency_energy_weights": [0.60, 0.25, 0.15],
            "annealing_time_budget_s": 0.5,
            "annealing_restarts": 1,
            "initial_temperature": 0.08,
            "final_temperature": 0.001,
            "pair_swaps": True,
            "three_way_moves": False,
            "local_search": True,
            "local_search_time_budget_s": 0.1,
            "cpu_quantum_cores": 1 / 65,
            "memory_quantum_gb": 1 / 1125,
            "milp_time_limit_s": 5.0,
            "genetic_population_size": 40,
            "genetic_generations": 60,
        },
        "inputs": {
            "azure_trace": str(args.trace),
            "azure_trace_sha256": sha256(args.trace),
            "carbon_series": str(args.carbon),
            "carbon_series_sha256": sha256(args.carbon),
        },
        "output_csv": str(args.output),
        "output_rows": len(combined),
        "interpretation": (
            "Azure CPU/memory demands are trace-derived; runtime, network, "
            "node power and deadline slack are simulator assumptions. "
            "Energy and operational carbon are model-derived estimates."
        ),
    }
    metadata_path = args.output.with_suffix(".json")
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    metrics = [
        "completion_rate",
        "estimated_carbon_per_completed_workload_gco2",
        "p95_completion_latency_ms",
        "decision_time_ms",
    ]
    summary = (
        combined.groupby(["deadline_slack", "policy"])[metrics]
        .mean(numeric_only=True)
        .round(8)
    )
    print("\nMEAN METRICS BY DEADLINE SLACK AND POLICY")
    print(summary.to_string())
    print(f"\nSaved run-level records: {args.output}")
    print(f"Saved experiment metadata: {metadata_path}")


if __name__ == "__main__":
    main()
