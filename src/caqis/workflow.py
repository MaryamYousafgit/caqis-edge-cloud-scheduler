"""Cross-workflow scheduling with dependency and shared-link contention models.

The model is a deterministic simulation heuristic, not a production cluster scheduler.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from time import perf_counter

from .models import CarbonSignal, EdgeNode, Workload


@dataclass(frozen=True)
class NetworkLink:
    """A shared full-duplex-independent link resource, modeled as one transfer lane."""

    link_id: str
    capacity_mbps: float

    def __post_init__(self) -> None:
        if not self.link_id or self.capacity_mbps <= 0:
            raise ValueError("link_id must be non-empty and capacity_mbps positive")


@dataclass(frozen=True)
class WorkflowTask:
    """A workload plus workflow-DAG and input-transfer metadata."""

    task_id: str
    workflow_id: str
    workload: Workload
    dependencies: tuple[str, ...] = ()
    network_path: tuple[str, ...] = ()
    input_data_mb: float = 0.0

    def __post_init__(self) -> None:
        if not self.task_id or not self.workflow_id:
            raise ValueError("task_id and workflow_id must not be empty")
        if self.task_id != self.workload.workload_id:
            raise ValueError("task_id must match workload.workload_id")
        if self.task_id in self.dependencies:
            raise ValueError("a task cannot depend on itself")
        if len(set(self.dependencies)) != len(self.dependencies):
            raise ValueError("dependencies must be unique")
        if self.input_data_mb < 0:
            raise ValueError("input_data_mb cannot be negative")
        if self.input_data_mb > 0 and not self.network_path:
            raise ValueError("positive input_data_mb requires a network_path")
        if len(set(self.network_path)) != len(self.network_path):
            raise ValueError("network_path link IDs must be unique")


@dataclass(frozen=True)
class ScheduledTask:
    task_id: str
    workflow_id: str
    node_id: str
    transfer_start_s: float
    transfer_finish_s: float
    compute_start_s: float
    finish_s: float
    estimated_energy_kwh: float
    estimated_carbon_gco2: float


@dataclass
class CrossWorkflowPlan:
    policy_name: str = "cross_workflow_bottleneck_aware"
    scheduled: list[ScheduledTask] = field(default_factory=list)
    unassigned: dict[str, str] = field(default_factory=dict)
    decision_time_ms: float = 0.0

    @property
    def total_carbon_gco2(self) -> float:
        return sum(item.estimated_carbon_gco2 for item in self.scheduled)

    @property
    def makespan_s(self) -> float:
        return max((item.finish_s for item in self.scheduled), default=0.0)


def _earliest_link_slot(
    earliest: float,
    duration: float,
    path: tuple[str, ...],
    reservations: dict[str, list[tuple[float, float]]],
) -> float:
    candidate = earliest
    if duration <= 0 or not path:
        return candidate
    while True:
        end = candidate + duration
        conflicts = [
            reserved_end
            for link_id in path
            for reserved_start, reserved_end in reservations[link_id]
            if candidate < reserved_end - 1e-12 and reserved_start < end - 1e-12
        ]
        if not conflicts:
            return candidate
        candidate = min(conflicts)


def _earliest_node_slot(
    earliest: float,
    duration: float,
    workload: Workload,
    node: EdgeNode,
    reservations: list[tuple[float, float, float, float]],
) -> float | None:
    candidate = earliest
    while True:
        end = candidate + duration
        overlapping = [
            item for item in reservations
            if candidate < item[1] - 1e-12 and item[0] < end - 1e-12
        ]
        cpu = workload.cpu_cores + sum(item[2] for item in overlapping)
        memory = workload.memory_gb + sum(item[3] for item in overlapping)
        if cpu <= node.cpu_cores + 1e-9 and memory <= node.memory_gb + 1e-9:
            return candidate
        if not overlapping:
            return None
        candidate = min(item[1] for item in overlapping)


def schedule_cross_workflows(
    tasks: list[WorkflowTask] | tuple[WorkflowTask, ...],
    nodes: list[EdgeNode] | tuple[EdgeNode, ...],
    carbon_signal: CarbonSignal,
    links: list[NetworkLink] | tuple[NetworkLink, ...],
    *,
    carbon_weight: float = 0.6,
    deadline_weight: float = 0.4,
) -> CrossWorkflowPlan:
    """Schedule dependent tasks while reserving shared network and node capacity.

    Transfers on a shared link are serialized. Compute tasks may overlap on a node
    when aggregate CPU and memory reservations remain within node capacity.
    """
    started = perf_counter()
    if carbon_weight < 0 or deadline_weight < 0 or carbon_weight + deadline_weight <= 0:
        raise ValueError("objective weights must be non-negative and not both zero")

    task_map = {task.task_id: task for task in tasks}
    node_map = {node.node_id: node for node in nodes}
    link_map = {link.link_id: link for link in links}
    if len(task_map) != len(tasks):
        raise ValueError("task IDs must be unique")
    if not node_map or not link_map and any(task.network_path for task in tasks):
        raise ValueError("network paths require declared links and at least one node")
    for task in tasks:
        missing = set(task.dependencies) - task_map.keys()
        unknown_links = set(task.network_path) - link_map.keys()
        if missing:
            raise ValueError(f"{task.task_id} has unknown dependencies: {sorted(missing)}")
        if unknown_links:
            raise ValueError(f"{task.task_id} has unknown links: {sorted(unknown_links)}")

    link_reservations: dict[str, list[tuple[float, float]]] = {
        link_id: [] for link_id in link_map
    }
    node_reservations: dict[str, list[tuple[float, float, float, float]]] = {
        node_id: [] for node_id in node_map
    }
    finish_by_task: dict[str, float] = {}
    failed: set[str] = set()
    pending = set(task_map)
    plan = CrossWorkflowPlan()

    while pending:
        blocked = [
            task_id for task_id in pending
            if set(task_map[task_id].dependencies) & failed
        ]
        for task_id in blocked:
            plan.unassigned[task_id] = "blocked by an unassigned dependency"
            failed.add(task_id)
            pending.remove(task_id)
        if blocked:
            continue

        ready = [
            task_map[task_id] for task_id in pending
            if set(task_map[task_id].dependencies) <= finish_by_task.keys()
        ]
        if not ready:
            if pending:
                raise ValueError("workflow dependencies contain a cycle")
            break

        ready.sort(key=lambda item: (item.workload.deadline_s, item.workflow_id, item.task_id))
        task = ready[0]
        workload = task.workload
        dependency_finish = max(
            (finish_by_task[item] for item in task.dependencies), default=0.0
        )
        options: list[tuple[float, float, str, float, float, float, float, float]] = []
        carbon_scale = max(
            (
                (node.max_power_w - node.idle_power_w)
                * min(workload.cpu_cores / node.cpu_cores, 1.0)
                * workload.runtime_s_by_node[node.node_id]
                / 3_600_000.0
                * carbon_signal.intensity_gco2_kwh_by_region[node.region]
            )
            for node in node_map.values()
            if node.node_id in workload.runtime_s_by_node
            and node.region in carbon_signal.intensity_gco2_kwh_by_region
            and workload.cpu_cores <= node.cpu_cores
            and workload.memory_gb <= node.memory_gb
        ) if any(
            node.node_id in workload.runtime_s_by_node
            and node.region in carbon_signal.intensity_gco2_kwh_by_region
            and workload.cpu_cores <= node.cpu_cores
            and workload.memory_gb <= node.memory_gb
            for node in node_map.values()
        ) else 1e-12

        for node in node_map.values():
            runtime = workload.runtime_s_by_node.get(node.node_id)
            intensity = carbon_signal.intensity_gco2_kwh_by_region.get(node.region)
            if runtime is None or intensity is None:
                continue
            if workload.cpu_cores > node.cpu_cores or workload.memory_gb > node.memory_gb:
                continue

            path_capacity = min(
                (link_map[link_id].capacity_mbps for link_id in task.network_path),
                default=float("inf"),
            )
            transfer_duration = (
                task.input_data_mb * 8.0 / path_capacity
                if task.input_data_mb > 0 and task.network_path else 0.0
            )
            transfer_start = _earliest_link_slot(
                dependency_finish, transfer_duration, task.network_path, link_reservations
            )
            transfer_finish = transfer_start + transfer_duration
            propagation = workload.network_latency_ms_by_node.get(node.node_id, 0.0) / 1000.0
            compute_earliest = max(dependency_finish, transfer_finish + propagation)
            compute_start = _earliest_node_slot(
                compute_earliest, runtime, workload, node, node_reservations[node.node_id]
            )
            if compute_start is None:
                continue
            finish = compute_start + runtime
            if finish > workload.deadline_s + 1e-9:
                continue

            utilization = min(workload.cpu_cores / node.cpu_cores, 1.0)
            dynamic_power = (node.max_power_w - node.idle_power_w) * utilization
            energy = dynamic_power * runtime / 3_600_000.0
            carbon = energy * intensity
            carbon_term = carbon / max(carbon_scale, 1e-12)
            deadline_term = finish / workload.deadline_s
            score = (
                carbon_weight * carbon_term + deadline_weight * deadline_term
            ) / (carbon_weight + deadline_weight)
            options.append((score, finish, node.node_id, transfer_start,
                            transfer_finish, compute_start, energy, carbon))

        if not options:
            plan.unassigned[task.task_id] = "no node/link schedule meets its deadline"
            failed.add(task.task_id)
            pending.remove(task.task_id)
            continue

        _, finish, node_id, transfer_start, transfer_finish, compute_start, energy, carbon = min(
            options, key=lambda item: (item[0], item[1], item[2])
        )
        if task.network_path and transfer_finish > transfer_start:
            for link_id in task.network_path:
                link_reservations[link_id].append((transfer_start, transfer_finish))
        node_reservations[node_id].append(
            (compute_start, finish, workload.cpu_cores, workload.memory_gb)
        )
        scheduled = ScheduledTask(
            task.task_id, task.workflow_id, node_id, transfer_start, transfer_finish,
            compute_start, finish, energy, carbon
        )
        plan.scheduled.append(scheduled)
        finish_by_task[task.task_id] = finish
        pending.remove(task.task_id)

    plan.decision_time_ms = (perf_counter() - started) * 1000.0
    return plan
