# Gene Resolution & Alias Review Policy

## Purpose

GenomeFlow keeps a fact row with `gene_key = NULL` when its source identifier
does not resolve to the current Ensembl-derived `dim_gene` reference. It does
not silently invent a gene link.

## Current diagnostic categories

- **ClinVar:** non-empty gene symbols that are absent from `dim_gene` are
  placed in a cross-reference review category.
- **GTEx:** Ensembl IDs absent from `dim_gene` are placed in a
  reference-release reconciliation category.

## Controlled alias workflow

An alias may be applied only through a versioned cross-reference artifact that
records the source identifier, proposed canonical Ensembl ID, reference source
and release, reviewer, decision, and review date. Automatic fuzzy matching,
substring matching, and gene-symbol guessing are prohibited.

## Regression policy

The existing quality gate warns above 1% unresolved rows and fails above 5%.
An alias/reconciliation change must rerun the data-quality report and preserve
or improve the unresolved rate. A lower rate alone is not sufficient evidence
of correctness; every new mapping remains auditable.


## Audited exact-reference rebuild (gene-reconciliation-v1)

The opt-in local fresh-source rebuild now records each source gene token in
`variant_gene_audit` and each supported relationship in `bridge_variant_gene`.
The original source annotation and one fact row per variant are preserved.
A multi-gene annotation has no preferred scalar gene. Descriptive annotations,
ambiguous symbols and partial matches remain unresolved in the quality metric.

Under the requested technical reconciliation, the automated reviewer records an
`approved` technical decision only for an exact, unique current symbol or an exact
HGNC approved/previous symbol with one Ensembl target in the current reference
and a matching chromosome. Every record names the reviewer, decision date,
reference content hash and policy version. This approval is a technical evidence
audit; `independent_scientific_review=false` remains explicit. HGNC `alias_symbol`
and fuzzy/substring matches are not used. The reference is fetched per run and
its bytes verified before use. A stable GTEx Ensembl ID absent from the reference
remains in an identifier review queue; no symbol-based substitution is applied.

The 1%/5% thresholds remain unchanged. The variant metric counts complete audited
bridge coverage across **all variants**; every token must be supported. Raw scalar
null counts are also reported. Non-gene/structural descriptions stay in the
denominator and can still fail the gate. Bridge/audit coverage, unique relationship
keys, source-token identity and foreign keys are validated before the metric runs.
The versioned rule set is `contracts/gene_reconciliation_policy.json`.

Version 2 also checks explicit ClinVar GeneID/HGNC_ID through the pinned HGNC
reference. Only complete, unique, mutually consistent source ID sets can supply
disambiguation. Conflicting source sets or a symbol contradicting an asserted
stable target reject the symbol link. Unknown/incomplete stable IDs provide no
disambiguation. Accepted targets must exist locally on the same chromosome.

GRCh38 1-based inclusive intervals for typed deletions, duplications, copy-number
changes, inversions and indels receive overlap candidates only within 50 to
10,000,000 bp. Short, invalid, build-conflicting and oversized intervals receive
explicit review statuses. Candidate overlaps never enter the approved bridge or
receive quality credit. Prose annotations do not establish intervals.

Exact GTEx IDs absent locally are queried against Ensembl archive. Retirement,
possible replacement, missing response and reference conflicts remain distinct
review outcomes. No replacement, including score 1.0, automatically remaps an
expression measurement. Independent scientific review remains outstanding.

Version 3 adds exact current NCBI human Gene reference evidence (GeneID, Symbol,
dbXrefs, type_of_gene and chromosome), with fetched bytes and derived-reference
hashes. Only a unique exact symbol record of an explicitly recognized gene type
can supply a link. All explicit Ensembl targets must exist locally; exactly one
must match the source chromosome and, for an ambiguous current symbol, its
current candidate set. Supplied GeneID/HGNC_ID must agree. Existing stable-ID or
chromosome conflicts are never overridden. NCBI synonyms and numeric LOC suffix
inference are not used. Biological-region, other, unknown/unrecognized entity
types remain unresolved and require applicability review. Classification changes
neither the all-variant denominator nor the 1%/5% thresholds.

Structural review records now count pending gene tokens and non-gene entity
tokens and distinguish their review work. Even complete explicit gene links do
not approve a structural effect. All overlap records retain zero quality credit;
independent scientific review remains false.

The species-named NCBI download is filtered to exact taxonomy 9606; upstream and
excluded-row counts are retained. Non-9606 records cannot supply gene mappings.

Annotation applicability policy v1 records source-reported aggregate gene counts
and explicit named subsets separately from gene assertions. Counts and the phrase
“none … curated to show dosage sensitivity” never establish an empty gene set or
absence of biological effect. Exact unique same-chromosome names are mentions
with optional candidates only; they cannot complete the unresolved source token.

Exact current NCBI biological-region records may verify that a source annotation
names a non-gene entity when supplied identifiers and chromosomes agree. This is
annotation identity evidence, not functional-effect or gene-target approval.
NCBI types other/unknown remain unestablished for gene-model applicability.
“Biological-region annotation only” describes the supplied annotations, not all
possible genes affected by a variant. Source conflicts stay explicit. All variants
receive a review row, all review records retain zero quality credit, and no
variants are exempted from the existing gene-link metric. Independent scientific
applicability and structural-effect review remain required.
