from caqis.candidates import validate_plan
from caqis.engine import hybrid_schedule
from caqis.models import CarbonSignal, EdgeNode, Workload


def setup_problem():
    workloads = [
        Workload("one", 1.0, 1.0, 5.0, {"edge": 1.0, "cloud": 2.0}),
        Workload("two", 1.0, 1.0, 5.0, {"edge": 1.0, "cloud": 2.0}),
    ]
    nodes = [
        EdgeNode("edge", "region-a", 1.0, 1.0, 5.0, 20.0),
        EdgeNode("cloud", "region-b", 2.0, 2.0, 8.0, 30.0),
    ]
    carbon = CarbonSignal({"region-a": 450.0, "region-b": 120.0})
    return workloads, nodes, carbon


def test_hybrid_scheduler_returns_valid_plan():
    workloads, nodes, carbon = setup_problem()
    plan = hybrid_schedule(workloads, nodes, carbon, seed=3, time_budget_s=1.0, max_sweeps=500)
    assert plan.policy_name in {
        "caqis_feasible_qubo_annealing",
        "caqis_classical_fallback",
    }
    assert plan.solver_time_ms is not None or plan.fallback_reason is not None
    assert not (set(plan.unassigned) & {item.workload_id for item in plan.placements})
    if plan.policy_name == "caqis_feasible_qubo_annealing":
        assert plan.solver_objective == sum(item.normalized_cost for item in plan.placements)
        assert plan.qubo_energy is not None


def test_hybrid_scheduler_uses_classical_fallback_on_invalid_budget():
    workloads, nodes, carbon = setup_problem()
    plan = hybrid_schedule(workloads, nodes, carbon, time_budget_s=0)
    assert plan.policy_name == "caqis_classical_fallback"
    assert "time budget" in plan.fallback_reason
    assert len(plan.placements) == len(workloads)


def test_hybrid_scheduler_can_reassign_a_greedy_partial_warm_start():
    from caqis.policies import carbon_aware_greedy

    workloads = [
        Workload("a-flex", 1.0, 1.0, 5.0, {"n1": 1.0, "n2": 1.0}),
        Workload("b-n1-only", 1.0, 1.0, 5.0, {"n1": 1.0}),
    ]
    nodes = [
        EdgeNode("n1", "clean", 1.0, 1.0, 5.0, 20.0),
        EdgeNode("n2", "dirty", 1.0, 1.0, 5.0, 20.0),
    ]
    carbon = CarbonSignal({"clean": 100.0, "dirty": 500.0})

    greedy = carbon_aware_greedy(workloads, nodes, carbon)
    assert len(greedy.placements) == 1
    assert len(greedy.unassigned) == 1

    plan = hybrid_schedule(workloads, nodes, carbon, seed=7, time_budget_s=0.5, max_sweeps=500)

    assert plan.policy_name == "caqis_feasible_qubo_annealing"
    assert len(plan.placements) == 2
    assert not plan.unassigned
    assert validate_plan(plan, workloads, nodes, carbon) == []


def test_hybrid_scheduler_supports_deterministic_multiple_restarts():
    workloads, nodes, carbon = setup_problem()
    first = hybrid_schedule(
        workloads,
        nodes,
        carbon,
        seed=17,
        time_budget_s=0.2,
        annealing_restarts=2,
        local_search_time_budget_s=0.0,
    )
    second = hybrid_schedule(
        workloads,
        nodes,
        carbon,
        seed=17,
        time_budget_s=0.2,
        annealing_restarts=2,
        local_search_time_budget_s=0.0,
    )
    assert first.policy_name == second.policy_name
    assert [(p.workload_id, p.node_id) for p in first.placements] == [
        (p.workload_id, p.node_id) for p in second.placements
    ]
    assert first.solver_objective == second.solver_objective


def test_hybrid_scheduler_rejects_zero_restarts_with_fallback():
    workloads, nodes, carbon = setup_problem()
    plan = hybrid_schedule(workloads, nodes, carbon, annealing_restarts=0)
    assert plan.policy_name == "caqis_classical_fallback"
    assert "annealing_restarts" in plan.fallback_reason

def test_hybrid_scheduler_optional_assignment_repair_returns_valid_plan():
    workloads, nodes, carbon = setup_problem()
    plan = hybrid_schedule(
        workloads,
        nodes,
        carbon,
        seed=11,
        time_budget_s=0.2,
        enable_assignment_repair=True,
    )
    assert validate_plan(plan, workloads, nodes, carbon) == []
