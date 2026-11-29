"""QUBO construction for discrete workload-to-node placement."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .candidates import normalize_candidate_costs
from .models import EdgeNode, PlacementCandidate, SchedulePlan, Workload
from .rejection import rejection_penalty


@dataclass
class QuboModel:
    """Symmetric Q matrix and stable full-penalty energy evaluator."""

    matrix: np.ndarray
    labels: list[str]
    candidate_by_index: dict[int, PlacementCandidate]
    rejection_by_workload: dict[str, int]
    workload_ids: list[str]
    rejection_cost_by_workload: dict[str, float] = field(default_factory=dict)
    penalty_weight: float = 1.0
    constraints: list[tuple[list[tuple[int, float]], float]] = field(default_factory=list)

    def energy(self, bits: np.ndarray) -> float:
        """Evaluate the full penalty objective without large-constant cancellation.

        The stored Q matrix omits constraint constants. Evaluating residuals
        directly restores those constants and is numerically stable for fine
        resource quantization; the minimizer is unchanged.
        """
        vector = np.asarray(bits, dtype=np.float64)
        if vector.shape != (len(self.labels),):
            raise ValueError("bit vector has the wrong shape")
        objective = sum(
            candidate.normalized_cost * vector[index]
            for index, candidate in self.candidate_by_index.items()
        )
        objective += sum(
            self.rejection_cost_by_workload[workload_id] * vector[index]
            for workload_id, index in self.rejection_by_workload.items()
        )
        penalty = 0.0
        for terms, target in self.constraints:
            residual = sum(coefficient * vector[index] for index, coefficient in terms) - target
            penalty += residual * residual
        return float(objective + self.penalty_weight * penalty)

    def decode(self, bits: np.ndarray, policy_name: str = "qubo") -> SchedulePlan:
        vector = np.asarray(bits, dtype=np.int8)
        if vector.shape != (len(self.labels),):
            raise ValueError("bit vector has the wrong shape")
        plan = SchedulePlan(policy_name=policy_name)
        assigned: set[str] = set()
        for index, candidate in self.candidate_by_index.items():
            if vector[index]:
                plan.placements.append(candidate)
                assigned.add(candidate.workload_id)
        candidate_workloads = {
            candidate.workload_id for candidate in self.candidate_by_index.values()
        }
        for workload_id in self.workload_ids:
            if workload_id not in assigned:
                reject_index = self.rejection_by_workload.get(workload_id)
                reason = (
                    "optimizer deferred workload (rejection penalty)"
                    if reject_index is not None and vector[reject_index]
                    else (
                        "optimizer selected no placement"
                        if workload_id in candidate_workloads
                        else "no individually feasible node"
                    )
                )
                plan.unassigned[workload_id] = reason
        return plan


def _add_squared_constraint(
    matrix: np.ndarray,
    terms: list[tuple[int, int]],
    target: int,
    penalty: float,
) -> None:
    """Add penalty * (sum(coef_i * x_i) - target)^2; omit its constant."""
    for index, coefficient in terms:
        matrix[index, index] += penalty * (coefficient * coefficient - 2 * target * coefficient)
    for position, (left, left_coefficient) in enumerate(terms):
        for right, right_coefficient in terms[position + 1 :]:
            interaction = penalty * left_coefficient * right_coefficient
            matrix[left, right] += interaction
            matrix[right, left] += interaction


def _units(value: float, quantum: float, *, round_up: bool) -> int:
    scaled = value / quantum
    return int(np.ceil(scaled - 1e-10) if round_up else np.floor(scaled + 1e-10))


def build_qubo(
    candidates_by_workload: dict[str, list[PlacementCandidate]],
    workloads: list[Workload],
    nodes: list[EdgeNode],
    *,
    cpu_quantum_cores: float = 0.25,
    memory_quantum_gb: float = 0.25,
    penalty_weight: float | None = None,
    carbon_weight: float = 0.6,
    latency_weight: float = 0.25,
    energy_weight: float = 0.15,
    rejection_penalty_scale: float = 1.0,
) -> QuboModel:
    """Build assignment and per-node CPU/memory capacity penalties.

    Resource demands are conservatively quantized: demands round upward and
    capacities round downward. This can reject borderline placements but
    cannot make the encoded resource limit more permissive than the input.
    """
    if cpu_quantum_cores <= 0 or memory_quantum_gb <= 0:
        raise ValueError("resource quantization must be positive")
    if rejection_penalty_scale <= 0:
        raise ValueError("rejection_penalty_scale must be positive")

    normalized = normalize_candidate_costs(
        candidates_by_workload,
        carbon_weight=carbon_weight,
        latency_weight=latency_weight,
        energy_weight=energy_weight,
    )
    candidate_by_index: dict[int, PlacementCandidate] = {}
    labels: list[str] = []
    workload_variables: dict[str, list[int]] = {}
    rejection_by_workload: dict[str, int] = {}
    rejection_cost_by_workload: dict[str, float] = {}

    for workload_id, options in normalized.items():
        workload_variables[workload_id] = []
        for candidate in options:
            index = len(labels)
            labels.append(f"place:{workload_id}:{candidate.node_id}")
            candidate_by_index[index] = candidate
            workload_variables[workload_id].append(index)
        if options:
            reject_index = len(labels)
            labels.append(f"reject:{workload_id}")
            rejection_by_workload[workload_id] = reject_index
            rejection_cost_by_workload[workload_id] = rejection_penalty(
                next(item for item in workloads if item.workload_id == workload_id),
                rejection_penalty_scale,
            )
            workload_variables[workload_id].append(reject_index)

    if not labels:
        return QuboModel(
            matrix=np.zeros((0, 0), dtype=np.float64),
            labels=[],
            candidate_by_index={},
            rejection_by_workload={},
            workload_ids=[item.workload_id for item in workloads],
            penalty_weight=1.0,
        )

    workload_map = {item.workload_id: item for item in workloads}
    node_map = {item.node_id: item for item in nodes}
    objective_total = sum(
        candidate.normalized_cost for candidate in candidate_by_index.values()
    ) + sum(rejection_cost_by_workload.values())
    penalty = penalty_weight if penalty_weight is not None else max(1.0, objective_total + 1.0)
    if penalty <= 0:
        raise ValueError("penalty_weight must be positive")

    matrix = np.zeros((len(labels), len(labels)), dtype=np.float64)
    constraints: list[tuple[list[tuple[int, float]], float]] = []
    for index, candidate in candidate_by_index.items():
        matrix[index, index] += candidate.normalized_cost
    for workload_id, index in rejection_by_workload.items():
        matrix[index, index] += rejection_cost_by_workload[workload_id]

    # Exactly one node must be selected for each workload with at least one candidate.
    for indices in workload_variables.values():
        if indices:
            terms = [(index, 1) for index in indices]
            _add_squared_constraint(matrix, terms, 1, penalty)
            constraints.append((terms, 1.0))

    # Encode each node's CPU and memory inequalities as equality constraints
    # with binary slack variables. Quantization is conservative by construction.
    for node_id, node in node_map.items():
        for resource, quantum, capacity_value, demand_attribute in (
            ("cpu", cpu_quantum_cores, node.cpu_cores, "cpu_cores"),
            ("memory", memory_quantum_gb, node.memory_gb, "memory_gb"),
        ):
            capacity_units = _units(capacity_value, quantum, round_up=False)
            terms: list[tuple[int, int]] = []
            for index, candidate in candidate_by_index.items():
                if candidate.node_id != node_id:
                    continue
                demand = getattr(workload_map[candidate.workload_id], demand_attribute)
                demand_units = _units(demand, quantum, round_up=True)
                terms.append((index, demand_units))

            remaining_bits = (
                max(0, int(np.ceil(np.log2(capacity_units + 1)))) if capacity_units else 0
            )
            for bit in range(remaining_bits):
                slack_weight = 2**bit
                slack_index = len(labels)
                labels.append(f"slack:{node_id}:{resource}:{bit}")
                matrix = np.pad(matrix, ((0, 1), (0, 1)))
                terms.append((slack_index, slack_weight))

            if terms:
                _add_squared_constraint(matrix, terms, capacity_units, penalty)
                constraints.append((terms, float(capacity_units)))

    return QuboModel(
        matrix=matrix,
        labels=labels,
        candidate_by_index=candidate_by_index,
        rejection_by_workload=rejection_by_workload,
        workload_ids=[item.workload_id for item in workloads],
        rejection_cost_by_workload=rejection_cost_by_workload,
        penalty_weight=penalty,
        constraints=constraints,
    )
