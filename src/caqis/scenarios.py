"""Deterministic synthetic workload and heterogeneous-node scenarios."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .models import CarbonSignal, EdgeNode, Workload


@dataclass(frozen=True)
class Scenario:
    workloads: list[Workload]
    nodes: list[EdgeNode]
    carbon_signal: CarbonSignal
    seed: int


def generate_scenario(
    workload_count: int = 24,
    seed: int = 42,
    carbon_volatility: float = 0.25,
    deadline_slack: float = 1.6,
) -> Scenario:
    """Create a reproducible synthetic edge-cloud epoch.

    Synthetic power and carbon inputs are for algorithm development only.
    They are not measurements from physical devices or a live electricity API.
    """
    if workload_count < 1:
        raise ValueError("workload_count must be at least one")
    if not 0 <= carbon_volatility <= 1:
        raise ValueError("carbon_volatility must be between zero and one")
    if deadline_slack <= 0:
        raise ValueError("deadline_slack must be positive")

    rng = np.random.default_rng(seed)
    nodes = [
        EdgeNode("edge-a", "zone-a", 4.0, 8.0, 7.0, 22.0),
        EdgeNode("edge-b", "zone-b", 4.0, 8.0, 8.0, 24.0),
        EdgeNode("regional", "zone-c", 8.0, 16.0, 18.0, 60.0),
        EdgeNode("cloud", "zone-d", 16.0, 32.0, 45.0, 135.0),
    ]
    base_intensity = {
        "zone-a": 520.0,
        "zone-b": 360.0,
        "zone-c": 210.0,
        "zone-d": 125.0,
    }
    intensities = {
        region: max(0.0, value * (1.0 + rng.uniform(-carbon_volatility, carbon_volatility)))
        for region, value in base_intensity.items()
    }
    carbon = CarbonSignal(
        intensities,
        source=f"synthetic-seed-{seed}",
    )

    speed = {"edge-a": 1.0, "edge-b": 1.2, "regional": 2.0, "cloud": 3.0}
    network = {"edge-a": (4.0, 12.0), "edge-b": (6.0, 18.0),
               "regional": (15.0, 35.0), "cloud": (45.0, 95.0)}
    classes = ["safety_critical", "interactive", "batch"]
    slack_by_class = {
        "safety_critical": deadline_slack * 0.8,
        "interactive": deadline_slack,
        "batch": deadline_slack * 1.8,
    }

    workloads: list[Workload] = []
    for index in range(workload_count):
        cpu = float(rng.choice([0.25, 0.5, 0.75, 1.0, 1.5]))
        memory = float(rng.choice([0.25, 0.5, 1.0, 2.0, 3.0]))
        base_runtime = float(rng.uniform(1.0, 5.0)) * (0.5 + cpu)
        runtime_by_node = {
            node.node_id: base_runtime / speed[node.node_id]
            for node in nodes
        }
        network_by_node = {
            node.node_id: float(rng.uniform(*network[node.node_id]))
            for node in nodes
        }
        fastest_completion = min(
            runtime_by_node[node.node_id] + network_by_node[node.node_id] / 1000.0
            for node in nodes
        )
        workload_class = classes[index % len(classes)]
        deadline = fastest_completion * slack_by_class[workload_class]
        workloads.append(
            Workload(
                workload_id=f"workload-{index + 1:04d}",
                cpu_cores=cpu,
                memory_gb=memory,
                deadline_s=deadline,
                runtime_s_by_node=runtime_by_node,
                network_latency_ms_by_node=network_by_node,
                workload_class=workload_class,
            )
        )

    return Scenario(workloads, nodes, carbon, seed)
