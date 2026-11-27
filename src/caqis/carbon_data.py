"""Load normalized hourly grid-intensity signals for scheduling epochs."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .models import CarbonSignal

REQUIRED_COLUMNS = {
    "timestamp_utc",
    "zone",
    "carbon_intensity_gco2_kwh",
    "is_estimated",
}


def load_carbon_timeseries(
    path: Path,
    *,
    zones: set[str] | None = None,
    allow_estimated: bool = False,
    allow_unknown_estimation_status: bool = False,
) -> pd.DataFrame:
    """Load validated hourly data, excluding estimated/unknown rows by default."""
    frame = pd.read_csv(path)
    missing = REQUIRED_COLUMNS.difference(frame.columns)
    if missing:
        raise ValueError(
            "Normalized carbon data is missing columns: "
            + ", ".join(sorted(missing))
        )

    frame = frame.copy()
    frame["timestamp_utc"] = pd.to_datetime(
        frame["timestamp_utc"], utc=True, errors="coerce"
    )
    frame["zone"] = frame["zone"].astype("string").str.upper()
    frame["carbon_intensity_gco2_kwh"] = pd.to_numeric(
        frame["carbon_intensity_gco2_kwh"], errors="coerce"
    )
    frame["is_estimated"] = frame["is_estimated"].astype("boolean")
    if frame[list(REQUIRED_COLUMNS)].isna().any().any():
        # Unknown estimation status is handled by its explicit opt-in below.
        non_estimation = REQUIRED_COLUMNS - {"is_estimated"}
        if frame[list(non_estimation)].isna().any().any():
            raise ValueError("Carbon data contains invalid required values.")
    if (frame["carbon_intensity_gco2_kwh"] < 0).any():
        raise ValueError("Carbon intensity cannot be negative.")
    if zones is not None:
        absent = zones - set(frame["zone"].dropna().unique())
        if absent:
            raise ValueError("Missing requested zones: " + ", ".join(sorted(absent)))
        frame = frame[frame["zone"].isin(zones)]

    if not allow_estimated:
        frame = frame[frame["is_estimated"].eq(False)]
    if not allow_unknown_estimation_status:
        frame = frame[frame["is_estimated"].notna()]

    if frame.duplicated(["timestamp_utc", "zone"]).any():
        raise ValueError("Carbon data contains duplicate zone-hour rows.")
    return frame.sort_values(["timestamp_utc", "zone"]).reset_index(drop=True)


def common_hourly_timestamps(
    frame: pd.DataFrame, zones: set[str]
) -> list[datetime]:
    """Return UTC hours available for every requested zone."""
    timestamps_by_zone = {
        zone: set(frame.loc[frame["zone"] == zone, "timestamp_utc"].tolist())
        for zone in zones
    }
    if not timestamps_by_zone:
        return []
    common = set.intersection(*timestamps_by_zone.values())
    return sorted(timestamp.to_pydatetime() for timestamp in common)


def carbon_signal_for_hour(
    frame: pd.DataFrame,
    timestamp: datetime,
    *,
    region_to_zone: Mapping[str, str],
    source: str = "Grid Intensity API",
) -> CarbonSignal:
    """Create one regional CarbonSignal snapshot from a common UTC hour."""
    if timestamp.tzinfo is None:
        raise ValueError("timestamp must be timezone-aware.")
    timestamp_utc = timestamp.astimezone(timezone.utc)
    values: dict[str, float] = {}
    for region, zone in region_to_zone.items():
        matches = frame[
            (frame["zone"] == zone)
            & (frame["timestamp_utc"] == pd.Timestamp(timestamp_utc))
        ]
        if len(matches) != 1:
            raise ValueError(
                f"Expected exactly one {zone} record at "
                f"{timestamp_utc.isoformat()}, found {len(matches)}."
            )
        values[region] = float(matches.iloc[0]["carbon_intensity_gco2_kwh"])
    return CarbonSignal(values, source=source, timestamp_utc=timestamp_utc)
