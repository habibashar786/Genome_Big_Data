// @vitest-environment jsdom
import { afterEach, expect, it, vi } from 'vitest';
import { cleanup, render, screen, within, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import EvidenceGraph from './EvidenceGraph';
import graph from '../../../docs/project_management/evidence/biological_integration_20261102_final/graph-1108.json';

afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });

it('renders actual captured population/pathway evidence and exports the entire API graph', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => graph }));
  let blob;
  vi.stubGlobal('URL', class extends URL {
    static createObjectURL(value) { blob = value; return 'blob:graph'; }
    static revokeObjectURL() {}
  });
  const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
  render(<MemoryRouter initialEntries={['/evidence-graph?variation_id=1108']}><main><EvidenceGraph /></main></MemoryRouter>);
  await screen.findByRole('region', { name: 'Biological knowledge and population evidence' });
  await userEvent.click(screen.getByText(`${graph.biological_evidence.frequencies.length} population allele-frequency observations`, { exact: true }));
  const table = screen.getByRole('region', { name: 'Population frequency evidence' });
  expect(within(table).getAllByRole('row')).toHaveLength(graph.biological_evidence.frequencies.length + 1);
  expect(table.textContent).toContain('Not supplied by provider');
  await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Show evidence' }), 'pathway');
  const node = screen.getByRole('button', { name: 'Glycogen breakdown (glycogenolysis); source_reported; inspect evidence' });
  node.focus();
  await userEvent.keyboard(' ');
  const inspector = screen.getByRole('region', { name: 'Selected evidence' });
  expect(inspector.textContent).toContain('R-HSA-70221.8');
  expect(within(inspector).getByRole('link', { name: 'Reactome source' }).href).toContain('/R-HSA-70221');
  await userEvent.click(screen.getByRole('button', { name: 'Download graph JSON' }));
  await waitFor(() => expect(click).toHaveBeenCalledTimes(1));
  const saved = await new Promise((resolve, reject) => {
    const reader = new FileReader(); reader.onload = () => resolve(JSON.parse(reader.result)); reader.onerror = reject; reader.readAsText(blob);
  });
  expect(saved).toEqual(graph);
  expect(saved.nodes.length).toBeGreaterThan(17);
  expect(saved.scientific_approval).toBe(false);
  expect(saved.runtime_activation).toBe(false);
});
