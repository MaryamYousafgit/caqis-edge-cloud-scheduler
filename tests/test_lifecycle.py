"""Unit tests for deferred-work lifecycle accounting."""

from caqis.lifecycle import run_lifecycle
from caqis.models import SchedulePlan
from caqis.scenarios import generate_scenario


def test_deferred_job_retries_and_completes_next_epoch():
    scenario = generate_scenario(workload_count=1, seed=8)
    workload = scenario.workloads[0]
    arrivals = [[workload], []]
    calls = {"epoch": 0}

    def scheduler(workloads, nodes, carbon, epoch):
        calls["epoch"] += 1
        if epoch == 0:
            return SchedulePlan(policy_name="test", unassigned={workload.workload_id: "capacity"})
        from caqis.policies import carbon_aware_greedy

        return carbon_aware_greedy(workloads, nodes, carbon)

    result = run_lifecycle(
        policy_name="test",
        scheduler=scheduler,
        nodes=scenario.nodes,
        carbon_base=scenario.carbon_signal,
        arrivals_by_epoch=arrivals,
        max_epochs=2,
        max_deferrals=1,
    )
    rec = result.records[0]
    assert rec.status == "completed"
    assert rec.attempts == 2
    assert rec.deferrals == 1
    assert rec.completed_epoch == 1
    assert rec.time_to_service_epochs == 2
    assert result.summary()["completed"] == 1
    assert result.summary()["expired"] == 0
    assert calls["epoch"] == 2


def test_job_expires_after_retry_budget():
    scenario = generate_scenario(workload_count=1, seed=9)
    workload = scenario.workloads[0]

    def never_schedule(workloads, nodes, carbon, epoch):
        return SchedulePlan(policy_name="test", unassigned={workload.workload_id: "capacity"})

    result = run_lifecycle(
        policy_name="test",
        scheduler=never_schedule,
        nodes=scenario.nodes,
        carbon_base=scenario.carbon_signal,
        arrivals_by_epoch=[[workload], []],
        max_epochs=2,
        max_deferrals=1,
    )
    assert result.records[0].status == "expired"
    assert result.records[0].deferrals == 2
    assert result.records[0].expired_epoch == 1
    assert result.summary()["expired"] == 1


def test_queue_aging_reduces_effective_deadline_and_carbon_changes():
    scenario = generate_scenario(workload_count=1, seed=11)
    workload = scenario.workloads[0]
    observed_deadlines = []
    observed_carbon = []

    def defer_first_epoch(workloads, nodes, carbon, epoch):
        observed_deadlines.append(workloads[0].deadline_s)
        observed_carbon.append(carbon.intensity_gco2_kwh_by_region["zone-a"])
        if epoch == 0:
            return SchedulePlan(policy_name="test", unassigned={workload.workload_id: "capacity"})
        from caqis.policies import carbon_aware_greedy

        return carbon_aware_greedy(workloads, nodes, carbon)

    run_lifecycle(
        policy_name="test",
        scheduler=defer_first_epoch,
        nodes=scenario.nodes,
        carbon_base=scenario.carbon_signal,
        arrivals_by_epoch=[[workload], []],
        max_epochs=2,
        max_deferrals=1,
    )
    assert observed_deadlines[1] < observed_deadlines[0]
    assert observed_carbon[0] != observed_carbon[1]


def test_duplicate_workload_ids_rejected():
    scenario = generate_scenario(workload_count=1, seed=10)
    workload = scenario.workloads[0]

    def empty_scheduler(workloads, nodes, carbon, epoch):
        return SchedulePlan(policy_name="test")

    try:
        run_lifecycle(
            policy_name="test",
            scheduler=empty_scheduler,
            nodes=scenario.nodes,
            carbon_base=scenario.carbon_signal,
            arrivals_by_epoch=[[workload], [workload]],
            max_epochs=2,
        )
    except ValueError as exc:
        assert "duplicate workload id" in str(exc)
    else:
        raise AssertionError("duplicate IDs should raise ValueError")
