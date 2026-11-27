from caqis.candidates import build_candidates, estimate_candidate, validate_plan
from caqis.models import CarbonSignal, EdgeNode, SchedulePlan, Workload


def fixture():
    workload = Workload(
        workload_id="task-1",
        cpu_cores=1.0,
        memory_gb=1.0,
        deadline_s=2.0,
        runtime_s_by_node={"edge-a": 1.0, "cloud-b": 2.0},
        network_latency_ms_by_node={"edge-a": 10.0, "cloud-b": 200.0},
    )
    nodes = [
        EdgeNode("edge-a", "zone-a", 2.0, 4.0, 8.0, 20.0),
        EdgeNode("cloud-b", "zone-b", 8.0, 16.0, 40.0, 100.0),
    ]
    carbon = CarbonSignal({"zone-a": 400.0, "zone-b": 100.0})
    return workload, nodes, carbon


def test_candidate_estimates_energy_and_carbon():
    workload, nodes, carbon = fixture()
    candidate = estimate_candidate(workload, nodes[0], carbon)
    assert candidate is not None
    assert candidate.completion_latency_ms == 1010.0
    assert candidate.estimated_energy_kwh > 0
    assert candidate.estimated_carbon_gco2 > 0


def test_deadline_filter_rejects_slow_remote_node():
    workload, nodes, carbon = fixture()
    candidates = build_candidates([workload], nodes, carbon)
    assert [item.node_id for item in candidates["task-1"]] == ["edge-a"]


def test_validator_detects_duplicate_assignment():
    workload, nodes, carbon = fixture()
    candidate = estimate_candidate(workload, nodes[0], carbon)
    plan = SchedulePlan(policy_name="test", placements=[candidate, candidate])
    errors = validate_plan(plan, [workload], nodes, carbon)
    assert any("duplicate assignment" in error for error in errors)


def test_validator_accepts_feasible_plan():
    workload, nodes, carbon = fixture()
    candidate = estimate_candidate(workload, nodes[0], carbon)
    plan = SchedulePlan(policy_name="test", placements=[candidate])
    assert validate_plan(plan, [workload], nodes, carbon) == []
