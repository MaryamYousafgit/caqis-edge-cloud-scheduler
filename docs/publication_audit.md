# Publication-readiness audit — CA-QIS

Audit date: 1 December 2026  
Audited revision: `5e74a32` (`main`, before publication revision branch)  
Scope: current 38-page Word/PDF manuscript, implementation, 100-seed primary benchmark, data documentation, and reproducibility artefacts.

## Executive assessment

The project is a substantial and functioning simulation prototype, but the current manuscript is **not yet ready for journal or conference submission**. Its strongest defensible contribution is an empirical investigation of a QUBO-based, feasibility-checked hybrid scheduler and its admission/rejection trade-offs—not a claim that quantum-inspired scheduling is generally superior.

The current results are mixed. CA-QIS improves on the carbon-aware greedy policy in the 100-seed trace-informed experiment, but it is slower and has higher modeled carbon per completed workload than the GA and MILP references. Those outcomes must be stated directly. A publication version needs a sharper research question, stronger external workload validation, an improved statistical analysis, verified references, and a complete public replication package.

## Verified strengths

- Working Python implementation with QUBO construction, classical simulated annealing, feasible local search, independent plan validation, and classical fallback.
- Six policy families are implemented: Round Robin, Minimum Completion Time, Carbon-Aware Greedy, GA, CA-QIS, and MILP.
- The repository contains multiple controlled experiments, run-level CSVs, analysis scripts, plots, and unit tests.
- Local verification on 1 December 2026: **43 tests passed** and **Ruff reported no issues**.
- The Azure trace source confirms that its fields include VM resource requests, priority, start/end times, and VM lifetime; the official documentation requires citation of Hadary et al., *Protean: VM Allocation Service at Scale*, OSDI 2020. The trace is CC-BY licensed. https://github.com/Azure/AzurePublicDataset/blob/master/AzureTracesForPacking2020.md
- The carbon-data manifest records the API, upstream source, emission-factor basis, hourly resolution, retrieval timestamp, missing observations, common-hour count, and normalized CSV SHA-256.

## Findings that must change in the paper

### 1. The main benchmark is trace-informed, not a replay of measured execution

The Azure-derived sample supplies CPU and memory demand. The benchmark constructs runtime using the explicit simulator formula:

`runtime = (5 + 4 × CPU cores + 0.2 × memory GB) / node speed`

Network delay is also sampled from assumed ranges. Thus, completion latency, deadline feasibility, energy, and carbon are model outputs. They are not observed application execution measurements. The paper must consistently call these *simulated completion latency* and *modeled operational carbon*.

The Azure trace's remaining VM lifetime is not used as application execution time in the primary benchmark runner. It should not be presented as such. The manuscript should distinguish the sampled resource-demand evidence from the synthetic runtime/network model.

### 2. The 100-seed result needs corrected statistical interpretation

The primary file contains 600 policy runs: 100 paired seeds × 6 policies. Mean carbon per completed workload is approximately:

| Policy | Mean modeled gCO2e per completed workload |
|---|---:|
| CA-QIS | 0.000203 |
| Carbon-aware Greedy | 0.000302 |
| Genetic Algorithm | 0.000177 |
| MILP reference | 0.000175 |

CA-QIS is about 32.7% lower than Greedy by this metric, but about 15.0% higher than GA and 16.5% higher than MILP. Mean decision time is approximately 551 ms for CA-QIS, 289 ms for GA, and 11 ms for MILP in this benchmark.

A preliminary paired re-analysis of the 100 seeds found a strongly skewed, tie-heavy difference distribution. For carbon per completed workload, CA-QIS had 41 lower / 59 tied / 0 higher seed outcomes against Greedy; 1 lower / 60 tied / 39 higher against GA; and 1 lower / 59 tied / 40 higher against MILP (ties defined within 1e-12). Paired mean-difference bootstrap intervals excluded zero for all three comparisons. Paired t-tests and Wilcoxon tests also indicated differences. The paper's broad statement that CA-QIS is "not statistically different" from GA/MILP therefore needs to be revisited. The analysis must report the effect size, paired distribution, ties, confidence intervals, and multiplicity adjustment, rather than selecting whichever test gives the preferred conclusion.

A new reproducible audit script is added at `experiments/audit_primary_results.py`. It reports policy summaries, paired bootstrap confidence intervals, paired t-tests, Wilcoxon-Pratt tests, sign tests, and Holm-adjusted Wilcoxon p-values. The exact script output should be used when revising the results section.

### 3. Baseline budgets need transparent treatment

The primary benchmark uses a 500 ms CA-QIS annealing budget plus local search, GA population/generation settings, and a 5-second MILP time limit. These are not equal computational budgets. Report them explicitly and add a budget-sensitivity experiment with common wall-clock caps or clearly framed solver-specific budgets. Include fallback rates and distinguish solver time from total decision time.

### 4. The current evaluation is narrow in system scale

The trace-driven primary benchmark uses 24 workloads and four simulated nodes (two edge, two cloud) across two carbon zones. The broader project has 12–48 workload studies and a separate four-epoch lifecycle experiment, but it does not yet establish scalability to larger, heterogeneous edge–cloud systems. Add a scale sweep with adequate repetitions, report QUBO variable counts and matrix density, and include decision-time growth.

### 5. Add an independent workload source with real task durations

The Azure Packing trace is suitable for VM placement/resource demand, but the runtime model is synthetic. A second workload source containing task start/end times and resource requests would strengthen external validity. Alibaba Cluster Trace 2018 includes batch task records, timestamps, planned CPU/memory, and an eight-day production-cluster window. Its official download is large and may require the provider's survey; do not silently substitute an unofficial preprocessed copy. Official documentation: https://github.com/alibaba/clusterdata/blob/master/cluster-trace-v2018/trace_2018.md

Use a manageable, documented subset if the terms and data access permit. Keep workload trace provenance separate from the synthetic carbon-zone assignment.

### 6. Carbon-data rights and provenance remain unresolved

The local manifest documents 17,516 hourly records: 8,760 for DE and 8,756 for FR, with four missing FR hours and 8,756 common timestamps. The API identifies its output as location-based gCO2eq/kWh, based on ENTSO-E generation data and IPCC AR6 lifecycle median factors. The API's source-code repository being MIT-licensed does not automatically license the returned dataset. The API output-data licence is unclear in the current project notes. Obtain written clarification or use a dataset with explicit reuse terms before publicly redistributing data. Cite the API as a third-party derived source, not as an official ENTSO-E carbon-intensity dataset. Do not impute the four missing hours.

### 7. Literature review and contribution statement need a full update

The existing reference list is too short for a journal paper and misses directly relevant 2025 work. At minimum, incorporate and critically compare:
- Asadov et al. (2025), *Carbon-Aware Spatio-Temporal Workload Shifting in Edge–Cloud Environments: A Review and Novel Algorithm*, Sustainability 17(14), 6433, DOI 10.3390/su17146433.
- Kristiansson et al. (2025), *Carbon-Aware Scheduling for Cyber-Physical Systems in the Edge-Cloud Continuum*, IEEE ICPS 2025, DOI 10.1109/ICPS65515.2025.11087897.
- Wu et al. (2025), *CarbonEdge: Leveraging Mesoscale Spatial Carbon-Intensity Variations for Low Carbon Edge Computing*, arXiv:2502.14076 (verify publication status before classifying as peer-reviewed).
- Zhu et al. (2025), *Does Energy-efficiency Mean Carbon-awareness? A Critical Evaluation of Sustainable Serverless Edge Scheduling*, UCC 2025, DOI 10.1145/3773274.3774929.
- Recent 2026 carbon-aware edge/cloud scheduling work identified in the literature search; verify bibliographic metadata and publication status before citing.

Do not claim that QUBO scheduling itself is novel. Position the contribution around the exact implementation choices and the empirical evidence that can be defended: conservative resource quantization, explicit rejection-cost sensitivity, feasibility validation/fallback, and regime-dependent performance trade-offs. A systematic search protocol (databases, query strings, dates, inclusion/exclusion criteria) is needed if the literature section is described as systematic.

### 8. Manuscript quality and replication package

The existing 38-page document is closer to a technical project report than a focused journal manuscript. Several figure captions are generated from filenames (for example, "Rejectionsensitivitycarbon") and need proper explanatory captions. The paper also contains author/supervisor placeholders and unresolved provenance notes. Rebuild it in the target venue's format after the experiments and claims are stable.

For publication, prepare a clean replication package containing:
- exact source revision and release tag;
- environment lockfile and platform information;
- dataset acquisition and preprocessing scripts;
- lawful data access instructions, checksums, and derived-data documentation;
- complete experiment configurations and seeds;
- scripts to regenerate every result table and figure;
- raw per-run outputs where redistribution is allowed;
- software licence and a persistent archive/DOI (for example, Zenodo).

The current GitHub repository is private, so a reviewer cannot independently access it. Do not change repository visibility without the author's explicit approval. Prepare a public-safe artifact release separately, after checking data rights and removing local-only files.

## Proposed publication work sequence

1. Freeze the current manuscript and preserve its original results.
2. Run the new paired statistical audit and reconcile every number in the paper with CSV outputs.
3. Add an independent real-duration workload trace, if access and licence permit.
4. Add scale, carbon-signal, capacity, and common-compute-budget experiments; predefine the primary metric and comparison family.
5. Add ablations for QUBO formulation, quantization, local search, and rejection cost.
6. Update the literature review and rewrite the contribution/novelty statement against the 2025–2026 state of the art.
7. Rebuild a concise journal-style manuscript, regenerate figures/tables, and prepare a public replication package.
8. Select a journal/conference and apply its exact scope, length, reference, and artifact requirements.

## External methodological references checked

- Official Azure Trace for Packing 2020 documentation and attribution: https://github.com/Azure/AzurePublicDataset/blob/master/AzureTracesForPacking2020.md
- Hadary et al., OSDI 2020, *Protean: VM Allocation Service at Scale*: https://www.usenix.org/conference/osdi20/presentation/hadary
- Asadov et al., 2025 review and algorithm: https://doi.org/10.3390/su17146433
- Kristiansson et al., IEEE ICPS 2025: https://doi.org/10.1109/ICPS65515.2025.11087897
- ACM SIGMOD reproducibility initiative: https://reproducibility.sigmod.org/

## 9. Reproducible statistical audit completed on 1 December 2026

The new `experiments/audit_primary_results.py` was executed against the 100-seed primary CSV with 30,000 paired bootstrap resamples per comparison. It wrote:
- `results/publication_primary_summary.csv`
- `results/publication_primary_paired_tests.csv`

For modeled carbon per completed workload, CA-QIS minus baseline results were:
- Greedy: mean paired difference -0.00009881 gCO2e; paired bootstrap 95% CI [-0.00012725, -0.00007172]; 41 CA-QIS-better, 59 ties, 0 worse; Holm-adjusted Wilcoxon p = 1.45e-7.
- GA: mean paired difference +0.00002648 gCO2e; paired bootstrap 95% CI [0.00000630, 0.00005372]; 1 better, 60 ties, 39 worse; Holm-adjusted Wilcoxon p = 5.47e-9.
- MILP: mean paired difference +0.00002875 gCO2e; paired bootstrap 95% CI [0.00000815, 0.00005607]; 1 better, 59 ties, 40 worse; Holm-adjusted Wilcoxon p = 3.45e-9.

For the shared normalized solver objective, CA-QIS had a mean paired gap of +0.02401 (1.60% average paired relative difference) versus GA and +0.02768 (1.72%) versus MILP. It was worse in 42 seeds and tied in 57 against GA; worse in 44 and tied in 56 against MILP. This indicates that CA-QIS often reaches the same solution as the stronger references, but when it differs, it is usually worse. Its mean decision time remains much higher.

The 100-seed carbon comparison's mean-of-means percentage difference differs from the mean of per-seed relative differences because many paired outcomes are exact ties. The paper must define which aggregation is reported and show the paired distribution.

**Required manuscript correction:** remove any statement that CA-QIS is statistically indistinguishable from GA or MILP in this 100-seed comparison. The current evidence indicates lower modeled carbon than Greedy, but statistically higher modeled carbon and a worse shared objective than GA/MILP, alongside substantial decision overhead. Interpret the p-values with the effect sizes, ties, seed pairing, and simulation limitations.

## 10. Manuscript revision 1 completed on 1 December 2026

A new focused, single-column journal-style manuscript was generated from the verified implementation and results:
- `paper/CAQIS_Publication_Manuscript_v1.pdf` — 17 pages.
- `paper/CAQIS_Publication_Manuscript_v1.docx` — editable Word source.
- `paper/CAQIS_Publication_Manuscript_v1.html` — generation source.
- `paper/publication_figures/` — six high-resolution figures.
- `paper/CAQIS_Publication_Manuscript_v1_README.md` — scope, revision notes and remaining work.
- `scripts/reproduce_publication.ps1` — PowerShell reproduction workflow.

The manuscript replaces the former 38-page expanded report as the recommended *publication-oriented draft* while preserving the earlier PDF and DOCX unchanged. It now has a focused abstract, research questions, related-work comparison, explicit system boundary, mathematical model, solver procedure, workload and carbon provenance, results, limitations, declarations, and 17 references. It incorporates the paired statistical audit and the trace-specific quantization diagnostic.

Local validation on 1 December 2026:
- Word COM exported the manuscript to PDF and editable DOCX.
- Manuscript length: 17 PDF pages, 5 tables, 6 embedded figures.
- Test suite: 43 passed.
- Ruff: all checks passed.
- PowerShell reproduction script: syntax parsed successfully.

The new document remains a generic journal-style manuscript rather than a venue-formatted submission. The author and declaration fields need completion. The main research gaps remain: independent workload trace with observed durations, common-compute-budget comparison, targeted ablations, stronger power calibration or sensitivity analysis, carbon-data licence clarification, and a public artifact archive with a persistent DOI. Do not describe this draft as accepted or submission-ready until those issues and the selected venue's requirements are resolved.
