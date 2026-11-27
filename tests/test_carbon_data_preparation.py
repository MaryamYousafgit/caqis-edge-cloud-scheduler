import pandas as pd
import pytest

from experiments.prepare_electricity_maps_data import normalize_carbon_csv


def test_normalize_hourly_carbon_data_and_preserve_estimation_flag(tmp_path):
    source = tmp_path / "source.csv"
    output = tmp_path / "normalized.csv"
    pd.DataFrame(
        [
            {
                "datetime": "2025-01-01T00:00:00Z",
                "zone": "de",
                "carbonIntensity": 300,
                "isEstimated": False,
            },
            {
                "datetime": "2025-01-01T01:00:00Z",
                "zone": "DE",
                "carbonIntensity": 280,
                "isEstimated": True,
            },
            {
                "datetime": "2025-01-01T00:00:00Z",
                "zone": "FR",
                "carbonIntensity": 50,
                "isEstimated": False,
            },
            {
                "datetime": "2025-01-01T00:00:00Z",
                "zone": "GB",
                "carbonIntensity": 200,
                "isEstimated": False,
            },
        ]
    ).to_csv(source, index=False)

    result = normalize_carbon_csv(source, output)

    normalized = pd.read_csv(output)
    assert result["total_rows"] == 4
    assert set(normalized["zone"]) == {"DE", "FR", "GB"}
    assert normalized.loc[normalized["zone"] == "DE", "is_estimated"].tolist() == [
        False,
        True,
    ]
    assert normalized["temporal_granularity"].eq("hourly").all()


def test_normalizer_rejects_duplicate_zone_hours(tmp_path):
    source = tmp_path / "duplicate.csv"
    output = tmp_path / "out.csv"
    pd.DataFrame(
        [
            ["2025-01-01T00:00:00Z", "DE", 100, False],
            ["2025-01-01T00:00:00Z", "DE", 101, False],
            ["2025-01-01T00:00:00Z", "FR", 90, False],
            ["2025-01-01T00:00:00Z", "GB", 80, False],
        ],
        columns=["datetime", "zone", "carbonIntensity", "isEstimated"],
    ).to_csv(source, index=False)

    with pytest.raises(ValueError, match="duplicate"):
        normalize_carbon_csv(source, output)


def test_normalizer_marks_unknown_estimation_status_instead_of_guessing(tmp_path):
    source = tmp_path / "without_flag.csv"
    output = tmp_path / "normalized.csv"
    pd.DataFrame(
        [
            ["2025-01-01T00:00:00Z", "DE", 100],
            ["2025-01-01T00:00:00Z", "FR", 90],
            ["2025-01-01T00:00:00Z", "GB", 80],
        ],
        columns=["datetime", "zone", "carbonIntensity"],
    ).to_csv(source, index=False)

    normalize_carbon_csv(source, output, estimated_column=None)

    normalized = pd.read_csv(output)
    assert normalized["is_estimated"].isna().all()


def test_normalizer_rejects_non_hourly_timestamps(tmp_path):
    source = tmp_path / "quarter_hour.csv"
    output = tmp_path / "normalized.csv"
    pd.DataFrame(
        [
            ["2025-01-01T00:15:00Z", "DE", 100, False],
            ["2025-01-01T00:15:00Z", "FR", 90, False],
            ["2025-01-01T00:15:00Z", "GB", 80, False],
        ],
        columns=["datetime", "zone", "carbonIntensity", "isEstimated"],
    ).to_csv(source, index=False)

    with pytest.raises(ValueError, match="non-hourly"):
        normalize_carbon_csv(source, output)
