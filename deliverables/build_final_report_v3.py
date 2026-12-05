from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from pathlib import Path
import csv
R=Path(r"D:\\CA-QIS-Research")
src=R/"paper/CAQIS_Professional_Research_Paper_Improved_v2.docx"
doc=Document(src)
doc.add_page_break()
h=doc.add_heading("Appendix: Cross-Workflow Bottleneck-Aware Carbon Scheduling",level=1)
doc.add_paragraph("This appendix records the additional workflow-aware experiments completed after the main technical report revision. It extends, but does not replace, the original CA-QIS research topic.")
doc.add_heading("A. Shared-link workflow pilot",level=2)
doc.add_paragraph("Four dependent workflows with 24 tasks share one modeled backbone link. Ten deterministic seeds are evaluated at 25, 50 and 100 Mbps and against a no-contention ablation.")
t=doc.add_table(rows=1,cols=4)
for c,v in zip(t.rows[0].cells,["Condition","Completion","Makespan","Carbon/task"]): c.text=v
for row in [("No contention","100.0%","10.61 s","0.000252 gCO2"),("25 Mbps","75.4%","17.30 s","0.000267 gCO2"),("50 Mbps","97.1%","15.00 s","0.000257 gCO2"),("100 Mbps","98.3%","12.19 s","0.000254 gCO2")]:
 cells=t.add_row().cells
 for c,v in zip(cells,row): c.text=v
doc.add_paragraph("The shared-link conditions reduce completion and increase makespan, particularly at 25 Mbps. Carbon per completed task is slightly higher under shared-link conditions; lower total carbon in some cases is partly caused by fewer completed tasks and is not an efficiency gain.")
doc.add_heading("B. Paired one-factor sensitivity",level=2)
doc.add_paragraph("An 80-instance paired study varied link capacity and edge carbon intensity independently, with ten deterministic workload seeds per condition. All 80 refined schedules passed independent feasibility validation, with zero deadline misses. Mean modeled carbon reduction declined from 27.87% at 90 gCO2/kWh to 1.01% at 320 gCO2/kWh. Network results were 16.43% at 16 Mbps and 16.13% at 32, 64 and 100 Mbps.")
doc.add_heading("C. Two-factor factorial sensitivity",level=2)
doc.add_paragraph("A 4 × 4 factorial experiment varied link capacity (16, 32, 64, 100 Mbps) and edge intensity (60, 120, 180, 240 gCO2/kWh) together. Four paired deterministic seeds were used at each of 16 combinations, for 64 instances. Cloud intensity remained fixed at 420 gCO2/kWh.")
with open(R/"results/two_factor_sensitivity_summary.csv",newline="",encoding="utf-8") as f: rows=list(csv.DictReader(f))
t=doc.add_table(rows=1,cols=4)
for c,v in zip(t.rows[0].cells,["Link Mbps","Edge intensity","Carbon reduction mean (SD)","Makespan mean"]): c.text=v
for x in rows:
 cells=t.add_row().cells
 vals=[f'{float(x["link_capacity_mbps"]):g}',f'{float(x["edge_carbon_intensity_gco2_kwh"]):g}',f'{float(x["carbon_reduction_percent_mean"]):.2f}% ({float(x["carbon_reduction_percent_sd"]):.2f})',f'{float(x["refined_makespan_s_mean"]):.2f} s']
 for c,v in zip(cells,vals): c.text=v
doc.add_paragraph("All 64 schedules passed independent feasibility validation and there were zero deadline misses. Mean carbon reduction ranged from 7.88% to 33.80%. Results declined with increasing edge intensity. For the tested workload family, the network-capacity response plateaued above 32 Mbps.")
for f,cap in [(R/"figures/two_factor_carbon_reduction.png","Figure A1. Carbon reduction across factorial conditions."),(R/"figures/two_factor_makespan.png","Figure A2. Makespan across factorial conditions."),(R/"figures/two_factor_runtime.png","Figure A3. Refinement runtime across factorial conditions.")]:
 if f.exists():
  doc.add_picture(str(f),width=Inches(5.5)); p=doc.add_paragraph(cap); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
doc.add_heading("D. Scope and limitations of the extension",level=2)
for x in [
"All workloads, runtimes, node power values and carbon signals are synthetic; no physical emissions or network measurements are claimed.",
"The shared link uses exclusive transfer reservations rather than packet-level queuing or bandwidth sharing.",
"The factorial design has four seeds and one DAG structure family, so results are exploratory rather than broadly generalizable.",
"Carbon reduction is relative to a feasible greedy seed, not an optimal solver or matched state-of-the-art baseline.",
"The refinement method is deterministic classical coordinate descent. No quantum advantage is claimed.",
"The cross-workflow heuristic and time-expanded QUBO remain separate prototypes; a dependency-aware integrated QUBO optimizer is future work."
]: doc.add_paragraph("• " + x)
doc.add_paragraph("Reproduction scripts and full instance-level data are provided in the repository under experiments/, results/, figures/ and docs/. See docs/two_factor_sensitivity.md and docs/factor_sensitivity_design.md.")
out=R/"deliverables/CAQIS_Professional_Research_Report_v3.docx"
doc.save(out); print(f"Created {out}; appended 16 factorial conditions.")
