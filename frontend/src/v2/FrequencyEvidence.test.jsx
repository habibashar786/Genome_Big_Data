// @vitest-environment jsdom
import { afterEach, expect, it } from 'vitest';
import { cleanup, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import FrequencyEvidence from './FrequencyEvidence';

afterEach(cleanup);
it('retains source populations, genuine zero and explicit denominator/version missingness', async () => {
  const provenance = {provider:'Ensembl',url:'https://rest.ensembl.org/variation/human/rs1',retrieved_utc:'2026-11-02T00:00:00Z'};
  render(<FrequencyEvidence observations={[
    {source_ordinal:1,population:'cohort:a',allele:'A',frequency:0,allele_count:0,allele_number:null,population_dataset_release:null,provenance},
    {source_ordinal:2,population:'cohort:b',allele:'A',frequency:.1,allele_count:2,allele_number:20,population_dataset_release:'test-v1',provenance},
  ]} />);
  await userEvent.click(screen.getByText('2 population allele-frequency observations'));
  const rows = screen.getAllByRole('row');
  expect(within(rows[1]).getAllByRole('cell').map(cell=>cell.textContent).slice(0,6)).toEqual(['cohort:a','A','0','0','Not reported','Not supplied by provider']);
  expect(rows[2].textContent).toContain('cohort:bA0.1220test-v1');
  expect(screen.getAllByRole('link',{name:'Ensembl source'})).toHaveLength(2);
});
