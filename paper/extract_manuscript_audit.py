from docx import Document
from pathlib import Path
p=Path(r"D:\CA-QIS-Research\paper\CAQIS_Journal_Style_Revision_v2.docx")
d=Document(p)
out=[]
for i,x in enumerate(d.paragraphs):
    t=x.text.strip()
    if t: out.append(f"P{i:03d} [{x.style.name}] {t}")
for ti,t in enumerate(d.tables):
    out.append(f"\nTABLE {ti}")
    for row in t.rows:
        out.append(" | ".join(c.text.replace("\n"," / ") for c in row.cells))
Path(r"D:\CA-QIS-Research\paper\manuscript_text_audit.txt").write_text("\n".join(out),encoding="utf-8")
print("Wrote",len(out),"audit lines")
