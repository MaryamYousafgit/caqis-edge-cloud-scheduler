from docx import Document
from pathlib import Path
p=Path(r"D:\CA-QIS-Research\paper\CAQIS_Full_Research_Article_Final_Draft.docx")
d=Document(p)
pars=list(d.paragraphs)
start=next(i for i,x in enumerate(pars) if x.text.strip()=="1.2 Study scope and contribution")
end=next(i for i,x in enumerate(pars) if x.text.strip()=="2. Related Work")
removed=0
for x in pars[start+1:end]:
    if not x.text.strip():
        x._p.getparent().remove(x._p); removed+=1
for x in d.paragraphs:
    if x.text.startswith("The experiments compare carbon") or x.text.startswith("The contribution is an implemented"):
        x.style=d.styles["NormalWeb"]
        if x._p.pPr is not None and x._p.pPr.numPr is not None:
            x._p.pPr.remove(x._p.pPr.numPr)
d.save(p)
print("Removed empty introduction/list paragraphs:",removed)
print("Intro paragraphs cleaned.")
