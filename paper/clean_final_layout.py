from docx import Document
from pathlib import Path
from docx.oxml.ns import qn
p=Path(r"D:\CA-QIS-Research\paper\CAQIS_Full_Research_Article_Final_Draft.docx")
d=Document(p)
removed=0
for para in list(d.paragraphs):
    ppr=para._p.pPr
    num=ppr.numPr if ppr is not None else None
    if not para.text.strip() and num is not None:
        para._p.getparent().remove(para._p); removed+=1
# Ensure the narrative replacement paragraphs are not inherited as list items.
for para in d.paragraphs:
    if para.text.startswith("The implementation and evaluation cover") or para.text.startswith("The experiments compare carbon") or para.text.startswith("The contribution is an implemented"):
        ppr=para._p.pPr
        if ppr is not None and ppr.numPr is not None:
            ppr.remove(ppr.numPr)
d.save(p)
print("Removed empty numbered list entries:",removed)
print("Remaining paragraphs:",len(d.paragraphs),"tables:",len(d.tables),"figures:",len(d.inline_shapes))
