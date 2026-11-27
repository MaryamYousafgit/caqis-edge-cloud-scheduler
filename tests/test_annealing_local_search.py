from caqis.annealing import deterministic_feasible_local_search
from caqis.candidates import build_candidates, validate_plan
from caqis.engine import _encode_feasible_warm_start
from caqis.models import CarbonSignal, EdgeNode, Workload
from caqis.policies import carbon_aware_greedy
from caqis.qubo import build_qubo


def make_problem():
    workloads = [
        Workload("w1", 1.0, 1.0, 10.0, {"n1": 1.0, "n2": 1.0}),
        Workload("w2", 1.0, 1.0, 10.0, {"n1": 1.0, "n2": 1.0}),
        Workload("w3", 1.0, 1.0, 10.0, {"n1": 1.0, "n2": 1.0}),
    ]
    nodes = [
        EdgeNode("n1", "r1", 2.0, 2.0, 5.0, 20.0),
        EdgeNode("n2", "r2", 2.0, 2.0, 5.0, 20.0),
    ]
    signal = CarbonSignal({"r1": 500.0, "r2": 100.0})
    candidates = build_candidates(workloads, nodes, signal)
    model = build_qubo(candidates, workloads, nodes, cpu_quantum_cores=0.01, memory_quantum_gb=0.01)
    greedy = carbon_aware_greedy(workloads, nodes, signal)
    bits = _encode_feasible_warm_start(
        model, greedy, workloads, nodes, cpu_quantum_cores=0.01, memory_quantum_gb=0.01
    )
    return model, workloads, nodes, signal, bits


def test_local_search_never_increases_qubo_energy_and_is_feasible():
    model, workloads, nodes, signal, initial = make_problem()
    initial_energy = model.energy(initial)
    bits, energy, _ = deterministic_feasible_local_search(
        model,
        workloads,
        nodes,
        initial_bits=initial,
        cpu_quantum_cores=0.01,
        memory_quantum_gb=0.01,
        max_iterations=10,
        time_budget_s=0.2,
    )
    plan = model.decode(bits, policy_name="local-search-test")
    assert energy <= initial_energy + 1e-9
    assert abs(model.energy(bits) - energy) < 1e-9
    assert validate_plan(plan, workloads, nodes, signal) == []
    assert not plan.unassigned


def test_local_search_is_deterministic_for_identical_input():
    model, workloads, nodes, _, initial = make_problem()
    first, first_energy, _ = deterministic_feasible_local_search(
        model,
        workloads,
        nodes,
        initial_bits=initial,
        cpu_quantum_cores=0.01,
        memory_quantum_gb=0.01,
        max_iterations=10,
        time_budget_s=0.2,
    )
    second, second_energy, _ = deterministic_feasible_local_search(
        model,
        workloads,
        nodes,
        initial_bits=initial,
        cpu_quantum_cores=0.01,
        memory_quantum_gb=0.01,
        max_iterations=10,
        time_budget_s=0.2,
    )
    assert (first == second).all()
    assert first_energy == second_energy
