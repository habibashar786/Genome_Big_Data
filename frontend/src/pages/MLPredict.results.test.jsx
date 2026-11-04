// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import axe from 'axe-core';
import MLPredict from './MLPredict';
import { predictSurvivalLive, fetchPredictionModels } from '../apiClient';

vi.mock('../apiClient', () => ({ predictSurvivalLive: vi.fn(), fetchPredictionModels: vi.fn() }));
afterEach(() => { cleanup(); vi.resetAllMocks(); });
beforeEach(() => fetchPredictionModels.mockResolvedValue({ models: [{ model_id: 'active', available: true, label: 'Test model', model_sha256: 'a'.repeat(64), expression_unit: 'TPM', expression_genes: ['TP53', 'KRAS', 'EGFR'], mutation_genes: ['TP53'], promotion_status: 'research_only_not_promoted' }] }));
const response = () => ({ success: true, latency: 12, source: 'test_fixture', data: {
  model_id: 'active', model_sha256: 'a'.repeat(64), expression_unit: 'TPM', risk_score: 0.42, predicted_status: 'LIVING',
  local_explanations: [
    { method: 'SHAP', status: 'available', implementation: 'TreeExplainer', contributions: [{ feature: 'age', value: 0.1234 }] },
    { method: 'LIME', status: 'unavailable', limitations: 'Background not available' },
  ],
} });

describe('prediction result accessibility and evidence integrity', () => {
  it('announces a result, exposes submitted inputs and supports keyboard explanation views', async () => {
    predictSurvivalLive.mockResolvedValue(response());
    render(<MLPredict />);
    const user = userEvent.setup();
    expect(screen.getByRole('button', { name: '✓ TP53' }).getAttribute('aria-pressed')).toBe('true');
    await screen.findByLabelText('TP53 Gene Expression (TPM)');
    await user.click(screen.getByRole('button', { name: 'Run Live ML Prediction' }));
    expect(await screen.findByRole('status')).toBeTruthy();
    expect(screen.getByText('42%')).toBeTruthy();
    expect(screen.getByRole('region', { name: 'Submitted research inputs' }).textContent).toContain('10.2 TPM');
    expect(screen.queryByText('Risk Radar')).toBeNull();
    expect(screen.queryByText('Moderate Risk')).toBeNull();
    await user.clear(screen.getByLabelText('Age at Diagnosis (years)'));
    await user.type(screen.getByLabelText('Age at Diagnosis (years)'), '70');
    expect(screen.getByText('62 years')).toBeTruthy();
    const shap = screen.getByRole('button', { name: /SHAP tree values/ });
    shap.focus();
    await user.keyboard('{Enter}');
    expect(shap.getAttribute('aria-pressed')).toBe('true');
    expect(screen.getByText('+0.1234')).toBeTruthy();
    const results = await axe.run(document.body, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'] }, rules: { 'color-contrast': { enabled: false } } });
    expect(results.violations).toEqual([]);
    await user.click(screen.getByRole('button', { name: 'LIME local surrogate' }));
    expect(screen.getAllByText('Background not available').length).toBeGreaterThan(0);
  });

  it('rejects an invalid model probability without displaying a substitute result', async () => {
    const invalid = response();
    invalid.data.risk_score = null;
    predictSurvivalLive.mockResolvedValue(invalid);
    render(<MLPredict />);
    await screen.findByLabelText('TP53 Gene Expression (TPM)');
    await userEvent.click(screen.getByRole('button', { name: 'Run Live ML Prediction' }));
    expect((await screen.findByRole('alert')).textContent).toContain('no valid outcome probability');
    expect(screen.queryByText('Exploratory model probability')).toBeNull();
  });
});
