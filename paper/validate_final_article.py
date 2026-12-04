from docx import Document
from pathlib import Path
import re
p=Path(r"D:\CA-QIS-Research\paper\CAQIS_Full_Research_Article_Final_Draft.docx")
d=Document(p)
out=[]
for i,x in enumerate(d.paragraphs):
 t=x.text.strip()
 if t: out.append(f"P{i:03d} [{x.style.name}] {t}")
for ti,t in enumerate(d.tables):
 out.append(f"\nTABLE {ti}")
 for row in t.rows: out.append(" | ".join(c.text.replace("\n"," / ") for c in row.cells))
Path(r"D:\CA-QIS-Research\paper\final_article_audit.txt").write_text("\n".join(out),encoding="utf-8")
txt="\n".join(out)
print("paras",len(d.paragraphs),"tables",len(d.tables),"figures",len(d.inline_shapes))
for pat in ["Research gap","Research Objectives","Research Questions","Insert student","Insert supervisor","[Author","to finalize before"]:
 print(pat, bool(re.search(re.escape(pat),txt,re.I)))
print("refs",sum(bool(re.match(r"^\[\d+\]",x.text.strip())) for x in d.paragraphs))
