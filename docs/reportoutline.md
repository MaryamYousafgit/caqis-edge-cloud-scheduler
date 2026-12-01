# Expanded Final Project Report Plan

The requested approximately 45-page deliverable is the expanded semester-project research report, not the earlier short R3 milestone manuscript. The earlier R3 submission specification was a 4–6 page IEEE two-column manuscript with separate supporting material. Keep those artifacts separate.

## Proposed 45-page structure

1. Title page, declaration, acknowledgements, abstract, contents (front matter; page count treatment follows department rules)
2. Introduction and research motivation (4 pages)
3. Background and technical foundations (5 pages)
4. Critical literature review and comparative synthesis (7 pages)
5. Problem formulation, research gap, questions, and hypotheses (3 pages)
6. Requirements and software architecture (5 pages)
7. Mathematical model and algorithms (5 pages)
8. Implementation and engineering decisions (4 pages)
9. Experimental design, datasets, and reproducibility (3 pages)
10. Results and statistical analysis (4 pages; only after complete experiments)
11. Discussion, threats to validity, limitations, and implications (3 pages)
12. Conclusion and future work (2 pages)
13. References and appendices (as needed; page-count convention to be confirmed)

## Evidence requirements

- Architecture diagrams must match implemented modules and interfaces.
- Algorithm listings must match executable code.
- Every chart must be generated from committed or archived run-level data.
- Results must include baselines and ablations, not only the proposed method.
- Any API, trace, or dataset must have source, access date, licence/provenance, and preprocessing documented.
- A negative result is a valid result when measured and analyzed honestly.
- The overload chapter must distinguish the original fallback baseline from the explicit-rejection follow-up, include the paired 30-seed comparison, and discuss the 1,080-run rejection-cost sensitivity study. Explain that a lower penalty can reduce modeled carbon by rejecting more work, while a higher penalty favors completion at higher modeled carbon. Discuss deferred-work semantics as a limitation.
- Include the deferred-work lifecycle study as a separate result: multi-epoch scheduling, retries, queue aging, expiration, carbon variation, starvation proxy, and decision overhead. Interpret carbon together with completion and delay rather than in isolation.
- No padding, fabricated results, or unverified citations.
