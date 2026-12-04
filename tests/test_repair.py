from caqis.models import EdgeNode, PlacementCandidate, SchedulePlan, Workload
from caqis.repair import repair_incomplete_plan


def test_repair_inserts_deferred_workload_when_capacity_is_available():
    workloads = [
        Workload("already", 1.0, 1.0, 5.0, {"n1": 1.0}),
        Workload("waiting", 1.0, 1.0, 5.0, {"n2": 1.0}),
    ]
    nodes = [
        EdgeNode("n1", "r1", 1.0, 1.0, 5.0, 20.0),
        EdgeNode("n2", "r2", 1.0, 1.0, 5.0, 20.0),
    ]
    candidates = {
        "already": [PlacementCandidate("already", "n1", 1.0, 100.0, 100.0)],
        "waiting": [PlacementCandidate("waiting", "n2", 1.0, 10.0, 10.0)],
    }
    plan = SchedulePlan(
        policy_name="test",
        placements=[candidates["already"][0]],
        unassigned={"waiting": "optimizer deferred workload"},
    )

    repaired = repair_incomplete_plan(plan, candidates, workloads, nodes)

    assert {item.workload_id for item in repaired.placements} == {"already", "waiting"}
    assert not repaired.unassigned
    assert len(plan.placements) == 1  # input remains unchanged


def test_repair_uses_one_relocation_to_place_a_more_valuable_waiting_job():
    workloads = [
        Workload("flexible", 1.0, 1.0, 5.0, {"n1": 1.0, "n2": 1.0}),
        Workload("n1_only", 1.0, 1.0, 5.0, {"n1": 1.0}),
    ]
    nodes = [
        EdgeNode("n1", "r1", 1.0, 1.0, 5.0, 20.0),
        EdgeNode("n2", "r2", 1.0, 1.0, 5.0, 20.0),
    ]
    incumbent = PlacementCandidate("flexible", "n1", 1.0, 100.0, 100.0)
    waiting_option = PlacementCandidate("n1_only", "n1", 1.0, 1.0, 1.0)
    alternative = PlacementCandidate("flexible", "n2", 1.0, 1.0, 1.0)
    candidates = {
        "flexible": [incumbent, alternative],
        "n1_only": [waiting_option],
    }
    plan = SchedulePlan(
        policy_name="test",
        placements=[incumbent],
        unassigned={"n1_only": "optimizer deferred workload"},
    )

    repaired = repair_incomplete_plan(plan, candidates, workloads, nodes)

    assignment = {item.workload_id: item.node_id for item in repaired.placements}
    assert assignment == {"n1_only": "n1", "flexible": "n2"}
    assert not repaired.unassigned


def test_repair_rejects_non_positive_penalty_scale():
    import pytest

    with pytest.raises(ValueError, match="scale must be positive"):
        repair_incomplete_plan(SchedulePlan("test"), {}, [], [], rejection_penalty_scale=0)


def test_repair_preserves_deferral_when_no_valid_relocation_exists():
    workloads = [
        Workload("incumbent", 1.0, 1.0, 5.0, {"n1": 1.0}),
        Workload("waiting", 1.0, 1.0, 5.0, {"n1": 1.0}),
    ]
    nodes = [EdgeNode("n1", "r1", 1.0, 1.0, 5.0, 20.0)]
    incumbent = PlacementCandidate("incumbent", "n1", 1.0, 1.0, 1.0)
    waiting_option = PlacementCandidate("waiting", "n1", 1.0, 1.0, 1.0)
    plan = SchedulePlan(
        policy_name="test",
        placements=[incumbent],
        unassigned={"waiting": "no feasible placement"},
    )

    repaired = repair_incomplete_plan(
        plan,
        {"incumbent": [incumbent], "waiting": [waiting_option]},
        workloads,
        nodes,
    )

    assert {item.workload_id for item in repaired.placements} == {"incumbent"}
    assert repaired.unassigned == {"waiting": "no feasible placement"}
