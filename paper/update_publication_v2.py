"""Create a corrected, versioned publication manuscript without overwriting v1."""
from __future__ import annotations

from pathlib import Path

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"
SOURCE = PAPER / "CAQIS_Publication_Manuscript_v1.docx"
OUTPUT = PAPER / "CAQIS_Publication_Manuscript_v2.docx"
REPOSITORY_URL = "https://github.com/MaryamYousafgit/caqis-edge-cloud-scheduler"


def replace_paragraph(paragraph, old: str, new: str) -> None:
    if old in paragraph.text:
        updated = paragraph.text.replace(old, new)
        for run in paragraph.runs:
            run.text = ""
        if paragraph.runs:
            paragraph.runs[0].text = updated
        else:
            paragraph.add_run(updated)


def main() -> None:
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)
    document = Document(SOURCE)

    replacements = {
        "Author: [Author name and contact to be completed]": "Author: Maryam Yousaf",
        "Affiliation: NUST, College of Electrical & Mechanical Engineering, Pakistan [confirm author affiliation]":
            "Affiliation: NUST, College of Electrical & Mechanical Engineering, Pakistan",
        "Version: Publication-oriented revision, 1 December 2026":
            "Version: Revision 2, implementation status updated 4 December 2026",
        "https://github.com/ABC123MARYAM/caqis-edge-cloud-scheduler": REPOSITORY_URL,
    }
    for paragraph in document.paragraphs:
        for old, new in replacements.items():
            replace_paragraph(paragraph, old, new)

    declarations = next(
        (p for p in document.paragraphs if p.text.strip() == "Declarations"),
        None,
    )
    if declarations is None:
        raise RuntimeError("Could not find the Declarations heading")

    blocks = [
        ("Heading 1", "Implementation update and scope boundary"),
        ("Normal", "The following software components were added after the primary experiments described in this manuscript. They are documented here for completeness, but they are not part of the reported primary benchmark results."),
        ("Heading 2", "Optional assignment-repair operator"),
        ("Normal", "The hybrid engine now includes an opt-in post-decoding repair operator. It attempts direct insertion of deferred workloads and bounded one-workload relocation exchanges while checking the original CPU and memory capacities. The option is disabled by default (enable_assignment_repair=False). Unless a result is explicitly labelled as a repair ablation, the reported experiments use the default configuration without this operator."),
        ("Heading 2", "Selective quantization diagnostics"),
        ("Normal", "A separate helper module implements conservative resource-unit conversion, a quantized-feasibility certificate, and selective refinement of a node/resource quantum when a placement is feasible in continuous units but blocked by coarse rounding. This helper does not currently rerun the QUBO optimizer or automatically change the main scheduling loop. It is a diagnostic and experimental component, not a source of the performance results reported in this paper."),
        ("Heading 2", "Verification status"),
        ("Normal", "On 4 December 2026, the project test suite passed 53 automated tests and Ruff reported no code-quality issues. These checks cover the implemented software paths and regression cases; they do not by themselves establish scheduling-performance gains, production readiness, or research novelty."),
        ("Normal", "The primary empirical conclusions in this manuscript remain unchanged. Any separate repair or quantization experiment must be reported with its own configuration, paired results, limitations and statistical analysis. No performance improvement is claimed merely because these components have been implemented."),
    ]
    for style, text in blocks:
        paragraph = declarations.insert_paragraph_before(text, style=style)
        paragraph.paragraph_format.keep_together = True

    document.save(OUTPUT)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()
