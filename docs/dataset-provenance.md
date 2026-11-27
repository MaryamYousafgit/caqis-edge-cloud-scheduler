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

- reference vCPU request = CPU fraction × 16
- reference memory request = memory fraction × 64 GiB

These are normalization scales for experiments, not claims about the anonymized physical hardware specifications. The selected machine generation is used consistently for the sampled workload types.

At snapshot day 7, the observed remaining VM lifetime is calculated as:

`(endtime - 7) × 86,400 seconds`

This is a resource-reservation/VM-residence duration proxy. It is **not** a measured CPU execution time or end-user response latency. Any experiment that uses this duration must label latency-like outputs accordingly and discuss this limitation. The current prototype's latency metric should not be interpreted as request-response latency when driven by this trace.

### Required citation

Ori Hadary, Luke Marshall, Ishai Menache, Abhisek Pan, David Dion, Esaias Greeff, Star Dorminey, Shailesh Joshi, Yang Chen, Mark Russinovich, and Thomas Moscibroda. “Protean: VM Allocation Service at Scale.” Proceedings of the 14th USENIX Symposium on Operating Systems Design and Implementation (OSDI 2020), November 2020.

The trace documentation requests citation of this paper for research use. Preserve the CC-BY attribution notice when redistributing the processed sample.

## 2. Carbon-intensity data: Electricity Maps academic access

**Coverage:** https://app.electricitymaps.com/coverage  
**Academic access:** https://help.electricitymaps.com/en/articles/13168512-academic-data-access-and-availability  
**API documentation:** https://app.electricitymaps.com/docs/reference/carbon-intensity

Electricity Maps states that eligible students and educators at accredited institutions can apply for academic access using a verified institutional email. Academic access is for non-commercial research and education. It provides historical CSV downloads for sustainability signals and API access to historical and real-time signals; access remains subject to the provider's terms. Externally shared or published work must attribute Electricity Maps. Raw API keys and restricted datasets must not be placed in this repository or redistributed.

### Important Pakistan coverage limitation

Pakistan (zone PK) is currently listed as Tier C. Electricity Maps defines Tier C zones as lacking measured hourly source data, with monthly or yearly totals only. Therefore, Pakistan's current Electricity Maps data must **not** be presented as measured hourly carbon-intensity data for a temporal carbon-aware scheduling experiment.

For a main experiment that requires measured hourly variation, select Tier A zones shown on the live coverage page (for example, Germany, France, and Great Britain) and verify the exact signal, year, granularity, and historical coverage before acquisition. This means the carbon-grid case study is not geographically Pakistan-specific; node zones are experimental grid regions, and the anonymized Azure trace does not supply a geographic mapping to them.

If the project later requires Pakistan-specific hourly signals, investigate an independently validated source and document its methodology and access terms. Do not interpolate monthly/yearly Pakistan values and label them measured hourly observations.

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
