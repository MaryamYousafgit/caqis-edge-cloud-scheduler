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
    plan = hybrid_schedule(
        workloads, nodes, carbon, seed=3, time_budget_s=1.0, max_sweeps=500
    )
    assert plan.policy_name in {
        "caqis_feasible_qubo_annealing",
        "caqis_unseeded_qubo_annealing",
        "caqis_classical_fallback",
    }
    assert plan.solver_time_ms is not None or plan.fallback_reason is not None
    assert not (set(plan.unassigned) & {item.workload_id for item in plan.placements})


def test_hybrid_scheduler_uses_classical_fallback_on_invalid_budget():
    workloads, nodes, carbon = setup_problem()
    plan = hybrid_schedule(workloads, nodes, carbon, time_budget_s=0)
    assert plan.policy_name == "caqis_classical_fallback"
    assert "time budget" in plan.fallback_reason
    assert len(plan.placements) == len(workloads)
