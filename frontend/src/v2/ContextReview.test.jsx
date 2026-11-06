// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import axe from 'axe-core';
import ContextReview from './ContextReview';
import cases from './fixtures/contextReview.json';

afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });
const response = data => ({ ok: true, json: async () => data });
async function inspect(data) {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response(data)));
  render(<ContextReview />);
  await userEvent.type(screen.getByLabelText('Review VariationID'), data.variation_id);
  await userEvent.click(screen.getByRole('button', { name: 'Inspect source context' }));
  await screen.findByRole('region', { name: 'Source context result' });
}

describe('source context review using actual API payloads', () => {
  it('retries the failed next page without requiring the user to restart the investigation', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValueOnce(response(cases.paginated))
      .mockRejectedValueOnce(new Error('Temporary page outage'))
      .mockResolvedValueOnce(response(cases.next_page)));
    render(<ContextReview/>);
    await userEvent.type(screen.getByLabelText('Review VariationID'), cases.paginated.variation_id);
    await userEvent.click(screen.getByRole('button', { name: 'Inspect source context' }));
    const next = await screen.findByRole('button', { name: 'Next context page' });
    await userEvent.click(next);
    expect((await screen.findByRole('alert')).textContent).toContain('Temporary page outage');
    expect(screen.queryByRole('table')).toBeNull();
    await userEvent.click(next);
    expect(await screen.findByText(`${cases.next_page.total_relationships} source relationships; showing 51–${50 + cases.next_page.relationships.length}.`)).toBeTruthy();
    expect(fetch).toHaveBeenCalledTimes(3);
    expect(fetch.mock.calls[1][0]).toBe(fetch.mock.calls[2][0]);
    expect(document.activeElement).toBe(next);
  });
  it('downloads nothing on export failure or a changed pin, then recovers with the same snapshot', async () => {
    await inspect(cases.empty);
    const payload = { ...cases.empty, runtime_activation: false, limit: 0,
      acceptance_states: { scientific_review: 'pending_reviewer' } };
    fetch.mockResolvedValueOnce({ ok: false, json: async () => ({ detail: 'Export temporarily unavailable' }) })
      .mockResolvedValueOnce(response({ ...payload, snapshot: { ...payload.snapshot, manifest_sha256: '0'.repeat(64) } }))
      .mockResolvedValueOnce(response(payload));
    const makeBlob = vi.fn(() => 'blob:review-export');
    vi.stubGlobal('URL', class extends URL {
      static createObjectURL = makeBlob;
      static revokeObjectURL = vi.fn();
    });
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
    const button = screen.getByRole('button', { name: 'Download complete review JSON' });
    await userEvent.click(button);
    expect((await screen.findByRole('alert')).textContent).toContain('Export temporarily unavailable');
    expect(click).not.toHaveBeenCalled();
    await userEvent.click(button);
    expect((await screen.findByRole('alert')).textContent).toContain('Review snapshot changed');
    expect(makeBlob).not.toHaveBeenCalled();
    await userEvent.click(button);
    expect(await screen.findByText('Review JSON prepared for download.')).toBeTruthy();
    expect(click).toHaveBeenCalledTimes(1);
    expect(click.mock.contexts[0].download).toBe(`research-review-${payload.variation_id}.json`);
  });
  it('keeps IncludedRecord interpretation pending and supports keyboard access', async () => {
    await inspect(cases.included);
    expect(screen.getByText('IncludedRecord/SimpleAllele', { selector: 'dd' })).toBeTruthy();
    expect(screen.getByRole('region', { name: 'Separate acceptance gates' }).textContent).toContain('pending reviewer');
    expect(screen.getByRole('region', { name: 'Separate acceptance gates' }).textContent).toContain('not approved');
    expect(screen.getByRole('status').textContent).toContain('Gate blocked. Independent approval pending.');
    expect(screen.getByText(/Included variants do not inherit classifications/)).toBeTruthy();
    expect(screen.getByRole('status').getAttribute('aria-atomic')).toBe('true');
    expect(screen.getByRole('status').getAttribute('aria-live')).toBe('polite');
    expect(screen.getByRole('status').textContent).toContain(`VariationID ${cases.included.variation_id}. Showing 1 through 3 of 3 source relationships.`);
    expect(screen.getByRole('region', { name: 'Source relationship table' }).tabIndex).toBe(0);
    expect((await axe.run(document.body, { rules: { 'color-contrast': { enabled: false } } })).violations).toEqual([]);
  });
  it('provides all relationship fields without a clipped table on compact screens', async () => {
    vi.stubGlobal('matchMedia', vi.fn(() => ({ matches: true, addEventListener: vi.fn(), removeEventListener: vi.fn() })));
    await inspect(cases.haplotype);
    expect(screen.queryByRole('table')).toBeNull();
    expect(screen.getByRole('list', { name: 'Source relationships · effects unassessed' })).toBeTruthy();
    for (const label of ['Source entity', 'Entity type', 'Relationship', 'Context', 'Identity review', 'Effects']) expect(screen.getByText(label, { selector: 'dt' })).toBeTruthy();
    expect(screen.getByText('ClassifiedRecord/Haplotype/SimpleAllele · Component 1')).toBeTruthy();
    expect(screen.getByText('unassessed')).toBeTruthy();
  });
  it('shows component identity instead of a parent effect', async () => {
    await inspect(cases.haplotype);
    expect(screen.getByText(/Component 1: VariationID/)).toBeTruthy();
    expect(screen.getByText('ClassifiedRecord/Haplotype/SimpleAllele · Component 1')).toBeTruthy();
    expect(screen.getByText('unassessed')).toBeTruthy();
  });
  it('does not equate an empty gene list with no biology', async () => {
    await inspect(cases.empty);
    expect(screen.getByText('Source gene list is empty. This does not establish absence of biological effects.')).toBeTruthy();
    expect(screen.queryByRole('table')).toBeNull();
  });
  it('retains both source loci without selecting one', async () => {
    await inspect(cases.multi_locus);
    expect(screen.getByText('Multiple source loci · no preferred locus selected')).toBeTruthy();
    for (const locus of cases.multi_locus.source_loci) expect(screen.getByText(`Chr ${locus.chromosome}: ${locus.start}–${locus.stop}`)).toBeTruthy();
  });
  it('paginates the real API list without duplicating relationships', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValueOnce(response(cases.paginated)).mockResolvedValueOnce(response(cases.next_page)));
    render(<ContextReview />);
    await userEvent.type(screen.getByLabelText('Review VariationID'), cases.paginated.variation_id);
    await userEvent.click(screen.getByRole('button', { name: 'Inspect source context' }));
    const next = await screen.findByRole('button', { name: 'Next context page' });
    expect(screen.getByRole('group', { name: 'Source context pagination' }).contains(next)).toBe(true);
    await userEvent.click(next);
    expect(await screen.findByText(`${cases.next_page.total_relationships} source relationships; showing 51–${50 + cases.next_page.relationships.length}.`)).toBeTruthy();
    expect(screen.getByRole('status').textContent).toContain(`Showing 51 through ${50 + cases.next_page.relationships.length} of ${cases.next_page.total_relationships}`);
  });
  it('retains the live region and focused pagination button while fetching the next page', async () => {
    let resolvePage;
    const pending = new Promise(resolve => { resolvePage = resolve; });
    vi.stubGlobal('fetch', vi.fn().mockResolvedValueOnce(response(cases.paginated)).mockReturnValueOnce(pending));
    render(<ContextReview />);
    const liveRegion = screen.getByRole('status');
    await userEvent.type(screen.getByLabelText('Review VariationID'), cases.paginated.variation_id);
    await userEvent.click(screen.getByRole('button', { name: 'Inspect source context' }));
    const next = await screen.findByRole('button', { name: 'Next context page' });
    await userEvent.click(next);
    expect(document.activeElement).toBe(next);
    expect(screen.getByRole('status')).toBe(liveRegion);
    expect(next.getAttribute('aria-disabled')).toBe('true');
    expect(screen.queryByRole('table')).toBeNull();
    await act(async () => resolvePage(response(cases.next_page)));
    expect(screen.getByRole('status')).toBe(liveRegion);
    expect(screen.getByRole('status').textContent).toContain('Showing 51 through');
    expect(document.activeElement).toBe(next);
    expect(next.getAttribute('aria-disabled')).toBe('false');
  });
  it('shows disabled evidence as unavailable without a substitute', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, json: async () => ({ detail: 'Review disabled.' }) }));
    render(<ContextReview />);
    await userEvent.type(screen.getByLabelText('Review VariationID'), '1');
    await userEvent.click(screen.getByRole('button', { name: 'Inspect source context' }));
    expect((await screen.findByRole('alert')).textContent).toContain('No source context was substituted');
    expect(screen.queryByRole('table')).toBeNull();
  });
  it('rejects promoted response states', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response({ ...cases.haplotype, scientific_approval: true })));
    render(<ContextReview />);
    await userEvent.type(screen.getByLabelText('Review VariationID'), cases.haplotype.variation_id);
    await userEvent.click(screen.getByRole('button', { name: 'Inspect source context' }));
    expect((await screen.findByRole('alert')).textContent).toContain('contract failed validation');
  });
  it('retries the same VariationID after a failed request', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValueOnce({ ok: false, json: async () => ({ detail: 'Temporary review outage.' }) })
      .mockResolvedValueOnce(response(cases.haplotype)));
    render(<ContextReview />);
    await userEvent.type(screen.getByLabelText('Review VariationID'), cases.haplotype.variation_id);
    const button = screen.getByRole('button', { name: 'Inspect source context' });
    await userEvent.click(button); await screen.findByRole('alert');
    await userEvent.click(button);
    expect(await screen.findByText('ClassifiedRecord/Haplotype', { selector: 'dd' })).toBeTruthy();
  });
  it('rejects effect approval even when top-level review flags remain blocked', async () => {
    const altered = structuredClone(cases.haplotype);
    altered.relationships[0].effect_status = 'approved';
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response(altered)));
    render(<ContextReview />);
    await userEvent.type(screen.getByLabelText('Review VariationID'), altered.variation_id);
    await userEvent.click(screen.getByRole('button', { name: 'Inspect source context' }));
    expect((await screen.findByRole('alert')).textContent).toContain('contract failed validation');
  });
  it('hides old evidence while another request is pending and ignores stale replies', async () => {
    let release;
    const pending = new Promise(resolve => { release = resolve; });
    vi.stubGlobal('fetch', vi.fn().mockResolvedValueOnce(response(cases.haplotype)).mockReturnValueOnce(pending).mockResolvedValueOnce(response(cases.empty)));
    render(<ContextReview />);
    const input = screen.getByLabelText('Review VariationID');
    const button = screen.getByRole('button', { name: 'Inspect source context' });
    await userEvent.type(input, cases.haplotype.variation_id); await userEvent.click(button);
    await screen.findByText('ClassifiedRecord/Haplotype');
    await userEvent.clear(input); await userEvent.type(input, cases.included.variation_id); await userEvent.click(button);
    expect(screen.queryByText('ClassifiedRecord/Haplotype')).toBeNull();
    await userEvent.clear(input); await userEvent.type(input, cases.empty.variation_id); await userEvent.click(button);
    await screen.findByText('Source gene list is empty. This does not establish absence of biological effects.');
    await act(async () => release(response(cases.included)));
    expect(screen.queryByText('IncludedRecord/SimpleAllele')).toBeNull();
  });
});
