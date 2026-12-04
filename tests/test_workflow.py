import pytest

from caqis.models import CarbonSignal, EdgeNode, Workload
from caqis.workflow import NetworkLink, WorkflowTask, schedule_cross_workflows


def fixture():
    node = EdgeNode("edge", "zone", 4.0, 8.0, 5.0, 25.0)
    carbon = CarbonSignal({"zone": 300.0})
    link = NetworkLink("shared", 8.0)
    return [node], carbon, [link]


def task(task_id, *, dependencies=(), data_mb=0.0, path=(), runtime=2.0, deadline=40.0):
    workload = Workload(
        task_id, 0.5, 0.5, deadline, {"edge": runtime}
    )
    return WorkflowTask(
        task_id, "workflow-" + task_id, workload,
        tuple(dependencies), tuple(path), data_mb
    )


def test_shared_link_serializes_competing_workflow_transfers():
    nodes, carbon, links = fixture()
    tasks = [
        task("a", data_mb=8.0, path=("shared",)),
        task("b", data_mb=8.0, path=("shared",)),
    ]

    plan = schedule_cross_workflows(tasks, nodes, carbon, links)
    starts = sorted(item.transfer_start_s for item in plan.scheduled)

    assert starts == [0.0, 8.0]
    assert plan.makespan_s == 18.0
    assert not plan.unassigned


def test_dependent_task_cannot_start_before_parent_finishes():
    nodes, carbon, links = fixture()
    tasks = [
        task("parent", runtime=3.0),
        task("child", dependencies=("parent",), runtime=1.0),
    ]

    plan = schedule_cross_workflows(tasks, nodes, carbon, links)
    by_id = {item.task_id: item for item in plan.scheduled}

    assert by_id["child"].compute_start_s >= by_id["parent"].finish_s
    assert len(plan.scheduled) == 2


def test_cycle_in_workflow_dependencies_is_rejected():
    nodes, carbon, links = fixture()
    tasks = [
        task("a", dependencies=("b",)),
        task("b", dependencies=("a",)),
    ]

    with pytest.raises(ValueError, match="cycle"):
        schedule_cross_workflows(tasks, nodes, carbon, links)


def test_transfer_that_misses_deadline_is_left_unassigned():
    nodes, carbon, links = fixture()
    tasks = [task("late", data_mb=8.0, path=("shared",), deadline=5.0)]

    plan = schedule_cross_workflows(tasks, nodes, carbon, links)

    assert not plan.scheduled
    assert "late" in plan.unassigned


def test_unknown_network_link_is_rejected():
    nodes, carbon, links = fixture()
    tasks = [task("bad", data_mb=1.0, path=("missing",))]

    with pytest.raises(ValueError, match="unknown links"):
        schedule_cross_workflows(tasks, nodes, carbon, links)


def test_positive_transfer_requires_a_network_path():
    with pytest.raises(ValueError, match="network_path"):
        task("bad", data_mb=1.0)
