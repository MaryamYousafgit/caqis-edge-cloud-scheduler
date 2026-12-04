from docx import Document
p=r"D:\CA-QIS-Research\paper\CAQIS_Professional_Research_Paper.docx"
d=Document(p)
print("paras",len(d.paragraphs),"tables",len(d.tables),"inline",sum(len(x._p.xpath('.//w:drawing')) for x in d.paragraphs))
for i,x in enumerate(d.paragraphs):
 t=x.text.strip()
 if t and (x.style.name.startswith("Heading") or "References" in t or "Reproducibility statement" in t or t.startswith("[1]")):
  print(i,repr(x.style.name),repr(t[:220]))
print("tables",[(len(t.rows),len(t.columns)) for t in d.tables])
