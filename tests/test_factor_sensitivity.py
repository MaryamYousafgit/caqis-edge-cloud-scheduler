from experiments.run_factor_sensitivity import build_conditions


def test_factor_sensitivity_uses_paired_seeds_and_one_factor_at_a_time():
    conditions = build_conditions(3)
    assert len(conditions) == 24

    network = [item for item in conditions if item["axis"] == "network_capacity"]
    carbon = [item for item in conditions if item["axis"] == "edge_carbon_intensity"]
    assert len(network) == 12
    assert len(carbon) == 12

    for item in network:
        assert item["edge_intensity"] == 160.0
        assert item["link_mbps"] in (16.0, 32.0, 64.0, 100.0)
    for item in carbon:
        assert item["link_mbps"] == 32.0
        assert item["edge_intensity"] in (90.0, 160.0, 240.0, 320.0)

    for group in (network, carbon):
        for value in sorted({item["condition_value"] for item in group}):
            assert sorted(item["seed"] for item in group
                          if item["condition_value"] == value) == [0, 1, 2]


def test_factor_sensitivity_rejects_zero_seeds():
    import pytest

    with pytest.raises(ValueError):
        build_conditions(0)
