# CA-QIS publication manuscript — revision 1

This folder contains a new journal-style manuscript based on the implemented CA-QIS scheduler and the reproducible experiment outputs in the repository.

## Manuscript files

- `CAQIS_Publication_Manuscript_v1.pdf` — formatted 17-page manuscript.
- `CAQIS_Publication_Manuscript_v1.docx` — editable Word source.
- `CAQIS_Publication_Manuscript_v1.html` — source used to generate the Word/PDF files.
- `publication_figures/` — publication-specific charts and architecture diagram.

The previous 38-page expanded report is preserved and has not been overwritten.

## What changed in this revision

- Reframed the document as a focused research article rather than an expanded course report.
- Rewrote the abstract, introduction, related work, method, results, discussion and limitations.
- Added relevant 2025–2026 literature and corrected the Azure trace attribution.
- Replaced the earlier primary benchmark interpretation with a reproducible paired analysis using 30,000 bootstrap resamples, Wilcoxon-Pratt tests, Holm adjustment and explicit tie counts.
- Added new publication-specific plots for the architecture, primary carbon results, decision overhead and paired effect estimates.
- Included the quantization diagnostic, workload-scale, deadline, deferral-penalty and lifecycle results.
- Removed filename-like captions, unresolved dataset-source instructions and the malformed command appendix.
- Added a PowerShell reproduction workflow at `scripts/reproduce_publication.ps1`.

## Current research status

This is a substantially improved **publication-oriented manuscript draft**, not yet a submission-ready or accepted paper. The evidence is still limited by the four-node simulated topology, synthetic runtime/network/power assumptions, geographically unmatched workload and carbon inputs, and solver-specific computational budgets.

Before submission, the research should add:
1. an independent workload dataset with observed task durations;
2. common-compute-budget comparisons for CA-QIS, GA and MILP;
3. ablations of the QUBO, warm start, local search and deferral penalty;
4. calibrated power measurements or a defensible sensitivity analysis;
5. confirmation of the carbon API output-data licence;
6. a public, versioned artifact release with a persistent DOI;
7. author details, declarations and the selected venue's exact format.

The current GitHub repository is private. Do not make it public until dataset rights and the artifact contents have been reviewed.

## Reproduction

From the project root in PowerShell, with the documented local input files present:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/reproduce_publication.ps1
```

The script regenerates the main benchmark, workload-scale and deadline experiments, paired statistical audit, lifecycle and rejection sensitivity studies, figures, tests and lint checks. It may take considerable time because it reruns all experiments.

## Key references

- Azure Trace for Packing 2020 documentation: https://github.com/Azure/AzurePublicDataset/blob/master/AzureTracesForPacking2020.md
- Asadov et al. (2025): https://doi.org/10.3390/su17146433
- Ruparel (2026): https://doi.org/10.1186/s13677-026-00904-7
- Fu et al. (2026): https://doi.org/10.1038/s41598-026-62950-0
