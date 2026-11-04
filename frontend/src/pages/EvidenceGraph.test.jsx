// @vitest-environment jsdom
import { afterEach, expect, it, vi } from 'vitest';
import { cleanup, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import axe from 'axe-core';
import EvidenceGraph from './EvidenceGraph';
import graph from '../../../docs/project_management/evidence/graph_review_20261101/graph-6978.json';
import largeGraph from '../../../docs/project_management/evidence/graph_review_20261101/graph-3572.json';

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
async function load() {
  render(<MemoryRouter><main><EvidenceGraph /></main></MemoryRouter>);
  await userEvent.type(screen.getByLabelText('ClinVar VariationID'), '6978');
  await userEvent.click(screen.getByRole('button', { name: 'Load evidence graph' }));
}

it('locates real identity discrepancies and exposes exact source evidence by keyboard', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => graph }));
  await load();
  const comparison = await screen.findByRole('region', { name: 'Knowledge comparison and evidence gaps' });
  expect(comparison.textContent).toContain('identity review');
  const entity = graph.nodes.find(node => node.status === 'conflict');
  await userEvent.click(within(comparison).getByRole('button', { name: `Locate ${entity.label}` }));
  const inspector = screen.getByRole('region', { name: 'Selected evidence' });
  expect(inspector.textContent).toContain(entity.evidence.raw_attributes.GeneID);
  expect(inspector.textContent).toContain(entity.evidence.identity_reasons[0]);
  const node = screen.getByRole('button', { name: `${entity.label}; conflict; inspect evidence` });
  node.focus();
  await userEvent.keyboard('{Enter}');
  expect(node.getAttribute('aria-pressed')).toBe('true');
  expect(within(inspector).getByRole('link', { name: 'ClinVar source' }).href).toContain('/6978/');
  const results = await axe.run(document.body, { rules: { 'color-contrast': { enabled: false } } });
  expect(results.violations).toEqual([]);
});

it('fails without a substituted graph and permits a retry', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValueOnce({ ok: false }).mockResolvedValueOnce({ ok: true, json: async () => graph }));
  await load();
  expect((await screen.findByRole('alert')).textContent).toContain('No graph was substituted');
  expect(screen.queryByRole('region', { name: 'Evidence graph visualization' })).toBeNull();
  await userEvent.click(screen.getByRole('button', { name: 'Load evidence graph' }));
  expect(await screen.findByRole('region', { name: 'Evidence graph visualization' })).toBeTruthy();
});


it('keeps every node available when the drawing is bounded', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => largeGraph }));
  render(<MemoryRouter initialEntries={['/evidence-graph?variation_id=3572']}><main><EvidenceGraph /></main></MemoryRouter>);
  await screen.findByRole('region', { name: 'Evidence graph visualization' });
  const tail = largeGraph.nodes.at(-1);
  await userEvent.click(screen.getByText(`All matching nodes (${largeGraph.nodes.length})`, { exact: true }));
  await userEvent.click(screen.getByRole('button', { name: `${tail.label} · ${tail.status}`, exact: true }));
  expect(screen.getByRole('region', { name: 'Selected evidence' }).textContent).toContain(tail.id);
  expect(screen.getByRole('button', { name: `${tail.label}; ${tail.status}; inspect evidence`, exact: true })).toBeTruthy();
});
