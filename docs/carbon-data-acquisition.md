# Carbon-Intensity Dataset Acquisition and Processing

## Selected regions

The main grid-region comparison uses the following Electricity Maps zones:

| Zone | Region | Coverage tier |
|---|---|---|
| DE | Germany | Tier A |
| FR | France | Tier A |
| GB | Great Britain | Tier A |

The provider's live coverage page is authoritative for current zone, signal, temporal granularity, and historical availability. Re-check it before downloading each year. Pakistan (PK) is currently Tier C and is not used as an hourly measured-data zone in the primary experiment.

## Required signal and temporal resolution

Use historical **carbon intensity** in gCO2eq/kWh at hourly granularity. The primary analysis should use one consistent emission-factor convention (prefer lifecycle), one flow-tracing convention (prefer consumption-based/flow-traced), and the same time window across DE, FR, and GB.

Do not mix:
- average carbon intensity with marginal operating emissions;
- direct emissions with lifecycle emissions;
- production-based with consumption-based values;
- actual observations with forecasts or estimates without flagging them.

The source's estimated-data flag must be retained when present. The normalization script preserves it. If the export has no estimation flag, the script marks the status as unknown rather than assuming the values are measured.

## Academic access and restrictions

Electricity Maps academic access requires a valid institutional email and is for non-commercial research/education. CSV downloads are available for historical sustainability signals, including carbon intensity; API access is the route for programmatic access and other signals. Dataset availability varies by zone, year, signal and granularity. Cite Electricity Maps in any externally shared research. Do not redistribute the original provider dataset, expose API keys, or commit credentials. Check the current terms and academic-access guidance before acquisition.

Official references:
- Coverage: https://app.electricitymaps.com/coverage
- Academic data access: https://help.electricitymaps.com/en/articles/13168512-academic-data-access-and-availability
- CSV datasets: https://help.electricitymaps.com/en/articles/13169264-datasets-and-csv-downloads
- API carbon-intensity history: https://app.electricitymaps.com/docs/reference/carbon-intensity/history
- Terms: https://help.electricitymaps.com/en/articles/11750446-terms-of-service

## Download checklist

1. Register using the university institutional email and follow the provider's academic-access process.
2. Confirm that DE, FR and GB each have historical hourly carbon-intensity coverage for the same calendar period.
3. Prefer one complete calendar year for the main study if available; otherwise select the longest common complete period and state it.
4. Download CSVs for the three zones with identical signal settings and year/granularity.
5. Keep the untouched provider exports under `data/raw/electricity_maps/`. Do not upload restricted raw data or credentials.
6. Inspect source headers and run the normalizer. If provider headers differ, pass the correct column names explicitly.
7. Inspect the normalized output's per-zone row counts, timestamp range, missing-hour counts, and estimated/unknown counts.
8. Do not silently fill gaps. Either restrict the primary analysis to common complete hours or pre-register and document an explicit missing-data policy.
9. Record download date, dataset year, emission-factor type, flow-tracing choice, estimated-data treatment, and source citation in the experiment manifest.

## Normalization

After placing an export at `data/raw/electricity_maps/historical.csv`, run:

```powershell
.\.venv\Scripts\python.exe experiments\prepare_electricity_maps_data.py
```

If the source column names differ:

```powershell
.\.venv\Scripts\python.exe experiments\prepare_electricity_maps_data.py --timestamp-column datetime --zone-column zone --intensity-column carbonIntensity --estimated-column isEstimated
```

If the provider export genuinely has no estimated-status field, use `--no-estimated-column`. The output will explicitly mark the status as unknown; it will not label the data as measured.

Canonical output columns:
- `timestamp_utc`: timezone-aware UTC hour
- `zone`: DE, FR, or GB
- `carbon_intensity_gco2_kwh`: non-negative numeric intensity
- `is_estimated`: true, false, or unknown
- `source`: Electricity Maps
- `temporal_granularity`: hourly

The normalizer rejects missing timestamps/intensities, non-hourly timestamps, duplicate zone-hour records, and missing required zones. It reports missing hours but does not impute them.

## Research design implications

The Azure VM trace and electricity-grid data have no common geographic mapping. Therefore, the experiment is a **controlled cross-region scheduling study**, not a claim that the Azure VMs physically ran in Germany, France or Great Britain. The grid zones supply distinct time-varying carbon signals to simulated edge/cloud nodes. The mapping from simulated nodes to grid zones must be declared in the experiment configuration and held constant across policies.

At each scheduling epoch, the scheduler receives the carbon intensity for the corresponding UTC hour. All policies receive the same timestamped signal. This makes the policy comparison paired and prevents one method from receiving more favorable carbon data.

The energy model remains a separate assumption. Carbon intensity in gCO2eq/kWh is multiplied by estimated IT energy in kWh. Until actual device power is measured, resulting emissions are **model-based operational-carbon estimates**, not observed emissions. Solver energy and idle energy remain outside the current model unless separately instrumented.
