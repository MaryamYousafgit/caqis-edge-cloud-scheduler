"""Time-expanded QUBO prototype for cross-workflow scheduling.

This deliberately remains separate from the original single-epoch QUBO.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import ceil, floor

import numpy as np

from .models import CarbonSignal, EdgeNode
from .workflow import NetworkLink, WorkflowTask


@dataclass(frozen=True)
class TimeOption:
    task_id: str
    node_id: str
    start_slot: int
    transfer_start_slot: int
    transfer_end_slot: int
    compute_start_slot: int
    finish_slot: int
    carbon_gco2: float
    cpu_cores: float
    memory_gb: float
    network_path: tuple[str, ...]


@dataclass
class TimeExpandedQubo:
    """Binary options with exactly-one, precedence, link and resource penalties."""

    options: list[TimeOption]
    labels: list[str]
    penalty_weight: float
    slot_seconds: float
    horizon_slots: int
    task_ids: list[str]
    constraints: list[tuple[list[tuple[int, float]], float]]
    conflicts: list[tuple[int, int]]

    def energy(self, bits: np.ndarray) -> float:
        vector = np.asarray(bits, dtype=np.float64)
        if vector.shape != (len(self.labels),):
            raise ValueError("bit vector has the wrong shape")
        if not np.isin(vector, (0.0, 1.0)).all():
            raise ValueError("bit vector must contain only binary values")
        objective = sum(option.carbon_gco2 * vector[i] for i, option in enumerate(self.options))
        penalty = sum(
            (sum(coef * vector[i] for i, coef in terms) - target) ** 2
            for terms, target in self.constraints
        )
        penalty += sum(vector[i] * vector[j] for i, j in self.conflicts)
        return float(objective + self.penalty_weight * penalty)

    def matrix_and_offset(self) -> tuple[np.ndarray, float]:
        """Return symmetric Q and constant offset such that E(x) = x.T @ Q @ x + offset.

        The symmetric convention stores half of each pairwise conflict coefficient
        in each off-diagonal entry, matching NumPy's quadratic form.
        """
        count = len(self.labels)
        matrix = np.zeros((count, count), dtype=np.float64)
        for index, option in enumerate(self.options):
            matrix[index, index] += option.carbon_gco2

        offset = 0.0
        for terms, target in self.constraints:
            offset += self.penalty_weight * target * target
            for index, coefficient in terms:
                matrix[index, index] += self.penalty_weight * (
                    coefficient * coefficient - 2.0 * target * coefficient
                )
            for position, (left, left_coefficient) in enumerate(terms):
                for right, right_coefficient in terms[position + 1:]:
                    value = self.penalty_weight * left_coefficient * right_coefficient
                    matrix[left, right] += value
                    matrix[right, left] += value

        for left, right in self.conflicts:
            value = self.penalty_weight / 2.0
            matrix[left, right] += value
            matrix[right, left] += value
        return matrix, float(offset)

    def decode(self, bits: np.ndarray) -> dict[str, TimeOption]:
        raw = np.asarray(bits)
        if raw.shape != (len(self.labels),):
            raise ValueError("bit vector has the wrong shape")
        if not np.isin(raw, (0, 1)).all():
            raise ValueError("bit vector must contain only binary values")
        vector = raw.astype(np.int8, copy=False)
        chosen: dict[str, TimeOption] = {}
        for i, option in enumerate(self.options):
            if vector[i]:
                if option.task_id in chosen:
                    raise ValueError(f"multiple options selected for {option.task_id}")
                chosen[option.task_id] = option
        return chosen


def _overlap(a0: int, a1: int, b0: int, b1: int) -> bool:
    return a0 < b1 and b0 < a1


def build_time_expanded_qubo(
    tasks: list[WorkflowTask],
    nodes: list[EdgeNode],
    carbon: CarbonSignal,
    links: list[NetworkLink],
    *,
    slot_seconds: float = 1.0,
    horizon_seconds: float = 60.0,
    penalty_weight: float = 1000.0,
) -> TimeExpandedQubo:
    """Build discrete start-time options and quadratic hard-constraint penalties.

    Transfer and compute durations round upward to slots. A task's input transfer
    starts with its option and compute follows transfer plus propagation latency.
    This is a bounded prototype, not a full routing or time-varying-carbon model.
    """
    if slot_seconds <= 0 or horizon_seconds <= 0 or penalty_weight <= 0:
        raise ValueError("slot, horizon, and penalty values must be positive")
    task_map = {task.task_id: task for task in tasks}
    node_map = {node.node_id: node for node in nodes}
    link_map = {link.link_id: link for link in links}
    if len(task_map) != len(tasks):
        raise ValueError("task IDs must be unique")
    if len(node_map) != len(nodes):
        raise ValueError("node IDs must be unique")
    if len(link_map) != len(links):
        raise ValueError("link IDs must be unique")
    if not node_map:
        raise ValueError("at least one node is required")
    for task in tasks:
        if set(task.dependencies) - task_map.keys():
            raise ValueError(f"{task.task_id} has unknown dependencies")
        if set(task.network_path) - link_map.keys():
            raise ValueError(f"{task.task_id} has unknown network links")

    completed: set[str] = set()
    pending = set(task_map)
    while pending:
        ready = {
            task_id for task_id in pending
            if set(task_map[task_id].dependencies) <= completed
        }
        if not ready:
            raise ValueError("workflow dependencies contain a cycle")
        completed.update(ready)
        pending.difference_update(ready)

    horizon = floor(horizon_seconds / slot_seconds + 1e-10)
    options: list[TimeOption] = []
    by_task: dict[str, list[int]] = {task.task_id: [] for task in tasks}
    for task in tasks:
        workload = task.workload
        for node in nodes:
            runtime = workload.runtime_s_by_node.get(node.node_id)
            intensity = carbon.intensity_gco2_kwh_by_region.get(node.region)
            if (runtime is None or intensity is None or workload.cpu_cores > node.cpu_cores
                    or workload.memory_gb > node.memory_gb):
                continue
            transfer_seconds = task.input_data_mb * 8.0 / min(
                (link_map[x].capacity_mbps for x in task.network_path), default=float("inf")
            )
            transfer_slots = ceil(transfer_seconds / slot_seconds - 1e-12)
            compute_slots = ceil(runtime / slot_seconds - 1e-12)
            propagation_slots = ceil(
                workload.network_latency_ms_by_node.get(node.node_id, 0.0) / 1000 / slot_seconds - 1e-12
            )
            for start in range(horizon + 1):
                transfer_start, transfer_end = start, start + transfer_slots
                compute_start = transfer_end + propagation_slots
                finish = compute_start + compute_slots
                if finish > horizon or finish * slot_seconds > workload.deadline_s + 1e-9:
                    continue
                energy = ((node.max_power_w - node.idle_power_w)
                          * min(workload.cpu_cores / node.cpu_cores, 1.0)
                          * runtime / 3_600_000)
                index = len(options)
                options.append(TimeOption(
                    task.task_id, node.node_id, start, transfer_start, transfer_end,
                    compute_start, finish, energy * intensity, workload.cpu_cores,
                    workload.memory_gb, task.network_path
                ))
                by_task[task.task_id].append(index)

    labels = [f"x:{o.task_id}:{o.node_id}:{o.start_slot}" for o in options]
    constraints: list[tuple[list[tuple[int, float]], float]] = []
    for task_id, indices in by_task.items():
        if not indices:
            raise ValueError(f"no feasible time option for task {task_id}")
        constraints.append(([(i, 1.0) for i in indices], 1.0))

    conflicts: set[tuple[int, int]] = set()

    # Precedence conflicts only exist between options of directly dependent tasks.
    for child in tasks:
        child_indices = by_task[child.task_id]
        for parent_id in child.dependencies:
            for parent_index in by_task[parent_id]:
                parent_option = options[parent_index]
                for child_index in child_indices:
                    child_option = options[child_index]
                    if child_option.transfer_start_slot < parent_option.finish_slot:
                        conflicts.add((min(parent_index, child_index),
                                       max(parent_index, child_index)))

    # Shared-link conflicts are generated per link using sorted transfer intervals.
    intervals_by_link: dict[str, list[tuple[int, int, int]]] = {
        link_id: [] for link_id in link_map
    }
    for option_index, option in enumerate(options):
        if option.transfer_end_slot <= option.transfer_start_slot:
            continue
        for link_id in option.network_path:
            intervals_by_link[link_id].append((
                option.transfer_start_slot, option.transfer_end_slot, option_index
            ))

    for intervals in intervals_by_link.values():
        intervals.sort()
        for position, (start, end, option_index) in enumerate(intervals):
            for next_position in range(position + 1, len(intervals)):
                other_start, other_end, other_index = intervals[next_position]
                if other_start >= end:
                    break
                if options[option_index].task_id == options[other_index].task_id:
                    continue
                if _overlap(start, end, other_start, other_end):
                    conflicts.add((min(option_index, other_index),
                                   max(option_index, other_index)))

    # Capacity equalities with binary slack at each node/time/resource.
    for node in nodes:
        for slot in range(horizon):
            active = [i for i, option in enumerate(options)
                      if option.node_id == node.node_id
                      and option.compute_start_slot <= slot < option.finish_slot]
            for resource, capacity in (("cpu", node.cpu_cores), ("memory", node.memory_gb)):
                attr = "cpu_cores" if resource == "cpu" else "memory_gb"
                quantum = 0.25
                capacity_units = floor(capacity / quantum + 1e-10)
                terms = [(i, ceil(getattr(options[i], attr) / quantum - 1e-12)) for i in active]
                for bit in range(capacity_units.bit_length()):
                    slack_index = len(labels)
                    labels.append(f"slack:{node.node_id}:{resource}:{slot}:{bit}")
                    terms.append((slack_index, 1 << bit))
                if terms:
                    constraints.append((terms, float(capacity_units)))

    return TimeExpandedQubo(
        options, labels, penalty_weight, slot_seconds, horizon,
        [task.task_id for task in tasks], constraints, sorted(conflicts)
    )


def validate_time_schedule(
    model: TimeExpandedQubo,
    selected: dict[str, TimeOption],
    tasks: list[WorkflowTask],
    nodes: list[EdgeNode],
    links: list[NetworkLink],
) -> tuple[str, ...]:
    """Independently report feasibility violations in a decoded schedule.

    This checker deliberately evaluates the decoded schedule and domain capacities;
    it does not reuse the QUBO's penalty terms or conflict list.
    """
    violations: list[str] = []
    task_map = {task.task_id: task for task in tasks}
    node_map = {node.node_id: node for node in nodes}
    link_map = {link.link_id: link for link in links}

    if len(task_map) != len(tasks):
        violations.append("input task IDs are not unique")
    if len(node_map) != len(nodes):
        violations.append("input node IDs are not unique")
    if len(link_map) != len(links):
        violations.append("input link IDs are not unique")

    expected = set(model.task_ids)
    supplied = set(selected)
    if len(expected) != len(model.task_ids):
        violations.append("QUBO model task IDs are not unique")
    if expected != set(task_map):
        violations.append("QUBO model task IDs do not match supplied tasks")
    if model.slot_seconds <= 0 or model.horizon_slots < 0:
        violations.append("QUBO model has an invalid time scale")
    for missing in sorted(expected - supplied):
        violations.append(f"task {missing} has no selected option")
    for extra in sorted(supplied - expected):
        violations.append(f"unknown selected task {extra}")

    valid_options: dict[str, TimeOption] = {}
    for task_id, option in selected.items():
        if task_id != option.task_id:
            violations.append(f"selection key {task_id} does not match option task {option.task_id}")
            continue
        if task_id not in task_map:
            violations.append(f"selected option references unknown task {task_id}")
            continue
        if option.node_id not in node_map:
            violations.append(f"task {task_id} uses unknown node {option.node_id}")
            continue
        if any(link_id not in link_map for link_id in option.network_path):
            violations.append(f"task {task_id} uses an unknown network link")
            continue
        if option not in model.options:
            violations.append(f"task {task_id} option is not a candidate in this QUBO")
            continue
        valid_options[task_id] = option

        task = task_map[task_id]
        node = node_map[option.node_id]
        workload = task.workload
        slot_seconds = model.slot_seconds
        if option.start_slot < 0 or option.transfer_start_slot < 0:
            violations.append(f"task {task_id} starts before slot zero")
        if option.start_slot != option.transfer_start_slot:
            violations.append(f"task {task_id} transfer does not start at its option start")
        if not (option.transfer_start_slot <= option.transfer_end_slot
                <= option.compute_start_slot <= option.finish_slot):
            violations.append(f"task {task_id} has inconsistent transfer/compute intervals")
        if option.finish_slot > model.horizon_slots:
            violations.append(f"task {task_id} exceeds the scheduling horizon")
        if option.finish_slot * slot_seconds > workload.deadline_s + 1e-9:
            violations.append(f"task {task_id} misses its deadline")

        runtime = workload.runtime_s_by_node.get(node.node_id)
        if runtime is None:
            violations.append(f"task {task_id} has no runtime estimate for node {node.node_id}")
        else:
            expected_compute = ceil(runtime / slot_seconds - 1e-12)
            if option.finish_slot - option.compute_start_slot != expected_compute:
                violations.append(f"task {task_id} compute duration differs from workload runtime")
        path = task.network_path
        transfer_seconds = (
            task.input_data_mb * 8.0 / min(link_map[item].capacity_mbps for item in path)
            if path else 0.0
        )
        expected_transfer = ceil(transfer_seconds / slot_seconds - 1e-12)
        if option.transfer_end_slot - option.transfer_start_slot != expected_transfer:
            violations.append(f"task {task_id} transfer duration differs from input size and link capacity")
        propagation = workload.network_latency_ms_by_node.get(node.node_id, 0.0) / 1000.0
        expected_propagation = ceil(propagation / slot_seconds - 1e-12)
        if option.compute_start_slot - option.transfer_end_slot != expected_propagation:
            violations.append(f"task {task_id} propagation delay differs from workload estimate")
        if (option.cpu_cores + 1e-9 < workload.cpu_cores
                or option.memory_gb + 1e-9 < workload.memory_gb):
            violations.append(f"task {task_id} option understates resource demand")
        if option.cpu_cores > node.cpu_cores + 1e-9:
            violations.append(f"task {task_id} exceeds node {node.node_id} CPU capacity alone")
        if option.memory_gb > node.memory_gb + 1e-9:
            violations.append(f"task {task_id} exceeds node {node.node_id} memory capacity alone")
        if tuple(task.network_path) != tuple(option.network_path):
            violations.append(f"task {task_id} option route differs from its workflow route")

    for task_id, option in valid_options.items():
        task = task_map[task_id]
        for dependency in task.dependencies:
            parent = valid_options.get(dependency)
            if parent is None:
                violations.append(f"task {task_id} has no scheduled dependency {dependency}")
            elif option.transfer_start_slot < parent.finish_slot:
                violations.append(f"task {task_id} starts before dependency {dependency} finishes")

    scheduled = list(valid_options.values())
    for index, first in enumerate(scheduled):
        for second in scheduled[index + 1:]:
            shared_links = set(first.network_path) & set(second.network_path)
            if shared_links and _overlap(
                first.transfer_start_slot, first.transfer_end_slot,
                second.transfer_start_slot, second.transfer_end_slot,
            ):
                violations.append(
                    f"tasks {first.task_id} and {second.task_id} overlap on shared link(s) "
                    f"{', '.join(sorted(shared_links))}"
                )

    for node_id, node in node_map.items():
        for slot in range(model.horizon_slots):
            active = [
                option for option in scheduled
                if option.node_id == node_id
                and option.compute_start_slot <= slot < option.finish_slot
            ]
            cpu_used = sum(option.cpu_cores for option in active)
            memory_used = sum(option.memory_gb for option in active)
            if cpu_used > node.cpu_cores + 1e-9:
                violations.append(
                    f"node {node_id} CPU capacity exceeded in slot {slot}: "
                    f"{cpu_used:g}>{node.cpu_cores:g}"
                )
            if memory_used > node.memory_gb + 1e-9:
                violations.append(
                    f"node {node_id} memory capacity exceeded in slot {slot}: "
                    f"{memory_used:g}>{node.memory_gb:g}"
                )

    return tuple(violations)


def encode_time_schedule(
    model: TimeExpandedQubo,
    selected: dict[str, TimeOption],
    tasks: list[WorkflowTask],
    nodes: list[EdgeNode],
    links: list[NetworkLink],
) -> np.ndarray:
    """Encode a validated feasible schedule, including resource-slack bits."""
    violations = validate_time_schedule(model, selected, tasks, nodes, links)
    if violations:
        raise ValueError("cannot encode an infeasible schedule: " + "; ".join(violations))

    bits = np.zeros(len(model.labels), dtype=np.int8)
    for task_id, option in selected.items():
        try:
            index = model.options.index(option)
        except ValueError as exc:
            raise ValueError(f"option for {task_id} is not part of this QUBO") from exc
        bits[index] = 1

    node_map = {node.node_id: node for node in nodes}
    for index, label in enumerate(model.labels):
        if not label.startswith("slack:"):
            continue
        _, node_id, resource, slot_text, bit_text = label.split(":")
        slot, bit = int(slot_text), int(bit_text)
        attr = "cpu_cores" if resource == "cpu" else "memory_gb"
        quantum = 0.25
        capacity = getattr(node_map[node_id], attr)
        capacity_units = floor(capacity / quantum + 1e-10)
        used_units = sum(
            ceil(getattr(option, attr) / quantum - 1e-12)
            for option in selected.values()
            if option.node_id == node_id
            and option.compute_start_slot <= slot < option.finish_slot
        )
        residual = capacity_units - used_units
        if residual < 0 or residual > sum(1 << int(item.rsplit(":" , 1)[1]) for item in model.labels if item.startswith(f"slack:{node_id}:{resource}:{slot}:")):
            raise ValueError("resource slack cannot represent the selected schedule")
        bits[index] = 1 if residual & (1 << bit) else 0

    expected_objective = sum(option.carbon_gco2 for option in selected.values())
    if not np.isclose(model.energy(bits), expected_objective, rtol=1e-9, atol=1e-12):
        raise ValueError("encoded schedule does not satisfy the QUBO constraints")
    return bits


def refine_feasible_schedule(
    model: TimeExpandedQubo,
    selected: dict[str, TimeOption],
    tasks: list[WorkflowTask],
    nodes: list[EdgeNode],
    links: list[NetworkLink],
    *,
    max_passes: int = 10,
) -> dict[str, TimeOption]:
    """Improve a feasible seed by accepting only validated carbon-reducing moves.

    This deterministic coordinate-descent baseline changes one task option at a
    time. Every accepted move is checked by the independent schedule validator,
    so dependencies, deadlines, shared links, and node capacities remain valid.
    It is a classical local-search baseline, not a quantum optimizer.
    """
    if max_passes < 1:
        raise ValueError("max_passes must be at least one")
    violations = validate_time_schedule(model, selected, tasks, nodes, links)
    if violations:
        raise ValueError(
            "initial schedule must be feasible: " + "; ".join(violations)
        )

    current = dict(selected)
    options_by_task: dict[str, list[TimeOption]] = {
        task_id: [] for task_id in model.task_ids
    }
    for option in model.options:
        options_by_task[option.task_id].append(option)

    for _ in range(max_passes):
        changed = False
        for task_id in model.task_ids:
            incumbent = current[task_id]
            incumbent_carbon = sum(
                option.carbon_gco2 for option in current.values()
            )
            candidates = sorted(
                options_by_task[task_id],
                key=lambda option: (
                    option.carbon_gco2,
                    option.finish_slot,
                    option.node_id,
                    option.start_slot,
                ),
            )
            best = incumbent
            best_total = incumbent_carbon
            for candidate in candidates:
                if candidate == incumbent:
                    continue
                trial = dict(current)
                trial[task_id] = candidate
                if validate_time_schedule(model, trial, tasks, nodes, links):
                    continue
                trial_total = sum(
                    option.carbon_gco2 for option in trial.values()
                )
                if trial_total < best_total - 1e-12:
                    best = candidate
                    best_total = trial_total
            if best != incumbent:
                current[task_id] = best
                changed = True
        if not changed:
            break

    final_violations = validate_time_schedule(model, current, tasks, nodes, links)
    if final_violations:
        raise RuntimeError(
            "feasibility-preserving search produced an invalid schedule: "
            + "; ".join(final_violations)
        )
    return current
