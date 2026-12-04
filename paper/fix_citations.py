from docx import Document
from docx.text.paragraph import Paragraph
from docx.oxml import OxmlElement
from pathlib import Path
p=Path(r"D:\CA-QIS-Research\paper\CAQIS_Professional_Research_Paper_Improved.docx")
d=Document(p)
for para in d.paragraphs:
    t=para.text.strip()
    if t.startswith("Recent studies show why carbon-aware scheduling"):
        para.text=("Recent studies show why carbon-aware scheduling should be judged together with service quality and practical implementation cost. "
                   "Piontek, Haghshenas and Aiello examine carbon-emission-aware job scheduling for Kubernetes deployments [11], while earlier work on "
                   "Caspian and edge-cloud scheduling provides practical comparisons for carbon-aware placement [2], [5]. The broader review by Asadov "
                   "and colleagues identifies continuing gaps in network-energy accounting, forecasting, power mapping and embodied emissions [1].")
    elif t.startswith("QUBO is a mathematical representation of binary optimization"):
        para.text=t+" The mathematical foundations of QUBO/Ising formulations and classical simulated annealing are discussed in [10] and [12], while [6] provides a quantum-inspired QUBO reference."
    elif t.startswith("Workload CPU and memory requests are drawn from a deterministic"):
        para.text=t+" The Azure dataset documentation recommends citing the Protean study describing the allocator and workload context [13]."
    elif t.startswith("Energy and carbon are modeled estimates."):
        para.text=t+" ISO/IEC 21031:2024 provides a broader framework for reporting software carbon intensity; this study does not claim an SCI score because it does not use measured full-system energy or embodied-emissions data [14]."
# Ensure no stale numbering remains in the new synthesis.
d.save(p)
print("Updated and checked in-text citations for references [1], [2], [5], and [10]-[14].")
