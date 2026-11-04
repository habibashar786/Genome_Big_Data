"""Read-only VCV evidence probe. Never assigns genes or changes quality credit."""
from __future__ import annotations

import argparse
import hashlib
import json
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ENDPOINT = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi'


def parse_records(payload: bytes, requested: list[str]) -> list[dict]:
    root = ET.fromstring(payload)
    records = root.findall('.//VariationArchive')
    returned = [record.get('VariationID') for record in records]
    if len(set(returned)) != len(returned) or set(returned) != set(requested):
        raise ValueError('VCV response has duplicate, missing or unexpected variation IDs')
    result = []
    for record in records:
        allele = record.find('./ClassifiedRecord/SimpleAllele')
        if allele is None:
            raise ValueError('Expected classified simple allele; composite records require separate review')
        genes = [dict(g.attrib) for g in allele.findall('./GeneList/Gene')]
        locations = [dict(loc.attrib) for loc in allele.findall('./Location/SequenceLocation')
                     if loc.get('Assembly') == 'GRCh38']
        result.append({'variation_id': record.get('VariationID'),
                       'accession': record.get('Accession'), 'version': record.get('Version'),
                       'last_updated': record.get('DateLastUpdated'), 'genes': genes,
                       'grch38_locations': locations,
                       'relationship_counts': dict(Counter(
                           g.get('Source', '') + ': ' + g.get('RelationshipType', '') for g in genes)),
                       'quality_credit': False, 'independent_scientific_review': False})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-root', type=Path, required=True)
    parser.add_argument('--ids', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    requested = args.ids.split(',')
    if not requested or len(requested) > 50 or any(not v.isdigit() for v in requested):
        parser.error('Supply between one and 50 numeric VariationIDs')
    if len(set(requested)) != len(requested):
        parser.error('Duplicate requested IDs')
    # Exclusive destination protects evidence from accidental overwrite.
    args.output.mkdir(parents=True, exist_ok=False)
    response = requests.get(ENDPOINT, params={'db': 'clinvar', 'id': args.ids,
        'rettype': 'vcv', 'is_variationid': 'true', 'retmode': 'xml'}, timeout=120)
    response.raise_for_status()
    (args.output/'response.xml').write_bytes(response.content)
    records = parse_records(response.content, requested)
    gold = args.run_root/'data_lake/gold'
    fact = pd.read_parquet(gold/'fact_variant.parquet')
    genes = pd.read_parquet(gold/'dim_gene.parquet')
    for record in records:
        rows = fact[fact.variation_id.astype(str).eq(record['variation_id'])]
        if len(rows) != 1:
            raise ValueError('Requested variant not unique in retained run')
        row = rows.iloc[0]
        record['retained_annotation'] = row.source_gene_annotation
        record['retained_gene_link_status'] = row.gene_link_status
        record['xml_gene_count'] = len(record['genes'])
        statuses = Counter()
        for gene in record['genes']:
            matches = genes[genes.gene_symbol.eq(gene.get('Symbol', ''))]
            matches = matches[matches.chromosome_key.eq(row.chromosome_key)]
            # Symbol-only matching is a diagnostic, never approved ID reconciliation.
            statuses['unique_same_chromosome_symbol' if len(matches) == 1 else
                     'absent_or_ambiguous_symbol'] += 1
        record['diagnostic_symbol_counts'] = dict(statuses)
    payload = {'retrieved_utc': datetime.now(timezone.utc).isoformat(),
        'request_url': response.url, 'response_sha256': hashlib.sha256(response.content).hexdigest(),
        'retained_run_root': str(args.run_root), 'records': records,
        'boundary': 'Source-reported relationships only. Calculated overlap does not establish effect. '
                    'No bridge writes, gene credit, denominator exemption or scientific approval.',
        'quality_credit': False}
    (args.output/'assessment.json').write_text(json.dumps(payload, indent=2))
    print(json.dumps([{k: r[k] for k in ('variation_id', 'xml_gene_count',
        'relationship_counts', 'diagnostic_symbol_counts')} for r in records], indent=2))


if __name__ == '__main__':
    main()
