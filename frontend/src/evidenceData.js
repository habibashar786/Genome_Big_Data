// Preserve missing observations and compare expression by tissue identity.
export function variantRow(record, index) {
  return {
    id: record.variant_key ?? record.variant_id ?? `row-${index}`,
    variationId: record.variant_id ?? record.variation_id,
    gene: record.hgnc_symbol ?? 'Not recorded',
    chr: record.chromosome ?? 'Not recorded',
    pos: record.position ?? null,
    ref: record.reference_allele ?? 'Not recorded',
    alt: record.alternate_allele ?? 'Not recorded',
    significance: record.clinical_significance ?? 'Not recorded',
    disease: record.phenotype_list ?? record.disease_name ?? 'Not recorded',
    af: record.population_frequencies?.length ? `${record.population_frequencies.length} population observations` : record.allele_frequency ?? 'Not recorded',
    populationFrequencies: record.population_frequencies ?? [],
    afReason: record.allele_frequency_reason ?? 'No population frequency observation is available in this response.',
    phenotypeStatus: record.phenotype_status,
  };
}

export function expressionRows(records) {
  return records.slice(0, 15).map(record => ({
    tissue: record.tissue_name || record.tissue_site_detail || null,
    tpm: record.mean_tpm ?? record.tpm ?? null,
  })).filter(record => record.tissue !== null);
}

export function compareExpression(first, second, firstGene, secondGene) {
  const left = new Map(first.map(record => [record.tissue, record.tpm]));
  const right = new Map(second.map(record => [record.tissue, record.tpm]));
  return [...new Set([...left.keys(), ...right.keys()])].map(tissue => ({
    tissue,
    [firstGene]: left.get(tissue) ?? null,
    [secondGene]: right.get(tissue) ?? null,
  }));
}
