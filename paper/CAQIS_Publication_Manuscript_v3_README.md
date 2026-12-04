# CA-QIS publication manuscript — revision 3

## Current manuscript files

- CAQIS_Publication_Manuscript_v3.pdf — 18-page PDF.
- CAQIS_Publication_Manuscript_v3.docx — editable Word version.
- CAQIS_Publication_Manuscript_v1.pdf and .docx — preserved original publication-oriented draft.
- CAQIS_Publication_Manuscript_v2.pdf and .docx — preserved implementation-status revision.

Revision 3 corrects the author name and repository URL, documents the optional assignment-repair and selective-quantization components without overstating their role, and adds the completed 100-seed paired repair ablation.

## What revision 3 reports

- The original CA-QIS primary benchmark findings remain unchanged.
- The optional repair operator remains disabled by default.
- In the separate 100-seed paired ablation, no statistically reliable change was detected in completion, modeled carbon per completed workload, combined normalized objective, or decision time.
- The mean modeled carbon per completed workload was higher with repair, but the paired confidence interval included zero and the tie-aware Wilcoxon test was not significant.
- The selective quantization helper is diagnostic only; it does not currently rerun QUBO or alter the default scheduling loop.
- The project test suite passed 53 tests and Ruff passed on 4 December 2026.

The full repair-ablation protocol is documented in docs/repair_ablation.md. The run-level CSV is retained locally at results/repair_ablation_100seed_fixed.csv and excluded from Git while third-party carbon-data reuse terms remain unresolved.

## Important limitations

This remains a research manuscript draft, not a camera-ready paper or an accepted publication. It is in a generic single-column format, and declarations still require author confirmation. The evaluation remains simulation-based, uses a four-node topology, synthetic runtime/network/power assumptions, geographically unmatched workload and carbon inputs, and solver-specific budgets. The repository is private. The carbon API output-data licence still needs clarification before any public redistribution.

Do not submit this version unchanged. The next research work should improve the technical model and evaluation, then revise the manuscript to match those actual results. The previous expanded reports and v1/v2 manuscripts are preserved.
