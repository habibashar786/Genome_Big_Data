"""Run proposed accounting gates on the complete retained dataset."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from data_quality.assessment_candidate import assess
from data_transformation.gene_reconciliation import bridge_coverage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New evidence directory; never publishes serving artifacts")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output directory must not already exist")
    root = Path.cwd()
    context = root/'.tools/population-shapes-20261024'
    gold = root/'.tools/direct-annotation-20261031/gold'
    candidate_path = root/'.tools/identity-423-20261031/candidate_relationships.parquet'
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    packet = json.loads((root/'docs/project_management/evidence/population_shapes_20261024/scientific_evidence_packet.json').read_text())
    for name in ['annotations.parquet', 'relationships.parquet']:
        assert sha(context/name) == packet['artifact_sha256'][name]
    assert sha(candidate_path) == json.loads((candidate_path.parent/'summary.json').read_text())['candidate_sha256']
    annotations = pd.read_parquet(context/'annotations.parquet')
    original = pd.read_parquet(context/'relationships.parquet').set_index(['variant_key', 'source_ordinal'])
    updates = pd.read_parquet(candidate_path).set_index(['variant_key', 'source_ordinal'])
    assert updates.index.is_unique and updates.index.isin(original.index).all()
    preserve = [c for c in original if c not in ('identity_status', 'exact_entity_id')]
    assert original.loc[updates.index, preserve].equals(updates[preserve])
    original.loc[updates.index, ['identity_status', 'exact_entity_id']] = updates[['identity_status', 'exact_entity_id']]
    relationships = original.reset_index()
    read = lambda name: pd.read_parquet(gold/(name+'.parquet'))
    fact, bridge, audit, genes = map(read, ['fact_variant', 'bridge_variant_gene', 'variant_gene_audit', 'dim_gene'])
    match = fact[['variant_key', 'variation_id']].merge(annotations[['variant_key', 'variation_id']], on='variant_key', validate='one_to_one')
    assert len(match) == len(fact) and match.variation_id_x.astype(str).eq(match.variation_id_y.astype(str)).all()
    complete = bridge_coverage(fact, bridge, audit, genes)
    result = assess(annotations, relationships, fact, complete)
    result.update(generated_utc=datetime.now(timezone.utc).isoformat(), snapshot_label='31 October 2026 • isolated candidate',
                  baseline_unresolved=2895, candidate_gene_links=5, additional_complete_variants=1,
                  source_empty=int(annotations.capture_status.eq('source_empty').sum()),
                  entity_types=relationships.entity_type.value_counts().to_dict())
    paths = [context/'annotations.parquet', context/'relationships.parquet', candidate_path, gold/'fact_variant.parquet', gold/'variant_gene_audit.parquet', gold/'bridge_variant_gene.parquet', gold/'dim_gene.parquet', root/'contracts/source_annotation_review_candidate.json', root/'docs/project_management/research_review_authorization_20261101.json', Path(__file__), root/'data_quality/assessment_candidate.py']
    result['input_sha256'] = {str(p.relative_to(root)): sha(p) for p in paths}
    out = args.output
    out.mkdir(parents=True, exist_ok=False)
    relationships[relationships.identity_status.ne('identified')].to_csv(out/'quarantined_relationships.csv', index=False)
    (out/'assessment.json').write_text(json.dumps(result, indent=2))
    print(json.dumps({k:v for k,v in result.items() if k != 'input_sha256'}, indent=2))


if __name__ == '__main__':
    main()
