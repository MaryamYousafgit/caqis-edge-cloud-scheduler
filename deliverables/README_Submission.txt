CA-QIS SEMESTER PROJECT DELIVERABLES

Main updated technical report:
- CAQIS_Professional_Research_Report_v3.pdf
- CAQIS_Professional_Research_Report_v3.docx
This is based on the existing 37-page technical report revision 2, with a new appendix documenting the cross-workflow pilot, paired sensitivity study, 64-instance factorial experiment, figures, results and limitations.

Presentation:
- CAQIS_Project_Presentation.pdf
- CAQIS_Project_Presentation.pptx
12 slides.

Supplementary extension report:
- CAQIS_Cross_Workflow_Extension_Report.pdf
- CAQIS_Cross_Workflow_Extension_Report.docx

Research artifacts are also in the repository:
- docs/crossworkflowstudy.md
- docs/factor_sensitivity_design.md
- docs/two_factor_sensitivity.md
- experiments/run_factor_sensitivity.py
- experiments/run_two_factor_sensitivity.py
- experiments/analyze_two_factor_sensitivity.py
- results/factor_sensitivity.csv
- results/factor_sensitivity_summary.csv
- results/two_factor_sensitivity.csv
- results/two_factor_sensitivity_summary.csv
- figures/two_factor_carbon_reduction.png
- figures/two_factor_makespan.png
- figures/two_factor_runtime.png

Important research-integrity notes:
- The evaluation is simulation-based with synthetic workloads, power and carbon inputs.
- The cross-workflow heuristic and time-expanded QUBO are separate prototypes; do not describe them as an integrated dependency-aware QUBO optimizer.
- The refinement method is classical coordinate descent; no quantum advantage is claimed.
- The 64-instance factorial study uses four paired seeds and one DAG structure family.
- The project test suite last passed 86 tests; Ruff passed repository-wide after the analyzer import fix.
- Conference submission, acceptance and similarity report are not included or claimed.
- Confirm supervisor details, institutional declarations, references and required submission format before formal submission.
