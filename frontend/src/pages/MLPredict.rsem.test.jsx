// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import MLPredict from './MLPredict';
import { fetchPredictionModels, predictSurvivalLive } from '../apiClient';
vi.mock('../apiClient', () => ({ fetchPredictionModels: vi.fn(), predictSurvivalLive: vi.fn() }));
afterEach(() => { cleanup(); vi.resetAllMocks(); });
const model = (id, unit) => ({ model_id: id, available: true, label: id, expression_unit: unit, expression_genes: ['TP53', 'KRAS', 'EGFR'], mutation_genes: ['TP53'], model_sha256: 'a'.repeat(64), promotion_status: 'research_only_not_promoted' });
describe('RSEM measured input contract', () => {
  it('clears TPM on selection, requires every RSEM measurement and submits its version', async () => {
    fetchPredictionModels.mockResolvedValue({ models: [model('active', 'TPM'), model('local_multiomic', 'RSEM_normalized')] });
    predictSurvivalLive.mockResolvedValue({ success: true, data: { model_id: 'local_multiomic', model_sha256: 'a'.repeat(64), expression_unit: 'RSEM_normalized', risk_score: 0.3, predicted_status: 'LIVING' } });
    render(<MLPredict />);
    const user = userEvent.setup();
    await screen.findByLabelText('TP53 Gene Expression (TPM)');
    await user.selectOptions(screen.getByLabelText('Research model'), 'local_multiomic');
    expect(screen.getByLabelText('TP53 Gene Expression (RSEM normalized)').value).toBe('');
    await user.click(screen.getByRole('button', { name: 'Run Live ML Prediction' }));
    expect(screen.getByRole('alert').textContent).toContain('every panel gene');
    expect(predictSurvivalLive).not.toHaveBeenCalled();
    for (const gene of ['TP53', 'KRAS', 'EGFR']) await user.type(screen.getByLabelText(`${gene} Gene Expression (RSEM normalized)`), '123.5');
    await user.click(screen.getByRole('button', { name: 'Run Live ML Prediction' }));
    expect(await screen.findByText('30%')).toBeTruthy();
    const payload = predictSurvivalLive.mock.calls[0][0];
    expect(payload.gene_expression_rsem).toEqual({ TP53: 123.5, KRAS: 123.5, EGFR: 123.5 });
    expect(payload.gene_expression_tpm).toBeUndefined();
    expect(payload.model_sha256).toBe('a'.repeat(64));
    expect(screen.getByRole('link', { name: 'View evaluation for this model' }).getAttribute('href')).toBe('/evaluation?model=local_multiomic');
  });
  it('blocks inference when the model contract cannot be loaded', async () => {
    fetchPredictionModels.mockRejectedValue(new Error('Contract unavailable'));
    render(<MLPredict />);
    expect((await screen.findByRole('alert')).textContent).toContain('Contract unavailable');
    expect(screen.getByRole('button', { name: 'Run Live ML Prediction' }).disabled).toBe(true);
  });
});
