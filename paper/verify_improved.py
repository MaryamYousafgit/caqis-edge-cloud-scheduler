from docx import Document
from pathlib import Path
from zipfile import ZipFile
import re
base=Path(r"D:\CA-QIS-Research\paper")
for name in ["CAQIS_Professional_Research_Paper.docx","CAQIS_Professional_Research_Paper_Improved.docx"]:
 p=base/name; d=Document(p)
 with ZipFile(p) as z:
  media=[x for x in z.namelist() if x.startswith("word/media/")]
 print(name,"paras",len(d.paragraphs),"tables",len(d.tables),"media",len(media))
 print("references:")
 start=False
 for para in d.paragraphs:
  t=para.text.strip()
  if t=="References": start=True; continue
  if start and (t.startswith("[") or t.lower()=="reproducibility statement"): print(t[:250])
 print("added citations:",[t for t in ["[10]","[11]","[12]","[13]","[14]","[15]","[16]","[17]","[18]"] if any(t in p.text for p in d.paragraphs)])
