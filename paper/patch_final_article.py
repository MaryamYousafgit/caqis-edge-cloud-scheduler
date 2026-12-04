from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from pathlib import Path

p=Path(r"D:\CA-QIS-Research\paper\CAQIS_Full_Research_Article_Final_Draft.docx")
d=Document(p)

# Fix nomenclature in tables.
for table in d.tables:
    for row in table.rows:
        for cell in row.cells:
            if cell.text.strip()=="CA-QIS, trace-specific quantum":
                cell.text="CA-QIS (trace-specific quantization)"

# Clarify aggregate-mean versus paired per-seed percentage.
for para in d.paragraphs:
    if para.text.startswith("CA-QIS had lower mean modeled carbon per completed workload"):
        para.add_run(" The ratio of the aggregate policy means corresponds to a 32.7% reduction relative to Greedy; the mean of per-seed relative differences is 21.2%. These are different aggregations and should not be interchanged, particularly because the paired distribution contains many ties.")

# Correct the private repository/data-release statement.
for para in d.paragraphs:
    if para.text.startswith("The implementation, experiment runners, analysis scripts, tests, documentation and figures are maintained"):
        para.text=("The implementation, experiment runners, analysis scripts, tests, documentation and figures are maintained in the project's GitHub repository. "
                   "The repository is private at the time of writing, and a public, versioned replication archive with a persistent DOI has not yet been released. "
                   "The carbon-intensity output data are not redistributed because the provider's output-data licence has not been confirmed. "
                   "Accordingly, independent reproduction currently requires authorized access to the source repository and retrieval of the input data under the provider's terms.")

# Insert declarations transparently, without inventing funding or conflict information.
ref_heading=next((x for x in d.paragraphs if x.text.strip()=="References"),None)
if ref_heading is not None:
    h=OxmlElement("w:p"); ref_heading._p.addprevious(h)
    hp=Paragraph(h,ref_heading._parent); hp.style=d.styles["Heading1"]; hp.add_run("Declarations")
    b=OxmlElement("w:p"); ref_heading._p.addprevious(b)
    bp=Paragraph(b,ref_heading._parent); bp.style=d.styles["NormalWeb"]
    bp.add_run("Funding, competing interests, author contributions, ethics approval and consent statements were not documented in the project records available for this revision. The author must confirm and complete the declarations required by the selected journal before submission.")

# Running header and page-number footer.
for sec in d.sections:
    sec.header_distance=Pt(28); sec.footer_distance=Pt(28)
    hp=sec.header.paragraphs[0]
    hp.text="CA-QIS | Carbon-aware workload placement in edge–cloud systems"
    hp.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    for r in hp.runs:
        r.font.name="Times New Roman"; r.font.size=Pt(8); r.italic=True
    fp=sec.footer.paragraphs[0]
    fp.alignment=WD_ALIGN_PARAGRAPH.CENTER
    fp.text=" "
    run=fp.add_run("Page ")
    run.font.name="Times New Roman"; run.font.size=Pt(9)
    fld=OxmlElement("w:fldSimple"); fld.set(qn("w:instr"),"PAGE")
    fp._p.append(fld)

d.save(p)
print("Patched declarations, data availability, table terminology and page furniture.")
print("Tables",len(d.tables),"Figures",len(d.inline_shapes),"Paragraphs",len(d.paragraphs))
