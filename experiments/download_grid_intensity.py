"""Download and normalize 2025 hourly grid carbon intensity for DE and FR.

Source: Grid Intensity API (ENTSO-E generation mix + IPCC AR6 lifecycle factors).
Raw monthly JSON responses are retained for provenance; no gap imputation occurs.
"""

from __future__ import annotations

import argparse
import calendar
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "grid_intensity"
OUTPUT = ROOT / "data" / "processed" / "grid_intensity_hourly_2025.csv"
ZONES = ("DE", "FR")
YEAR = 2025
BASE_URL = "https://grid.deknijf.com/v1/intensity"


def fetch_month(zone: str, start: datetime, end: datetime) -> dict:
    params = {
        "country": zone,
        "start": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "end": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    url = f"{BASE_URL}?{urlencode(params)}"
    request = Request(url, headers={"User-Agent": "CA-QIS-Research/1.0"})
    last_error = None
    for attempt in range(3):
        try:
            with urlopen(request, timeout=45) as response:
                return json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError) as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(2**attempt)
    raise RuntimeError(f"Failed to download {zone} {start:%Y-%m}: {last_error}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, default=YEAR)
    parser.add_argument("--zones", nargs="+", default=list(ZONES))
    args = parser.parse_args()
    if set(args.zones) != set(ZONES):
        raise ValueError(f"This reproducible study currently expects exactly {ZONES}.")
    if args.year != YEAR:
        raise ValueError(f"Protocol currently pins the primary dataset to {YEAR}.")

    rows: list[dict] = []
    provenance: dict = {
        "provider": "Grid Intensity API",
        "api_base": BASE_URL,
        "upstream": "ENTSO-E Transparency Platform",
        "emission_factors": "IPCC AR6 lifecycle median",
        "method": "location-based",
        "unit": "gCO2eq/kWh",
        "granularity": "hourly",
        "year": args.year,
        "zones": {},
    }

    for zone in args.zones:
        zone_dir = RAW_DIR / zone
        zone_dir.mkdir(parents=True, exist_ok=True)
        zone_rows = []
        for month in range(1, 13):
            last_day = calendar.monthrange(args.year, month)[1]
            start = datetime(args.year, month, 1, tzinfo=timezone.utc)
            if month == 12:
                end = datetime(args.year + 1, 1, 1, tzinfo=timezone.utc)
            else:
                end = datetime(args.year, month + 1, 1, tzinfo=timezone.utc)

            payload = fetch_month(zone, start, end)
            raw_path = zone_dir / f"{args.year}-{month:02d}.json"
            raw_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

            if payload.get("country") != zone:
                raise ValueError(
                    f"Unexpected country in response for {zone}: {payload.get('country')}"
                )
            if payload.get("unit") != "gCO2eq/kWh":
                raise ValueError(f"Unexpected unit for {zone}: {payload.get('unit')}")
            if payload.get("granularity") != "hourly":
                raise ValueError(f"Unexpected granularity for {zone}: {payload.get('granularity')}")
            metadata = payload.get("metadata", {})
            if metadata.get("emission_factors") != "IPCC AR6 lifecycle median":
                raise ValueError(f"Unexpected emission-factor metadata: {metadata}")

            expected = last_day * 24
            data = payload.get("data", [])
            for item in data:
                timestamp = pd.Timestamp(item["timestamp"])
                if timestamp.tzinfo is None:
                    raise ValueError("API returned a timestamp without timezone.")
                timestamp = timestamp.tz_convert("UTC")
                if timestamp < start or timestamp >= end:
                    raise ValueError(f"API returned an out-of-window timestamp: {timestamp}")
                value = float(item["intensity"])
                if value < 0:
                    raise ValueError("API returned negative carbon intensity.")
                estimated_flag = item.get("is_estimated")
                if not isinstance(estimated_flag, bool):
                    raise TypeError(
                        "Missing or invalid is_estimated flag; refusing to assume actual data."
                    )
                zone_rows.append(
                    {
                        "timestamp_utc": timestamp.isoformat(),
                        "zone": zone,
                        "carbon_intensity_gco2_kwh": value,
                        "is_estimated": estimated_flag,
                        "source": "Grid Intensity API",
                        "temporal_granularity": "hourly",
                        "emission_factor_basis": "IPCC AR6 lifecycle median",
                        "method": payload.get("method", "unknown"),
                    }
                )
            print(f"{zone} {args.year}-{month:02d}: {len(data)}/{expected} hourly records")
            time.sleep(0.15)

        frame = pd.DataFrame(zone_rows)
        if frame.empty:
            raise ValueError(f"No records returned for {zone}.")
        frame["timestamp_utc"] = pd.to_datetime(frame["timestamp_utc"], utc=True)
        if frame.duplicated(["timestamp_utc", "zone"]).any():
            raise ValueError(f"Duplicate zone-hour records found for {zone}.")
        frame = frame.sort_values("timestamp_utc")
        expected_index = pd.date_range(
            f"{args.year}-01-01T00:00:00Z",
            f"{args.year + 1}-01-01T00:00:00Z",
            freq="h",
            inclusive="left",
        )
        actual_index = pd.DatetimeIndex(frame["timestamp_utc"])
        missing = expected_index.difference(actual_index)
        extra = actual_index.difference(expected_index)
        if len(extra):
            raise ValueError(f"{zone}: {len(extra)} timestamps fall outside requested year.")
        estimated = int(frame["is_estimated"].sum())
        provenance["zones"][zone] = {
            "rows": len(frame),
            "expected_rows": len(expected_index),
            "missing_hours": len(missing),
            "missing_timestamps_utc": [ts.isoformat() for ts in missing],
            "estimated_rows": estimated,
            "start_utc": frame["timestamp_utc"].min().isoformat(),
            "end_utc": frame["timestamp_utc"].max().isoformat(),
            "raw_monthly_files": 12,
        }
        rows.extend(frame.to_dict(orient="records"))

    combined = pd.DataFrame(rows).sort_values(["timestamp_utc", "zone"])
    combined["timestamp_utc"] = combined["timestamp_utc"].map(lambda x: x.isoformat())
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    combined.to_csv(OUTPUT, index=False)
    common = set(combined.loc[combined.zone == args.zones[0], "timestamp_utc"]) & set(
        combined.loc[combined.zone == args.zones[1], "timestamp_utc"]
    )
    provenance["common_hour_count"] = len(common)
    provenance["total_rows"] = len(combined)
    provenance["output_csv"] = str(OUTPUT.relative_to(ROOT))
    provenance["output_sha256"] = hashlib.sha256(OUTPUT.read_bytes()).hexdigest()
    provenance["downloaded_utc"] = datetime.now(timezone.utc).isoformat()
    provenance_path = ROOT / "data" / "processed" / "grid_intensity_manifest_2025.json"
    provenance_path.write_text(json.dumps(provenance, indent=2), encoding="utf-8")

    print("\nDOWNLOAD SUMMARY")
    print(json.dumps(provenance, indent=2))
    print(f"\nNormalized CSV: {OUTPUT}")
    print(f"Manifest: {provenance_path}")
    print(
        "No missing observations were imputed. Review missing_hours and estimated_rows before experiments."
    )


if __name__ == "__main__":
    main()
