from datetime import datetime, timezone

import pandas as pd
import pytest

from caqis.carbon_data import (
    carbon_signal_for_hour,
    common_hourly_timestamps,
    load_carbon_timeseries,
)


def _write_normalized(path):
    pd.DataFrame(
        [
            ["2025-01-01T00:00:00Z", "DE", 300.0, False, "Electricity Maps", "hourly"],
            ["2025-01-01T00:00:00Z", "FR", 50.0, False, "Electricity Maps", "hourly"],
            ["2025-01-01T00:00:00Z", "GB", 200.0, False, "Electricity Maps", "hourly"],
            ["2025-01-01T01:00:00Z", "DE", 280.0, True, "Electricity Maps", "hourly"],
            ["2025-01-01T01:00:00Z", "FR", 45.0, False, "Electricity Maps", "hourly"],
        ],
        columns=[
            "timestamp_utc",
            "zone",
            "carbon_intensity_gco2_kwh",
            "is_estimated",
            "source",
            "temporal_granularity",
        ],
    ).to_csv(path, index=False)


def test_loader_excludes_estimated_data_and_builds_common_hours(tmp_path):
    path = tmp_path / "carbon.csv"
    _write_normalized(path)

    frame = load_carbon_timeseries(path, zones={"DE", "FR", "GB"})

    assert len(frame) == 4
    assert common_hourly_timestamps(frame, {"DE", "FR", "GB"}) == [
        datetime(2025, 1, 1, tzinfo=timezone.utc)
    ]


def test_signal_maps_zones_to_scheduler_regions(tmp_path):
    path = tmp_path / "carbon.csv"
    _write_normalized(path)
    frame = load_carbon_timeseries(path, zones={"DE", "FR", "GB"})
    timestamp = datetime(2025, 1, 1, tzinfo=timezone.utc)

    signal = carbon_signal_for_hour(
        frame,
        timestamp,
        region_to_zone={"edge-a": "DE", "regional": "FR", "cloud": "GB"},
    )

    assert signal.intensity_gco2_kwh_by_region == {
        "edge-a": 300.0,
        "regional": 50.0,
        "cloud": 200.0,
    }
    assert signal.source == "Grid Intensity API"


def test_signal_requires_timezone_aware_timestamp(tmp_path):
    path = tmp_path / "carbon.csv"
    _write_normalized(path)
    frame = load_carbon_timeseries(path, zones={"DE", "FR", "GB"})

    with pytest.raises(ValueError, match="timezone-aware"):
        carbon_signal_for_hour(
            frame,
            datetime(2025, 1, 1),
            region_to_zone={"edge-a": "DE"},
        )


def test_loader_can_explicitly_include_estimated_data(tmp_path):
    path = tmp_path / "carbon.csv"
    _write_normalized(path)

    frame = load_carbon_timeseries(
        path,
        zones={"DE", "FR", "GB"},
        allow_estimated=True,
    )

    assert len(frame) == 5
