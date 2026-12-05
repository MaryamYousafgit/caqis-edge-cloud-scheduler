from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pathlib import Path
R=Path(r"D:\\CA-QIS-Research"); O=R/"deliverables"; O.mkdir(exist_ok=True)
p=Presentation(); p.slide_width=Inches(13.333); p.slide_height=Inches(7.5)
navy=RGBColor(25,43,62); green=RGBColor(53,112,92); dark=RGBColor(40,48,55); white=RGBColor(255,255,255)
def bg(sl,c=white):
 x=sl.shapes.add_shape(MSO_SHAPE.RECTANGLE,0,0,p.slide_width,p.slide_height); x.fill.solid(); x.fill.fore_color.rgb=c; x.line.fill.background(); sl.shapes._spTree.remove(x._element); sl.shapes._spTree.insert(2,x._element)
def txt(sl,t,x,y,w,h,z=21,c=dark,b=False):
 q=sl.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h)); f=q.text_frame; f.word_wrap=True; f.margin_left=Inches(.05); f.margin_right=Inches(.05); a=f.paragraphs[0]; a.text=t; a.font.name="Aptos"; a.font.size=Pt(z); a.font.bold=b; a.font.color.rgb=c
def add(title,items,sub=""):
 sl=p.slides.add_slide(p.slide_layouts[6]); bg(sl); bar=sl.shapes.add_shape(MSO_SHAPE.RECTANGLE,0,0,p.slide_width,Inches(.2)); bar.fill.solid(); bar.fill.fore_color.rgb=green; bar.line.fill.background()
 txt(sl,title,.65,.5,12,.7,30,navy,True)
 if sub: txt(sl,sub,.7,1.2,12,.5,15,green)
 y=1.65 if sub else 1.45
 for item in items: txt(sl,"•  "+item,.9,y,11.6,.76,20); y+=.91
 txt(sl,"CA-QIS  |  NUST CEME",.7,7.1,6,.2,9,green,True); txt(sl,str(len(p.slides)),12.2,7.1,.4,.2,9,green)
sl=p.slides.add_slide(p.slide_layouts[6]); bg(sl,navy)
txt(sl,"CARBON-AWARE HYBRID CLASSICAL AND\nQUANTUM-INSPIRED SOFTWARE ARCHITECTURE",.85,1.05,11.8,1.55,30,white,True)
txt(sl,"FOR RESOURCE-CONSTRAINED EDGE ENVIRONMENTS",.9,2.8,11.5,.6,21,RGBColor(190,210,198),True)
txt(sl,"Research progress, implementation and evaluation",.9,4.0,10,.5,19,white)
txt(sl,"Maryam Yousaf  |  MS Software Engineering  |  NUST CEME",.9,5.8,11,.4,15,white)
add("Research problem",["Edge and cloud resources differ in capacity, energy use and carbon intensity.","Independent workloads compete for CPU, memory and network resources.","Carbon-efficient placement must remain feasible and respect deadlines.","Dependent workflows introduce shared-link bottlenecks and downstream completion effects."],"The challenge is balancing modeled carbon cost with feasibility and service performance.")
add("Research objectives",["Develop a carbon-aware edge–cloud scheduling framework with classical and quantum-inspired optimization components.","Represent placement, resource limits and explicit defer/rejection decisions.","Extend evaluation toward dependent workflows sharing constrained network links.","Measure feasibility, completion, modeled carbon, makespan and scheduling overhead.","Separate simulated estimates from physical measurements."])
add("CA-QIS architecture",["Input: workload requirements, node capacities, deadlines and carbon-intensity signals.","Optimization: QUBO/Ising formulation with classical heuristic and solver baselines.","Decision: placement or explicit deferral, followed by independent feasibility validation.","Fallback: safe classical scheduling when an optimized decision is infeasible or unavailable.","Evaluation: carbon, completion, makespan, feasibility and runtime."],"The original CA-QIS architecture remains the foundation.")
add("Cross-workflow extension",["Four dependent workflows with 24 tasks in the initial pilot.","Each workflow is a six-task chain; tasks share a modeled backbone link.","Network capacity conditions: 25, 50 and 100 Mbps.","Ten deterministic synthetic seeds; matched shared-link and no-contention inputs.","The extension is a separate workflow-aware heuristic, not yet an integrated dependency-aware QUBO optimizer."])
add("Experimental methodology",["Use deterministic seeds to compare the same generated workloads across conditions.","Independently validate assignment, precedence, transfer reservations, node resources and deadlines.","Report completion rate and makespan alongside modeled carbon per completed task.","Run paired sensitivity conditions while changing one environmental factor at a time.","Workloads, carbon signals and network behavior remain synthetic model assumptions."])
add("Initial shared-link pilot",["No-contention ablation: 100.0% completion; 10.61 s mean makespan.","25 Mbps shared link: 75.4% completion; 17.30 s mean makespan.","50 Mbps shared link: 97.1% completion; 15.00 s mean makespan.","100 Mbps shared link: 98.3% completion; 12.19 s mean makespan.","Constrained shared links can delay dependent workflows and reduce completion."],"Ten seeds × 24 tasks per condition; synthetic simulation estimates.")
add("Paired and factorial sensitivity",["One-factor study: 80 instances across four network and four carbon levels, with ten paired seeds; all schedules feasible and zero deadline misses.","Mean carbon reduction fell from 27.87% at 90 gCO₂/kWh to 1.01% at 320 gCO₂/kWh.","Factorial study: 64 instances across 16 network/carbon combinations, with four paired seeds.","All 64 factorial schedules were feasible with zero deadline misses; mean reduction ranged from 7.88% to 33.80%.","Network results plateaued above 32 Mbps in this workload family; reductions are relative to a feasible greedy seed."],"Synthetic sensitivity evidence; not an optimality or real-world performance claim.")
add("Interpretation",["Results indicate a service-versus-carbon trade-off under modeled network pressure.","Carbon benefit depends strongly on the relative edge/cloud carbon-intensity assumptions.","Network effects plateau in the tested workload range above 32 Mbps.","The experiments do not establish real-world emissions savings, optimality or quantum advantage.","Broader DAG structures and realistic bandwidth sharing remain future work."])
add("Limitations and next validation",["Workloads, runtimes, power and carbon values are synthetic inputs.","Transfers use exclusive reservations rather than packet-level bandwidth sharing.","Cross-workflow heuristic is not integrated into the time-expanded QUBO pipeline.","Sensitivity seeds share one DAG topology; broader workload diversity is needed.","Compare against matched dependency-aware baselines and tractable MILP references."])
add("Conclusion",["CA-QIS provides a research prototype for carbon-aware edge–cloud scheduling.","The workflow pilot shows shared-link constraints can affect completion and makespan.","Paired sensitivity results show modeled carbon benefit changes with edge intensity and link capacity.","The next step is integrated optimization and stronger baseline validation.","No quantum advantage or physical emissions reduction is claimed."])
add("Reproducibility",["Repository: github.com/MaryamYousafgit/caqis-edge-cloud-scheduler","Branch: publication-revision; latest commit: 01b932b.","Before factorial extension: 86 tests passed and Ruff checks passed.","Experiment scripts, CSV outputs, figures and design notes are maintained in the project.","Re-run final tests after the current factorial experiment is incorporated."])
f=O/"CAQIS_Project_Presentation.pptx"; p.save(f); print(f"Created {f}; slides={len(p.slides)}")
