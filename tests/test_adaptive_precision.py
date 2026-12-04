import itertools

import pytest

from caqis.adaptive_precision import (
    certify_quantized_placement,
    conservative_units,
    selectively_refine_blocked_resources,
)
from caqis.models import EdgeNode, Workload


def test_conservative_integer_certificate_implies_original_feasibility():
    values = [0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0]
    for quantum, capacity, demands in itertools.product(
        [0.125, 0.25, 0.5], values, itertools.product(values, repeat=2)
    ):
        units = sum(conservative_units(demand, capacity, quantum)[0] for demand in demands)
        capacity_units = conservative_units(0.0, capacity, quantum)[1]
        if units <= capacity_units:
            assert sum(demands) <= capacity + 1e-9


def test_refines_only_the_resource_that_blocks_a_real_feasible_placement():
    workloads = [
        Workload("w1", 0.51, 0.25, 5.0, {"n1": 1.0}),
        Workload("w2", 0.49, 0.25, 5.0, {"n1": 1.0}),
    ]
    nodes = [EdgeNode("n1", "r", 1.0, 1.0, 2.0, 5.0)]
    placements = {"w1": "n1", "w2": "n1"}
    quanta = {("n1", "cpu"): 0.5, ("n1", "memory"): 0.5}
    refined, blocked = selectively_refine_blocked_resources(
        workloads, nodes, placements, quanta
    )
    assert blocked == [("n1", "cpu")]
    assert refined[("n1", "cpu")] == 0.25
    assert refined[("n1", "memory")] == 0.5


def test_does_not_refine_a_continuously_infeasible_placement():
    workloads = [Workload("w1", 1.1, 0.5, 5.0, {"n1": 1.0})]
    nodes = [EdgeNode("n1", "r", 1.0, 1.0, 2.0, 5.0)]
    refined, blocked = selectively_refine_blocked_resources(
        workloads,
        nodes,
        {"w1": "n1"},
        {("n1", "cpu"): 0.5, ("n1", "memory"): 0.5},
    )
    assert blocked == []
    assert refined[("n1", "cpu")] == 0.5


def test_refinement_factor_must_be_greater_than_one():
    with pytest.raises(ValueError):
        selectively_refine_blocked_resources([], [], {}, {}, refinement_factor=1.0)


def test_certificate_reports_quantized_rejection():
    workloads = [
        Workload("w1", 0.51, 0.25, 5.0, {"n1": 1.0}),
        Workload("w2", 0.49, 0.25, 5.0, {"n1": 1.0}),
    ]
    nodes = [EdgeNode("n1", "r", 1.0, 1.0, 2.0, 5.0)]
    errors = certify_quantized_placement(
        workloads,
        nodes,
        {"w1": "n1", "w2": "n1"},
        {("n1", "cpu"): 0.5, ("n1", "memory"): 0.5},
    )
    assert any("n1/cpu" in error for error in errors)
