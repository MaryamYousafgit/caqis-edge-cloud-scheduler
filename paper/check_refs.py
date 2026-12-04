from docx import Document
from pathlib import Path
d=Document(r"D:\CA-QIS-Research\paper\CAQIS_Professional_Research_Paper_Improved.docx")
for i,p in enumerate(d.paragraphs):
 t=p.text.strip()
 if t.startswith("[") or ("[10]" in t or "[11]" in t or "[12]" in t or "[13]" in t or "[14]" in t):
  print(i,ascii(t[:350]))
print("tables",len(d.tables),"drawings",sum(len(p._p.xpath(".//w:drawing")) for p in d.paragraphs))
