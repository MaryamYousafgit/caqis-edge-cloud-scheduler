from docx import Document
d=Document(r"D:\CA-QIS-Research\paper\CAQIS_Professional_Research_Paper_Improved.docx")
for i,p in enumerate(d.paragraphs):
 if p.style.name.lower()=="caption" or p.text.strip().lower().startswith("figure"):
  print(i,repr(p.text))
