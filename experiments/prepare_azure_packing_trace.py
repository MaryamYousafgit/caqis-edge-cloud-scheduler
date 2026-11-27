"""Prepare a reproducible sample from Microsoft's Azure VM Packing Trace."""

from __future__ import annotations

import argparse
import csv
import random
import sqlite3
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATABASE = (
    ROOT / "data" / "raw" / "azure_packing_2020" / "packing_trace_zone_a_v1.sqlite"
)
DEFAULT_OUTPUT = (
    ROOT / "data" / "processed" / "azure_packing_day7_machine16_sample.csv"
)


def prepare_sample(
    database: Path,
    output: Path,
    *,
    snapshot_day: float = 7.0,
    machine_id: int = 16,
    sample_size: int = 10_000,
    seed: int = 42,
    reference_cpu_cores: float = 16.0,
    reference_memory_gb: float = 64.0,
) -> dict[str, float | int]:
    """Reservoir-sample active, completed high-priority VMs at one snapshot.

    Azure reports CPU and memory requests as fractions of a machine. The
    reference core/GiB values are explicit scale factors for the simulator,
    not claims about the anonymized physical machine's specifications.
    """
    if sample_size <= 0:
        raise ValueError("sample_size must be positive")
    if reference_cpu_cores <= 0 or reference_memory_gb <= 0:
        raise ValueError("reference resource scales must be positive")
    if not database.exists():
        raise FileNotFoundError(f"Trace database not found: {database}")

    rng = random.Random(seed)
    connection = sqlite3.connect(f"file:{database}?mode=ro", uri=True)
    try:
        type_rows = connection.execute(
            "SELECT vmTypeId, core, memory FROM vmType WHERE machineId = ?",
            (machine_id,),
        ).fetchall()
        type_resources = {
            int(vm_type_id): (float(cpu_fraction), float(memory_fraction))
            for vm_type_id, cpu_fraction, memory_fraction in type_rows
        }
        if not type_resources:
            raise ValueError(f"No VM types found for machineId={machine_id}")

        cursor = connection.execute(
            """
            SELECT vmId, vmTypeId, priority, starttime, endtime
            FROM vm
            WHERE priority = 0
              AND starttime <= ?
              AND endtime > ?
              AND endtime IS NOT NULL
            """,
            (snapshot_day, snapshot_day),
        )

        reservoir: list[tuple] = []
        eligible_count = 0
        while True:
            batch = cursor.fetchmany(50_000)
            if not batch:
                break
            for vm_id, vm_type_id, priority, start_day, end_day in batch:
                resources = type_resources.get(int(vm_type_id))
                if resources is None:
                    continue
                cpu_fraction, memory_fraction = resources
                eligible_count += 1
                remaining_lifetime_s = (float(end_day) - snapshot_day) * 86_400.0
                row = (
                    int(vm_id),
                    int(vm_type_id),
                    int(priority),
                    float(start_day),
                    float(end_day),
                    cpu_fraction,
                    memory_fraction,
                    remaining_lifetime_s,
                )
                if len(reservoir) < sample_size:
                    reservoir.append(row)
                else:
                    replacement = rng.randrange(eligible_count)
                    if replacement < sample_size:
                        reservoir[replacement] = row

        if not reservoir:
            raise ValueError("No eligible VM requests matched the selected snapshot.")

        reservoir.sort(key=lambda row: row[0])
        output.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = [
            "workload_id",
            "vm_id",
            "vm_type_id",
            "machine_id",
            "priority",
            "snapshot_day",
            "start_day",
            "end_day",
            "remaining_lifetime_s",
            "cpu_fraction_of_machine",
            "memory_fraction_of_machine",
            "cpu_cores_reference",
            "memory_gb_reference",
            "reference_cpu_cores",
            "reference_memory_gb",
        ]
        with output.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            for row in reservoir:
                (
                    vm_id,
                    vm_type_id,
                    priority,
                    start_day,
                    end_day,
                    cpu_fraction,
                    memory_fraction,
                    remaining_lifetime_s,
                ) = row
                writer.writerow(
                    {
                        "workload_id": f"azure-vm-{vm_id}",
                        "vm_id": vm_id,
                        "vm_type_id": vm_type_id,
                        "machine_id": machine_id,
                        "priority": priority,
                        "snapshot_day": snapshot_day,
                        "start_day": start_day,
                        "end_day": end_day,
                        "remaining_lifetime_s": remaining_lifetime_s,
                        "cpu_fraction_of_machine": cpu_fraction,
                        "memory_fraction_of_machine": memory_fraction,
                        "cpu_cores_reference": cpu_fraction * reference_cpu_cores,
                        "memory_gb_reference": memory_fraction * reference_memory_gb,
                        "reference_cpu_cores": reference_cpu_cores,
                        "reference_memory_gb": reference_memory_gb,
                    }
                )
    finally:
        connection.close()

    cpu_values = np.array([row[5] * reference_cpu_cores for row in reservoir])
    memory_values = np.array([row[6] * reference_memory_gb for row in reservoir])
    lifetime_values = np.array([row[7] for row in reservoir])
    return {
        "eligible_population": eligible_count,
        "sample_size": len(reservoir),
        "machine_id": machine_id,
        "snapshot_day": snapshot_day,
        "mean_cpu_cores_reference": float(cpu_values.mean()),
        "mean_memory_gb_reference": float(memory_values.mean()),
        "median_remaining_lifetime_hours": float(np.median(lifetime_values) / 3600),
        "output_bytes": output.stat().st_size,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--snapshot-day", type=float, default=7.0)
    parser.add_argument("--machine-id", type=int, default=16)
    parser.add_argument("--sample-size", type=int, default=10_000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--reference-cpu-cores", type=float, default=16.0)
    parser.add_argument("--reference-memory-gb", type=float, default=64.0)
    args = parser.parse_args()

    summary = prepare_sample(
        args.database,
        args.output,
        snapshot_day=args.snapshot_day,
        machine_id=args.machine_id,
        sample_size=args.sample_size,
        seed=args.seed,
        reference_cpu_cores=args.reference_cpu_cores,
        reference_memory_gb=args.reference_memory_gb,
    )
    print("Prepared Azure VM packing trace sample:")
    for key, value in summary.items():
        print(f"  {key}: {value}")
    print(f"  output: {args.output}")


if __name__ == "__main__":
    main()
