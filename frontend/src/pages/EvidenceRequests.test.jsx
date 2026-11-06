// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import axe from 'axe-core';
import { MemoryRouter, useLocation } from 'react-router-dom';
import VariantExplorer from './VariantExplorer';
import Expression from './Expression';
import { searchVariantsLive, fetchTissueExpressionLive } from '../apiClient';

vi.mock('../apiClient', () => ({ searchVariantsLive: vi.fn(), fetchTissueExpressionLive: vi.fn() }));
// Test the visible evidence table, independent of chart layout in jsdom.
vi.mock('recharts', () => ({
  ResponsiveContainer: () => null, BarChart: () => null, Bar: () => null,
  XAxis: () => null, YAxis: () => null, Tooltip: () => null, CartesianGrid: () => null, Cell: () => null,
}));
afterEach(() => { cleanup(); vi.resetAllMocks(); vi.unstubAllGlobals(); });
const deferred = () => { let resolve; const promise = new Promise(done => { resolve = done; }); return { promise, resolve }; };
const variant = gene => ({ success: true, variants: [{ hgnc_symbol: gene }], provenance: { mode: 'gold', source_name: gene } });
const expression = rows => ({ success: true, records: rows, provenance: { mode: 'gold', source_name: 'gtex' } });

describe('evidence request lifecycle', () => {
  it('applies case-insensitive significance values from shared URLs', async () => {
    searchVariantsLive.mockResolvedValue(variant('AGL'));
    render(<MemoryRouter initialEntries={['/variants?gene=AGL&significance=pathogenic']}><VariantExplorer/></MemoryRouter>);
    await waitFor(() => expect(searchVariantsLive).toHaveBeenCalledWith('AGL', 'Pathogenic', 100));
  });
  it('does not silently broaden an unsupported URL filter and recovers when corrected', async () => {
    searchVariantsLive.mockResolvedValue(variant('AGL'));
    render(<MemoryRouter initialEntries={['/variants?gene=AGL&significance=typo']}><VariantExplorer/></MemoryRouter>);
    expect((await screen.findByRole('alert')).textContent).toContain('Unsupported significance filter "typo"');
    expect(searchVariantsLive).not.toHaveBeenCalled();
    expect(screen.queryByText(/variants in view/)).toBeNull();
    await userEvent.click(screen.getByRole('button', { name: 'All', exact: true }));
    await waitFor(() => expect(searchVariantsLive).toHaveBeenCalledWith('AGL', 'All', 100));
    expect(await screen.findByText(/1 variants in view/)).toBeTruthy();
  });
  it('retains combined and conflicting classifications returned by the filtered API', async () => {
    searchVariantsLive.mockResolvedValue({ success: true, variants: [
      { hgnc_symbol: 'AGL', clinical_significance: 'Pathogenic/Likely pathogenic' },
      { hgnc_symbol: 'AGL', clinical_significance: 'Conflicting classifications of pathogenicity' },
    ] });
    render(<MemoryRouter initialEntries={['/variants?gene=AGL&significance=Pathogenic']}><VariantExplorer/></MemoryRouter>);
    expect(await screen.findByText('Pathogenic/Likely pathogenic')).toBeTruthy();
    expect(screen.getByText('Conflicting classifications of pathogenicity')).toBeTruthy();
    expect(screen.getByText(/2 variants in view/)).toBeTruthy();
  });
  it('queries source Uncertain significance for the VUS shortcut', async () => {
    searchVariantsLive.mockResolvedValue({ success: true, variants: [{ hgnc_symbol: 'AGL', clinical_significance: 'Uncertain significance' }] });
    render(<MemoryRouter initialEntries={['/variants?gene=AGL&significance=VUS']}><VariantExplorer/></MemoryRouter>);
    await waitFor(() => expect(searchVariantsLive).toHaveBeenCalledWith('AGL', 'Uncertain significance', 100));
    expect(await screen.findByText(/1 variants in view/)).toBeTruthy();
  });
  it('reopens the gene and significance shown in a shared variant URL', async () => {
    function QueryLocation() { return <output aria-label="Current query">{useLocation().search}</output>; }
    searchVariantsLive.mockResolvedValue(variant('BRCA1'));
    const view = render(<MemoryRouter initialEntries={['/variants?gene=AGL']}><VariantExplorer/><QueryLocation/></MemoryRouter>);
    const { fireEvent } = await import('@testing-library/react');
    fireEvent.change(screen.getByLabelText('Search variants by gene'), { target: { value: 'BRCA1' } });
    await userEvent.click(screen.getByRole('button', { name: 'Pathogenic', exact: true }));
    const query = screen.getByLabelText('Current query').textContent;
    expect(new URLSearchParams(query).get('gene')).toBe('BRCA1');
    expect(new URLSearchParams(query).get('significance')).toBe('Pathogenic');
    view.unmount();
    render(<MemoryRouter initialEntries={['/variants'+query]}><VariantExplorer/></MemoryRouter>);
    expect(screen.getByLabelText('Search variants by gene').value).toBe('BRCA1');
    await waitFor(() => expect(searchVariantsLive).toHaveBeenLastCalledWith('BRCA1', 'Pathogenic', 100));
  });
  it('preserves all variant fields and sorting in compact cards', async () => {
    vi.stubGlobal('matchMedia', vi.fn(() => ({ matches: true, addEventListener: vi.fn(), removeEventListener: vi.fn() })));
    const longAllele = 'ACGT'.repeat(40);
    searchVariantsLive.mockResolvedValue({ success: true, variants: [
      { variant_key: 1, hgnc_symbol: 'TP53', chromosome: '17', position: 1, reference_allele: longAllele, alternate_allele: 'A', clinical_significance: 'Pathogenic', disease_name: 'Recorded phenotype', allele_frequency: 0 },
      { variant_key: 2, hgnc_symbol: 'BRCA1', chromosome: '17', position: 2 },
    ] });
    render(<MemoryRouter><VariantExplorer /></MemoryRouter>);
    await screen.findByRole('heading', { name: 'TP53' });
    const list = screen.getByRole('list', { name: 'Variant results' });
    expect(screen.queryByRole('table')).toBeNull();
    expect([...list.querySelectorAll('h3')].map(e => e.textContent)).toEqual(['BRCA1', 'TP53']);
    expect(screen.getByText('Recorded phenotype')).toBeTruthy();
    expect(screen.getByText(longAllele)).toBeTruthy();
    const disclosure = screen.getByText('Show reference allele (160 characters)');
    await userEvent.click(disclosure);
    expect(disclosure.closest('details').open).toBe(true);
    await userEvent.selectOptions(screen.getByLabelText('Sort variants by'), 'pos');
    expect([...list.querySelectorAll('h3')].map(e => e.textContent)).toEqual(['TP53', 'BRCA1']);
    await userEvent.click(screen.getByRole('button', { name: 'Order: ascending' }));
    expect([...list.querySelectorAll('h3')].map(e => e.textContent)).toEqual(['BRCA1', 'TP53']);
    expect(list.textContent).toContain('Allele frequency0');
  });
  it('supports keyboard sorting and announces its direction', async () => {
    searchVariantsLive.mockResolvedValue({ success: true, variants: [{ hgnc_symbol: 'TP53' }, { hgnc_symbol: 'BRCA1' }] });
    render(<MemoryRouter><VariantExplorer /></MemoryRouter>);
    await screen.findByText('TP53', { selector: 'td span' });
    const sort = screen.getByRole('button', { name: 'Sort by Gene' });
    const user = userEvent.setup();
    for (let index = 0; index < 20 && document.activeElement !== sort; index++) await user.tab();
    expect(document.activeElement).toBe(sort);
    expect(sort.closest('th').getAttribute('aria-sort')).toBe('ascending');
    await user.keyboard('{Enter}');
    expect(sort.closest('th').getAttribute('aria-sort')).toBe('descending');
    expect(screen.getAllByRole('row')[1].textContent).toContain('TP53');
  });

  it.each(['variants', 'expression'])('has no automated structural accessibility violations for %s evidence', async page => {
    searchVariantsLive.mockResolvedValue(variant('TP53'));
    fetchTissueExpressionLive.mockResolvedValue(expression([{ tissue_site_detail: 'Lung', mean_tpm: 12 }]));
    render(<MemoryRouter>{page === 'variants' ? <VariantExplorer /> : <Expression />}</MemoryRouter>);
    await screen.findByText('Evidence provenance');
    const results = await axe.run(document.body, {
      runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] },
      rules: { 'color-contrast': { enabled: false } },
    });
    expect(results.violations).toEqual([]);
  });

  it('does not present pending or failed variants as zero matches; retry can return a real empty result', async () => {
    const pending = deferred();
    searchVariantsLive.mockReturnValueOnce(pending.promise).mockResolvedValueOnce({ success: true, variants: [] });
    render(<MemoryRouter><VariantExplorer /></MemoryRouter>);
    expect(screen.getByText('Loading variant evidence…')).toBeTruthy();
    expect(screen.queryByText('Pathogenic', { selector: 'div' })).toBeNull();
    expect(screen.queryByText('No variants match your query.')).toBeNull();
    await act(async () => pending.resolve({ success: false, error: 'Offline' }));
    expect(screen.getByRole('alert').textContent).toContain('Offline');
    expect(screen.queryByText('0 variants in view')).toBeNull();
    await userEvent.click(screen.getByRole('button', { name: 'Retry variants' }));
    expect(await screen.findByText('No variants match your query.')).toBeTruthy();
  });

  it('hides old variants while filters change and ignores an out-of-order response', async () => {
    const old = deferred();
    searchVariantsLive.mockResolvedValueOnce(variant('OLD')).mockReturnValueOnce(old.promise).mockResolvedValueOnce(variant('NEW'));
    render(<MemoryRouter><VariantExplorer /></MemoryRouter>);
    expect(await screen.findByText('OLD', { selector: 'td span' })).toBeTruthy();
    const input = screen.getByLabelText('Search variants by gene');
    // One change per query makes the request order deterministic.
    const { fireEvent } = await import('@testing-library/react');
    fireEvent.change(input, { target: { value: 'PENDING' } });
    expect(screen.queryByText('OLD', { selector: 'td span' })).toBeNull();
    await waitFor(() => expect(searchVariantsLive).toHaveBeenCalledTimes(2));
    fireEvent.change(input, { target: { value: 'NEW' } });
    expect(await screen.findByText('NEW', { selector: 'td span' })).toBeTruthy();
    await act(async () => old.resolve(variant('PENDING')));
    expect(screen.queryByText('PENDING', { selector: 'td span' })).toBeNull();
    expect(screen.getByText('NEW', { selector: 'td span' })).toBeTruthy();
  });

  it('hides expression charts and provenance during query changes and failed comparisons', async () => {
    const pending = deferred();
    fetchTissueExpressionLive.mockResolvedValueOnce(expression([{ tissue_site_detail: 'Lung', mean_tpm: 12 }]))
      .mockReturnValueOnce(pending.promise).mockResolvedValueOnce({ success: false });
    render(<Expression />);
    expect(await screen.findByText('Lung')).toBeTruthy();
    await userEvent.selectOptions(screen.getByLabelText('Primary Gene'), 'EGFR');
    expect(screen.getByText('Loading expression evidence…')).toBeTruthy();
    expect(screen.queryByText('Lung')).toBeNull();
    expect(screen.queryByText('Evidence provenance')).toBeNull();
    await act(async () => pending.resolve(expression([])));
    expect(await screen.findByText('No expression records match the selected genes.')).toBeTruthy();
    await userEvent.click(screen.getByRole('button', { name: 'Compare', exact: true }));
    expect(await screen.findByRole('alert')).toBeTruthy();
    expect(screen.queryByRole('table')).toBeNull();
  });
});
