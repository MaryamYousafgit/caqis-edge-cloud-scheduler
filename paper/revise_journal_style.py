from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, Inches
from pathlib import Path

src = Path(r"D:\CA-QIS-Research\paper\CAQIS_Professional_Research_Paper_Improved.docx")
out = Path(r"D:\CA-QIS-Research\paper\CAQIS_Journal_Style_Revision_v2.docx")
doc = Document(src)

replacements = {
    "Research paper — expanded technical manuscript": "",
    "1.1 Background": "1.1 Background and motivation",
    "1.2 Problem statement": "1.2 Problem formulation and study scope",
    "2. Related Work and Research Position": "2. Related Work",
    "2.3 Comparative synthesis of closely related systems": "2.3 Comparative analysis of related systems",
    "2.5 Research gap and positioning": "2.5 Synthesis and study positioning",
    "3. System Model and Architecture": "3. System Model and Scheduling Architecture",
    "8. Threats to Validity and Limitations": "8. Limitations and Validity Considerations",
    "9. Conclusion and Future Work": "9. Conclusion",
    "Reproducibility statement": "Reproducibility",
}
for p in doc.paragraphs:
    t = p.text.strip()
    if t in replacements:
        new = replacements[t]
        if not new:
            p.text = ""
        else:
            p.text = new
    elif t == "1.3 Aim and objectives":
        p.text = "The study design and implementation are guided by the following objectives:"
        p.style = doc.styles["Normal"]
    elif t == "1.4 Research questions":
        p.text = "The evaluation is organized around five questions:"
        p.style = doc.styles["Normal"]
    elif t == "1.5 Contributions":
        p.text = "The paper makes the following engineering and empirical contributions:"
        p.style = doc.styles["Normal"]

# Consistent academic hierarchy; preserve all body text, tables and inline objects.
for p in doc.paragraphs:
    if p.style.name in ("Heading1", "Heading2", "Heading3"):
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_before = Pt(12 if p.style.name == "Heading1" else 8)
        p.paragraph_format.space_after = Pt(5)
    if p.style.name == "NormalWeb":
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.12

# Center and strengthen the manuscript title; retain the descriptive subtitle.
if doc.paragraphs:
    doc.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in doc.paragraphs[0].runs:
        r.bold = True
        r.font.size = Pt(18)
if len(doc.paragraphs) > 1:
    doc.paragraphs[1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in doc.paragraphs[1].runs:
        r.italic = True
        r.font.size = Pt(11)

doc.save(out)
print(f"Saved: {out}")
print(f"Paragraphs: {len(doc.paragraphs)}; tables: {len(doc.tables)}; inline shapes: {len(doc.inline_shapes)}")
