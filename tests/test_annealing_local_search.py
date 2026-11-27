from caqis.annealing import deterministic_feasible_local_search, feasible_simulated_annealing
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


def test_local_search_finds_coordinated_relocation_not_direct_swap():
    from caqis.models import SchedulePlan

    workloads = [
        Workload("flex", 1.0, 1.0, 10.0, {"a": 1.0, "b": 1.0}),
        Workload("blocker", 1.0, 1.0, 10.0, {"b": 1.0, "c": 1.0}),
    ]
    nodes = [
        EdgeNode("a", "dirty", 1.0, 1.0, 5.0, 20.0),
        EdgeNode("b", "clean", 1.0, 1.0, 5.0, 20.0),
        EdgeNode("c", "mid", 1.0, 1.0, 5.0, 20.0),
    ]
    signal = CarbonSignal({"dirty": 500.0, "clean": 100.0, "mid": 200.0})
    raw = build_candidates(workloads, nodes, signal)
    initial_plan = SchedulePlan(
        policy_name="manual-warm-start",
        placements=[
            next(item for item in raw["flex"] if item.node_id == "a"),
            next(item for item in raw["blocker"] if item.node_id == "b"),
        ],
    )
    model = build_qubo(raw, workloads, nodes, cpu_quantum_cores=0.01, memory_quantum_gb=0.01)
    initial = _encode_feasible_warm_start(
        model,
        initial_plan,
        workloads,
        nodes,
        cpu_quantum_cores=0.01,
        memory_quantum_gb=0.01,
    )
    before = model.energy(initial)
    bits, energy, _ = deterministic_feasible_local_search(
        model,
        workloads,
        nodes,
        initial_bits=initial,
        cpu_quantum_cores=0.01,
        memory_quantum_gb=0.01,
        max_iterations=5,
        time_budget_s=0.5,
    )
    plan = model.decode(bits, policy_name="two-relocation-test")
    assert energy < before
    assert {item.workload_id: item.node_id for item in plan.placements} == {
        "flex": "b",
        "blocker": "c",
    }
    assert validate_plan(plan, workloads, nodes, signal) == []


def test_three_way_neighborhood_preserves_feasibility_and_reproducibility():
    model, workloads, nodes, signal, initial = make_problem()
    first, first_energy, _ = feasible_simulated_annealing(
        model,
        workloads,
        nodes,
        initial_bits=initial,
        seed=123,
        time_budget_s=0.05,
        max_sweeps=200,
        cpu_quantum_cores=0.01,
        memory_quantum_gb=0.01,
        enable_three_way_moves=True,
    )
    second, second_energy, _ = feasible_simulated_annealing(
        model,
        workloads,
        nodes,
        initial_bits=initial,
        seed=123,
        time_budget_s=0.05,
        max_sweeps=200,
        cpu_quantum_cores=0.01,
        memory_quantum_gb=0.01,
        enable_three_way_moves=True,
    )
    plan = model.decode(first, policy_name="three-way-test")
    assert first_energy <= model.energy(initial) + 1e-9
    assert abs(model.energy(first) - first_energy) < 1e-9
    assert (first == second).all()
    assert first_energy == second_energy
    assert validate_plan(plan, workloads, nodes, signal) == []
    assert not plan.unassigned
