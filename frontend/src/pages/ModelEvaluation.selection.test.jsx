// @vitest-environment jsdom
import { afterEach, expect, it, vi } from 'vitest';
import { act, cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ModelEvaluation from './ModelEvaluation';
import { fetchModelEvaluation } from '../apiClient';

vi.mock('../apiClient', () => ({ fetchModelEvaluation: vi.fn() }));
afterEach(() => { cleanup(); vi.resetAllMocks(); window.history.replaceState({}, '', '/'); });

it('rejects an unknown model link without fetching the active model', async () => {
  window.history.replaceState({}, '', '/evaluation?model=unknown-model');
  render(<ModelEvaluation/>);
  expect((await screen.findByRole('alert')).textContent).toContain('Unknown model selection "unknown-model"');
  expect(fetchModelEvaluation).not.toHaveBeenCalled();
  expect(screen.getByRole('button', { name: 'Refresh artifact' }).disabled).toBe(true);
  expect(screen.getByRole('link', { name: 'Local multi-omic preview' }).getAttribute('href')).toBe('/evaluation?model=local_multiomic');
});

it('retains the requested model through loading, error and refresh', async () => {
  window.history.replaceState({}, '', '/evaluation?model=local_multiomic');
  let release;
  fetchModelEvaluation.mockReturnValueOnce(new Promise(resolve => { release = resolve; }))
    .mockRejectedValueOnce(new Error('Artifact temporarily unavailable'))
    .mockResolvedValueOnce({ available: false });
  render(<ModelEvaluation/>);
  const refresh=screen.getByRole('button', { name: 'Refresh artifact' });
  expect(refresh.disabled).toBe(true);
  expect(screen.getByText(/Requested model: Local multi-omic preview/)).toBeTruthy();
  await act(async () => release({ available: false }));
  await userEvent.click(refresh);
  expect((await screen.findByRole('alert')).textContent).toContain('Artifact temporarily unavailable');
  await userEvent.click(refresh);
  expect(await screen.findByText('Evidence artifact unavailable')).toBeTruthy();
  expect(screen.queryByRole('alert')).toBeNull();
  expect(fetchModelEvaluation.mock.calls.map(call => call[0])).toEqual(['local_multiomic','local_multiomic','local_multiomic']);
});
