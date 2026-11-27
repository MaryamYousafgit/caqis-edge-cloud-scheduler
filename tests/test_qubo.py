import itertools

import numpy as np

from caqis.annealing import simulated_annealing
from caqis.candidates import build_candidates, validate_plan
from caqis.models import CarbonSignal, EdgeNode, Workload
from caqis.qubo import build_qubo


def small_problem():
    workloads = [
        Workload("w1", 1.0, 1.0, 5.0, {"n1": 1.0, "n2": 2.0}),
        Workload("w2", 1.0, 1.0, 5.0, {"n1": 1.0, "n2": 2.0}),
    ]
    nodes = [
        EdgeNode("n1", "a", 1.0, 1.0, 5.0, 20.0),
        EdgeNode("n2", "b", 2.0, 2.0, 8.0, 30.0),
    ]
    carbon = CarbonSignal({"a": 500.0, "b": 100.0})
    return workloads, nodes, carbon


def test_qubo_matrix_is_symmetric_and_finite():
    workloads, nodes, carbon = small_problem()
    candidates = build_candidates(workloads, nodes, carbon)
    model = build_qubo(candidates, workloads, nodes)
    assert model.matrix.shape[0] == len(model.labels)
    assert np.allclose(model.matrix, model.matrix.T)
    assert np.isfinite(model.matrix).all()


def test_exhaustive_qubo_minimum_decodes_to_feasible_plan():
    workloads, nodes, carbon = small_problem()
    candidates = build_candidates(workloads, nodes, carbon)
    model = build_qubo(candidates, workloads, nodes)
    assert len(model.labels) <= 24
    states = (
        np.asarray(bits, dtype=np.int8)
        for bits in itertools.product((0, 1), repeat=len(model.labels))
    )
    best = min(states, key=model.energy)
    plan = model.decode(best)
    assigned = {item.workload_id for item in plan.placements}
    assert assigned == {"w1", "w2"}
    assert validate_plan(plan, workloads, nodes, carbon) == []


def test_annealing_is_reproducible_for_fixed_seed():
    workloads, nodes, carbon = small_problem()
    model = build_qubo(build_candidates(workloads, nodes, carbon), workloads, nodes)
    first, first_energy, _ = simulated_annealing(model, seed=7, max_sweeps=50)
    second, second_energy, _ = simulated_annealing(model, seed=7, max_sweeps=50)
    assert np.array_equal(first, second)
    assert first_energy == second_energy


def test_annealing_candidate_is_validated_before_use():
    workloads, nodes, carbon = small_problem()
    model = build_qubo(build_candidates(workloads, nodes, carbon), workloads, nodes)
    bits, _, _ = simulated_annealing(model, seed=11, time_budget_s=1.0, max_sweeps=500)
    plan = model.decode(bits)
    assert validate_plan(plan, workloads, nodes, carbon) == []


def test_feasible_annealing_preserves_constraints_and_never_worsens_warm_start():
    from caqis.annealing import feasible_simulated_annealing
    from caqis.engine import _encode_feasible_warm_start
    from caqis.policies import carbon_aware_greedy

    workloads, nodes, carbon = small_problem()
    candidates = build_candidates(workloads, nodes, carbon)
    model = build_qubo(candidates, workloads, nodes)
    greedy = carbon_aware_greedy(workloads, nodes, carbon)
    initial = _encode_feasible_warm_start(model, greedy, workloads, nodes)

    bits, energy, _ = feasible_simulated_annealing(
        model,
        workloads,
        nodes,
        initial_bits=initial,
        seed=19,
        time_budget_s=0.5,
        max_sweeps=300,
    )
    plan = model.decode(bits)

    assert energy == model.energy(bits)
    assert energy <= model.energy(initial) + 1e-9
    assert validate_plan(plan, workloads, nodes, carbon) == []
    assert {item.workload_id for item in plan.placements} == {"w1", "w2"}


def test_feasible_annealing_is_reproducible():
    from caqis.annealing import feasible_simulated_annealing
    from caqis.engine import _encode_feasible_warm_start
    from caqis.policies import carbon_aware_greedy

    workloads, nodes, carbon = small_problem()
    model = build_qubo(build_candidates(workloads, nodes, carbon), workloads, nodes)
    initial = _encode_feasible_warm_start(
        model, carbon_aware_greedy(workloads, nodes, carbon), workloads, nodes
    )
    first, first_energy, _ = feasible_simulated_annealing(
        model, workloads, nodes, initial_bits=initial, seed=23, time_budget_s=0.2
    )
    second, second_energy, _ = feasible_simulated_annealing(
        model, workloads, nodes, initial_bits=initial, seed=23, time_budget_s=0.2
    )
    assert np.array_equal(first, second)
    assert first_energy == second_energy


def test_qubo_objective_weights_change_placement_objective():
    workloads, nodes, carbon = small_problem()
    candidates = build_candidates(workloads, nodes, carbon)
    balanced = build_qubo(candidates, workloads, nodes)
    carbon_first = build_qubo(
        candidates,
        workloads,
        nodes,
        carbon_weight=0.9,
        latency_weight=0.08,
        energy_weight=0.02,
    )
    assert not np.allclose(balanced.matrix, carbon_first.matrix)


def test_stable_energy_matches_matrix_up_to_constant_offset():
    workloads, nodes, carbon = small_problem()
    model = build_qubo(build_candidates(workloads, nodes, carbon), workloads, nodes)
    rng = np.random.default_rng(2026)
    offsets = []
    for _ in range(128):
        vector = rng.integers(0, 2, size=len(model.labels), dtype=np.int8)
        offsets.append(model.energy(vector) - float(vector @ model.matrix @ vector))
    assert np.ptp(offsets) < 1e-8


def test_trace_rational_quanta_encode_a_feasible_warm_start_without_penalty():
    from caqis.engine import _encode_feasible_warm_start
    from caqis.policies import carbon_aware_greedy

    cpu_quantum = 1 / 65
    memory_quantum = 1 / 1125
    workloads = [
        Workload("w1", cpu_quantum * 8, memory_quantum * 64, 5.0, {"n1": 1.0}),
        Workload("w2", cpu_quantum * 20, memory_quantum * 128, 5.0, {"n1": 1.0}),
    ]
    nodes = [EdgeNode("n1", "a", 4.0, 16.0, 5.0, 20.0)]
    carbon = CarbonSignal({"a": 200.0})
    candidates = build_candidates(workloads, nodes, carbon)
    model = build_qubo(
        candidates,
        workloads,
        nodes,
        cpu_quantum_cores=cpu_quantum,
        memory_quantum_gb=memory_quantum,
    )
    greedy = carbon_aware_greedy(workloads, nodes, carbon)
    bits = _encode_feasible_warm_start(
        model,
        greedy,
        workloads,
        nodes,
        cpu_quantum_cores=cpu_quantum,
        memory_quantum_gb=memory_quantum,
    )
    selected_cost = sum(item.normalized_cost for item in greedy.placements)
    assert np.isclose(model.energy(bits), selected_cost)
