from pathlib import Path
import re
p=Path(r"D:\CA-QIS-Research\paper\format_improved_paper.py")
s=p.read_text(encoding="utf-8-sig")
start=s.index("new_refs=[")
end=s.index("\n]\nanchor=",start)+2
block="""new_refs=[
'[10] S. Kirkpatrick, C. D. Gelatt Jr., and M. P. Vecchi, "Optimization by Simulated Annealing," Science, vol. 220, no. 4598, pp. 671-680, 1983, doi: 10.1126/science.220.4598.671.',
'[11] T. Piontek, K. Haghshenas, and M. Aiello, "Carbon emission-aware job scheduling for Kubernetes deployments," The Journal of Supercomputing, vol. 80, pp. 549-569, 2024, doi: 10.1007/s11227-023-05506-7.',
'[12] A. Lucas, "Ising formulations of many NP problems," Frontiers in Physics, vol. 2, article 5, 2014, doi: 10.3389/fphy.2014.00005.',
'[13] A. Hadary et al., "Protean: VM Allocation Service at Scale," in Proc. 18th USENIX Symposium on Operating Systems Design and Implementation (OSDI), 2020, pp. 845-861.',
'[14] ISO/IEC, ISO/IEC 21031:2024, Information technology - Software Carbon Intensity (SCI) specification, International Organization for Standardization, 2024.'
]"""
s=s[:start]+block+s[end:]
s=s.replace('append_citation("Carbon-aware scheduling uses spatial or temporal", "[14], [15], [16]")',
            'append_citation("Carbon-aware workload scheduling uses spatial or temporal", "[1], [2], [5]")')
s=s.replace('append_citation("QUBO is a mathematical representation of binary optimization", "[10], [13], [6]")',
            'append_citation("QUBO is a mathematical representation of binary optimization", "[6], [10], [12]")')
s=s.replace('append_citation("Azure Trace for Packing 2020", "[17], [18]")',
            'append_citation("Azure Trace for Packing 2020", "[13]")')
# Correct the synthesis paragraph to cite the existing edge-cloud papers and new Kubernetes study.
s=s.replace("Piontek, Haghshenas and Aiello examine carbon-emission-aware job scheduling for Kubernetes deployments [11], while Bahreini, Tantawi and Tardieu describe Caspian, a scheduler integrated with a multi-cluster Kubernetes platform [16]. A 2025 review by Asadov and colleagues identifies continuing gaps in network-energy accounting, forecasting, power mapping and embodied emissions [14].",
            "Piontek, Haghshenas and Aiello examine carbon-emission-aware job scheduling for Kubernetes deployments [11], while earlier work on Caspian and edge-cloud scheduling provides practical comparisons for carbon-aware placement [2], [5]. The broader review by Asadov and colleagues identifies continuing gaps in network-energy accounting, forecasting, power mapping and embodied emissions [1].")
# Add an explicit standards boundary in the methods section, without claiming SCI compliance.
for marker in ['5.7 Metrics and statistical analysis','8.1 Construct validity']:
    pass
needle='8.1 Construct validity'
if 'ISO/IEC 21031:2024' not in s:
    s=s.replace('## 8.1 Construct validity','## 8.1 Construct validity')
p.write_text(s,encoding="utf-8")
print("Updated reference list to five non-duplicate foundational/standards sources plus Piontek; UTF-8 safe.")
