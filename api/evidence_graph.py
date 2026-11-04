"""A traceable graph projection of pinned review evidence, with no inferred effects."""
import hashlib

import pandas as pd
from fastapi import HTTPException

from api.config import api_settings
from api.context_review import build_context_export
from api.variant_annotations import attach_annotations
from api.biological_evidence import supplement
from data_ingestion.biological_evidence import variant_key


def build_evidence_graph(variation_id):
    context = build_context_export(variation_id).model_dump(mode='json')
    variant_id = f'clinvar:{variation_id}'
    source_url = f'https://www.ncbi.nlm.nih.gov/clinvar/variation/{variation_id}/'
    nodes = [{'id': variant_id, 'kind': 'variant', 'label': f'ClinVar {variation_id}',
              'status': context['capture_status'], 'source_url': source_url,
              'record_shape': context['record_shape'], 'coordinate_status': context['coordinate_status']}]
    edges, issues = [], []
    for row in context['relationships']:
        # One node per source occurrence preserves conflicting, repeated and missing identities.
        entity_id = f'{variant_id}:entity:{row["source_ordinal"]}'
        raw = row['raw_attributes']
        nodes.append({'id': entity_id, 'kind': 'source_entity',
                      'label': raw.get('Symbol') or raw.get('GeneID') or 'Unidentified entity',
                      'status': row['identity_status'], 'evidence': row})
        edges.append({'id': f'relationship:{row["source_ordinal"]}', 'source': variant_id,
                      'target': entity_id, 'label': raw.get('RelationshipType') or 'Unrecorded relationship',
                      'source_kind': raw.get('Source'), 'status': row['identity_status'],
                      'source_ordinal': row['source_ordinal'], 'source_url': source_url})
        if row['identity_status'] != 'identified':
            issues.append({'node_id': entity_id, 'kind': 'identity_review', 'status': row['identity_status'],
                           'detail': '; '.join(row['identity_reasons']) or 'Identity has not been established.'})
    variant_path = api_settings.gold_root/'fact_variant.parquet'
    phenotype, annotation_pins, matched_key = None, None, None
    if variant_path.exists():
        fact = pd.read_parquet(variant_path)
        selected = fact[fact.variation_id.astype(str).eq(variation_id)].copy()
        if len(selected) > 1:
            raise HTTPException(503, 'Ambiguous variant identity; graph annotations unavailable.')
        if not selected.empty:
            chromosomes = pd.read_parquet(api_settings.gold_root/'dim_chromosome.parquet')
            selected = selected.merge(chromosomes[['chromosome_key', 'chromosome']], on='chromosome_key', validate='many_to_one')
            selected = selected.rename(columns={'variation_id': 'variant_id', 'position_vcf': 'position',
                'ref_allele_vcf': 'reference_allele', 'alt_allele_vcf': 'alternate_allele'})
            record = attach_annotations(selected, api_settings.gold_root).iloc[0]
            matched_key = variant_key(record)
            phenotype = record.phenotype_list
            annotation_pins = record.phenotype_provenance
    if phenotype:
        for ordinal, label in enumerate(phenotype.split('|'), 1):
            node_id = f'{variant_id}:phenotype:{ordinal}'
            missing = label.strip().lower() in {'not provided', 'not specified', '-', 'na', 'unknown'}
            nodes.append({'id': node_id, 'kind': 'source_missingness' if missing else 'phenotype', 'label': label,
                          'status': 'source_missing' if missing else 'source_reported', 'source_url': source_url})
            edges.append({'id': f'phenotype:{ordinal}', 'source': variant_id, 'target': node_id,
                          'label': 'source missingness marker' if missing else 'reported phenotype text', 'status': 'source_missing' if missing else 'source_reported',
                          'source_kind': 'ClinVar summary', 'source_url': source_url})
    else:
        issues.append({'node_id': variant_id, 'kind': 'missing_phenotype', 'status': 'unavailable',
                       'detail': 'No matching phenotype annotation is available in this snapshot.'})
    external = supplement(variation_id, matched_key) if matched_key else {'status': 'unavailable_variant_identity', 'frequencies': [], 'pathways': [], 'issues': []}
    existing_ids = {node['id'] for node in nodes}
    for row in external.get('pathways', []):
        entity_id = f'{variant_id}:entity:{row["source_ordinal"]}'
        entity = next((node for node in nodes if node['id'] == entity_id), None)
        if not entity or entity['status'] != 'identified':
            continue
        node_id = 'reactome:'+row['stable_id']
        if node_id not in existing_ids:
            nodes.append({'id': node_id, 'kind': 'pathway', 'label': row['label'], 'status': 'source_reported',
                          'source_url': row['source_url'], 'external_evidence': row})
            existing_ids.add(node_id)
        edges.append({'id': f'reactome:{row["source_ordinal"]}:{row["stable_id"]}', 'source': entity_id, 'target': node_id,
                      'label': 'gene product participates in pathway', 'status': 'source_reported', 'source_kind': 'Reactome',
                      'source_url': row['source_url'], 'provenance': row['provenance']})
    for index, row in enumerate(external.get('frequencies', [])):
        node_id = f'{variant_id}:frequency:{index}'
        nodes.append({'id': node_id, 'kind': 'population_frequency', 'label': f'{row["population"]}: {row["frequency"]:.6g}',
                      'status': 'source_reported', 'external_evidence': row})
        edges.append({'id': f'frequency:{index}', 'source': variant_id, 'target': node_id,
                      'label': f'observed alternate allele {row["allele"]} frequency', 'status': 'source_reported',
                      'source_kind': 'Ensembl population evidence', 'source_url': row['provenance']['url'], 'provenance': row['provenance']})
    if not external.get('frequencies'):
        issues.append({'node_id': variant_id, 'kind': 'missing_frequency', 'status': external['status'],
                       'detail': 'No verified alternate-allele population observations are available in the configured supplement. Missing is not zero.'})
    issues.extend({'node_id': variant_id, 'kind': 'cross_source_review', 'status': 'review_required', 'detail': detail} for detail in external.get('issues', []))
    return {'schema_version': 'evidence-graph-v1', 'variation_id': variation_id,
            'graph_kind': 'pinned_source_evidence', 'nodes': nodes, 'edges': edges, 'issues': issues,
            'biological_evidence': external,
            'snapshot': context['snapshot'], 'phenotype_provenance': annotation_pins,
            'variant_artifact_sha256': hashlib.sha256(variant_path.read_bytes()).hexdigest() if variant_path.exists() else None,
            'acceptance_states': context['acceptance_states'], 'scientific_approval': False, 'runtime_activation': False,
            'comparison_scope': 'Pinned identity discrepancies, exact-allele population observations and Reactome pathway membership. Cross-source chronology, population comparability and variant effects remain under review; pathway membership does not establish a variant effect.',
            'disclaimer': 'Source-reported relationships and phenotype text are context, not causal effects. Repeated or unresolved entities remain separate. Independent scientific review is pending.'}
