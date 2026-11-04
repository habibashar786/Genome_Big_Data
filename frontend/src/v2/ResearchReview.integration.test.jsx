// @vitest-environment jsdom
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { cleanup, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ContextReview from './ContextReview';
import cases from '../../../docs/project_management/evidence/research_review_integration_20261101_final/api_cases.json';

const ok = data => ({ ok: true, json: async () => data });
let saved;
let clicked;
beforeEach(() => {
  saved = [];
  vi.stubGlobal('URL', class extends URL {
    static createObjectURL(blob) { saved.push(blob); return 'blob:review-download'; }
    static revokeObjectURL() {}
  });
  clicked = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
});
afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });

async function inspect(sample, exportReply = () => ok(sample.export)) {
  vi.stubGlobal('fetch', vi.fn(async url => {
    if (url.endsWith('/export')) return exportReply();
    const offset = Number(new URL(url, 'http://localhost').searchParams.get('offset'));
    return ok({ ...sample.page, offset, relationships: sample.export.relationships.slice(offset, offset + 50) });
  }));
  render(<ContextReview />);
  await userEvent.type(screen.getByLabelText('Review VariationID'), sample.page.variation_id);
  await userEvent.click(screen.getByRole('button', { name: 'Inspect source context' }));
  await screen.findByRole('region', { name: 'Source context result' });
}

function readBlob(blob) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(JSON.parse(reader.result));
    reader.onerror = reject;
    reader.readAsText(blob);
  });
}

it.each(Object.keys(cases))('renders and exports actual staged API payload: %s', async name => {
  const sample = cases[name];
  await inspect(sample);
  expect(screen.getByRole('region', { name: 'Separate acceptance gates' }).textContent).toContain('pending reviewer');
  for (const [status, count] of Object.entries(sample.page.identity_counts)) {
    expect(screen.getByText(new RegExp(`${status}: ${count}`))).toBeTruthy();
  }
  await userEvent.click(screen.getByRole('button', { name: 'Download complete review JSON' }));
  await waitFor(() => expect(clicked).toHaveBeenCalledTimes(1));
  const downloaded = await readBlob(saved[0]);
  expect(downloaded).toEqual(sample.export);
  expect(downloaded.runtime_activation).toBe(false);
  expect(downloaded.scientific_approval).toBe(false);
  expect(downloaded.snapshot.candidate_contract_sha256).toMatch(/^[a-f0-9]{64}$/);
  expect(downloaded.relationships).toHaveLength(downloaded.total_relationships);
});

it('exports all 137 relationships after moving to a later page', async () => {
  await inspect(cases.paginated);
  await userEvent.click(screen.getByRole('button', { name: 'Next context page' }));
  await screen.findByText('137 source relationships; showing 51–100.');
  await userEvent.click(screen.getByRole('button', { name: 'Download complete review JSON' }));
  await waitFor(() => expect(clicked).toHaveBeenCalledTimes(1));
  const downloaded = await readBlob(saved[0]);
  expect(downloaded.relationships.map(row => row.source_ordinal)).toEqual(Array.from({ length: 137 }, (_, i) => i + 1));
});

it('fails closed on disabled export and recovers after configuration restoration', async () => {
  let disabled = true;
  await inspect(cases.conflict, () => disabled
    ? { ok: false, json: async () => ({ detail: 'Source context review is disabled pending explicit snapshot configuration.' }) }
    : ok(cases.conflict.export));
  await userEvent.click(screen.getByRole('button', { name: 'Download complete review JSON' }));
  expect((await screen.findByRole('alert')).textContent).toContain('No export was downloaded');
  expect(saved).toHaveLength(0);
  disabled = false;
  await userEvent.click(screen.getByRole('button', { name: 'Download complete review JSON' }));
  await waitFor(() => expect(clicked).toHaveBeenCalledTimes(1));
  expect(await readBlob(saved[0])).toEqual(cases.conflict.export);
});

it.each(['truncated', 'promoted', 'different_snapshot'])('rejects unsafe export: %s', async failure => {
  const data = structuredClone(cases.paginated.export);
  if (failure === 'truncated') data.relationships = data.relationships.slice(0, 50);
  if (failure === 'promoted') data.runtime_activation = true;
  if (failure === 'different_snapshot') data.snapshot.manifest_sha256 = '0'.repeat(64);
  await inspect(cases.paginated, () => ok(data));
  await userEvent.click(screen.getByRole('button', { name: 'Download complete review JSON' }));
  expect((await screen.findByRole('alert')).textContent).toContain('No export was downloaded');
  expect(clicked).not.toHaveBeenCalled();
  expect(saved).toHaveLength(0);
});
