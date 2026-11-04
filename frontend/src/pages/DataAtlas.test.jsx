// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import userEvent from '@testing-library/user-event';
import axe from 'axe-core';
import { fetchDatasetInventory } from '../apiClient';
import DataAtlas from './DataAtlas';

vi.mock('../apiClient', () => ({ fetchDatasetInventory: vi.fn() }));
afterEach(() => { cleanup(); vi.resetAllMocks(); });
const mount = () => render(<MemoryRouter><DataAtlas /></MemoryRouter>);
describe('live inventory states', () => {
  it('shows loading while awaiting the API', () => {
    fetchDatasetInventory.mockReturnValue(new Promise(() => {}));
    mount();
    expect(screen.getByRole('status').textContent).toContain('Loading');
  });
  it('shows an empty registry explicitly', async () => {
    fetchDatasetInventory.mockResolvedValue({ datasets: [] });
    mount();
    expect(await screen.findByText('No datasets registered')).toBeTruthy();
  });
  it('reports an outage without source cards', async () => {
    fetchDatasetInventory.mockRejectedValue(new Error('Service offline'));
    mount();
    expect(await screen.findByText('Dataset inventory unavailable')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Retry inventory' })).toBeTruthy();
    expect(screen.queryByRole('article')).toBeNull();
  });
  it('keeps partial evidence visible without inventing freshness or row counts', async () => {
    fetchDatasetInventory.mockResolvedValue({ datasets: [{ source_id: 'clinvar', display_name: 'ClinVar', collections: [{ name: 'clinvar', silver_available: false, lineage_status: 'missing', rows_in: 0, rows_out: null }] }] });
    mount();
    expect(await screen.findByText('Inventory degraded')).toBeTruthy();
    expect(screen.getByText('ClinVar')).toBeTruthy();
    expect(screen.getByText('Freshness unknown')).toBeTruthy();
    expect(screen.getByText('Recorded row flow: 0 → Unknown')).toBeTruthy();
  });

  it('supports keyboard retry and replaces the outage with current inventory', async () => {
    fetchDatasetInventory.mockRejectedValueOnce(new Error('Service offline'))
      .mockResolvedValueOnce({ datasets: [] });
    mount();
    const retry = await screen.findByRole('button', { name: 'Retry inventory' });
    const user = userEvent.setup();
    await user.tab();
    expect(document.activeElement).toBe(retry);
    await user.keyboard('{Enter}');
    expect(await screen.findByText('No datasets registered')).toBeTruthy();
    expect(screen.queryByText('Dataset inventory unavailable')).toBeNull();
  });

  it('has no automatically detectable WCAG A/AA violations in the populated view', async () => {
    fetchDatasetInventory.mockResolvedValue({ datasets: [{ source_id: 'clinvar', display_name: 'ClinVar', collections: [{ name: 'clinvar', silver_available: true, lineage_status: 'recorded', rows_in: 12, rows_out: 10 }] }] });
    mount();
    await screen.findByText('ClinVar');
    const results = await axe.run(document.body, {
      runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'] },
      rules: { 'color-contrast': { enabled: false } },
    });
    expect(results.violations).toEqual([]);
  });
});
