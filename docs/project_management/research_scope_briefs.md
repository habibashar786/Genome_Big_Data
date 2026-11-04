# Remaining research packages — bounded reconciliation briefs

Date: 2026-10-21. These are proposed implementation bounds for the existing E2
and E5 scope, not delivered research results or final scientific acceptance.
No existing core/V2/E requirement is removed.

## E2 chemistry and assay normalization (L09)

First acceptance corpus: 100 traceable assay records covering 20 compound
identities, using permitted public records and clearly labelled synthetic
invalid/edge cases. Normalize compound identity, structure representation,
assay units, relation/operator and target/assay context. Preserve raw values,
source identifiers, release, retrieval date and license/terms decision.

Required cases: duplicates, salts/alternate representations, invalid structures,
unknown units, inequalities, incompatible assay types, missing targets and
contradictory observations. Do not collapse incompatible assays into one score.
Output: versioned validated records, rejection report, source-linked structure
display and tests reproducing normalization decisions.

Blockers before connector implementation: select a permitted publisher/release,
verify terms, approve schema and normalization policy, and choose compatible
chemistry dependencies after local resource measurement. Corpus size is a
starting acceptance bound, not a claim of sufficient scientific coverage.

## E5 constrained generative research (L11)

First task: generate candidates under a finite, reviewer-defined constraint set
using at most 100 proposals per run; display at most 20 passing candidates for
review. Record generator/model version, input evidence, prompt/template, seed,
constraints, deduplication method, structure validation and scoring provenance.

Output: immutable candidate manifest, accepted/rejected counts with reasons,
uncertainty/limitations and explicit generated_hypothesis labels. Test invalid
outputs, duplicated structures, violated constraints, missing scoring artifacts,
repeat-run reproducibility and reviewer rejection. No wet-lab execution or
claims of binding, safety, efficacy or synthesizability.

Blockers: E2 source/identity contracts, E3/E4 reproducibility, evidence synthesis
linkage and an approved generator/scoring specification. Do not select a large
hosted model or incur service costs implicitly. If limits change, version the
brief and acceptance corpus; do not silently expand the release.
