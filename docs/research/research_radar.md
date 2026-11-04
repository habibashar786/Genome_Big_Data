# GenomeFlow Research Radar

**Purpose:** a versioned learning queue, not an automatic implementation queue.
Each item needs a scoped proposal, evidence packet, safety review, and accepted
benchmark before it can affect the platform.

## Current signals to incorporate

| Signal | What it changes in GenomeFlow | Guardrail |
|---|---|---|
| Generative structure-based design benchmarks report that target awareness, generalization to unseen proteins, chemical-risk motifs, and virtual-screening outcomes remain difficult. | E5 evaluates constrained candidates with validity, diversity, target-aware held-out tests, and uncertainty; it never promotes a score alone. | Generation remains `generated_hypothesis`, not a drug claim. |
| Protein/binder benchmark work highlights verifier-dependent bias and the importance of fixed, throughput-aware protocols. | E3/E5 retain evaluator identity/version and compare methods under the same split and budget. | A docking or structure verifier cannot self-certify success. |
| TRIPOD+AI emphasizes transparent reporting, reproducibility, fairness, and avoiding overinterpretation for health prediction models. | E3 records data/split/seed/model/threshold/run metadata, calibration, and external-validation status. | The survival demo remains non-clinical research only. |
| Genomic-reporting guidance separates sample/QC details, assay characteristics, alteration annotation, and actionability evidence. | E2/E4 show evidence type, source, context, uncertainty, and contradictions separately. | No patient report or treatment recommendation is produced. |

## Initial source register

- TRIPOD+AI reporting statement (BMJ, 2024):
  <https://www.bmj.com/content/385/bmj-2023-078378>
- ESMO genomic-test reporting recommendations (2024):
  <https://pubmed.ncbi.nlm.nih.gov/39112111/>
- MolGenBench structure-based generative-model evaluation (Nature Communications, 2026):
  <https://www.nature.com/articles/s41467-026-78105-8>
- ProtDBench preprint on standardized protein-binder evaluation (2026):
  <https://arxiv.org/abs/2605.04118>

## Research-intake checklist

1. Record the primary source, publication date, license/access, and intended
   claim level.
2. Identify the external benchmark, data split, comparator, and evaluation
   protocol before implementation.
3. State what would falsify the proposed benefit and whether experimental
   validation is required.
4. Create an E1 evidence packet and pass independent quality/safety review.
5. Only then propose an additive implementation layer and a dashboard view.
