"""Create publication manuscript v3 with the completed repair ablation."""
from __future__ import annotations

from pathlib import Path

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"
SOURCE = PAPER / "CAQIS_Publication_Manuscript_v2.docx"
OUTPUT = PAPER / "CAQIS_Publication_Manuscript_v3.docx"


def main() -> None:
    document = Document(SOURCE)
    title_text = "Carbon-Aware Hybrid Classical and Quantum-Inspired Software Architecture for Resource-Constrained Edge Environments"
    subtitle_text = "A QUBO-based hybrid scheduler for carbon-aware workload placement, explicit deferral and feasibility control"
    for paragraph, value in zip(document.paragraphs[:2], (title_text, subtitle_text), strict=True):
        for run in paragraph.runs:
            run.text = ""
        if paragraph.runs:
            paragraph.runs[0].text = value
        else:
            paragraph.add_run(value)
    for paragraph in document.paragraphs:
        if paragraph.text.startswith("Version: Revision 2,"):
            for run in paragraph.runs:
                run.text = ""
            paragraph.add_run("Version: Revision 3, paired repair ablation added 4 December 2026")

    declarations = next(
        (p for p in document.paragraphs if p.text.strip() == "Declarations"),
        None,
    )
    if declarations is None:
        raise RuntimeError("Could not find the Declarations heading")

    blocks = [
        ("Heading 2", "Paired repair-operator ablation"),
        ("Normal", "A supplementary 100-seed paired experiment compared default CA-QIS with the same scheduler configuration using the optional assignment-repair operator. Each pair used the same Azure-derived 24-workload scenario, carbon timestamp, seed, 0.5-second annealing budget and 0.02-second local-search budget. Both methods completed the experiment without a fallback event."),
        ("Normal", "Completion was 99.625% without repair and 99.667% with repair (paired difference +0.0417 percentage points; 95% bootstrap interval −0.0833 to +0.2083 percentage points; Wilcoxon p = 0.5637). Modeled carbon per completed workload was 0.000160745 and 0.000163880 gCO2e, respectively (paired difference +0.000003135 gCO2e; 95% interval −0.000003580 to +0.000012372; p = 0.9815). Repair was better in 9 seeds, tied in 83 and worse in 8 for this carbon metric."),
        ("Normal", "The combined normalized objective was lower by 0.00457 with repair, but its 95% interval (−0.01427 to +0.00264) included zero (p = 0.5341). Mean decision time increased by 2.54 ms (95% interval −1.25 to +6.37 ms; p = 0.3007). No statistically reliable change was detected in completion, modeled carbon, objective or decision time. The repair operator therefore remains optional and disabled by default; this ablation does not support a claim that it improves CA-QIS."),
        ("Normal", "The full protocol, run-level output and limitations are documented in docs/repair_ablation.md. The experiment uses a single simulated topology and one optimizer-budget configuration; its findings should not be generalized beyond that setting."),
    ]
    for style, text in blocks:
        paragraph = declarations.insert_paragraph_before(text, style=style)
        paragraph.paragraph_format.keep_together = True

    document.save(OUTPUT)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()
