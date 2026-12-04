from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
p=r"D:\CA-QIS-Research\paper\CAQIS_Professional_Research_Paper_Improved.docx"
d=Document(p)
d.settings.odd_and_even_pages_header_footer=False
for sec in d.sections:
    sec.different_first_page_header_footer=False
    for part in [sec.header,sec.first_page_header,sec.even_page_header]:
        for para in part.paragraphs: para.clear()
    hp=sec.header.paragraphs[0]
    hp.add_run("CA-QIS | CARBON-AWARE EDGE-CLOUD WORKLOAD PLACEMENT")
    hp.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    for r in hp.runs:
        r.font.name="Cambria"; r.font.size=Pt(8); r.italic=True
        r.font.color.rgb=RGBColor(90,100,110)
    for part in [sec.footer,sec.first_page_footer,sec.even_page_footer]:
        for para in part.paragraphs: para.clear()
    fp=sec.footer.paragraphs[0]
    fp.add_run("NUST CEME | Page ")
    fp.alignment=WD_ALIGN_PARAGRAPH.CENTER
    for r in fp.runs:
        r.font.name="Cambria"; r.font.size=Pt(8)
    fld=OxmlElement("w:fldSimple"); fld.set(qn("w:instr"),"PAGE")
    fp._p.append(fld)
d.save(p)
print("Cleaned all primary, first-page and even-page header/footer variants.")
