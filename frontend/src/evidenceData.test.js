import { describe, expect, it } from 'vitest';
import { compareExpression, expressionRows, variantRow } from './evidenceData';

describe('scientific missing-data integrity', () => {
  it('does not invent variants, phenotypes or population frequencies', () => {
    const result = variantRow({}, 0);
    expect(result.pos).toBeNull();
    for (const key of ['chr', 'ref', 'alt', 'disease', 'af']) expect(result[key]).toBe('Not recorded');
    expect(variantRow({ allele_frequency: 0, position: 0 }, 1).af).toBe(0);
  });
  it('matches tissue identity despite different ordering and preserves missing values', () => {
    const first = expressionRows([{ tissue_site_detail: 'Lung', mean_tpm: 0 }, { tissue_site_detail: 'Liver', mean_tpm: 8 }]);
    const second = expressionRows([{ tissue_site_detail: 'Liver', mean_tpm: 4 }, { tissue_site_detail: 'Brain', mean_tpm: 3 }]);
    expect(compareExpression(first, second, 'TP53', 'BRCA1')).toEqual([
      { tissue: 'Lung', TP53: 0, BRCA1: null },
      { tissue: 'Liver', TP53: 8, BRCA1: 4 },
      { tissue: 'Brain', TP53: null, BRCA1: 3 },
    ]);
    expect(expressionRows([{ tissue_site_detail: 'Lung' }])[0].tpm).toBeNull();
  });
});
