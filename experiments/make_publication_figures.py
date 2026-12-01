from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "paper" / "publication_figures"
OUT.mkdir(parents=True, exist_ok=True)
d = pd.read_csv(ROOT / "results" / "publication_primary_summary.csv")
labels = {"round_robin":"Round Robin","minimum_completion_time":"Min. completion","carbon_aware_greedy":"Carbon-aware greedy","genetic_algorithm":"Genetic algorithm","caqis_hybrid":"CA-QIS","milp_reference":"MILP reference"}
order = list(labels)
carbon = d[d.metric == "estimated_carbon_per_completed_workload_gco2"].set_index("policy").loc[order]
x = np.arange(len(order))
fig, ax = plt.subplots(figsize=(8.4,4.8))
ax.bar(x, carbon["mean"].to_numpy()*1e6, yerr=carbon["std"].to_numpy()*1e6, capsize=3)
ax.set_xticks(x,[labels[k] for k in order],rotation=18,ha="right")
ax.set_ylabel("Modeled carbon per completed workload (Âµg CO2e)")
ax.set_title("Primary 100-seed benchmark: carbon per completed workload")
ax.grid(axis="y",alpha=.25); fig.tight_layout()
fig.savefig(OUT/"primary_carbon.png",dpi=300,bbox_inches="tight"); plt.close(fig)
decision = d[d.metric == "decision_time_ms"].set_index("policy").loc[order]
fig, ax = plt.subplots(figsize=(8.4,4.8))
ax.bar(x,decision["mean"].to_numpy(),yerr=decision["std"].to_numpy(),capsize=3)
ax.set_yscale("log"); ax.set_xticks(x,[labels[k] for k in order],rotation=18,ha="right")
ax.set_ylabel("Mean scheduler decision time (ms, log scale)")
ax.set_title("Primary 100-seed benchmark: decision overhead")
ax.grid(axis="y",alpha=.25,which="both"); fig.tight_layout()
fig.savefig(OUT/"primary_decision_time.png",dpi=300,bbox_inches="tight"); plt.close(fig)
p=pd.read_csv(ROOT/"results"/"publication_primary_paired_tests.csv")
p=p[p.metric=="estimated_carbon_per_completed_workload_gco2"]
keys=["carbon_aware_greedy","genetic_algorithm","milp_reference"]
rows=[p[p.comparison.str.endswith(k)].iloc[0] for k in keys]
means=np.array([r["mean_difference"] for r in rows])*1e6
lo=np.array([r["paired_bootstrap_ci95_low"] for r in rows])*1e6
hi=np.array([r["paired_bootstrap_ci95_high"] for r in rows])*1e6
fig,ax=plt.subplots(figsize=(8.4,4.8))
ax.errorbar(means,np.arange(3),xerr=[means-lo,hi-means],fmt="o",capsize=4)
ax.axvline(0,linewidth=1,linestyle="--"); ax.set_yticks(np.arange(3),["Greedy","Genetic algorithm","MILP"])
ax.set_xlabel("Paired difference: CA-QIS minus comparator (Âµg CO2e)")
ax.set_title("Paired-seed effect estimates with 95% bootstrap intervals")
ax.grid(axis="x",alpha=.25); fig.tight_layout()
fig.savefig(OUT/"paired_effects.png",dpi=300,bbox_inches="tight"); plt.close(fig)
fig,ax=plt.subplots(figsize=(9,5.4)); ax.set_xlim(0,10); ax.set_ylim(0,7); ax.axis("off")
boxes=[(0.4,5.35,2.3,1.0,"Workload and node profiles"),(3.85,5.35,2.3,1.0,"Regional carbon input"),(7.25,5.35,2.3,1.0,"Candidate filtering and cost scaling"),(7.25,3.45,2.3,1.0,"QUBO construction: assignment and slack"),(3.85,3.45,2.3,1.0,"Classical annealing and local search"),(0.4,3.45,2.3,1.0,"Independent plan validation"),(0.4,1.35,2.3,1.0,"Validated plan or greedy fallback"),(3.85,1.35,2.3,1.0,"Metrics and experiment outputs")]
for x0,y0,w,h,label in boxes:
 ax.add_patch(plt.Rectangle((x0,y0),w,h,fill=False,linewidth=1.3)); ax.text(x0+w/2,y0+h/2,label,ha="center",va="center",fontsize=8,wrap=True)
def arrow(a,b): ax.annotate("",xy=b,xytext=a,arrowprops={"arrowstyle": "->", "lw": 1.2})
arrow((2.7,5.85),(3.85,5.85)); arrow((6.15,5.85),(7.25,5.85)); arrow((8.4,5.35),(8.4,4.45)); arrow((7.25,3.95),(6.15,3.95)); arrow((3.85,3.95),(2.7,3.95)); arrow((1.55,3.45),(1.55,2.35)); arrow((2.7,1.85),(3.85,1.85))
ax.text(5,0.55,"Simulation boundary: no live cluster execution or physical energy metering",ha="center",fontsize=9,style="italic")
fig.tight_layout(); fig.savefig(OUT/"architecture.png",dpi=300,bbox_inches="tight"); plt.close(fig)
print("Created",", ".join(p.name for p in OUT.glob("*.png")))

