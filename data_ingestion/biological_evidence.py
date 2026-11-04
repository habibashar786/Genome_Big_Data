"""Normalize explicitly matched source evidence; no scientific acceptance implied."""
import math
import re


def explicit_ensembl_targets(reference):
    """Retain all explicit targets; adjacent cross-references cannot hide ambiguity."""
    return sorted(set(re.findall(r'(?:^|\|)Ensembl:(ENSG[0-9]+)(?=\||$)', reference.get('dbXrefs') or '')))


def variant_key(row):
    try:
        position = int(row['position'])
        if position < 1 or float(row['position']) != position:
            return None
        chromosome = str(row['chromosome'])
        if chromosome not in {*(str(i) for i in range(1, 23)), 'X', 'Y', 'MT'}:
            return None
        if not all(isinstance(row[name], str) and row[name] for name in ['reference_allele', 'alternate_allele']):
            return None
        return {'assembly': 'GRCh38', 'chromosome': chromosome, 'position': position,
                'reference': row['reference_allele'], 'alternate': row['alternate_allele']}
    except (KeyError, ValueError, TypeError, OverflowError):
        return None


def normalized_alleles(position, reference, alternate):
    """Minimal forward-strand representation; no repeat left alignment or liftover."""
    if not re.fullmatch('[ACGT]+', reference or '') or not re.fullmatch('[ACGT]+', alternate or '') or reference == alternate:
        return None
    while reference and alternate and reference[0] == alternate[0]:
        position += 1
        reference, alternate = reference[1:], alternate[1:]
    while reference and alternate and reference[-1] == alternate[-1]:
        reference, alternate = reference[:-1], alternate[:-1]
    return position, reference or '-', alternate or '-'


def extract_frequencies(payload, key):
    if key is None:
        return [], ['unavailable_variant_identity']
    normalized = normalized_alleles(key['position'], key['reference'], key['alternate'])
    if normalized is None:
        return [], ['unsupported_allele_representation']
    position, ref, alt = normalized
    matched = [m for m in payload.get('mappings', []) if m.get('assembly_name') == key['assembly']
               and str(m.get('seq_region_name')) == key['chromosome'] and m.get('strand') == 1
               and m.get('start') == position and m.get('end') == position + (0 if ref == '-' else len(ref)) - 1
               and (m.get('allele_string') or '').split('/')[0] == ref
               and alt in (m.get('allele_string') or '').split('/')[1:]]
    if len(matched) != 1:
        return [], ['assembly_locus_or_allele_mismatch' if not matched else 'ambiguous_variant_mapping']
    rows, issues = [], []
    for ordinal, item in enumerate(payload.get('populations', []), 1):
        if item.get('allele') != alt:
            continue
        freq = item.get('frequency')
        if isinstance(freq, bool) or not isinstance(freq, (float, int)) or not math.isfinite(freq) or not 0 <= freq <= 1 or not item.get('population'):
            issues.append(f'invalid_frequency_row:{ordinal}')
            continue
        rows.append({'source_ordinal': ordinal, 'population': item['population'], 'allele': alt,
                     'vcf_alternate': key['alternate'], 'frequency': freq,
                     'allele_count': item.get('allele_count'), 'allele_number': item.get('allele_number'),
                     'population_dataset_release': None, 'denominator_status': 'reported' if item.get('allele_number') is not None else 'not_reported_by_endpoint'})
    by_population = {}
    for row in rows:
        by_population.setdefault(row['population'], set()).add(row['frequency'])
    issues += [f'conflicting_same_population_observations:{population}' for population, values in by_population.items() if len(values) > 1]
    return rows, issues
