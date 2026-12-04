import numpy as np
import pytest

from caqis.annealing import simulated_annealing
from caqis.models import CarbonSignal, EdgeNode, Workload
from caqis.time_qubo import build_time_expanded_qubo
from caqis.workflow import NetworkLink, WorkflowTask


def _small_model():
    node = EdgeNode("edge", "r", 2, 4, 5, 20)
    carbon = CarbonSignal({"r": 300})
    tasks = [
        WorkflowTask("a", "wf-a", Workload("a", 1, 1, 20, {"edge": 2})),
        WorkflowTask("b", "wf-b", Workload("b", 1, 1, 20, {"edge": 2})),
    ]
    return build_time_expanded_qubo(
        tasks, [node], carbon, [], slot_seconds=1, horizon_seconds=2
    )


def test_time_expanded_options_respect_dependency_and_shared_link():
    node = EdgeNode("edge", "r", 2, 4, 5, 20)
    carbon = CarbonSignal({"r": 300})
    link = NetworkLink("shared", 8)
    tasks = [
        WorkflowTask(
            "a", "wf-a", Workload("a", 1, 1, 20, {"edge": 2}),
            network_path=("shared",), input_data_mb=1
        ),
        WorkflowTask(
            "b", "wf-b", Workload("b", 1, 1, 20, {"edge": 2}),
            network_path=("shared",), input_data_mb=1
        ),
    ]
    model = build_time_expanded_qubo(
        tasks, [node], carbon, [link], slot_seconds=1, horizon_seconds=10
    )
    assert model.options
    assert model.conflicts
    assert len(model.labels) >= len(model.options)
    assert np.isfinite(model.energy(np.zeros(len(model.labels), dtype=np.int8)))


def test_time_expanded_rejects_task_with_no_feasible_option():
    node = EdgeNode("edge", "r", 1, 1, 5, 20)
    task = WorkflowTask("a", "wf", Workload("a", 2, 1, 5, {"edge": 1}))
    with pytest.raises(ValueError, match="no feasible time option"):
        build_time_expanded_qubo([task], [node], CarbonSignal({"r": 300}), [])


def test_time_expanded_small_model_has_exactly_one_penalty():
    model = _small_model()
    assignment_constraints = model.constraints[:len(model.task_ids)]
    assert len(assignment_constraints) == len(model.task_ids)
    for terms, target in assignment_constraints:
        assert target == 1
        assert all(i < len(model.options) for i, _ in terms)
        assert len(terms) == 1


def test_matrix_representation_matches_direct_energy_for_every_small_state():
    model = _small_model()
    matrix, offset = model.matrix_and_offset()
    assert matrix.shape == (len(model.labels), len(model.labels))
    assert np.allclose(matrix, matrix.T)
    rng = np.random.default_rng(19)
    states = [np.zeros(len(model.labels), dtype=np.int8)]
    states.extend(
        rng.integers(0, 2, size=len(model.labels), dtype=np.int8)
        for _ in range(256)
    )
    for bits in states:
        assert model.energy(bits) == pytest.approx(
            float(bits @ matrix @ bits + offset)
        )


def test_energy_and_decoder_reject_non_binary_states():
    model = _small_model()
    invalid = np.zeros(len(model.labels), dtype=float)
    invalid[0] = 0.5
    with pytest.raises(ValueError, match="binary"):
        model.energy(invalid)
    with pytest.raises(ValueError, match="binary"):
        model.decode(invalid)



def test_existing_simulated_annealer_accepts_time_expanded_model():
    model = _small_model()
    bits, energy, elapsed_ms = simulated_annealing(
        model, seed=7, time_budget_s=0.02, max_sweeps=20
    )
    assert bits.shape == (len(model.labels),)
    assert np.isin(bits, (0, 1)).all()
    assert energy == pytest.approx(model.energy(bits))
    assert elapsed_ms >= 0


from caqis.time_qubo import validate_time_schedule


def _validation_case(*, node_cpu=2, with_link=False, dependent=False):
    node = EdgeNode("edge", "r", node_cpu, 4, 5, 20)
    carbon = CarbonSignal({"r": 300})
    links = [NetworkLink("shared", 8)] if with_link else []
    tasks = [
        WorkflowTask(
            "a", "wf-a", Workload("a", 1, 1, 20, {"edge": 2}),
            network_path=("shared",) if with_link else (),
            input_data_mb=1 if with_link else 0,
        ),
        WorkflowTask(
            "b", "wf-b", Workload("b", 1, 1, 20, {"edge": 2}),
            dependencies=("a",) if dependent else (),
            network_path=("shared",) if with_link else (),
            input_data_mb=1 if with_link else 0,
        ),
    ]
    model = build_time_expanded_qubo(
        tasks, [node], carbon, links, slot_seconds=1, horizon_seconds=10
    )
    return model, tasks, [node], links


def _option(model, task_id, start_slot):
    return next(
        option for option in model.options
        if option.task_id == task_id and option.start_slot == start_slot
    )


def test_independent_validator_accepts_feasible_sequential_schedule():
    model, tasks, nodes, links = _validation_case()
    selected = {"a": _option(model, "a", 0), "b": _option(model, "b", 2)}
    assert validate_time_schedule(model, selected, tasks, nodes, links) == ()


def test_independent_validator_detects_missing_task():
    model, tasks, nodes, links = _validation_case()
    selected = {"a": _option(model, "a", 0)}
    violations = validate_time_schedule(model, selected, tasks, nodes, links)
    assert any("task b has no selected option" in item for item in violations)


def test_independent_validator_detects_dependency_violation():
    model, tasks, nodes, links = _validation_case(dependent=True)
    selected = {"a": _option(model, "a", 0), "b": _option(model, "b", 0)}
    violations = validate_time_schedule(model, selected, tasks, nodes, links)
    assert any("starts before dependency a finishes" in item for item in violations)


def test_independent_validator_detects_shared_link_overlap():
    model, tasks, nodes, links = _validation_case(with_link=True)
    selected = {"a": _option(model, "a", 0), "b": _option(model, "b", 0)}
    violations = validate_time_schedule(model, selected, tasks, nodes, links)
    assert any("overlap on shared link" in item for item in violations)


def test_independent_validator_detects_node_capacity_overload():
    model, tasks, nodes, links = _validation_case(node_cpu=1.5)
    selected = {"a": _option(model, "a", 0), "b": _option(model, "b", 0)}
    violations = validate_time_schedule(model, selected, tasks, nodes, links)
    assert any("CPU capacity exceeded" in item for item in violations)


def test_annealer_result_is_checked_by_independent_validator():
    node = EdgeNode("edge", "r", 2, 4, 5, 20)
    carbon = CarbonSignal({"r": 300})
    tasks = [
        WorkflowTask("a", "wf-a", Workload("a", 1, 1, 20, {"edge": 2})),
        WorkflowTask("b", "wf-b", Workload("b", 1, 1, 20, {"edge": 2})),
    ]
    model = build_time_expanded_qubo(
        tasks, [node], carbon, [], slot_seconds=1, horizon_seconds=2
    )
    bits, _, _ = simulated_annealing(
        model, seed=7, time_budget_s=0.05, max_sweeps=30
    )
    selected = model.decode(bits)
    assert validate_time_schedule(model, selected, tasks, [node], []) == ()


def test_tiny_qubo_minimum_matches_exhaustive_feasible_schedule_search():
    from itertools import product

    node = EdgeNode("tiny", "r", 0.5, 0.5, 2, 10)
    carbon = CarbonSignal({"r": 250})
    tasks = [
        WorkflowTask("x", "wf-x", Workload("x", 0.25, 0.25, 1, {"tiny": 1})),
        WorkflowTask("y", "wf-y", Workload("y", 0.25, 0.25, 1, {"tiny": 1})),
    ]
    model = build_time_expanded_qubo(
        tasks, [node], carbon, [], slot_seconds=1, horizon_seconds=1,
        penalty_weight=1000,
    )
    feasible_energies = []
    for state in product((0, 1), repeat=len(model.labels)):
        bits = np.asarray(state, dtype=np.int8)
        try:
            selected = model.decode(bits)
        except ValueError:
            continue
        if len(selected) != len(tasks):
            continue
        if validate_time_schedule(model, selected, tasks, [node], []):
            continue
        feasible_energies.append(model.energy(bits))

    assert feasible_energies
    best_state = min(
        product((0, 1), repeat=len(model.labels)),
        key=lambda state: model.energy(np.asarray(state, dtype=np.int8)),
    )
    best_bits = np.asarray(best_state, dtype=np.int8)
    best_schedule = model.decode(best_bits)
    assert validate_time_schedule(model, best_schedule, tasks, [node], []) == ()
    assert model.energy(best_bits) == pytest.approx(min(feasible_energies))


def test_feasible_schedule_encoding_sets_option_and_slack_bits():
    from caqis.time_qubo import encode_time_schedule

    model, tasks, nodes, links = _validation_case()
    selected = {"a": _option(model, "a", 0), "b": _option(model, "b", 2)}
    bits = encode_time_schedule(model, selected, tasks, nodes, links)
    assert model.decode(bits) == selected
    assert model.energy(bits) == pytest.approx(
        sum(option.carbon_gco2 for option in selected.values())
    )


def test_feasible_schedule_encoder_rejects_invalid_schedule():
    from caqis.time_qubo import encode_time_schedule

    model, tasks, nodes, links = _validation_case(dependent=True)
    selected = {"a": _option(model, "a", 0), "b": _option(model, "b", 0)}
    with pytest.raises(ValueError, match="cannot encode an infeasible schedule"):
        encode_time_schedule(model, selected, tasks, nodes, links)
from dataclasses import replace


def test_builder_rejects_duplicate_node_and_link_ids():
    node = EdgeNode("edge", "r", 2, 4, 5, 20)
    task = WorkflowTask("a", "wf", Workload("a", 1, 1, 20, {"edge": 2}))
    with pytest.raises(ValueError, match="node IDs must be unique"):
        build_time_expanded_qubo(
            [task], [node, node], CarbonSignal({"r": 300}), []
        )
    link = NetworkLink("shared", 8)
    linked_task = WorkflowTask(
        "b", "wf", Workload("b", 1, 1, 20, {"edge": 2}),
        network_path=("shared",), input_data_mb=1,
    )
    with pytest.raises(ValueError, match="link IDs must be unique"):
        build_time_expanded_qubo(
            [linked_task], [node], CarbonSignal({"r": 300}), [link, link]
        )


def test_builder_rejects_dependency_cycles():
    tasks = [
        WorkflowTask("a", "wf", Workload("a", 1, 1, 20, {"edge": 2}), ("b",)),
        WorkflowTask("b", "wf", Workload("b", 1, 1, 20, {"edge": 2}), ("a",)),
    ]
    with pytest.raises(ValueError, match="contain a cycle"):
        build_time_expanded_qubo(
            tasks, [EdgeNode("edge", "r", 2, 4, 5, 20)],
            CarbonSignal({"r": 300}), [],
        )


def test_validator_rejects_forged_option_not_in_qubo():
    model, tasks, nodes, links = _validation_case()
    valid = _option(model, "a", 0)
    forged = replace(valid, carbon_gco2=valid.carbon_gco2 + 1.0)
    selected = {"a": forged, "b": _option(model, "b", 2)}
    violations = validate_time_schedule(model, selected, tasks, nodes, links)
    assert any("not a candidate in this QUBO" in item for item in violations)


def test_validator_rejects_option_with_incorrect_compute_duration():
    model, tasks, nodes, links = _validation_case()
    valid = _option(model, "a", 0)
    forged = replace(valid, finish_slot=valid.finish_slot + 1)
    selected = {"a": forged, "b": _option(model, "b", 2)}
    violations = validate_time_schedule(model, selected, tasks, nodes, links)
    assert any("not a candidate in this QUBO" in item for item in violations)


def test_validator_rejects_model_built_for_different_task_set():
    model, tasks, nodes, links = _validation_case()
    other_task = WorkflowTask(
        "different", "wf", Workload("different", 1, 1, 20, {"edge": 2})
    )
    violations = validate_time_schedule(
        model, {"a": _option(model, "a", 0), "b": _option(model, "b", 2)},
        [tasks[0], other_task], nodes, links,
    )
    assert any("do not match supplied tasks" in item for item in violations)
def test_indexed_conflict_generation_matches_pairwise_reference():
    model, tasks, _, _ = _validation_case(with_link=True, dependent=True)
    task_map = {task.task_id: task for task in tasks}
    expected = set()
    for left_index, left in enumerate(model.options):
        left_task = task_map[left.task_id]
        for right_index in range(left_index + 1, len(model.options)):
            right = model.options[right_index]
            if left.task_id == right.task_id:
                continue
            right_task = task_map[right.task_id]
            precedence_conflict = (
                left.task_id in right_task.dependencies
                and right.transfer_start_slot < left.finish_slot
            ) or (
                right.task_id in left_task.dependencies
                and left.transfer_start_slot < right.finish_slot
            )
            shared_link_conflict = (
                bool(set(left.network_path) & set(right.network_path))
                and left.transfer_start_slot < right.transfer_end_slot
                and right.transfer_start_slot < left.transfer_end_slot
            )
            if precedence_conflict or shared_link_conflict:
                expected.add((left_index, right_index))
    assert set(model.conflicts) == expected
def test_shared_link_conflicts_do_not_penalize_alternative_options_of_same_task():
    nodes = [
        EdgeNode("edge", "r1", 2, 4, 5, 20),
        EdgeNode("cloud", "r2", 4, 8, 10, 40),
    ]
    task = WorkflowTask(
        "single", "wf",
        Workload(
            "single", 1, 1, 10, {"edge": 2, "cloud": 1},
            {"edge": 10, "cloud": 20},
        ),
        network_path=("shared",), input_data_mb=1,
    )
    model = build_time_expanded_qubo(
        [task], nodes, CarbonSignal({"r1": 100, "r2": 300}),
        [NetworkLink("shared", 8)], slot_seconds=1, horizon_seconds=10,
    )
    assert len(model.options) > 1
    assert model.conflicts == []


def test_feasible_local_search_reduces_carbon_without_violations():
    from caqis.time_qubo import refine_feasible_schedule

    nodes = [
        EdgeNode("edge", "low", 2, 4, 5, 15),
        EdgeNode("cloud", "high", 4, 8, 5, 15),
    ]
    carbon = CarbonSignal({"low": 25, "high": 400})
    task = WorkflowTask(
        "job", "wf",
        Workload(
            "job", 1, 1, 10, {"edge": 9, "cloud": 2},
            {"edge": 10, "cloud": 10},
        ),
    )
    model = build_time_expanded_qubo(
        [task], nodes, carbon, [], slot_seconds=1, horizon_seconds=10,
    )
    initial = {"job": next(
        option for option in model.options if option.node_id == "cloud"
    )}
    refined = refine_feasible_schedule(
        model, initial, [task], nodes, [],
    )
    assert refined["job"].node_id == "edge"
    assert refined["job"].carbon_gco2 < initial["job"].carbon_gco2
    assert validate_time_schedule(model, refined, [task], nodes, []) == ()


def test_feasible_local_search_rejects_invalid_seed():
    from caqis.time_qubo import refine_feasible_schedule

    model, tasks, nodes, links = _validation_case()
    with pytest.raises(ValueError, match="initial schedule must be feasible"):
        refine_feasible_schedule(model, {"a": _option(model, "a", 0)}, tasks, nodes, links)


def test_feasible_local_search_requires_positive_pass_limit():
    from caqis.time_qubo import refine_feasible_schedule

    model, tasks, nodes, links = _validation_case()
    selected = {"a": _option(model, "a", 0), "b": _option(model, "b", 2)}
    with pytest.raises(ValueError, match="at least one"):
        refine_feasible_schedule(
            model, selected, tasks, nodes, links, max_passes=0
        )
