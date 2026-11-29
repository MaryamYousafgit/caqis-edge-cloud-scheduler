# Dataset Provenance and Acquisition Plan

## 1. Workload trace: Microsoft Azure Trace for Packing 2020

**Source:** Microsoft Azure Public Dataset, *Azure Trace for Packing 2020*
**Documentation:** https://github.com/Azure/AzurePublicDataset/blob/master/AzureTracesForPacking2020.md
**Download:** https://github.com/Azure/AzurePublicDataset/releases/download/dataset-packing-2020/azurevmallocation_dataset2020_AzurePackingTraceV1.zip
**License:** CC-BY Attribution License (retain attribution and cite the accompanying OSDI 2020 paper).

The trace is a SQLite database describing VM requests collected over a 14-day period. It contains request priority, anonymized VM and tenant identifiers, start/end times, VM types, and CPU, memory, SSD, HDD, and network requirements expressed as fractions of a machine generation. The dataset documentation states that high-priority VM lifetimes are not affected by allocation decisions; low-priority lifetimes may be shortened by eviction and are therefore excluded from the current sample.

### Local acquisition and sample

The raw archive is stored locally at:

- `data/raw/azurevmallocation_dataset2020_AzurePackingTraceV1.zip`
- Extracted database: `data/raw/azure_packing_2020/packing_trace_zone_a_v1.sqlite`

The raw archive and database are excluded from Git. The reproducible extraction script is `experiments/prepare_azure_packing_trace.py`.

The current deterministic sample is:

- `data/processed/azure_packing_day7_machine16_sample.csv`
- Snapshot time: day 7 of the trace
- Priority: high (priority 0) only
- Right-censored requests with NULL end times are excluded
- VM hardware type: machineId 16, which has the largest number of VM-type mappings in the trace (281)
- Eligible population after these filters: 252,647 requests
- Sample: 10,000 requests, reservoir-sampled with seed 42
- No duplicate VM IDs were found in the sample

### Resource and duration interpretation

The original CPU and memory fields are fractional machine units, not physical vCPU and GiB values. For compatibility with the prototype's current model, the sample converter applies explicit reference scales of 16 vCPU and 64 GiB:

- reference vCPU request = CPU fraction Ã— 16
- reference memory request = memory fraction Ã— 64 GiB

These are normalization scales for experiments, not claims about the anonymized physical hardware specifications. The selected machine generation is used consistently for the sampled workload types.

At snapshot day 7, the observed remaining VM lifetime is calculated as:

`(endtime - 7) Ã— 86,400 seconds`

This is a resource-reservation/VM-residence duration proxy. It is **not** a measured CPU execution time or end-user response latency. Any experiment that uses this duration must label latency-like outputs accordingly and discuss this limitation. The current prototype's latency metric should not be interpreted as request-response latency when driven by this trace.

### Required citation

Ori Hadary, Luke Marshall, Ishai Menache, Abhisek Pan, David Dion, Esaias Greeff, Star Dorminey, Shailesh Joshi, Yang Chen, Mark Russinovich, and Thomas Moscibroda. â€œProtean: VM Allocation Service at Scale.â€ Proceedings of the 14th USENIX Symposium on Operating Systems Design and Implementation (OSDI 2020), November 2020.

The trace documentation requests citation of this paper for research use. Preserve the CC-BY attribution notice when redistributing the processed sample.

## 2. Carbon-intensity data: Grid Intensity API

**API:** https://grid.deknijf.com/
**API source repository:** https://github.com/rdeknijf/grid-emissions-api
**Upstream generation source:** ENTSO-E Transparency Platform
**Emission-factor basis:** IPCC AR6 lifecycle median
**Method:** location-based, hourly, gCO2eq/kWh

The project acquired 2025 hourly observations for DE (Germany-Luxembourg bidding zone) and FR (France) using monthly API requests. The API has no authentication requirement. The acquisition script is `experiments/download_grid_intensity.py`; raw JSON is stored locally under `data/raw/grid_intensity/`, normalized data under `data/processed/`, and a checksum/provenance manifest is generated alongside it.

The resulting files contain 8,760 DE rows and 8,756 FR rows. Four FR hours are absent: 2025-10-25 12:00 UTC and 2025-12-10 15:00, 16:00, and 17:00 UTC. There are 8,756 common timestamps. No estimated rows were flagged. The primary paired experiment uses only common timestamps and does not impute missing values.

The DE identifier represents the Germany-Luxembourg bidding zone, not Germany alone. The API's output is location-based and uses IPCC AR6 lifecycle median factors; it is not flow-traced consumption intensity or marginal emissions. Great Britain is excluded from the primary experiment because its NESO source has a different native resolution and methodology.

The API source-code repository states an MIT licence for its software. That does not automatically license the API's returned data or underlying database. The API landing page does not clearly state a separate output-data licence. Therefore raw JSON and normalized CSV files remain local and are excluded from Git. Before public redistribution of values or a derived dataset, obtain clarification from the maintainer and review upstream ENTSO-E terms. Do not describe the dataset itself as MIT-licensed.

The Azure VM trace and European grid data are not physically co-located. This is a controlled cross-region simulation, not evidence that Azure VMs ran in DE or FR. Pakistan-specific hourly carbon intensity is not represented by this dataset.
## 3. Alternative carbon source: WattTime research access

WattTime invites researchers to request complimentary emissions-data access for research. Approval is required. Its marginal operating emissions rate is conceptually different from average grid carbon intensity, so it should be treated as a separate sensitivity analysis rather than mixed into one time series without explanation.

Source: https://watttime.org/data-science/for-research/

## 4. Reproduction commands

Download the Azure archive from the official source into the raw-data path above, extract it to `data/raw/azure_packing_2020/`, then run:

```powershell
.\.venv\Scripts\python.exe experiments\prepare_azure_packing_trace.py --snapshot-day 7 --machine-id 16 --sample-size 10000 --seed 42
```

The script writes the sample to `data/processed/azure_packing_day7_machine16_sample.csv`. Do not commit raw credentials, API tokens, or restricted provider data.


### Integrity checksums

- Source archive SHA-256: `AF967499C4F2C38BB37F8FBB202768115CFF6C2E522272A498A414762D85FE16`
- Processed 10,000-row sample SHA-256: `999716A8EFE10FBCFDA12D3435F791D29E71DD9DDD9D29025758D841BB52BD68`
- Processed sample size: 1,834,388 bytes
