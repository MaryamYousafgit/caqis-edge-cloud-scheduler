"""Normalize an Electricity Maps historical CSV into the CA-QIS hourly schema.

No missing values are imputed. Estimated-data status is retained when the
source provides it; otherwise it is explicitly marked unknown.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "raw" / "electricity_maps" / "historical.csv"
DEFAULT_OUTPUT = (
    ROOT / "data" / "processed" / "electricity_maps_hourly_normalized.csv"
)
REQUIRED_ZONES = {"DE", "FR", "GB"}


def normalize_carbon_csv(
    input_path: Path,
    output_path: Path,
    *,
    timestamp_column: str = "datetime",
    zone_column: str = "zone",
    intensity_column: str = "carbonIntensity",
    estimated_column: str | None = "isEstimated",
    expected_zones: set[str] | None = None,
) -> dict[str, object]:
    """Validate and normalize hourly carbon-intensity records."""
    if not input_path.exists():
        raise FileNotFoundError(f"Input CSV not found: {input_path}")

    source = pd.read_csv(input_path)
    required = {timestamp_column, zone_column, intensity_column}
    missing = required.difference(source.columns)
    if missing:
        raise ValueError(
            "Missing required source columns: "
            + ", ".join(sorted(missing))
            + ". Pass the correct column names using the --*-column options."
        )

    frame = pd.DataFrame()
    timestamps = pd.to_datetime(source[timestamp_column], utc=True, errors="coerce")
    if timestamps.isna().any():
        raise ValueError(
            f"{int(timestamps.isna().sum())} timestamps are missing or invalid."
        )
    if not timestamps.dt.minute.eq(0).all() or not timestamps.dt.second.eq(0).all():
        raise ValueError("Input contains non-hourly timestamps; resample explicitly first.")

    frame["timestamp_utc"] = timestamps
    frame["zone"] = source[zone_column].astype("string").str.strip().str.upper()
    frame["carbon_intensity_gco2_kwh"] = pd.to_numeric(
        source[intensity_column], errors="coerce"
    )
    if frame["zone"].isna().any() or frame["zone"].eq("").any():
        raise ValueError("Zone identifiers cannot be empty.")
    if frame["carbon_intensity_gco2_kwh"].isna().any():
        raise ValueError("Carbon-intensity values must be numeric and non-missing.")
    if (frame["carbon_intensity_gco2_kwh"] < 0).any():
        raise ValueError("Carbon intensity cannot be negative.")

    if estimated_column and estimated_column in source.columns:
        raw_estimated = source[estimated_column]
        normalized = raw_estimated.astype("string").str.strip().str.lower()
        mapping = {
            "true": True, "1": True, "yes": True,
            "false": False, "0": False, "no": False,
        }
        unknown = normalized.notna() & ~normalized.isin(mapping)
        if unknown.any():
            raise ValueError(
                f"Unrecognized values in {estimated_column}: "
                f"{sorted(normalized[unknown].unique().tolist())}"
            )
        frame["is_estimated"] = normalized.map(mapping).astype("boolean")
    else:
        frame["is_estimated"] = pd.Series(
            pd.NA, index=frame.index, dtype="boolean"
        )

    duplicate_mask = frame.duplicated(["timestamp_utc", "zone"], keep=False)
    if duplicate_mask.any():
        raise ValueError(
            f"Found {int(duplicate_mask.sum())} duplicate zone-hour rows."
        )

    zones = expected_zones or REQUIRED_ZONES
    observed = set(frame["zone"].dropna().unique())
    missing_zones = zones - observed
    if missing_zones:
        raise ValueError(
            "Expected zones absent from source: " + ", ".join(sorted(missing_zones))
        )

    frame = frame.sort_values(["zone", "timestamp_utc"]).reset_index(drop=True)
    frame["source"] = "Electricity Maps"
    frame["temporal_granularity"] = "hourly"
    frame.to_csv(output_path, index=False)

    zone_summary = {}
    for zone, group in frame.groupby("zone", sort=True):
        ordered = group["timestamp_utc"].sort_values()
        expected_hours = int(
            (ordered.iloc[-1] - ordered.iloc[0]).total_seconds() // 3600
        ) + 1
        zone_summary[zone] = {
            "rows": len(group),
            "start_utc": ordered.iloc[0].isoformat(),
            "end_utc": ordered.iloc[-1].isoformat(),
            "missing_hour_count": expected_hours - len(group),
            "estimated_rows": int(group["is_estimated"].fillna(False).sum()),
            "unknown_estimation_status_rows": int(group["is_estimated"].isna().sum()),
            "mean_carbon_intensity": float(
                group["carbon_intensity_gco2_kwh"].mean()
            ),
        }

    return {
        "total_rows": len(frame),
        "zones": zone_summary,
        "output_bytes": output_path.stat().st_size,
        "output": str(output_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--timestamp-column", default="datetime")
    parser.add_argument("--zone-column", default="zone")
    parser.add_argument("--intensity-column", default="carbonIntensity")
    parser.add_argument("--estimated-column", default="isEstimated")
    parser.add_argument("--no-estimated-column", action="store_true")
    args = parser.parse_args()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    summary = normalize_carbon_csv(
        args.input,
        args.output,
        timestamp_column=args.timestamp_column,
        zone_column=args.zone_column,
        intensity_column=args.intensity_column,
        estimated_column=(
            None if args.no_estimated_column else args.estimated_column
        ),
    )
    print(pd.Series(summary["zones"]).to_string())
    print(f"\nNormalized {summary['total_rows']} rows to {summary['output']}")
    print(f"Output size: {summary['output_bytes']} bytes")


if __name__ == "__main__":
    main()
