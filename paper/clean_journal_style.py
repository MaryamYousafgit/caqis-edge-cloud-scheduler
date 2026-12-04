from docx import Document
from pathlib import Path
p=Path(r"D:\CA-QIS-Research\paper\CAQIS_Journal_Style_Revision_v2.docx")
d=Document(p)
for para in d.paragraphs:
    t=para.text.strip()
    if t in (
        "The study design and implementation are guided by the following objectives:",
        "The evaluation is organized around five questions:",
        "The paper makes the following engineering and empirical contributions:",
    ):
        para.text=""
    elif t == "RQ1: How does CA-QIS compare with conventional scheduling baselines in modeled carbon, completion and decision time?":
        para.text="The evaluation addresses five questions. RQ1: How does CA-QIS compare with conventional scheduling baselines in modeled carbon, completion and decision time?"
# Remove report-only cover labels while retaining the institutional affiliation and author line.
for para in d.paragraphs[:10]:
    t=para.text.strip()
    if t.startswith("Programme:") or t.startswith("Study type:") or t.startswith("Supervisor:") or t.startswith("Submission date:"):
        para.text=""
    elif t.startswith("Institution:"):
        para.text="Affiliation: NUST, College of Electrical & Mechanical Engineering, Pakistan"
    elif t.startswith("Author:"):
        para.text="Maryam Yousaf"
d.save(p)
print("Cleaned journal-style introduction and title-page metadata.")
print("Tables:",len(d.tables),"Figures:",len(d.inline_shapes),"Paragraphs:",len(d.paragraphs))
