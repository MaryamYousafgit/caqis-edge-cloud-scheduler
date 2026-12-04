"""Create a corrected full technical-report revision while preserving the source."""
from __future__ import annotations

from pathlib import Path

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"
SOURCE = PAPER / "CAQIS_Professional_Research_Paper_Improved.docx"
OUTPUT = PAPER / "CAQIS_Professional_Research_Paper_Improved_v2.docx"
REPOSITORY_URL = "https://github.com/MaryamYousafgit/caqis-edge-cloud-scheduler"


def set_paragraph_text(paragraph, value: str) -> None:
    for run in paragraph.runs:
        run.text = ""
    if paragraph.runs:
        paragraph.runs[0].text = value
    else:
        paragraph.add_run(value)


def main() -> None:
    document = Document(SOURCE)

    title = (
        "Carbon-Aware Hybrid Classical and Quantum-Inspired Software Architecture "
        "for Resource-Constrained Edge Environments"
    )
    set_paragraph_text(document.paragraphs[0], title)

    replacements = {
        "Author: [Insert student name]": "Author: Maryam Yousaf",
        "Submission date: December 2026": "Submission date: 4 December 2026",
        "https://github.com/ABC123MARYAM/caqis-edge-cloud-scheduler": REPOSITORY_URL,
    }
    for paragraph in document.paragraphs:
        for old, new in replacements.items():
            if old in paragraph.text:
                set_paragraph_text(paragraph, paragraph.text.replace(old, new))

    # Extend the implementation map without removing any existing rows.
    module_map = document.tables[7]
    for values in (
        (
            "Optional assignment repair",
            "repair.py",
            "Opt-in direct insertion and one-relocation repair; disabled by default",
        ),
        (
            "Quantization diagnostics",
            "adaptive_precision.py",
            "Conservative feasibility certificate and selective resource-quantum refinement; not integrated into the default scheduler",
        ),
    ):
        cells = module_map.add_row().cells
        for cell, value in zip(cells, values, strict=True):
            cell.text = value

    references = next(
        (p for p in document.paragraphs if p.text.strip() == "References"),
        None,
    )
    if references is None:
        raise RuntimeError("Could not find References heading")

    blocks = [
        ("Heading 1", "10. Implementation Update and Supplementary Repair Ablation"),
        ("Normal", "The original CA-QIS experiments and conclusions in Sections 4–9 remain unchanged. Two additional software components were added after those experiments: an optional assignment-repair operator and a standalone selective-quantization diagnostic. The repair option is disabled by default. The quantization helper does not rerun QUBO or automatically change the main scheduling loop. Neither component is used to produce the primary benchmark results in this report."),
        ("Heading 2", "10.1 Paired repair-operator experiment"),
        ("Normal", "A supplementary 100-seed paired experiment compared default CA-QIS with the same scheduler configuration using the optional repair operator. Each pair used the same Azure-derived 24-workload scenario, carbon timestamp, seed, 0.5-second annealing budget and 0.02-second local-search budget. Both methods completed the corrected experiment without a fallback event. Runtime, network delay, energy and carbon remain modeled quantities."),
    ]
    for style, text in blocks:
        paragraph = references.insert_paragraph_before(text, style=style)
        paragraph.paragraph_format.keep_together = True

    metric_bullets = [
        "Completion: 99.625% without repair and 99.667% with repair; paired difference +0.0417 percentage points (95% CI -0.0833 to +0.2083; p=0.5637).",
        "Modeled carbon per completed workload: 0.000160745 gCO2e without repair and 0.000163880 gCO2e with repair; paired difference +0.000003135 gCO2e (95% CI -0.000003580 to +0.000012372; p=0.9815).",
        "Combined normalized objective: 2.408361 without repair and 2.403792 with repair; paired difference -0.004569 (95% CI -0.014268 to +0.002635; p=0.5341).",
        "Decision time: 559.65 ms without repair and 562.19 ms with repair; paired difference +2.54 ms (95% CI -1.25 to +6.37; p=0.3007).",
    ]
    for item in metric_bullets:
        bullet = references.insert_paragraph_before("- " + item, style="Normal")
        bullet.paragraph_format.keep_together = True

    interpretation = references.insert_paragraph_before(
        "No statistically reliable change was detected in completion, modeled carbon per completed workload, combined objective or decision time. For modeled carbon per completed workload, repair was better in 9 seeds, tied in 83 and worse in 8. The mean modeled carbon per completed workload was approximately 5.73% higher with repair, although the paired confidence interval included zero and the Wilcoxon test was not significant. The operator therefore remains optional and disabled by default; this experiment does not support a claim that it improves CA-QIS.",
        style="Normal",
    )
    interpretation.paragraph_format.keep_together = True
    protocol = references.insert_paragraph_before(
        "The complete protocol, run-level output location and limitations are documented in docs/repair_ablation.md. The run-level CSV is retained locally and excluded from Git while third-party carbon-data reuse terms remain unresolved.",
        style="Normal",
    )
    protocol.paragraph_format.keep_together = True
    verification = references.insert_paragraph_before(
        "Software verification on 4 December 2026: 53 automated tests passed and Ruff reported no issues. These checks establish regression coverage for the implemented paths, not publication readiness, production performance or research novelty.",
        style="Normal",
    )
    verification.paragraph_format.keep_together = True

    # Remove the accidental tool-output artefact from the old manuscript.
    for paragraph in list(document.paragraphs):
        if paragraph.text.strip().startswith("[executed on device:"):
            paragraph._element.getparent().remove(paragraph._element)

    document.save(OUTPUT)
    print(f"Created {OUTPUT}")
    print(f"Tables preserved and extended: {len(document.tables)}")
    print(f"Inline images preserved: {len(document.inline_shapes)}")


if __name__ == "__main__":
    main()
