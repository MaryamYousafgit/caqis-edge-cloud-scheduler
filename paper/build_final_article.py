from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pathlib import Path
import re, shutil

src=Path(r"D:\CA-QIS-Research\paper\CAQIS_Journal_Style_Revision_v2.docx")
out=Path(r"D:\CA-QIS-Research\paper\CAQIS_Full_Research_Article_Final_Draft.docx")
shutil.copy2(src, out)
doc=Document(out)

def setp(p, text):
    p.clear()
    p.add_run(text)

# Conventional article narrative: remove report-style objectives/RQ/contribution inventories.
for i,p in enumerate(doc.paragraphs):
    t=p.text.strip()
    if t=="1.2 Problem formulation and study scope":
        setp(p,"1.2 Study scope and contribution")
    elif t=="2.5 Synthesis and study positioning":
        setp(p,"2.5 Summary and positioning")
    elif t=="Appendix C. Data provenance items to finalize before submission":
        setp(p,"Appendix C. Data provenance and data-use conditions")
    elif t=="The aim is to design, implement and evaluate a carbon-aware hybrid classical and quantum-inspired scheduling prototype for resource-constrained edge–cloud environments.":
        setp(p,"This study evaluates whether a QUBO-based hybrid scheduler can combine carbon-aware placement costs with explicit resource-feasibility and workload-deferral controls, and how its outcomes compare with conventional heuristic, evolutionary and mathematical-optimization baselines.")
    elif t=="The objectives are to:":
        setp(p,"The implementation and evaluation cover binary placement and rejection decisions, CPU and memory capacity constraints, carbon–latency–energy costs, a classical annealing search with feasible refinement, independent validation, fallback behaviour, and workload-scale, deadline, rejection-cost and deferred-work scenarios.")
    elif t.startswith("represent workload placement as a binary optimization problem;") or t.startswith("include modeled carbon, latency and incremental dynamic energy") or t.startswith("implement QUBO construction and classical simulated annealing;") or t.startswith("preserve assignment and resource feasibility") or t.startswith("provide a safe classical fallback;") or t.startswith("compare CA-QIS with heuristic, genetic and MILP baselines;") or t.startswith("investigate workload size, deadline slack") or t.startswith("evaluate deferred workloads across multiple scheduling epochs;") or t.startswith("report environmental estimates together"):
        setp(p,"")
    elif t=="The evaluation addresses five questions. RQ1: How does CA-QIS compare with conventional scheduling baselines in modeled carbon, completion and decision time?":
        setp(p,"The experiments compare carbon, completion and decision time against conventional baselines; examine sensitivity to workload size and deadline slack; quantify how rejection penalties change carbon–completion trade-offs; assess deferred-work behaviour across scheduling epochs; and measure the additional decision overhead introduced by the hybrid optimizer.")
    elif t.startswith("RQ2:") or t.startswith("RQ3:") or t.startswith("RQ4:") or t.startswith("RQ5:"):
        setp(p,"")
    elif t.startswith("The contributions are engineering and empirical rather than theoretical claims of quantum advantage:"):
        setp(p,"The contribution is an implemented and tested scheduling pipeline that combines QUBO placement, explicit deferral, conservative resource quantization, feasible classical annealing, independent plan validation and fallback. Its empirical contribution is a multi-scenario evaluation that reports service outcomes and optimizer overhead alongside modeled carbon. The work does not claim a new general optimization theory or quantum advantage.")
    elif t.startswith("an implemented QUBO workload-placement model") or t.startswith("a classical annealing search with feasible moves") or t.startswith("a warm-started hybrid policy") or t.startswith("a trace-informed evaluation") or t.startswith("a quantization and numerical-stability investigation;") or t.startswith("rejection-cost and deferred-work lifecycle experiments"):
        setp(p,"")

# Remove accidental citation in abstract and tighten language.
for p in doc.paragraphs:
    t=p.text
    if t.startswith("The evaluation uses a deterministic 10,000-record sample"):
        setp(p,t.replace("study. [13]","study."))
    if t.startswith("The 100-seed benchmark compared"):
        setp(p,"The 100-seed benchmark compared six policies on 100 paired scenario seeds, with 24 workloads per scenario. The table reports mean modeled carbon per completed workload and mean scheduler decision time for the four principal carbon-aware and optimization policies.")
    if t.startswith("CA-QIS reduced estimated carbon relative to Carbon-Aware Greedy"):
        setp(p,"CA-QIS had lower mean modeled carbon per completed workload than Carbon-Aware Greedy (0.000203 gCO2e versus 0.000302 gCO2e), but higher means than GA (0.000177 gCO2e) and MILP (0.000175 gCO2e). The paired analysis is important because many seed-level outcomes are ties. For CA-QIS minus Greedy, the mean paired difference was −9.88×10⁻⁵ gCO2e (95% paired-bootstrap CI [−1.272×10⁻⁴, −7.198×10⁻⁵]); CA-QIS had lower values in 41 seeds, tied in 59 and was worse in none (Holm-adjusted Wilcoxon–Pratt p = 1.45×10⁻⁷). Against GA, the mean paired difference was +2.648×10⁻⁵ gCO2e (95% CI [6.254×10⁻⁶, 5.433×10⁻⁵]), with 1 better, 60 tied and 39 worse outcomes (adjusted p = 5.47×10⁻⁹). Against MILP, the mean paired difference was +2.875×10⁻⁵ gCO2e (95% CI [7.992×10⁻⁶, 5.721×10⁻⁵]), with 1 better, 59 tied and 40 worse outcomes (adjusted p = 3.45×10⁻⁹). Thus, the primary evidence supports an advantage over Greedy on this modeled metric, but significantly higher carbon than GA and MILP. These are paired seed-level comparisons within one finite trace sample, not estimates of performance across all cloud workloads.")
    if t.startswith("CA-QIS used the optimizer in 97 of 100 scenarios"):
        setp(p,"CA-QIS used the hybrid optimizer in 97 of 100 scenarios and invoked the validated classical fallback in three. GA and MILP also recorded three fallback or unsuccessful solver outcomes in this benchmark. Solver configurations were not matched by a common compute budget: CA-QIS used a 500 ms annealing budget plus local refinement, GA used a fixed population/generation configuration, and MILP used a time-limited HiGHS solve. Decision-time comparisons are therefore descriptive of these configured implementations, not a controlled equal-compute contest. The benchmark is limited to small instances; the MILP result does not establish scalability to large systems.")
    if t.startswith("The project reports seed-level means and 95% confidence intervals."):
        setp(p,"The project reports seed-level means and 95% confidence intervals. The primary 100-seed comparison additionally uses 30,000 paired bootstrap resamples, Wilcoxon–Pratt tests, sign tests and Holm adjustment within each metric family; tie counts and paired effect sizes are reported. Paired t-tests are retained as a complementary parametric analysis. P-values are not treated as proof of equivalence, and repeated seeds from one finite trace sample are not independent samples from the global workload population.")
    if t.startswith("The starvation proxy is the fraction"):
        setp(p,"The starvation proxy is the fraction of workloads deferred at least twice. It is not a formal starvation guarantee. Decision time measures scheduler computation, not application execution time. For the primary benchmark, the carbon-per-completed-workload paired differences are reported with bootstrap intervals and tie-aware tests; the average of per-seed relative differences is not interchangeable with the percentage difference between aggregate policy means.")
    if t.startswith("The four missing FR hours") or t.startswith("The processed carbon dataset contains"):
        pass

# Replace carbon provenance paragraph with exact manifest facts.
for p in doc.paragraphs:
    t=p.text
    if t.startswith("The processed carbon dataset contains hourly 2025 location-based observations"):
        setp(p,"The processed carbon dataset contains hourly 2025 location-based observations for the Germany–Luxembourg (DE) and France (FR) bidding zones. The local acquisition manifest records 8,760 DE observations and 8,756 FR observations, with four missing FR hours and 8,756 common UTC timestamps. No estimated observations were flagged, and missing hours were not imputed. Data were retrieved on 27 November 2026 from the Grid Intensity API; the normalized CSV SHA-256 is 6bb1be5c82f89e9a84928a52174cd7343af12c1f1fb418160974b382afad33b2. The API reports location-based gCO2eq/kWh derived from ENTSO-E generation data and IPCC AR6 lifecycle median factors [8]–[10], [15].")
    if t.startswith("The workload trace and European carbon records are geographically unmatched"):
        setp(p,"The workload trace and European carbon records are geographically unmatched. Their combination is a controlled cross-region simulation input, not a reconstruction of a historical Azure deployment in Germany or France. The intensity signal is location-based, not a marginal emissions estimate. The API's software repository licence does not establish reuse rights for returned data; the output-data licence remains unclear in the project records. Accordingly, the raw API responses and normalized carbon series are not redistributed with this manuscript. Any public artifact release must obtain clarification from the provider and review the upstream ENTSO-E terms.")
    if t.startswith("Workload CPU and memory requests are drawn from a deterministic 10,000-row sample"):
        setp(p,"Workload CPU and memory requests are drawn from a deterministic 10,000-row sample of the Microsoft Azure Trace for Packing 2020: snapshot day seven, machine type 16, priority zero, reservoir-sampling seed 42. The processed sample SHA-256 recorded in the project notes is 999716A8EFE10FBCFDA12D3435F791D29E71DD9DDD9D29025758D841BB52BD68. The trace supplies VM allocation and resource-request information, not application execution durations for this scheduler. Runtime, network delay and deadline values are simulator assumptions. The dataset documentation requests attribution and citation of the Protean allocator study [7], [13].")
    if t.startswith("Before institutional submission, attach the exact dataset download/access dates"):
        setp(p,"The Azure Trace for Packing 2020 sample was prepared from the official archive using the documented day-seven, machine-16, priority-zero filter and seed-42 reservoir sample; the processed sample checksum is recorded above. The carbon series was retrieved on 27 November 2026, contains 17,516 observations (8,760 DE; 8,756 FR), has four missing FR hours and 8,756 common timestamps, and has normalized-file SHA-256 6bb1be5c82f89e9a84928a52174cd7343af12c1f1fb418160974b382afad33b2. The raw carbon responses and normalized series are not included because output-data redistribution rights have not been confirmed. The Azure sample attribution and applicable CC-BY conditions must be retained when the sample is redistributed. Before submission, the author must archive the exact software commit, raw-input checksums where redistribution is permitted, and a public-safe reproduction package.")

# Improve figure captions; preserve every embedded figure.
captions=[
"Figure 1. Mean modeled carbon per completed workload across workload batch sizes (12, 24, 36 and 48).",
"Figure 2. Workload completion rate across the four workload batch sizes.",
"Figure 3. Mean scheduler decision time across workload batch sizes.",
"Figure 4. Mean modeled carbon per completed workload under three deadline-slack settings.",
"Figure 5. Workload completion rate under tight, normal and relaxed deadline slack.",
"Figure 6. Mean scheduler decision time under the three deadline-slack settings.",
"Figure 7. Total modeled carbon as the workload-rejection penalty changes across demand levels.",
"Figure 8. Workload completion rate as the rejection penalty changes across demand levels.",
"Figure 9. Mean number of deferred workloads under each rejection-penalty setting.",
"Figure 10. Workload completion rate over the four-epoch deferred-work lifecycle.",
"Figure 11. Total modeled carbon over the four-epoch lifecycle.",
"Figure 12. Deferred workload counts over the four-epoch lifecycle.",
"Figure 13. Cumulative scheduler decision time per four-epoch lifecycle."
]
ci=0
for p in doc.paragraphs:
    if p.style.name=="Caption" or p.text.strip().startswith("Figure "):
        if ci < len(captions):
            setp(p,captions[ci]); ci+=1

# Bibliography: correct incomplete dataset and source records; append IPCC.
refs={
"[7] Microsoft, \"Azure Traces for Packing 2020,\" Azure Public Dataset documentation. The dataset contains VM requests, priority, lifetime and normalized resource-allocation information; the dataset documentation asks researchers to cite Hadary et al. [13]. Available: https://github.com/Azure/AzurePublicDataset/blob/master/AzureTracesForPacking2020.md.":
"[7] Microsoft, “Azure Traces for Packing 2020,” Azure Public Dataset documentation, 2020. Available: https://github.com/Azure/AzurePublicDataset/blob/master/AzureTracesForPacking2020.md. Accessed: 27 Nov. 2026. The documentation specifies dataset scope, fields and attribution requirements.",
"[8] Grid Intensity API, historical location-based grid-intensity data, https://grid.deknijf.com/. The exact API version, retrieval date and data provenance should be recorded from the local manifest.":
"[8] R. de Knijf, Grid Intensity API, historical location-based electricity-intensity endpoint, https://grid.deknijf.com/. Data retrieved 27 Nov. 2026. The API reports hourly location-based intensity in gCO2eq/kWh; see the accompanying project manifest for zones, coverage and checksum.",
"[9] ENTSO-E, Transparency Platform, https://transparency.entsoe.eu/. Consult the upstream data documentation and terms relevant to the processed carbon records.":
"[9] ENTSO-E, “ENTSO-E Transparency Platform,” online data portal, https://transparency.entsoe.eu/. Accessed: 27 Nov. 2026. Cited as the upstream generation-data source identified by the Grid Intensity API; this paper uses the third-party API output, not a direct ENTSO-E emissions product.",
"[13] A. Hadary et al., \"Protean: VM Allocation Service at Scale,\" in Proc. 18th USENIX Symposium on Operating Systems Design and Implementation (OSDI), 2020, pp. 845-861.":
"[13] O. Hadary, L. Marshall, I. Menache, A. Pan, E. E. Greeff, D. Dion, S. Dorminey, S. Joshi, Y. Chen, M. Russinovich, and T. Moscibroda, “Protean: VM Allocation Service at Scale,” in Proc. 14th USENIX Symposium on Operating Systems Design and Implementation (OSDI), 2020, pp. 845–861.",
}
for p in doc.paragraphs:
    if p.text.strip() in refs: setp(p,refs[p.text.strip()])
# Add the IPCC reference after ISO, if not already present.
for p in doc.paragraphs:
    if p.text.strip().startswith("[14] ISO/IEC"):
        new=OxmlElement("w:p")
        p._p.addnext(new)
        from docx.text.paragraph import Paragraph
        np=Paragraph(new,p._parent)
        np.style=doc.styles["Normal"]
        np.add_run("[15] IPCC, Climate Change 2022: Mitigation of Climate Change. Contribution of Working Group III to the Sixth Assessment Report of the Intergovernmental Panel on Climate Change, P. R. Shukla et al., Eds. Cambridge, UK and New York, NY, USA: Cambridge University Press, 2022. doi: 10.1017/9781009157926.")
        break

# General journal-style typography and page geometry.
sec=doc.sections[0]
sec.top_margin=Inches(0.78); sec.bottom_margin=Inches(0.78)
sec.left_margin=Inches(0.82); sec.right_margin=Inches(0.82)
for style_name in ["Normal","NormalWeb"]:
    if style_name in doc.styles:
        st=doc.styles[style_name]
        st.font.name="Times New Roman"; st.font.size=Pt(10.5)
        st._element.rPr.rFonts.set(qn("w:eastAsia"),"Times New Roman")
        st.paragraph_format.space_after=Pt(5)
        st.paragraph_format.line_spacing=1.08
for sty,size in [("Heading1",14),("Heading2",11.5),("Heading3",10.5)]:
    if sty in doc.styles:
        s=doc.styles[sty]; s.font.name="Times New Roman"; s.font.size=Pt(size); s.font.bold=True
        s._element.rPr.rFonts.set(qn("w:eastAsia"),"Times New Roman")
        s.paragraph_format.keep_with_next=True
        s.paragraph_format.space_before=Pt(11 if sty=="Heading1" else 7)
        s.paragraph_format.space_after=Pt(4)
for p in doc.paragraphs:
    if p.style.name in ("Normal","NormalWeb"):
        p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    if p.style.name=="Caption":
        p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs:
            r.font.name="Times New Roman"; r.font.size=Pt(9); r.italic=True
    if p.text.startswith("[") and re.match(r"^\[\d+\]",p.text):
        p.paragraph_format.left_indent=Inches(0.22)
        p.paragraph_format.first_line_indent=Inches(-0.22)
        p.paragraph_format.space_after=Pt(4)
# Title page hierarchy.
if doc.paragraphs:
    p=doc.paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    for r in p.runs: r.font.name="Times New Roman"; r.font.size=Pt(17); r.bold=True
if len(doc.paragraphs)>1:
    p=doc.paragraphs[1]; p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    for r in p.runs: r.font.name="Times New Roman"; r.font.size=Pt(11); r.italic=True

# Table typography: repeat header rows and use consistent compact formatting.
for table in doc.tables:
    table.alignment=WD_TABLE_ALIGNMENT.CENTER
    table.autofit=True
    for ri,row in enumerate(table.rows):
        for cell in row.cells:
            cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in cell.paragraphs:
                p.paragraph_format.space_after=Pt(2)
                p.paragraph_format.line_spacing=1.0
                for r in p.runs:
                    r.font.name="Times New Roman"; r.font.size=Pt(8.5)
                    if ri==0: r.bold=True
        if ri==0:
            trPr=row._tr.get_or_add_trPr()
            tblHeader=OxmlElement("w:tblHeader"); tblHeader.set(qn("w:val"),"true"); trPr.append(tblHeader)

# Avoid orphaned headings and keep equations with their surrounding discussion.
for p in doc.paragraphs:
    if p.style.name.startswith("Heading"):
        p.paragraph_format.keep_with_next=True

doc.save(out)
print("Saved",out)
print("Paragraphs",len(doc.paragraphs),"Tables",len(doc.tables),"Figures",len(doc.inline_shapes))
print("References",sum(1 for p in doc.paragraphs if re.match(r"^\[\d+\]",p.text.strip())))
