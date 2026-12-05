from __future__ import annotations

import csv
import statistics
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt

ROOT=Path(r"D:\\CA-QIS-Research")
src=ROOT/"results/two_factor_sensitivity.csv"
out=ROOT/"results/two_factor_sensitivity_summary.csv"
fig=ROOT/"figures"
with src.open(newline="",encoding="utf-8") as f: rows=list(csv.DictReader(f))
if not rows: raise SystemExit("No rows in factorial output")
groups=defaultdict(list)
for r in rows: groups[(float(r["link_capacity_mbps"]),float(r["edge_carbon_intensity_gco2_kwh"]))].append(r)
metrics=("carbon_reduction_percent","refined_carbon_gco2","refined_makespan_s","refinement_runtime_ms")
summary=[]
for (link,intensity),g in sorted(groups.items()):
 d={"link_capacity_mbps":link,"edge_carbon_intensity_gco2_kwh":intensity,"instances":len(g)}
 for m in metrics:
  vals=[float(x[m]) for x in g]; d[m+"_mean"]=statistics.mean(vals); d[m+"_sd"]=statistics.stdev(vals) if len(vals)>1 else 0.0
 d["feasible_count"]=sum(x["refined_feasible"].lower()=="true" for x in g)
 d["deadline_miss_total"]=sum(int(x["refined_deadline_misses"]) for x in g)
 summary.append(d)
with out.open("w",newline="",encoding="utf-8") as f:
 w=csv.DictWriter(f,fieldnames=list(summary[0])); w.writeheader(); w.writerows(summary)
fig.mkdir(exist_ok=True)
for metric,label,filename in [
 ("carbon_reduction_percent_mean","Mean carbon reduction (%)","two_factor_carbon_reduction.png"),
 ("refined_makespan_s_mean","Mean refined makespan (s)","two_factor_makespan.png"),
 ("refinement_runtime_ms_mean","Mean refinement runtime (ms)","two_factor_runtime.png")]:
 links=sorted({d["link_capacity_mbps"] for d in summary}); ints=sorted({d["edge_carbon_intensity_gco2_kwh"] for d in summary})
 matrix=[[next(d[metric] for d in summary if d["link_capacity_mbps"]==l and d["edge_carbon_intensity_gco2_kwh"]==i) for l in links] for i in ints]
 plt.figure(figsize=(8,5)); im=plt.imshow(matrix,aspect="auto",origin="lower")
 plt.xticks(range(len(links)),[f"{x:g}" for x in links]); plt.yticks(range(len(ints)),[f"{x:g}" for x in ints])
 plt.xlabel("Shared-link capacity (Mbps)"); plt.ylabel("Edge carbon intensity (gCO2/kWh)")
 plt.title(label+" by network and carbon condition"); plt.colorbar(im,label=label); plt.tight_layout()
 plt.savefig(fig/filename,dpi=180); plt.close()
 print("Figure:",fig/filename)
print(f"Rows={len(rows)}; factor combinations={len(summary)}; seeds/combination={len(rows)//len(summary)}")
print("Feasible:",sum(d["feasible_count"] for d in summary),"/",len(rows))
print("Deadline misses:",sum(d["deadline_miss_total"] for d in summary))
for d in summary:
 print(f"link={d['link_capacity_mbps']:g} Mbps edge={d['edge_carbon_intensity_gco2_kwh']:g}: carbon reduction={d['carbon_reduction_percent_mean']:.2f}% (SD {d['carbon_reduction_percent_sd']:.2f}), makespan={d['refined_makespan_s_mean']:.2f}s, feasible={d['feasible_count']}/{d['instances']}")
print("Summary:",out)
