// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, waitFor } from '@testing-library/react';
import axe from 'axe-core';
import MLPredict from './MLPredict';
import ModelEvaluation from './ModelEvaluation';
import KnowledgeEvidence from './KnowledgeEvidence';
import Pipeline from './Pipeline';
import About from './About';

vi.mock('../apiClient', () => ({
  fetchPredictionModels: vi.fn(async () => ({ models: [] })),
  predictSurvivalLive: vi.fn(), askPlatformKnowledge: vi.fn(),
  fetchModelEvaluation: vi.fn(async () => ({ available: false })),
  fetchEvidenceManifest: vi.fn(async () => { throw new Error('Evidence unavailable'); }),
  fetchDataQualityReport: vi.fn(async () => { throw new Error('Evidence unavailable'); }),
  fetchGeneResolutionReview: vi.fn(async () => { throw new Error('Evidence unavailable'); }),
  fetchPlatformStatus: vi.fn(async () => ({ status: 'degraded', services: [] })),
}));
vi.mock('recharts', () => ({
  RadarChart: () => null, Radar: () => null, PolarGrid: () => null, PolarAngleAxis: () => null,
  ResponsiveContainer: () => null, Tooltip: () => null, Bar: () => null, BarChart: () => null,
  CartesianGrid: () => null, Cell: () => null, Line: () => null, LineChart: () => null, XAxis: () => null, YAxis: () => null,
}));
afterEach(cleanup);
describe('supporting route accessibility', () => {
  it.each([
    ['prediction form', MLPredict], ['evaluation unavailable', ModelEvaluation],
    ['knowledge unavailable', KnowledgeEvidence], ['pipeline', Pipeline], ['about', About],
  ])('has labelled controls and structural accessibility in %s', async (_name, Page) => {
    const view = render(<Page />);
    await waitFor(() => expect(view.getByRole('heading', { level: 1 })).toBeTruthy());
    const results = await axe.run(document.body, {
      runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'] },
      rules: { 'color-contrast': { enabled: false } },
    });
    expect(results.violations).toEqual([]);
  });
});
