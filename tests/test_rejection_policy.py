from caqis.engine import hybrid_schedule
from caqis.genetic import genetic_algorithm
from caqis.milp import milp_reference
from caqis.models import CarbonSignal, EdgeNode, Workload
from caqis.rejection import rejection_penalty


def overloaded_priority_case():
    workloads = [
        Workload(
            "critical",
            0.75,
            0.75,
            5.0,
            {"edge": 1.0},
            workload_class="safety_critical",
        ),
        Workload(
            "batch",
            0.75,
            0.75,
            5.0,
            {"edge": 1.0},
            workload_class="batch",
        ),
    ]
    nodes = [EdgeNode("edge", "region", 1.0, 1.0, 5.0, 20.0)]
    carbon = CarbonSignal({"region": 200.0})
    return workloads, nodes, carbon


def assert_critical_workload_is_protected(plan):
    assert {item.workload_id for item in plan.placements} == {"critical"}
    assert plan.unassigned["batch"] == "optimizer deferred workload (rejection penalty)"


def test_rejection_penalty_protects_critical_and_urgent_work():
    workloads, _, _ = overloaded_priority_case()
    critical, batch = workloads
    assert rejection_penalty(critical) > rejection_penalty(batch)


def test_genetic_algorithm_uses_explicit_priority_aware_rejection():
    workloads, nodes, carbon = overloaded_priority_case()
    plan = genetic_algorithm(
        workloads,
        nodes,
        carbon,
        seed=21,
        population_size=32,
        generations=80,
    )
    assert_critical_workload_is_protected(plan)


def test_milp_reference_uses_explicit_priority_aware_rejection():
    workloads, nodes, carbon = overloaded_priority_case()
    plan = milp_reference(workloads, nodes, carbon, time_limit_s=5.0)
    assert_critical_workload_is_protected(plan)


def test_caqis_annealing_can_choose_an_explicit_rejection():
    workloads, nodes, carbon = overloaded_priority_case()
    plan = hybrid_schedule(
        workloads,
        nodes,
        carbon,
        seed=21,
        time_budget_s=0.25,
        max_sweeps=500,
        enable_local_search=False,
    )
    assert_critical_workload_is_protected(plan)
    assert plan.fallback_reason is None
