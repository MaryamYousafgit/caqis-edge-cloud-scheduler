# -*- coding: utf-8 -*-
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.section import WD_SECTION
from pathlib import Path
import shutil, re

base=Path(r"D:\CA-QIS-Research\paper")
src=base/"CAQIS_Professional_Research_Paper.docx"
out=base/"CAQIS_Professional_Research_Paper_Improved.docx"
shutil.copy2(src, base/"CAQIS_Professional_Research_Paper_PreImprovement_Backup.docx")
shutil.copy2(base/"CAQIS_Professional_Research_Paper.pdf", base/"CAQIS_Professional_Research_Paper_PreImprovement_Backup.pdf")
shutil.copy2(src,out)
doc=Document(out)

# Page layout and consistent academic typography.
for sec in doc.sections:
    sec.top_margin=Inches(.78); sec.bottom_margin=Inches(.78)
    sec.left_margin=Inches(.88); sec.right_margin=Inches(.82)
    sec.header_distance=Inches(.35); sec.footer_distance=Inches(.35)

styles=doc.styles
normal=styles["Normal"]
normal.font.name="Cambria"; normal.font.size=Pt(10.5); normal.font.color.rgb=RGBColor(25,25,25)
normal.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
normal.paragraph_format.space_after=Pt(6); normal.paragraph_format.space_before=Pt(0)
normal.paragraph_format.line_spacing=1.12
for name,size,before,after in [("Heading 1",16,16,7),("Heading 2",12.5,11,5),("Heading 3",11,8,3)]:
    st=styles[name]; st.font.name="Cambria"; st.font.size=Pt(size)
    st.font.bold=True; st.font.color.rgb=RGBColor(20,35,48)
    st.paragraph_format.space_before=Pt(before); st.paragraph_format.space_after=Pt(after)
    st.paragraph_format.keep_with_next=True
    st.paragraph_format.keep_together=True

# Format title page without changing title/subtitle wording.
for i,p in enumerate(doc.paragraphs[:12]):
    if i==0:
        p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs:
            r.font.name="Cambria"; r.font.size=Pt(22); r.bold=True
            r.font.color.rgb=RGBColor(25,45,62)
    elif i==1:
        p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs:
            r.font.name="Cambria"; r.font.size=Pt(13); r.italic=True
    elif p.text.strip() and i>1:
        p.paragraph_format.space_after=Pt(4)

# Apply clean table styling while preserving every row, cell and figure.
for table in doc.tables:
    table.alignment=WD_TABLE_ALIGNMENT.CENTER
    # Keep the source table style; standardize typography and borders without style loss.
    table.autofit=True
    for ri,row in enumerate(table.rows):
        trPr=row._tr.get_or_add_trPr()
        cant=OxmlElement("w:cantSplit"); trPr.append(cant)
        for cell in row.cells:
            cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in cell.paragraphs:
                p.paragraph_format.space_after=Pt(2)
                p.paragraph_format.line_spacing=1.0
                for run in p.runs:
                    run.font.name="Cambria"; run.font.size=Pt(8.5)
                    if ri==0: run.bold=True
    # repeat header row on subsequent pages where applicable
    if table.rows:
        trPr=table.rows[0]._tr.get_or_add_trPr()
        repeat=OxmlElement("w:tblHeader"); repeat.set(qn("w:val"),"true"); trPr.append(repeat)

# Improve figure captions and center figure-bearing paragraphs; do not remove/rebuild media.
for p in doc.paragraphs:
    txt=p.text.strip()
    if re.match(r"^(Figure|Fig\.)\s+\d+",txt,re.I):
        p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before=Pt(3); p.paragraph_format.space_after=Pt(8)
        for r in p.runs:
            r.font.name="Cambria"; r.font.size=Pt(9); r.italic=True
    if p._p.xpath(".//w:drawing"):
        p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before=Pt(4); p.paragraph_format.space_after=Pt(4)

# Add citations to relevant existing sections, keeping the original simple wording.
def append_citation(needle, citation):
    for p in doc.paragraphs:
        if needle.lower() in p.text.lower() and citation not in p.text:
            if p.runs:
                p.runs[-1].text += " " + citation
            else:
                p.add_run(" " + citation)
            return True
    return False

append_citation("Carbon-aware workload scheduling uses spatial or temporal", "[1], [2], [5]")
append_citation("QUBO is a mathematical representation of binary optimization", "[6], [10], [12]")
append_citation("Azure Trace for Packing 2020", "[13]")
append_citation("Software Carbon Intensity", "[12]")

# Insert a short, readable synthesis paragraph before the QUBO subsection.
for p in doc.paragraphs:
    if p.text.strip().startswith("2.4 QUBO and classical annealing"):
        pnew=OxmlElement("w:p")
        p._p.addprevious(pnew)
        from docx.text.paragraph import Paragraph
        q=Paragraph(pnew,p._parent)
        q.add_run(
            "Recent studies show why carbon-aware scheduling should be judged together with service quality "
            "and practical implementation cost. Piontek, Haghshenas and Aiello study carbon-emission-aware "
            "job scheduling for Kubernetes deployments [11], while Bahreini, Tantawi and Tardieu describe "
            "Caspian, a scheduler integrated with a multi-cluster Kubernetes platform [17]. A 2025 review by "
            "Asadov and colleagues identifies continuing gaps in network-energy accounting, forecasting, "
            "power mapping and embodied emissions [15]. These studies provide context for the narrower "
            "simulation-based contribution evaluated in this paper."
        )
        q.style=styles["Normal"]
        break

# Expand the reference list with traceable foundational, standard and peer-reviewed sources.
new_refs=[
'[10] S. Kirkpatrick, C. D. Gelatt Jr., and M. P. Vecchi, "Optimization by Simulated Annealing," Science, vol. 220, no. 4598, pp. 671-680, 1983, doi: 10.1126/science.220.4598.671.',
'[11] T. Piontek, K. Haghshenas, and M. Aiello, "Carbon emission-aware job scheduling for Kubernetes deployments," The Journal of Supercomputing, vol. 80, pp. 549-569, 2024, doi: 10.1007/s11227-023-05506-7.',
'[12] A. Lucas, "Ising formulations of many NP problems," Frontiers in Physics, vol. 2, article 5, 2014, doi: 10.3389/fphy.2014.00005.',
'[13] A. Hadary et al., "Protean: VM Allocation Service at Scale," in Proc. 18th USENIX Symposium on Operating Systems Design and Implementation (OSDI), 2020, pp. 845-861.',
'[14] ISO/IEC, ISO/IEC 21031:2024, Information technology - Software Carbon Intensity (SCI) specification, International Organization for Standardization, 2024.'
]
anchor=None
for p in doc.paragraphs:
    if p.text.strip().lower()=="reproducibility statement":
        anchor=p; break
if anchor is None:
    for p in doc.paragraphs:
        if p.text.strip().startswith(".\\.venv") or p.text.strip().startswith("https://github.com/ABC123MARYAM"):
            anchor=p; break
if anchor is not None:
    for ref in new_refs:
        np=OxmlElement("w:p"); anchor._p.addprevious(np)
        from docx.text.paragraph import Paragraph
        rp=Paragraph(np,anchor._parent); rp.add_run(ref)
        rp.paragraph_format.left_indent=Inches(.28)
        rp.paragraph_format.first_line_indent=Inches(-.28)
        rp.paragraph_format.space_after=Pt(4)
        rp.paragraph_format.line_spacing=1.0
        for rr in rp.runs:
            rr.font.name="Cambria"; rr.font.size=Pt(9)

# Running header and page number footer.
for sec in doc.sections:
    hp=sec.header.paragraphs[0]
    hp.text="CA-QIS  |  CARBON-AWARE EDGEâ€“CLOUD WORKLOAD PLACEMENT"
    hp.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    for r in hp.runs:
        r.font.name="Cambria"; r.font.size=Pt(8); r.italic=True
        r.font.color.rgb=RGBColor(90,100,110)
    fp=sec.footer.paragraphs[0]
    fp.alignment=WD_ALIGN_PARAGRAPH.CENTER
    run=fp.add_run("NUST CEME  â€¢  ")
    run.font.name="Cambria"; run.font.size=Pt(8)
    fld=OxmlElement("w:fldSimple"); fld.set(qn("w:instr"),"PAGE")
    fp._p.append(fld)

doc.core_properties.title="Carbon-Aware Hybrid Classical and Quantum-Inspired Workload Placement for Resource-Constrained Edgeâ€“Cloud Environments"
doc.core_properties.subject="Trace-informed simulation study of QUBO scheduling, feasibility control, and rejection-cost sensitivity"
doc.core_properties.keywords="carbon-aware scheduling, edge-cloud, QUBO, simulated annealing, workload placement"
doc.save(out)

# Verify preservation of media and tables against source.
orig=Document(src); new=Document(out)
orig_draw=sum(len(x._p.xpath('.//w:drawing')) for x in orig.paragraphs)
new_draw=sum(len(x._p.xpath('.//w:drawing')) for x in new.paragraphs)
orig_tables=len(orig.tables); new_tables=len(new.tables)
assert orig_draw==new_draw,(orig_draw,new_draw)
assert orig_tables==new_tables,(orig_tables,new_tables)
print(f"CREATED {out}")
print(f"paragraphs={len(new.paragraphs)} tables={new_tables} drawings={new_draw} references_added={len(new_refs)}")
print("Original document and PDF preserved as pre-improvement backups.")
