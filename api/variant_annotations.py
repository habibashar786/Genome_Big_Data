"""Read source annotations from the same-run Silver snapshot without changing Gold."""
import hashlib

import pandas as pd
from api.biological_evidence import supplement
from data_ingestion.biological_evidence import variant_key


def attach_annotations(variants, gold_root):
    result = variants.copy()
    if result.empty:
        return result
    source = gold_root.parent/'silver'/'clinvar'
    paths = sorted(source.glob('chromosome=*/reference_build=GRCh38/*.parquet'))
    frames, pins = [], {}
    for path in paths:
        frame = pd.read_parquet(path)
        frame['source_chromosome'] = path.parent.parent.name.split('=', 1)[1]
        frames.append(frame)
        pins[str(path.relative_to(gold_root.parent))] = hashlib.sha256(path.read_bytes()).hexdigest()
    annotations = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    indexed = None
    if not annotations.empty:
        annotations['variation_id'] = annotations.variation_id.astype(str)
        # Ambiguous identities must not multiply a result or choose a source row.
        annotations = annotations[~annotations.variation_id.duplicated(keep=False)]
        indexed = annotations.set_index('variation_id')
    rows = []
    for row in result.to_dict('records'):
        vid = str(row.get('variant_id', row.get('variation_id')))
        source_row = indexed.loc[vid] if indexed is not None and vid in indexed.index else None
        matches = source_row is not None and all(
            str(row.get(target)) == str(source_row.get(original)) for target, original in [
                ('chromosome', 'source_chromosome'), ('position', 'position_vcf'),
                ('reference_allele', 'ref_allele_vcf'), ('alternate_allele', 'alt_allele_vcf')])
        # Directly retained Gold annotation takes precedence; never borrow a mismatched source.
        phenotype = row.get('phenotype_list')
        if phenotype is None or pd.isna(phenotype):
            phenotype = source_row.get('phenotype_list') if matches else None
        row['phenotype_list'] = None if phenotype is None or pd.isna(phenotype) else str(phenotype)
        row['phenotype_status'] = ('source_reported' if row['phenotype_list'] else
                                   'source_identity_mismatch' if source_row is not None and not matches else 'unavailable_in_snapshot')
        row['phenotype_provenance'] = ({'source': 'ClinVar PhenotypeList', 'reference_build': 'GRCh38',
                                       'artifacts_sha256': pins} if matches else None)
        frequency = row.get('allele_frequency')
        row['allele_frequency'] = None if frequency is None or pd.isna(frequency) else frequency
        row['allele_frequency_status'] = 'source_reported' if row['allele_frequency'] is not None else 'not_ingested'
        row['allele_frequency_reason'] = (None if row['allele_frequency'] is not None else
            'Population allele frequency is not captured by this ClinVar summary ingestion. No population, allele count or denominator is available; missing is not zero.')
        key = variant_key(row)
        external = supplement(vid, key) if key is not None else {'status': 'unavailable_variant_identity', 'frequencies': []}
        row['population_frequencies'] = external.get('frequencies', [])
        row['biological_evidence_status'] = external['status']
        if row['population_frequencies']:
            row['allele_frequency_status'] = 'population_specific'
            row['allele_frequency_reason'] = 'Inspect populations separately. Provider release is distinct from population dataset release; missing denominators remain explicit.'
        elif external['status'] not in ['not_configured', 'unavailable_variant_identity']:
            row['allele_frequency_reason'] = f"Biological supplement: {external['status']}. " + '; '.join(external.get('issues', [])) + ' Missing is not zero.'
        rows.append(row)
    return pd.DataFrame(rows)
