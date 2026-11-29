# Carbon-Intensity Dataset Acquisition and Processing

## Selected primary dataset

The primary carbon-intensity input is the **Grid Intensity API** for the DE and FR bidding zones, calendar year 2025, at hourly UTC resolution.

- API: https://grid.deknijf.com/
- API source repository: https://github.com/rdeknijf/grid-emissions-api
- Country list: https://grid.deknijf.com/v1/countries
- Upstream generation data: ENTSO-E Transparency Platform
- Emission factors: IPCC AR6 lifecycle median
- Method: location-based
- Unit: gCO2eq/kWh
- Granularity: hourly
- DE bidding zone: Germany-Luxembourg
- FR bidding zone: France
- Period requested: 2025-01-01 00:00 UTC through 2025-12-31 23:00 UTC

The API provides historical hourly data from 2020 onward, requires no API key, and limits each historical request to 31 days. The acquisition script downloads each calendar month separately and preserves the original JSON responses.

## Why only DE and FR in the primary comparison?

Great Britain's NESO Carbon Intensity API is a useful, authoritative source, but its native temporal resolution is 30 minutes and its published methodology differs from the Grid Intensity API's IPCC AR6 lifecycle calculation. Combining the two without harmonizing temporal resolution and emissions boundaries would create a methodological confound. GB is therefore excluded from the primary experiment rather than mixed into the DE/FR series.

## Acquisition

Run from the repository root:

```powershell
.\.venv\Scripts\python.exe experiments\download_grid_intensity.py
```

Raw monthly API responses are retained under:
- `data/raw/grid_intensity/DE/YYYY-MM.json`
- `data/raw/grid_intensity/FR/YYYY-MM.json`

The normalized combined series is written to `data/processed/grid_intensity_hourly_2025.csv`. The provenance manifest is written to `data/processed/grid_intensity_manifest_2025.json`.

The downloader validates zone identity, units, hourly granularity, non-negative values, duplicate timestamps, timestamps within the requested year, and the presence of an explicit Boolean estimated-data flag. It does not impute missing observations.

## Acquired dataset audit

Download completed on 2026-11-27.

| Zone | Returned rows | Expected | Missing hours | Estimated rows |
|---|---:|---:|---:|---:|
| DE (Germany-Luxembourg) | 8,760 | 8,760 | 0 | 0 |
| FR (France) | 8,756 | 8,760 | 4 | 0 |
| **Total** | **17,516** | **17,520** | **4** | **0** |

The four missing French timestamps are:
- 2025-10-25 12:00 UTC
- 2025-12-10 15:00 UTC
- 2025-12-10 16:00 UTC
- 2025-12-10 17:00 UTC

There are 8,756 common UTC hours across DE and FR. The primary paired analysis must use this intersection. Do not fill or interpolate these four missing observations. The manifest records the exact missing timestamps and common-hour count.

## Data interpretation, licensing, and limitations

The API describes its intensity as location-based and derives values from ENTSO-E generation data using IPCC AR6 lifecycle median emission factors. This is not a flow-traced consumption-based signal and must not be described as marginal emissions.

The API's public source-code repository is MIT-licensed. That software licence does **not by itself establish a licence for the API's returned data or underlying database**. The API landing page does not clearly state a separate output-data licence. Accordingly, raw JSON and normalized CSV files remain local and are excluded from Git. Before publicly redistributing the values or a derived dataset, obtain clarification from the API maintainer and review the upstream ENTSO-E data terms. The project may cite and describe the source and methodology, but must not imply that the data itself is MIT-licensed.

The DE code represents the Germany-Luxembourg bidding zone, not Germany alone. The Azure VM allocation trace and European electricity-grid data are not physically co-located. The study is a controlled cross-region scheduling simulation: DE and FR provide distinct grid-intensity signals to simulated scheduler regions. It is not evidence that the Azure VMs ran in those countries.

The energy model remains an estimate. Carbon intensity in gCO2eq/kWh is multiplied by estimated IT energy in kWh. Until device power is measured, emissions are model-based estimates, not directly measured emissions. Solver energy and idle energy are excluded unless separately instrumented.

## Citation and attribution

Cite the Grid Intensity API and its documented methodology, the ENTSO-E Transparency Platform as the underlying generation-data source, and IPCC AR6 as the emission-factor source. The API is a third-party derived service, not an official ENTSO-E carbon-intensity product.

## Reproducibility

Record the exact retrieval date, script version/commit, raw monthly response files, normalized CSV SHA-256, per-zone row counts, missing-hour timestamps, estimated-row counts, and common-hour count. The generated manifest records the provider, upstream, emission-factor basis, period, zone summaries, download timestamp, and normalized-file checksum.
