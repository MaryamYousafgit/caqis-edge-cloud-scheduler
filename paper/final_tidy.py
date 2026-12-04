from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pathlib import Path
p=Path(r"D:\CA-QIS-Research\paper\CAQIS_Professional_Research_Paper_Improved.docx")
d=Document(p)
for para in d.paragraphs:
    t=para.text.strip()
    if t.startswith("Carbon-aware workload scheduling uses spatial or temporal"):
        para.text=("Carbon-aware workload scheduling uses spatial or temporal differences in electricity carbon intensity to influence workload placement or execution time. "
                   "Asadov et al. reviewed 28 studies in 2025 and found that spatial and temporal shifting were each considered in 18 studies, while 11 considered both. "
                   "Their review also highlights gaps in network-energy accounting, forecasting transparency, power mapping, embodied emissions and open-source reproducibility [1]. "
                   "This is directly relevant to CA-QIS because the current prototype focuses on spatial placement using hourly regional intensity signals. "
                   "It does not implement future workload forecasting or temporal shifting of real jobs.")
    elif t.startswith("QUBO is a mathematical representation of binary optimization"):
        para.text=("QUBO is a mathematical representation of binary optimization. It can be used by classical algorithms and by specialized annealing approaches; "
                   "the formulation itself does not imply quantum execution. Bowles et al. (2022) describe a classical quantum-inspired method for QUBO optimization [6]. "
                   "In this project, the solver is a Metropolis simulated-annealing implementation executed on a conventional CPU. The mathematical foundations of "
                   "QUBO/Ising formulations and classical simulated annealing are discussed in [10] and [12]. The study investigates whether the QUBO representation "
                   "is a useful engineering choice for the placement problem. It does not test a quantum processor, compare quantum hardware with classical hardware, "
                   "or establish quantum speedup.")
# Consistent, plain-English running headers and footers across sections.
for sec in d.sections:
    hp=sec.header.paragraphs[0]
    hp.text="CA-QIS | CARBON-AWARE EDGE-CLOUD WORKLOAD PLACEMENT"
    hp.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    for r in hp.runs:
        r.font.name="Cambria"; r.font.size=Pt(8); r.italic=True
        r.font.color.rgb=RGBColor(90,100,110)
    fp=sec.footer.paragraphs[0]
    fp.text="NUST CEME | Page "
    fp.alignment=WD_ALIGN_PARAGRAPH.CENTER
    for r in fp.runs:
        r.font.name="Cambria"; r.font.size=Pt(8)
    fld=OxmlElement("w:fldSimple"); fld.set(qn("w:instr"),"PAGE")
    fp._p.append(fld)
d.save(p)
print("Cleaned duplicate in-text citations and normalized running header/footer.")
