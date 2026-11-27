"""Core immutable domain models and transparent placement-cost estimates."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass(frozen=True)
class Workload:
    """A containerized workload to be placed in one scheduling epoch."""

    workload_id: str
    cpu_cores: float
    memory_gb: float
    deadline_s: float
    runtime_s_by_node: Mapping[str, float]
    network_latency_ms_by_node: Mapping[str, float] = field(default_factory=dict)
    workload_class: str = "interactive"

    def __post_init__(self) -> None:
        if not self.workload_id:
            raise ValueError("workload_id must not be empty")
        if self.cpu_cores <= 0 or self.memory_gb <= 0:
            raise ValueError("CPU and memory requests must be positive")
        if self.deadline_s <= 0:
            raise ValueError("deadline_s must be positive")
        if any(value <= 0 for value in self.runtime_s_by_node.values()):
            raise ValueError("runtime estimates must be positive")
        if any(value < 0 for value in self.network_latency_ms_by_node.values()):
            raise ValueError("network latency estimates cannot be negative")


@dataclass(frozen=True)
class EdgeNode:
    """A heterogeneous worker node with a simple power model."""

    node_id: str
    region: str
    cpu_cores: float
    memory_gb: float
    idle_power_w: float
    max_power_w: float

    def __post_init__(self) -> None:
        if not self.node_id or not self.region:
            raise ValueError("node_id and region must not be empty")
        if self.cpu_cores <= 0 or self.memory_gb <= 0:
            raise ValueError("node capacities must be positive")
        if self.idle_power_w < 0 or self.max_power_w < self.idle_power_w:
            raise ValueError("power model must satisfy 0 <= idle <= maximum")


@dataclass(frozen=True)
class CarbonSignal:
    """Timestamped regional carbon-intensity snapshot."""

    intensity_gco2_kwh_by_region: Mapping[str, float]
    source: str = "synthetic"
    timestamp_utc: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        if any(value < 0 for value in self.intensity_gco2_kwh_by_region.values()):
            raise ValueError("carbon intensity cannot be negative")


@dataclass(frozen=True)
class PlacementCandidate:
    """A single workload-to-node option that passes individual hard filters."""

    workload_id: str
    node_id: str
    estimated_energy_kwh: float
    estimated_carbon_gco2: float
    completion_latency_ms: float
    normalized_cost: float = 0.0


@dataclass
class SchedulePlan:
    """Policy output. Unassigned workloads retain an explicit reason."""

    policy_name: str
    placements: list[PlacementCandidate] = field(default_factory=list)
    unassigned: dict[str, str] = field(default_factory=dict)
    decision_time_ms: float = 0.0
    solver_energy_j: float | None = None
    solver_objective: float | None = None
    qubo_energy: float | None = None
    solver_time_ms: float | None = None
    fallback_reason: str | None = None

    @property
    def assigned_workload_ids(self) -> set[str]:
        return {placement.workload_id for placement in self.placements}

    @property
    def total_energy_kwh(self) -> float:
        return sum(item.estimated_energy_kwh for item in self.placements)

    @property
    def total_carbon_gco2(self) -> float:
        return sum(item.estimated_carbon_gco2 for item in self.placements)
