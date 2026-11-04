"""Isolated cached-input pipeline tasks for the local scheduled acceptance DAG."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/project_management/evidence/multiomic_airflow_20261021"


def source_hash() -> str:
    files = [p for folder in ("api", "ml", "data_ingestion", "data_transformation", "analytics", "data_quality", "orchestration")
             for p in (ROOT/folder).rglob("*.py")]
    return hashlib.sha256("".join(f"{p.relative_to(ROOT).as_posix()}:{hashlib.sha256(p.read_bytes()).hexdigest()}\n"
                                 for p in sorted(files)).encode()).hexdigest()


def hashes(directory: Path) -> dict:
    return {p.relative_to(directory).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(directory.rglob("*")) if p.is_file()}


def configure(run_id: str) -> Path:
    run_key = hashlib.sha256(run_id.encode()).hexdigest()[:16]
    namespace = os.getenv("GENOMEFLOW_ACCEPTANCE_NAMESPACE", "airflow-multiomic-20261021")
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", namespace):
        raise ValueError("Invalid acceptance namespace")
    root = ROOT/".tools"/namespace/"runs"/run_key/"data_lake"
    os.environ["GENOMEFLOW_DATA_LAKE_ROOT"] = str(root)
    os.environ["GOLD_ROOT"] = str(root/"gold")
    os.environ["MODEL_OUTPUT_DIR"] = str(root/"gold/ml_models")
    os.environ["DATABASE_URL"] = ""
    os.environ["MLFLOW_ENABLED"] = "false"
    return root


def prepare(run_id: str) -> str:
    target = configure(run_id)
    if target.exists():
        raise ValueError("Refusing to overwrite an existing acceptance run")
    shutil.copytree(ROOT/"data_lake/bronze", target/"bronze")
    cache = ROOT/".tools/patient-expression-20261022-v2"
    expression = target/"bronze/cbioportal_expression"
    expression.mkdir()
    shutil.copyfile(cache/"expression.parquet", expression/"expression.parquet")
    shutil.copyfile(cache/"mutations.parquet", expression/"mutations.parquet")
    shutil.copyfile(cache/"manifest.json", expression/"manifest.json")
    (target.parent/"start.json").write_text(json.dumps({"source_sha256": source_hash(),
        "live_data_hashes": hashes(ROOT/"data_lake"), "cached_inputs": hashes(target/"bronze")}))
    return str(target)


def silver(run_id: str) -> dict:
    configure(run_id)
    from data_transformation.silver_promoters import (
        CBioPortalClinicalSilverPromoter,
        CBioPortalMutationSilverPromoter,
        ClinVarSilverPromoter,
        EnsemblSilverPromoter,
        GTExSilverPromoter,
    )
    result = {}
    for cls in (EnsemblSilverPromoter, ClinVarSilverPromoter, CBioPortalClinicalSilverPromoter,
                CBioPortalMutationSilverPromoter, GTExSilverPromoter):
        path = cls().run()
        result[cls.source_name] = str(path)
    return result


def gold(run_id: str) -> dict:
    root = configure(run_id)
    import pandas as pd

    from data_ingestion.patient_expression import build_subject_expression
    from data_transformation.gold_builder import build_fact_mutation, main
    main()
    expression, report = build_subject_expression(
        pd.read_parquet(root/"bronze/cbioportal_expression/expression.parquet"),
        pd.read_parquet(root/"gold/dim_subject.parquet"))
    expression.to_parquet(root/"gold/fact_subject_expression.parquet", index=False)
    # Match mutation observations to the same selected RNA sample and patient.
    choices = expression[["study_id", "sampleId", "subject_key"]].drop_duplicates()
    mutations = pd.read_parquet(root/"bronze/cbioportal_expression/mutations.parquet")
    matched = mutations.merge(choices, on=["study_id", "sampleId"], validate="many_to_one")
    subjects = pd.read_parquet(root/"gold/dim_subject.parquet")
    expected = subjects.set_index("subject_key").subject_id
    if not matched.patientId.eq(matched.subject_key.map(expected)).all():
        raise ValueError("Mutation sample mapping disagrees with selected expression patient")
    fact = build_fact_mutation(matched.drop(columns="subject_key"), subjects,
        pd.read_parquet(root/"gold/dim_study.parquet"), pd.read_parquet(root/"gold/dim_gene.parquet"))
    fact.to_parquet(root/"gold/fact_subject_mutation.parquet", index=False)
    report["matched_mutation_rows"] = len(fact)
    report["mutation_query_genes"] = json.loads((root/"bronze/cbioportal_expression/manifest.json").read_text())["genes"]
    (root/"gold/subject_expression_lineage.json").write_text(json.dumps(report, indent=2))
    return report


def spark(run_id: str) -> dict:
    root = configure(run_id)
    import pandas as pd

    from data_transformation.spark_clinvar_analytics import main
    main()
    rows = len(pd.read_parquet(root/"silver/clinvar"))
    result = pd.read_parquet(root/"gold/spark_demo_gene_variant_burden.parquet")
    assert int(result.total_variants.sum()) == rows
    return {"rows": rows, "totals_reconcile": True}


def quality(run_id: str) -> str:
    configure(run_id)
    from data_quality.run_checks import main
    return main().overall_status


def analytics(run_id: str) -> dict:
    configure(run_id)
    from analytics.run_views import main
    return main()


def train(run_id: str) -> dict:
    root = configure(run_id)
    import joblib

    from ml.feature_engineering import create_feature_matrix, load_gold_tables
    from ml.local_explanations import explain_local_prediction
    from ml.run_pipeline import run_ml_pipeline
    model = run_ml_pipeline(gold_dir=root/"gold", output_dir=root/"gold/ml_models", input_profile="multiomic")
    X, _y, features = create_feature_matrix(*load_gold_tables(root/"gold"), input_profile="multiomic")
    assert len(features) == 24 and any(name.startswith("expr_rsem_") for name in features)
    pipeline = joblib.load(model)
    explanations = explain_local_prediction(pipeline, X.iloc[:1], X)
    assert all(item["status"] == "available" for item in explanations)
    return {"subjects": len(X), "features": len(features), "input_contract": X.attrs["input_contract"],
            "sample_probabilities": pipeline.predict_proba(X.iloc[:3])[:, 1].tolist(),
            "explanations": [{"method": e["method"], "status": e["status"]} for e in explanations]}


def verify(run_id: str, run_type: str, training_result: dict, *, evidence_dir: Path | None = None,
           schedule_control: str = "Single @once timetable; external controller pauses after completion",
           limitations: list[str] | None = None) -> dict:
    root = configure(run_id)
    start = json.loads((root.parent/"start.json").read_text())
    assert start["source_sha256"] == source_hash(), "Source changed during scheduled run"
    assert start["live_data_hashes"] == hashes(ROOT/"data_lake"), "Serving data changed"
    assert start["cached_inputs"] == hashes(root/"bronze"), "Cached inputs changed"
    evaluation = json.loads((root/"gold/ml_models/evaluation_report.json").read_text())
    model_manifest = json.loads((root/"gold/ml_models/run_manifest.json").read_text())
    expression_manifest = json.loads((root/"bronze/cbioportal_expression/manifest.json").read_text())
    result = {"run_id": run_id, "run_type": run_type, "source_sha256": source_hash(),
        "source_unchanged": True, "live_data_unchanged": True, "cached_inputs_unchanged": True,
        "training": training_result, "oof_roc_auc": evaluation["roc_auc"],
        "model_sha256": model_manifest["artifacts"]["model"]["sha256"],
        "promotion_status": model_manifest["promotion_status"], "expression_source": expression_manifest,
        "sample_selection": json.loads((root/"gold/subject_expression_lineage.json").read_text()),
        "limitations": limitations or ["Cached five-source Bronze replay, plus newly retrieved patient expression; not fresh download of all sources.",
            "Clinical/mutation and expression snapshots differ in retrieval date; study-release and held-out research review remain open.",
            "Bounded 11-gene RSEM research classifier; no clinical promotion or time-to-event validation."]}
    evidence = evidence_dir or EVIDENCE
    evidence.mkdir(parents=True, exist_ok=True)
    result["schedule_control"] = schedule_control
    (evidence/"scheduled_pipeline_receipt.json").write_text(json.dumps(result, indent=2))
    return {"subjects": training_result["subjects"], "source_unchanged": True}
