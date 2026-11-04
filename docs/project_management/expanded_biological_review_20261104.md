# Expanded biological capture and local preview switch — 4 November 2026

The expanded capture is complete, compared with the 102-variant baseline and verified in a separate local browser before switching the main development preview. Scientific approval and runtime activation remain pending. The production release gate, serving Gold data, model and schedules were not activated or modified.

## Measured comparison

| Measure | Baseline | Expanded |
|---|---:|---:|
| Variants in supplement | 102 | 301 |
| Variants with matched population observations | 35 | 128 |
| Population observations | 393 | 1,697 |
| Variants with retained pathway memberships | 98 | 283 |
| Retained pathway membership edges | 301 | 1,627 |
| Variants with at least one source failure | 45 | 73 |

The expansion adds 199 distinct variants using 200 evenly spaced positions across the retained fact population, unioned with the baseline. This systematic sample is not a claim of statistical or full-genome representativeness. All prior successful frequency observations are preserved. Thirty baseline variants fully recovered their failed sources; one more recovered partially. Failures and coverage categories overlap and must not be added as a partition.

The new immutable snapshot is `.tools/biological-evidence-expanded-20261102-v2/`, SHA256 `e2686298b9d84d095b15c903006deb680638e7d07d21bfeea2ed167e7c36d312`. Its parent is the retained 102-variant snapshot, SHA256 `b4651783995d8099f679e27be18b74511db28e701f147754f3677e253e0726e1`. Ensembl 116 and Reactome 98 were confirmed at acquisition boundaries. Successful raw responses were reused only for matching releases and retained population/context, preserving original timestamps and hashes. The attempt ledger records retries and remaining failures; 81 URLs had a second attempt. No failed lookup became zero frequency or negative biological evidence.

## Identity finding preserved in the comparison

ClinVar 3572 had a legacy VCF key with position -1 and `na/na` alleles. The newer guard correctly withdrew that unusable key to an unavailable state. It had no frequency observations before or after. The comparison accepts only this explicitly validated invalid-key withdrawal, records the old fields, and otherwise requires identical variant keys. Source-context records and population accounting remain retained; no successful frequency observation or gene-resolution credit was created by this correction.

Adjacent Ensembl cross-reference ambiguity is now detected without consuming separator characters. All eligible source entities in this 301-variant acquisition were checked; none had multiple explicit Ensembl targets. The current normalizer reproduces all 1,697 observations from their retained raw responses.

## Pre-switch and post-switch evidence

The candidate first ran on separate loopback ports 5186/8096. Browser checks verified new ClinVar 198 with eight population observations and recovered ClinVar 75 with four. The latter explicitly displayed `recovered sources: ensembl; still unavailable none`. Keyboard form submission, population disclosure and population-node evidence selection exposed source URL, retrieval time, hash, counts and denominator/version missingness.

Before switching, the main API on 8094 was checked and recorded as still serving the baseline pin. Only after the isolated API and browser checks passed was the main loopback API restarted with the candidate pin. The main UI on 5184 then verified recovery and new coverage, with scientific_approval=false and runtime_activation=false. The separate pre-switch servers were stopped. The development preview remains running for review.

The graph address was also corrected to track the submitted VariationID, so copying or reloading a reviewed graph opens the same variant. The browser verified the final address `http://127.0.0.1:5184/evidence-graph?variation_id=198` matched the displayed record.

## Verification and limits

50 focused Python tests and 36 focused frontend tests passed. Four graph tests passed after the URL fix; the final build passed. Lint retains existing pagination ref warnings. The known Starlette/httpx deprecation and jsdom canvas limitation remain. This work does not close native accessibility or independent scientific acceptance.

The API rehearsal verified graph/table frequency parity, bad-pin rejection, supplemental disable/restore with base-graph invariance, raw response hashes and recovered/new examples. Twenty-four retained source, serving Parquet and active-policy pins match the earlier integration baseline. All 73 current source-failure variants retain visible error/review states. Population dataset releases and denominators remain explicitly missing when not supplied. Pathway membership does not establish a variant effect. Full 49,981-variant enrichment remains outside this bounded capture.

Evidence directories:

- `evidence/expanded_comparison_20261103/`: aggregate comparison and per-record recovery/key-state differences.
- `evidence/expanded_validation_20261103/`: API examples, pre/post switch receipts, browser evidence/screenshots and hash-bound final verification.

The first comparison stopped on the invalid legacy key rather than silently ignoring it. After the invalid-key guard was validated, its explicit withdrawal was recorded and the comparison passed. An earlier release-endpoint outage was retained as an unsealed attempt; the subsequent capture completed with verified releases. No source failure or comparison finding was suppressed.

## Reproduction and rollback

Acquisition creates a new snapshot and keeps the parent immutable:

```powershell
.venv-win/Scripts/python.exe -m scripts.fetch_biological_evidence --gold .tools/airflow-fresh-20261023-v8/runs/94f1d592a7787780/data_lake/gold --context .tools/research-review-integration-20261101-final --baseline .tools/biological-evidence-20261102 --output .tools/expanded-NEW --sample 200
.venv-win/Scripts/python.exe -m scripts.compare_biological_snapshots --baseline .tools/biological-evidence-20261102 --candidate .tools/expanded-NEW --output docs/project_management/evidence/comparison-NEW
.venv-win/Scripts/python.exe -m scripts.verify_biological_integration --gold .tools/airflow-fresh-20261023-v8/runs/94f1d592a7787780/data_lake/gold --context .tools/research-review-integration-20261101-final --supplement .tools/expanded-NEW --baseline .tools/biological-evidence-20261102 --output docs/project_management/evidence/validation-NEW
```

Rollback of the loopback review process uses `GENOMEFLOW_BIOLOGICAL_EVIDENCE_DIR` pointing to `.tools/biological-evidence-20261102` and `GENOMEFLOW_BIOLOGICAL_EVIDENCE_MANIFEST_SHA256=b4651783995d8099f679e27be18b74511db28e701f147754f3677e253e0726e1`, followed by restart of that isolated process and reload of the UI. No .env edit, schema rollback or data deletion is required. These are preview controls; independent scientific and release activation authorization remain separate.
