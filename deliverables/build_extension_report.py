from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from pathlib import Path
import csv

R=Path(r"D:\\CA-QIS-Research"); O=R/"deliverables"; O.mkdir(exist_ok=True)
doc=Document()
sec=doc.sections[0]; sec.top_margin=Inches(.7); sec.bottom_margin=Inches(.7); sec.left_margin=Inches(.8); sec.right_margin=Inches(.8)
styles=doc.styles
styles["Normal"].font.name="Aptos"; styles["Normal"].font.size=Pt(10)
for st in ("Title","Heading 1","Heading 2"):
 styles[st].font.name="Aptos Display"
styles["Title"].font.color.rgb=RGBColor(25,43,62)
styles["Heading 1"].font.color.rgb=RGBColor(53,112,92)
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=p.add_run("CROSS-WORKFLOW SCHEDULING\nEXPERIMENTAL EXTENSION"); r.bold=True; r.font.size=Pt(22); r.font.color.rgb=RGBColor(25,43,62)
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
p.add_run("Supplementary research report for the CA-QIS project\n").italic=True
p.add_run("Maryam Yousaf | MS Software Engineering | NUST CEME")
doc.add_paragraph("Original research title: Carbon-Aware Hybrid Classical and Quantum-Inspired Software Architecture for Resource-Constrained Edge Environments.")
doc.add_heading("1. Purpose and scope",1)
doc.add_paragraph("This report documents an experimental extension examining carbon-aware scheduling across multiple dependent workflows that share constrained network resources. The extension preserves the original CA-QIS topic. It does not replace the original optimizer or claim that the new workflow heuristic is already integrated into the time-expanded QUBO.")
doc.add_heading("2. Initial shared-link pilot",1)
doc.add_paragraph("The pilot models four dependent workflows containing 24 tasks in total. Each workflow is a six-task linear chain. Tasks share one modeled backbone link at 25, 50 or 100 Mbps. Ten deterministic synthetic seeds are evaluated. A no-contention ablation retains workflow dependencies and node reservations but removes the shared transfer path.")
t=doc.add_table(rows=1, cols=4); t.style="Light Shading Accent 1"
for c,v in zip(t.rows[0].cells,["Condition","Completion","Mean makespan","Carbon / completed task"]): c.text=v
pilot=[("No contention","100.0%","10.61 s","0.000252 gCO2"),("25 Mbps","75.4%","17.30 s","0.000267 gCO2"),("50 Mbps","97.1%","15.00 s","0.000257 gCO2"),("100 Mbps","98.3%","12.19 s","0.000254 gCO2")]
for row in pilot:
 cells=t.add_row().cells
 for c,v in zip(cells,row): c.text=v
doc.add_paragraph("Interpretation: the constrained shared link can delay dependent workflows and reduce completion. Carbon per completed task is slightly higher under shared-link conditions. Lower total carbon in some constrained conditions is caused partly by fewer completed tasks and must not be interpreted as improved carbon efficiency.")
doc.add_heading("3. Paired one-factor sensitivity",1)
doc.add_paragraph("A separate 80-instance experiment uses ten paired seeds at four link capacities (16, 32, 64, 100 Mbps) while holding edge intensity at 160 gCO2/kWh, and ten paired seeds at four edge intensities (90, 160, 240, 320 gCO2/kWh) while holding link capacity at 32 Mbps. All 80 refined schedules were independently feasible and there were zero deadline misses.")
doc.add_paragraph("Mean carbon reduction relative to the feasible greedy seed declined from 27.87% at 90 gCO2/kWh to 1.01% at 320 gCO2/kWh. In the network sweep, mean reduction was 16.43% at 16 Mbps and 16.13% at 32, 64 and 100 Mbps. These are synthetic, model-specific results.")
doc.add_heading("4. Two-factor factorial sensitivity",1)
doc.add_paragraph("A 4 × 4 factorial design varies link capacity (16, 32, 64, 100 Mbps) and edge carbon intensity (60, 120, 180, 240 gCO2/kWh) together. Four deterministic workload seeds are paired across all 16 combinations, yielding 64 instances. Cloud intensity remains fixed at 420 gCO2/kWh. The workload generator creates eight tasks across three workflows with a fixed DAG structure per seed.")
with open(R/"results/two_factor_sensitivity_summary.csv",newline="",encoding="utf-8") as f: rows=list(csv.DictReader(f))
t=doc.add_table(rows=1,cols=4); t.style="Light Shading Accent 1"
for c,v in zip(t.rows[0].cells,["Link Mbps","Edge gCO2/kWh","Mean carbon reduction","Mean makespan"]): c.text=v
for x in rows:
 cells=t.add_row().cells
 vals=[f'{float(x["link_capacity_mbps"]):g}',f'{float(x["edge_carbon_intensity_gco2_kwh"]):g}',f'{float(x["carbon_reduction_percent_mean"]):.2f}% (SD {float(x["carbon_reduction_percent_sd"]):.2f})',f'{float(x["refined_makespan_s_mean"]):.2f} s']
 for c,v in zip(cells,vals): c.text=v
doc.add_paragraph("All 64 schedules passed independent feasibility validation and there were zero deadline misses. For every tested carbon intensity, the mean carbon reduction at 16 Mbps exceeded the results at 32 Mbps and above. The 32, 64 and 100 Mbps conditions produced identical mean values in this scenario family, indicating a plateau above 32 Mbps for these generated workloads. Carbon reduction decreased as edge intensity rose, consistent with the narrowing carbon advantage relative to the fixed cloud intensity.")
for fpath,caption in [(R/"figures/two_factor_carbon_reduction.png","Figure 1. Mean modeled carbon reduction across the two-factor design."),(R/"figures/two_factor_makespan.png","Figure 2. Mean refined makespan across the two-factor design."),(R/"figures/two_factor_runtime.png","Figure 3. Mean refinement runtime across the two-factor design.")]:
 if fpath.exists():
  doc.add_picture(str(fpath),width=Inches(5.8)); p=doc.add_paragraph(caption); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
doc.add_heading("5. Methodological limitations",1)
for x in [
"All workloads, runtimes, node power values and carbon intensities are synthetic model inputs; no physical emissions or network measurements are claimed.",
"The shared link uses exclusive transfer reservations, not packet-level queuing or bandwidth sharing.",
"The factorial experiment uses four paired seeds and one DAG structure family. It is exploratory and not a broad generalization.",
"The refinement procedure is deterministic classical coordinate descent. It is not evidence of quantum advantage.",
"Carbon reduction is measured relative to a feasible greedy seed, not an optimal solution or a matched state-of-the-art baseline.",
"The cross-workflow heuristic and time-expanded QUBO remain separate prototypes; integrated optimization is future work."
]: doc.add_paragraph(x,style="List Bullet")
doc.add_heading("6. Conclusion",1)
doc.add_paragraph("The experiments show that shared-link capacity and the relative edge/cloud carbon assumptions affect scheduling outcomes in the modeled scenarios. The strongest supported contribution at this stage is a reproducible synthetic evaluation of cross-workflow bottlenecks and carbon sensitivity. Further work must integrate the dependency-aware constraints into the optimization formulation and compare against matched dependency-aware baselines before stronger performance or novelty claims are made.")
doc.add_heading("Reproduction",1)
doc.add_paragraph("From the repository root, run: python experiments\\run_cross_workflow_bottleneck.py (see docs/crossworkflowstudy.md); python experiments\\run_factor_sensitivity.py --seeds 10; python experiments\\run_two_factor_sensitivity.py --seeds 4; python experiments\\analyze_two_factor_sensitivity.py.")
doc.add_paragraph("The factorial CSV, summary CSV, analysis script and figures are retained under results/, experiments/ and figures/.")
path=O/"CAQIS_Cross_Workflow_Extension_Report.docx"; doc.save(path); print(f"Created {path}; factorial rows={len(rows)}")
