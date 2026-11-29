"""Classical simulated annealing for the CA-QIS QUBO model."""

from __future__ import annotations

from time import perf_counter

import numpy as np

from .qubo import QuboModel


def simulated_annealing(
    model: QuboModel,
    *,
    seed: int = 42,
    time_budget_s: float = 0.25,
    max_sweeps: int = 2_000,
    initial_temperature: float | None = None,
    final_temperature: float = 0.01,
    initial_bits: np.ndarray | None = None,
) -> tuple[np.ndarray, float, float]:
    """Return best binary state, its QUBO energy, and elapsed milliseconds.

    This is a classical Metropolis simulated-annealing heuristic. It makes no
    claim of quantum execution or quantum speedup. The wall-clock budget is a
    stopping bound, not a real-time guarantee.
    """
    if time_budget_s <= 0 or max_sweeps <= 0:
        raise ValueError("time budget and max_sweeps must be positive")
    start_temperature = (
        max(2.0, model.penalty_weight * 2.0) if initial_temperature is None else initial_temperature
    )
    if start_temperature <= 0 or final_temperature <= 0:
        raise ValueError("temperatures must be positive")

    started = perf_counter()
    count = len(model.labels)
    if count == 0:
        empty = np.zeros(0, dtype=np.int8)
        return empty, 0.0, (perf_counter() - started) * 1000.0

    rng = np.random.default_rng(seed)
    if initial_bits is None:
        current = rng.integers(0, 2, size=count, dtype=np.int8)
    else:
        current = np.asarray(initial_bits, dtype=np.int8).copy()
        if current.shape != (count,) or not np.isin(current, (0, 1)).all():
            raise ValueError("initial_bits must be a binary vector matching the QUBO")
    current_energy = model.energy(current)
    best = current.copy()
    best_energy = current_energy
    indices = np.arange(count)

    for sweep in range(max_sweeps):
        fraction = sweep / max(1, max_sweeps - 1)
        temperature = start_temperature * (final_temperature / start_temperature) ** fraction
        for index in rng.permutation(indices):
            bit = int(current[index])
            proposed = current.copy()
            proposed[index] = 1 - bit
            proposed_energy = model.energy(proposed)
            delta = proposed_energy - current_energy
            if delta <= 0 or rng.random() < np.exp(-delta / temperature):
                current = proposed
                current_energy = proposed_energy
                if current_energy < best_energy:
                    best_energy = current_energy
                    best = current.copy()
        if perf_counter() - started >= time_budget_s:
            break

    elapsed_ms = (perf_counter() - started) * 1000.0
    return best, float(best_energy), elapsed_ms


def deterministic_feasible_local_search(
    model: QuboModel,
    workloads,
    nodes,
    *,
    initial_bits: np.ndarray,
    cpu_quantum_cores: float = 0.25,
    memory_quantum_gb: float = 0.25,
    max_iterations: int = 20,
    time_budget_s: float = 0.02,
) -> tuple[np.ndarray, float, float]:
    """Polish a feasible assignment using deterministic best-improvement moves.

    Each iteration exhaustively evaluates feasible single-workload relocations
    and pairwise node exchanges, then applies the best strictly improving QUBO
    move. Ties retain the first move in stable workload/node order.
    """
    from math import ceil, floor

    if max_iterations < 0 or time_budget_s < 0:
        raise ValueError("local-search limits cannot be negative")
    if cpu_quantum_cores <= 0 or memory_quantum_gb <= 0:
        raise ValueError("resource quantization must be positive")

    started = perf_counter()
    current = np.asarray(initial_bits, dtype=np.int8).copy()
    if current.shape != (len(model.labels),) or not np.isin(current, (0, 1)).all():
        raise ValueError("initial_bits must be a binary vector matching the QUBO")

    workload_map = {item.workload_id: item for item in workloads}
    node_map = {item.node_id: item for item in nodes}
    options: dict[str, dict[str, int]] = {}
    for index, candidate in model.candidate_by_index.items():
        options.setdefault(candidate.workload_id, {})[candidate.node_id] = index
    workload_ids = sorted(options)
    node_ids = sorted(node_map)
    slack: dict[tuple[str, str], list[tuple[int, int]]] = {}
    for index, label in enumerate(model.labels):
        if label.startswith("slack:"):
            _, node_id, resource, bit_text = label.split(":")
            slack.setdefault((node_id, resource), []).append((int(bit_text), index))

    def units(workload_id: str, resource: str) -> int:
        item = workload_map[workload_id]
        quantum = cpu_quantum_cores if resource == "cpu" else memory_quantum_gb
        value = item.cpu_cores if resource == "cpu" else item.memory_gb
        return ceil(value / quantum - 1e-10)

    def capacity(node_id: str, resource: str) -> int:
        item = node_map[node_id]
        quantum = cpu_quantum_cores if resource == "cpu" else memory_quantum_gb
        value = item.cpu_cores if resource == "cpu" else item.memory_gb
        return floor(value / quantum + 1e-10)

    def selected(state: np.ndarray, workload_id: str) -> int | None:
        chosen = [index for index in options.get(workload_id, {}).values() if state[index]]
        if len(chosen) > 1:
            raise ValueError(f"multiple assignments for {workload_id}")
        return chosen[0] if chosen else None

    def rebuild_slack(state: np.ndarray, affected: set[str]) -> bool:
        for node_id in affected:
            for resource in ("cpu", "memory"):
                used = sum(
                    units(wid, resource)
                    for wid in workload_ids
                    for index in [selected(state, wid)]
                    if index is not None and model.candidate_by_index[index].node_id == node_id
                )
                residual = capacity(node_id, resource) - used
                indices = slack.get((node_id, resource), [])
                represented = sum(1 << bit for bit, _ in indices)
                if residual < 0 or residual > represented:
                    return False
                if sum(1 << bit for bit, _ in indices if residual & (1 << bit)) != residual:
                    return False
                for bit, index in indices:
                    state[index] = 1 if residual & (1 << bit) else 0
        return True

    # Reject malformed/infeasible input instead of silently repairing it.
    for wid in workload_ids:
        selected(current, wid)
    if not rebuild_slack(current, set(node_ids)):
        raise ValueError("initial local-search state is infeasible")

    current_energy = model.energy(current)

    def evaluate(assignments: dict[str, str]):
        proposed = current.copy()
        affected: set[str] = set()
        for wid, destination in assignments.items():
            old_index = selected(current, wid)
            new_index = options.get(wid, {}).get(destination)
            if new_index is None:
                return None
            if old_index is not None:
                affected.add(model.candidate_by_index[old_index].node_id)
                proposed[old_index] = 0
            affected.add(destination)
            proposed[new_index] = 1
        if not rebuild_slack(proposed, affected):
            return None
        if np.array_equal(proposed, current):
            return None
        delta = model.energy(proposed) - current_energy
        return proposed, delta

    iterations = 0
    while iterations < max_iterations and perf_counter() - started < time_budget_s:
        best_move = None
        best_delta = -1e-12

        # Stable first-improvement tie-breaking, but choose the globally best
        # move in the neighborhood (best-improvement descent).
        budget_exhausted = False
        for wid in workload_ids:
            if perf_counter() - started >= time_budget_s:
                budget_exhausted = True
                break
            old = selected(current, wid)
            if old is None:
                continue
            old_node = model.candidate_by_index[old].node_id
            for destination in sorted(options[wid]):
                if destination == old_node:
                    continue
                result = evaluate({wid: destination})
                if result is not None and result[1] < best_delta:
                    best_delta = result[1]
                    best_move = result

        assigned = [(wid, selected(current, wid)) for wid in workload_ids]
        for position, (first_id, first_index) in enumerate(assigned):
            if perf_counter() - started >= time_budget_s:
                budget_exhausted = True
                break
            if first_index is None:
                continue
            first_node = model.candidate_by_index[first_index].node_id
            for second_id, second_index in assigned[position + 1 :]:
                if second_index is None:
                    continue
                second_node = model.candidate_by_index[second_index].node_id
                if first_node == second_node:
                    continue
                for first_destination in sorted(options[first_id]):
                    if first_destination == first_node:
                        continue
                    for second_destination in sorted(options[second_id]):
                        if perf_counter() - started >= time_budget_s:
                            budget_exhausted = True
                            break
                        if second_destination == second_node:
                            continue
                        # Evaluate coordinated two-workload relocations, not
                        # only direct swaps. This includes ejection-chain moves
                        # where one job vacates a node for another job.
                        result = evaluate(
                            {
                                first_id: first_destination,
                                second_id: second_destination,
                            }
                        )
                        if result is not None and result[1] < best_delta:
                            best_delta = result[1]
                            best_move = result
                    if budget_exhausted:
                        break
                if budget_exhausted:
                    break
            if budget_exhausted:
                break

        if best_move is None:
            break
        current, delta = best_move
        current_energy += delta
        iterations += 1
        if budget_exhausted:
            break

    energy = model.energy(current)
    elapsed_ms = (perf_counter() - started) * 1000.0
    return current, float(energy), elapsed_ms


def feasible_simulated_annealing(
    model: QuboModel,
    workloads,
    nodes,
    *,
    initial_bits: np.ndarray,
    seed: int = 42,
    time_budget_s: float = 0.25,
    max_sweeps: int = 2_000,
    initial_temperature: float = 0.08,
    final_temperature: float = 0.001,
    cpu_quantum_cores: float = 0.25,
    memory_quantum_gb: float = 0.25,
    enable_pair_swaps: bool = True,
    enable_three_way_moves: bool = False,
) -> tuple[np.ndarray, float, float]:
    """Anneal over workload reassignment moves while preserving feasibility.

    A move changes one workload's selected node and recomputes the binary
    capacity-slack representation on the affected nodes. This avoids the
    one-bit feasibility barrier that traps ordinary Metropolis flips behind
    one-hot assignment and resource-capacity penalties.
    """
    from math import ceil, floor

    if time_budget_s <= 0 or max_sweeps <= 0:
        raise ValueError("time budget and max_sweeps must be positive")
    if initial_temperature <= 0 or final_temperature <= 0:
        raise ValueError("temperatures must be positive")
    if cpu_quantum_cores <= 0 or memory_quantum_gb <= 0:
        raise ValueError("resource quantization must be positive")

    started = perf_counter()
    current = np.asarray(initial_bits, dtype=np.int8).copy()
    if current.shape != (len(model.labels),) or not np.isin(current, (0, 1)).all():
        raise ValueError("initial_bits must be a binary vector matching the QUBO")

    workload_map = {item.workload_id: item for item in workloads}
    node_map = {item.node_id: item for item in nodes}
    options_by_workload: dict[str, list[int]] = {}
    for index, candidate in model.candidate_by_index.items():
        options_by_workload.setdefault(candidate.workload_id, []).append(index)
    rejection_indices = model.rejection_by_workload

    slack_indices: dict[tuple[str, str], list[tuple[int, int]]] = {}
    for index, label in enumerate(model.labels):
        if not label.startswith("slack:"):
            continue
        _, node_id, resource, bit_text = label.split(":")
        slack_indices.setdefault((node_id, resource), []).append((int(bit_text), index))

    def resource_units(workload_id: str, resource: str) -> int:
        item = workload_map[workload_id]
        quantum = cpu_quantum_cores if resource == "cpu" else memory_quantum_gb
        value = item.cpu_cores if resource == "cpu" else item.memory_gb
        return ceil(value / quantum - 1e-10)

    def capacity_units(node_id: str, resource: str) -> int:
        node = node_map[node_id]
        quantum = cpu_quantum_cores if resource == "cpu" else memory_quantum_gb
        value = node.cpu_cores if resource == "cpu" else node.memory_gb
        return floor(value / quantum + 1e-10)

    def selected_index(state: np.ndarray, workload_id: str) -> int | None:
        chosen = [i for i in options_by_workload.get(workload_id, []) if state[i]]
        if len(chosen) > 1:
            raise ValueError(f"warm start has duplicate assignments for {workload_id}")
        return chosen[0] if chosen else None

    def used_units(state: np.ndarray, node_id: str, resource: str) -> int:
        return sum(
            resource_units(workload_id, resource)
            for workload_id in options_by_workload
            for selected in [selected_index(state, workload_id)]
            if selected is not None and model.candidate_by_index[selected].node_id == node_id
        )

    # Every workload with candidates must be assigned or explicitly rejected.
    # Duplicate assignments and missing decisions are never allowed.
    for workload_id in options_by_workload:
        selected = selected_index(current, workload_id)
        rejected = bool(
            workload_id in rejection_indices and current[rejection_indices[workload_id]]
        )
        if (selected is None) == (not rejected):
            raise ValueError(f"warm start must assign or reject {workload_id} exactly once")
    for (node_id, resource), indices in slack_indices.items():
        used = sum(
            resource_units(workload_id, resource)
            for workload_id in options_by_workload
            for selected in [selected_index(current, workload_id)]
            if selected is not None and model.candidate_by_index[selected].node_id == node_id
        )
        residual = capacity_units(node_id, resource) - used
        represented = sum(1 << bit for bit, _ in indices)
        if residual < 0 or residual > represented:
            raise ValueError(f"warm start has unrepresentable {resource} slack on {node_id}")
        encoded = sum(1 << bit for bit, _ in indices if residual & (1 << bit))
        if encoded != residual:
            raise ValueError(f"warm start slack encoding mismatch on {node_id}/{resource}")

    best = current.copy()
    current_energy = model.energy(current)
    best_energy = current_energy
    rng = np.random.default_rng(seed)
    workload_ids = list(options_by_workload)
    for sweep in range(max_sweeps):
        fraction = sweep / max(1, max_sweeps - 1)
        temperature = initial_temperature * (final_temperature / initial_temperature) ** fraction
        for workload_id in rng.permutation(workload_ids):
            old_index = selected_index(current, workload_id)
            reject_index = rejection_indices.get(workload_id)
            old_rejected = bool(reject_index is not None and current[reject_index])
            alternatives: list[tuple[str, int | None]] = [
                ("place", index) for index in options_by_workload[workload_id] if index != old_index
            ]
            if reject_index is not None and not old_rejected:
                alternatives.append(("reject", None))
            if old_rejected:
                alternatives = [("place", index) for index in options_by_workload[workload_id]]
            if not alternatives:
                continue
            action, new_index = alternatives[int(rng.integers(0, len(alternatives)))]
            old_node = (
                model.candidate_by_index[old_index].node_id if old_index is not None else None
            )
            proposed = current.copy()
            if old_index is not None:
                proposed[old_index] = 0
            if reject_index is not None:
                proposed[reject_index] = 1 if action == "reject" else 0
            if action == "place":
                assert new_index is not None
                new_node = model.candidate_by_index[new_index].node_id
                changed_nodes = {new_node}
                if old_node is not None:
                    changed_nodes.add(old_node)
                proposed[new_index] = 1
            else:
                changed_nodes = {old_node} if old_node is not None else set()

            # A rejection can be paired with an insertion in the capacity it frees.
            # This avoids requiring the annealer to cross a high-cost intermediate state.
            if action == "reject" and old_index is not None and old_node is not None:
                for waiting_id in workload_ids:
                    if waiting_id == workload_id:
                        continue
                    waiting_reject = rejection_indices.get(waiting_id)
                    if waiting_reject is None or not current[waiting_reject]:
                        continue
                    replacement = next(
                        (
                            index
                            for index in options_by_workload[waiting_id]
                            if model.candidate_by_index[index].node_id == old_node
                        ),
                        None,
                    )
                    if replacement is None:
                        continue
                    trial = proposed.copy()
                    trial[waiting_reject] = 0
                    trial[replacement] = 1
                    if all(
                        used_units(trial, old_node, resource) <= capacity_units(old_node, resource)
                        for resource in ("cpu", "memory")
                    ):
                        proposed = trial
                        break

            # If a previously rejected workload targets a full node, try a one-workload
            # ejection chain: relocate one blocker and insert the waiting job.
            if action == "place" and old_index is None:
                target_overloaded = any(
                    used_units(proposed, new_node, resource) > capacity_units(new_node, resource)
                    for resource in ("cpu", "memory")
                )
                if target_overloaded:
                    blockers = [
                        selected
                        for wid in options_by_workload
                        for selected in [selected_index(current, wid)]
                        if selected is not None
                        and model.candidate_by_index[selected].node_id == new_node
                    ]
                    repaired = False
                    for blocker_index in blockers:
                        blocker_id = model.candidate_by_index[blocker_index].workload_id
                        for alternate_index in options_by_workload[blocker_id]:
                            alternate_node = model.candidate_by_index[alternate_index].node_id
                            if alternate_index == blocker_index or alternate_node == new_node:
                                continue
                            trial = proposed.copy()
                            trial[blocker_index] = 0
                            trial[alternate_index] = 1
                            if all(
                                used_units(trial, node_id, resource)
                                <= capacity_units(node_id, resource)
                                for node_id in (new_node, alternate_node)
                                for resource in ("cpu", "memory")
                            ):
                                proposed = trial
                                changed_nodes.add(alternate_node)
                                repaired = True
                                break
                        if repaired:
                            break
                    if not repaired:
                        continue

            # Re-encode exact residual capacity for all affected nodes.
            feasible = True
            for node_id in changed_nodes:
                for resource in ("cpu", "memory"):
                    indices = slack_indices.get((node_id, resource), [])
                    used = sum(
                        resource_units(wid, resource)
                        for wid in options_by_workload
                        for chosen in [selected_index(proposed, wid)]
                        if chosen is not None
                        and model.candidate_by_index[chosen].node_id == node_id
                    )
                    residual = capacity_units(node_id, resource) - used
                    if residual < 0 or residual > sum(1 << bit for bit, _ in indices):
                        feasible = False
                        break
                    for bit, index in indices:
                        proposed[index] = 1 if residual & (1 << bit) else 0
                if not feasible:
                    break
            if not feasible:
                continue

            proposed_energy = model.energy(proposed)
            delta = proposed_energy - current_energy
            if delta <= 0 or rng.random() < np.exp(-delta / temperature):
                current = proposed
                current_energy = proposed_energy
                if current_energy < best_energy - 1e-12:
                    best_energy = current_energy
                    best = current.copy()
        # Pairwise node swaps let the search escape local minima where both
        # destination nodes are full and no single-workload move is feasible.
        if enable_pair_swaps and len(workload_ids) >= 2:
            for _ in range(len(workload_ids)):
                if perf_counter() - started >= time_budget_s:
                    break
                first_id, second_id = (
                    str(value) for value in rng.choice(workload_ids, size=2, replace=False)
                )
                first_index = selected_index(current, first_id)
                second_index = selected_index(current, second_id)
                if first_index is None or second_index is None:
                    continue
                first_node = model.candidate_by_index[first_index].node_id
                second_node = model.candidate_by_index[second_index].node_id
                if first_node == second_node:
                    continue
                first_alternatives = [
                    index
                    for index in options_by_workload[first_id]
                    if model.candidate_by_index[index].node_id == second_node
                ]
                second_alternatives = [
                    index
                    for index in options_by_workload[second_id]
                    if model.candidate_by_index[index].node_id == first_node
                ]
                if not first_alternatives or not second_alternatives:
                    continue
                proposed = current.copy()
                proposed[first_index] = 0
                proposed[second_index] = 0
                proposed[int(rng.choice(first_alternatives))] = 1
                proposed[int(rng.choice(second_alternatives))] = 1
                changed_nodes = {first_node, second_node}
                feasible = True
                for node_id in changed_nodes:
                    for resource in ("cpu", "memory"):
                        indices = slack_indices.get((node_id, resource), [])
                        used = sum(
                            resource_units(wid, resource)
                            for wid in options_by_workload
                            for chosen in [selected_index(proposed, wid)]
                            if chosen is not None
                            and model.candidate_by_index[chosen].node_id == node_id
                        )
                        residual = capacity_units(node_id, resource) - used
                        if residual < 0 or residual > sum(1 << bit for bit, _ in indices):
                            feasible = False
                            break
                        for bit, index in indices:
                            proposed[index] = 1 if residual & (1 << bit) else 0
                    if not feasible:
                        break
                if not feasible:
                    continue
                proposed_energy = model.energy(proposed)
                delta = proposed_energy - current_energy
                if delta <= 0 or rng.random() < np.exp(-delta / temperature):
                    current = proposed
                    current_energy = proposed_energy
                    if current_energy < best_energy - 1e-12:
                        best_energy = current_energy
                        best = current.copy()

        # Coordinated three-workload relocations can cross capacity barriers
        # that cannot be traversed by a single move or a direct two-way swap.
        if enable_three_way_moves and len(workload_ids) >= 3:
            for _ in range(len(workload_ids)):
                if perf_counter() - started >= time_budget_s:
                    break
                chosen_ids = [
                    str(value) for value in rng.choice(workload_ids, size=3, replace=False)
                ]
                chosen_indices = [selected_index(current, wid) for wid in chosen_ids]
                if any(index is None for index in chosen_indices):
                    continue
                alternatives_by_workload = [
                    [index for index in options_by_workload[wid] if index != old_index]
                    for wid, old_index in zip(chosen_ids, chosen_indices, strict=True)
                ]
                if any(not alternatives for alternatives in alternatives_by_workload):
                    continue
                proposed = current.copy()
                changed_nodes: set[str] = set()
                for old_index in chosen_indices:
                    old_node = model.candidate_by_index[int(old_index)].node_id
                    changed_nodes.add(old_node)
                    proposed[int(old_index)] = 0
                for alternatives in alternatives_by_workload:
                    new_index = int(rng.choice(alternatives))
                    new_node = model.candidate_by_index[new_index].node_id
                    changed_nodes.add(new_node)
                    proposed[new_index] = 1

                feasible = True
                for node_id in changed_nodes:
                    for resource in ("cpu", "memory"):
                        indices = slack_indices.get((node_id, resource), [])
                        used = used_units(proposed, node_id, resource)
                        residual = capacity_units(node_id, resource) - used
                        represented = sum(1 << bit for bit, _ in indices)
                        if residual < 0 or residual > represented:
                            feasible = False
                            break
                        for bit, index in indices:
                            proposed[index] = 1 if residual & (1 << bit) else 0
                    if not feasible:
                        break
                if not feasible:
                    continue

                proposed_energy = model.energy(proposed)
                delta = proposed_energy - current_energy
                if delta <= 0 or rng.random() < np.exp(-delta / temperature):
                    current = proposed
                    current_energy = proposed_energy
                    if current_energy < best_energy - 1e-12:
                        best_energy = current_energy
                        best = current.copy()

        if perf_counter() - started >= time_budget_s:
            break

    # Recompute to prevent accumulated floating-point drift in incremental deltas.
    best_energy = model.energy(best)
    elapsed_ms = (perf_counter() - started) * 1000.0
    return best, float(best_energy), elapsed_ms
