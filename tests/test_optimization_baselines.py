from caqis.candidates import validate_plan
from caqis.genetic import genetic_algorithm
from caqis.milp import milp_reference
from caqis.scenarios import generate_scenario


def test_genetic_algorithm_returns_valid_plan():
    scenario = generate_scenario(workload_count=8, seed=12)
    plan = genetic_algorithm(
        scenario.workloads, scenario.nodes, scenario.carbon_signal,
        seed=12, population_size=12, generations=15,
    )
    assert validate_plan(
        plan, scenario.workloads, scenario.nodes, scenario.carbon_signal
    ) == []


def test_milp_reference_returns_valid_plan():
    scenario = generate_scenario(workload_count=8, seed=13)
    plan = milp_reference(
        scenario.workloads, scenario.nodes, scenario.carbon_signal,
        time_limit_s=5.0,
    )
    assert validate_plan(
        plan, scenario.workloads, scenario.nodes, scenario.carbon_signal
    ) == []
