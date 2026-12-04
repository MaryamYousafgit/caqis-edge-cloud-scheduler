from docx import Document
from pathlib import Path
from docx.shared import Pt
p=Path(r"D:\CA-QIS-Research\paper\CAQIS_Full_Research_Article_Final_Draft.docx")
d=Document(p)
for x in d.paragraphs:
    t=x.text.strip()
    if t.startswith("[8] R. de Knijf,"):
        x.text="[8] Grid Intensity API, historical location-based electricity-intensity endpoint, https://grid.deknijf.com/. Data retrieved 27 Nov. 2026. The API reports hourly location-based intensity in gCO2eq/kWh; see the accompanying project manifest for zones, coverage and checksum."
    if t.startswith("[14] ISO/IEC,"):
        x.paragraph_format.space_before=Pt(8)
        x.paragraph_format.keep_with_next=True
    if t.startswith("[13] O. Hadary,"):
        x.paragraph_format.space_after=Pt(8)
    if t.startswith("The warm start helps by giving the solver a feasible greedy plan"):
        x.text=("The warm start helps by giving the solver a feasible greedy plan, but the search must improve on that plan to justify its additional overhead. "
                "Move-neighbourhood sensitivity tests suggest that adding more complex moves does not consistently improve the objective; they are not a full ablation of every pipeline component. "
                "The search design therefore requires careful budget and neighbourhood selection.")
    if t.startswith("Results depend on the chosen objective weights"):
        x.text=("Results depend on the chosen objective weights, rejection penalties, quantization, annealing temperatures, sweep counts, local-search budget and baseline configurations. "
                "Different settings may change the ranking. The rejection sensitivity experiment uses fixed work limits, while other studies use wall-clock limits; these should not be treated as identical computational budgets. "
                "The current evaluation also lacks an independent second workload trace with observed task durations, a matched wall-clock budget across all optimizers, a complete component-ablation study and calibrated power measurements. "
                "These omissions limit generalization and prevent a definitive claim of comparative optimizer superiority.")
    if t.startswith("The Azure Trace for Packing 2020 sample was prepared from the official archive"):
        x.text=("The Azure Trace for Packing 2020 sample was prepared from the official archive using the documented day-seven, machine-16, priority-zero filter and seed-42 reservoir sample; "
                "the processed sample SHA-256 is 999716A8EFE10FBCFDA12D3435F791D29E71DD9DDD9D29025758D841BB52BD68. "
                "The carbon series was retrieved on 27 November 2026, contains 17,516 observations (8,760 DE; 8,756 FR), has four missing FR hours and 8,756 common timestamps, "
                "and has normalized-file SHA-256 6bb1be5c82f89e9a84928a52174cd7343af12c1f1fb418160974b382afad33b2. "
                "The code revision used for this manuscript is bfc70b6a990139f858086800aee4b570786bd436 on branch publication-revision. "
                "The raw carbon responses and normalized series are not included because output-data redistribution rights have not been confirmed. "
                "The Azure sample attribution and applicable CC-BY conditions must be retained when the sample is redistributed. "
                "A public-safe software/data archive with a persistent DOI remains to be prepared.")
d.save(p)
print("Updated limitations, API citation and exact artifact provenance.")
