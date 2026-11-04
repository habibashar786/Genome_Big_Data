import { useEffect, useState } from 'react';
import { BrainCircuit, AlertTriangle, Loader, CheckCircle2, Clock, Cpu } from 'lucide-react';
import { fetchPredictionModels, predictSurvivalLive } from '../apiClient';

const GENES = ['TP53', 'BRCA1', 'BRCA2', 'EGFR', 'KRAS', 'PIK3CA', 'PTEN', 'MYC', 'RB1', 'BRAF', 'ERBB2'];

const DISCLAIMER = 'This model produces statistical correlations only and does not constitute clinical advice. Results are exploratory outputs from a portfolio project trained on public data.';

function RiskGauge({ probability }) {
  const pct = Math.round(probability * 100);
  const color = '#38bdf8';
  const label = 'Exploratory model probability';

  return (
    <div style={{ textAlign: 'center', padding: '20px 0' }}>
      <div style={{ position: 'relative', width: 160, height: 80, margin: '0 auto' }}>
        <svg aria-hidden="true" viewBox="0 0 160 80" width="160" height="80">
          <path d="M 10 75 A 70 70 0 0 1 150 75" stroke="#1e293b" strokeWidth="14" fill="none" strokeLinecap="round" />
          <path
            d="M 10 75 A 70 70 0 0 1 150 75"
            stroke={color}
            strokeWidth="14"
            fill="none"
            strokeLinecap="round"
            strokeDasharray={`${probability * 220} 220`}
            style={{ transition: 'stroke-dasharray 0.8s ease, stroke 0.4s ease' }}
          />
        </svg>
        <div style={{ position: 'absolute', bottom: 0, left: '50%', transform: 'translateX(-50%)', textAlign: 'center' }}>
          <div style={{ fontSize: 28, fontWeight: 800, color, lineHeight: 1 }}>{pct}%</div>
        </div>
      </div>
      <div style={{ fontSize: 16, fontWeight: 700, color, marginTop: 8 }}>{label}</div>
      <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 4 }}>Probability of the DECEASED dataset label; research only, not a clinical risk estimate</div>
    </div>
  );
}

export default function MLPredict() {
  const [form, setForm] = useState({
    age: 62,
    mutCount: 5,
    mutations: ['TP53'],
    expression: { TP53: '10.2', KRAS: '18.5', EGFR: '9.1' },
  });
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('inputs'); // submitted inputs | shap | lime
  const [models, setModels] = useState([]);
  const [modelId, setModelId] = useState('active');
  const [contractError, setContractError] = useState('');
  const [contractLoading, setContractLoading] = useState(true);
  const [reload, setReload] = useState(0);
  const model = models.find(item => item.model_id === modelId);
  const isRsem = model?.expression_unit === 'RSEM_normalized';
  const unitLabel = isRsem ? 'RSEM normalized' : model?.expression_unit || 'No expression';

  useEffect(() => {
    let current = true;
    fetchPredictionModels().then(data => {
      if (current) setModels(data.models || []);
    }).catch(error => { if (current) setContractError(error.message); })
      .finally(() => { if (current) setContractLoading(false); });
    return () => { current = false; };
  }, [reload]);

  function selectModel(identity) {
    setModelId(identity);
    setForm(f => ({ ...f, expression: {} }));
    setResult(null);
    setActiveTab('inputs');
  }

  function toggle(gene) {
    setForm(f => ({
      ...f,
      mutations: f.mutations.includes(gene)
        ? f.mutations.filter(g => g !== gene)
        : [...f.mutations, gene],
    }));
  }

  async function runPrediction() {
    if (!model?.available || contractLoading || contractError) return;
    const entries = Object.entries(form.expression).filter(([, value]) => value !== '');
    if (isRsem && model.expression_genes.some(gene => !entries.some(([name]) => name === gene))) {
      setResult({ error: 'Enter measured RSEM values for every panel gene. Blank values are not zero.' });
      return;
    }
    if (form.age === '' || !Number.isFinite(Number(form.age)) || Number(form.age) < 0 || Number(form.age) > 120 || form.mutCount === '' || !Number.isInteger(Number(form.mutCount)) || Number(form.mutCount) < 0 || entries.some(([, value]) => !Number.isFinite(Number(value)) || Number(value) < 0)) {
      setResult({ error: 'Enter valid age, nonnegative integer mutation count and finite nonnegative expression values.' });
      return;
    }
    setLoading(true);
    setResult(null);

    const payload = {
      model_id: modelId,
      model_sha256: model.model_sha256,
      age_at_diagnosis: Number(form.age),
      mutation_count: Number(form.mutCount),
      somatic_mutations: form.mutations,
      [isRsem ? 'gene_expression_rsem' : 'gene_expression_tpm']: Object.fromEntries(entries.map(([gene, value]) => [gene, Number(value)])),
    };

    const res = await predictSurvivalLive(payload);

    let riskScore;
    let status;
    let attributions = [];
    let localExplanations = [];
    const latency = res.latency;
    let source = res.source;

    if (res.success && res.data) {
      if (res.data.model_id !== modelId || res.data.model_sha256 !== model.model_sha256 || res.data.expression_unit !== model.expression_unit) {
        setResult({ error: 'The returned model identity or unit changed. Reload the model contract.' });
        setLoading(false);
        return;
      }
      riskScore = res.data.risk_score;
      if (typeof riskScore !== 'number' || !Number.isFinite(riskScore) || riskScore < 0 || riskScore > 1) {
        setResult({ error: 'The model returned no valid outcome probability.' });
        setLoading(false);
        return;
      }
      status = res.data.predicted_status ?? 'Not recorded';
      if (Array.isArray(res.data.top_feature_attributions)) {
        attributions = res.data.top_feature_attributions.map(a => ({
          feature: a.feature,
          value: Number(a.shap_val ?? a.value ?? 0),
        }));
      }
      if (Array.isArray(res.data.local_explanations)) localExplanations = res.data.local_explanations;
    } else {
      setResult({ error: res.error || 'The live model service is unavailable.', latency, source });
      setLoading(false);
      return;
    }

    attributions.sort((a, b) => Math.abs(b.value) - Math.abs(a.value));

    setResult({
      riskScore,
      status,
      attributions,
      localExplanations,
      submittedInputs: payload,
      latency,
      source,
      modelLabel: res.data.model_label || model.label,
      modelHash: res.data.model_sha256 || model.model_sha256,
      expressionUnit: res.data.expression_unit || model.expression_unit,
      promotionStatus: res.data.promotion_status || model.promotion_status,
      zeroDefaultGenes: res.data.input_contract?.legacy_zero_default_genes || [],
    });
    setLoading(false);
  }

  const selectedExplanation = result?.localExplanations?.find(item => item.method.toLowerCase() === activeTab);

  return (
    <div className="page-enter">
      <div className="page-header">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 12 }}>
          <div>
            <h1>ML Survival Prediction & AI Explainability</h1>
            <p>Scikit-learn RandomForest inference · inspect the persisted out-of-fold metrics in ML Evaluation · local feature-attribution view</p>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, background: 'rgba(56, 189, 248, 0.1)', padding: '6px 14px', borderRadius: 20, border: '1px solid rgba(56, 189, 248, 0.25)' }}>
            <span aria-hidden="true" style={{ width: 8, height: 8, borderRadius: '50%', background: result && !result.error ? '#34d399' : '#94a3b8' }} />
            <span style={{ fontSize: 12, fontWeight: 600, color: '#38bdf8' }}>{loading ? 'Model request pending' : result?.error ? 'Model request unavailable' : result ? 'Model response received' : 'Model service not queried'}</span>
          </div>
        </div>
      </div>

      <div className="page-body">
        <div className="alert alert-warn">
          <AlertTriangle size={16} style={{ flexShrink: 0 }} />
          {DISCLAIMER}
        </div>

        <div className="content-grid cols-1-2">
          {/* Input form */}
          <div className="card">
            <div className="section-header">
              <div className="section-title">🔬 Research Input Vector</div>
            </div>

            <div className="input-group">
              <label className="input-label" htmlFor="predict-model">Research model</label>
              <select id="predict-model" className="input-field" value={modelId} disabled={loading || contractLoading || !!contractError}
                onChange={e => selectModel(e.target.value)}>
                {models.length ? models.map(item => <option key={item.model_id} value={item.model_id} disabled={!item.available}>{item.label}{!item.available ? ' — unavailable' : ''}</option>) : <option value="active">Model contract pending</option>}
              </select>
              {contractLoading && <p role="status">Loading model input contract…</p>}
              {contractError && <div role="alert">{contractError} <button type="button" className="btn btn-secondary" onClick={() => { setContractLoading(true); setContractError(''); setReload(n => n + 1); }}>Reload model inputs</button></div>}
              {!contractLoading && !contractError && !model?.available && <p role="alert">{model?.reason || 'Selected model is unavailable.'}</p>}
              {model?.available && <p className="v2-source">{model.label} · {model.promotion_status.replaceAll('_', ' ')} · {unitLabel}. Model version {model.model_sha256.slice(0, 12)}.</p>}
            </div>

            <div className="input-group">
              <label className="input-label" htmlFor="predict-age">Age at Diagnosis (years)</label>
              <input type="number" className="input-field" min={18} max={100} id="predict-age" value={form.age}
                onChange={e => setForm(f => ({ ...f, age: e.target.value }))} />
            </div>

            <div className="input-group">
              <label className="input-label" htmlFor="predict-mutCount">Mutation count in the model panel</label>
              <input type="number" className="input-field" min={0} max={500} id="predict-mutCount" value={form.mutCount}
                onChange={e => setForm(f => ({ ...f, mutCount: e.target.value }))} />
            </div>

            <div className="input-group">
              <label className="input-label">Driver Gene Somatic Alterations</label>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 4 }}>
                {(model?.mutation_genes || GENES).map(g => (
                  <button
                    key={g}
                    type="button"
                    aria-pressed={form.mutations.includes(g)}
                    className={`btn ${form.mutations.includes(g) ? 'btn-primary' : 'btn-secondary'}`}
                    style={{ padding: '4px 10px', fontSize: 11, fontFamily: 'JetBrains Mono, monospace' }}
                    onClick={() => toggle(g)}
                  >
                    {form.mutations.includes(g) ? `✓ ${g}` : g}
                  </button>
                ))}
              </div>
            </div>

            {model?.expression_genes?.length > 0 && <fieldset style={{ border: 0, padding: 0, minWidth: 0 }}>
              <legend className="input-label">Patient expression ({unitLabel})</legend>
              <p className="v2-source">{isRsem ? 'All panel genes require measured batch-normalized RSEM values. TPM and z-scores are not interchangeable with RSEM.' : 'Legacy TPM model: omitted genes use the existing zero defaults, listed with the result. These defaults are not measured values.'}</p>
              {model.expression_genes.map(gene => <div className="input-group" key={gene}>
                <label className="input-label" htmlFor={`predict-expr-${gene}`}>{gene} Gene Expression ({unitLabel})</label>
                <input type="number" className="input-field" step="any" min={0} required={isRsem} id={`predict-expr-${gene}`} value={form.expression[gene] ?? ''}
                  onChange={e => setForm(f => ({ ...f, expression: { ...f.expression, [gene]: e.target.value } }))} />
              </div>)}
            </fieldset>}

            <button className="btn btn-primary" style={{ width: '100%', padding: '12px', justifyContent: 'center', marginTop: 8 }}
              onClick={runPrediction} disabled={loading || contractLoading || !!contractError || !model?.available}>
              {loading ? (
                <><Loader size={15} style={{ animation: 'spin 1s linear infinite' }} /> Running Live Pipeline Inference…</>
              ) : (
                <><BrainCircuit size={15} /> Run Live ML Prediction</>
              )}
            </button>

            <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
          </div>

          {/* Results Panel */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            {!result && !loading && (
              <div className="card" style={{ textAlign: 'center', padding: '52px 24px' }}>
                <div style={{ fontSize: 50, marginBottom: 14 }}>🤖</div>
                <h3 style={{ margin: '0 0 8px 0', fontSize: 18, color: 'var(--text-primary)' }}>AI Survival Outcome Predictor</h3>
                <div style={{ color: 'var(--text-secondary)', fontSize: 13, maxWidth: 440, margin: '0 auto', lineHeight: 1.6 }}>
                  Adjust the research inputs on the left, then click <strong style={{ color: 'var(--accent-primary)' }}>Run Live ML Prediction</strong> to execute real-time model inference and view model feature attributions.
                </div>
              </div>
            )}

            {loading && (
              <div className="card" role="status" style={{ textAlign: 'center', padding: '48px 24px' }}>
                <div style={{ fontSize: 44, marginBottom: 14 }}>⚙️</div>
                <div style={{ color: 'var(--text-primary)', fontSize: 15, fontWeight: 600 }}>Requesting research model output</div>
                <div style={{ color: 'var(--text-secondary)', fontSize: 13, marginTop: 4 }}>Standardizing feature matrix → Random Forest probability estimation → feature-attribution extraction</div>
                <div className="skeleton" style={{ height: 8, width: '60%', margin: '20px auto 0' }} />
              </div>
            )}

            {result?.error && <div className="alert alert-warn" role="alert"><AlertTriangle size={16} /> {result.error} No client-side fallback score or attribution was generated.</div>}
            {result && !result.error && (
              <>
                {/* Status Bar */}
                <div className="card" style={{ padding: '14px 20px', background: 'rgba(15, 23, 42, 0.8)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <CheckCircle2 size={16} color="#34d399" />
                      <span role="status" style={{ fontSize: 13, fontWeight: 600 }}>Research inference completed. Model output and explanations are available below.</span>
                      <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>(FastAPI evidence service)</span>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 14, fontSize: 12, color: 'var(--text-muted)' }}>
                      <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}><Clock size={13} /> {result.latency}ms latency</span>
                      <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}><Cpu size={13} /> Scikit-learn Pipeline</span>
                    </div>
                  </div>
                </div>

                {/* Primary Prediction Gauge Card */}
                <div className="card">
                  <div className="section-header">
                    <div className="section-title">📊 Exploratory Outcome Classification</div>
                    <span className={`badge ${result.status === 'DECEASED' ? 'badge-pathogenic' : 'badge-benign'}`}>
                      Endpoint: {result.status}
                    </span>
                  </div>
                  <RiskGauge probability={result.riskScore} />
                  <p className="v2-source" style={{ overflowWrap: 'anywhere' }}>{result.modelLabel} · {result.promotionStatus.replaceAll('_', ' ')} · expression unit: {result.expressionUnit || 'not used'} · model SHA-256: {result.modelHash}</p>
                  <a style={{ color: 'var(--accent-primary)' }} href={`/evaluation?model=${result.submittedInputs.model_id}`}>View evaluation for this model</a>
                  {result.zeroDefaultGenes.length > 0 && <div className="alert alert-warn">Legacy zero defaults used for unsubmitted TPM genes: {result.zeroDefaultGenes.join(', ')}. These are not measured expression values.</div>}
                </div>

                {/* Interactive Analysis Tabs */}
                <div className="card">
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: 12, marginBottom: 16 }}>
                    <button
                      type="button"
                      aria-pressed={activeTab === 'inputs'}
                      className={`btn ${activeTab === 'inputs' ? 'btn-primary' : 'btn-secondary'}`}
                      style={{ padding: '6px 14px', fontSize: 12 }}
                      onClick={() => setActiveTab('inputs')}
                    >
                      Submitted inputs
                    </button>
                    <button
                      type="button"
                      aria-pressed={activeTab === 'shap'}
                      className={`btn ${activeTab === 'shap' ? 'btn-primary' : 'btn-secondary'}`}
                      style={{ padding: '6px 14px', fontSize: 12 }}
                      onClick={() => setActiveTab('shap')}
                    >
                      🧮 SHAP tree values
                    </button>
                    <button
                      type="button"
                      aria-pressed={activeTab === 'lime'}
                      className={`btn ${activeTab === 'lime' ? 'btn-primary' : 'btn-secondary'}`}
                      style={{ padding: '6px 14px', fontSize: 12 }}
                      onClick={() => setActiveTab('lime')}
                    >
                      LIME local surrogate
                    </button>
                  </div>

                  {activeTab === 'inputs' && (
                    <section aria-label="Submitted research inputs">
                      <p className="v2-source">Values submitted for this result; not cohort percentiles or model attributions. Editing the form requires a new prediction.</p>
                      <dl>
                        <dt>Age at diagnosis</dt><dd>{result.submittedInputs.age_at_diagnosis} years</dd>
                        <dt>Mutation count</dt><dd>{result.submittedInputs.mutation_count}</dd>
                        <dt>Somatic mutations</dt><dd>{result.submittedInputs.somatic_mutations.join(', ') || 'None submitted'}</dd>
                        {Object.entries(result.submittedInputs.gene_expression_rsem || result.submittedInputs.gene_expression_tpm || {}).map(([gene, value]) => <div key={gene}><dt>{gene} expression</dt><dd>{value} {result.expressionUnit === 'RSEM_normalized' ? 'RSEM normalized' : 'TPM'}</dd></div>)}
                      </dl>
                    </section>
                  )}

                  {activeTab === 'shap' && (
                    <div>
                      <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 14 }}>
                        {selectedExplanation?.implementation || 'SHAP artifact unavailable'} · status: {selectedExplanation?.status || 'unavailable'}. Local model behavior only; not causal or clinical explanation.
                      </div>
                      {selectedExplanation?.status !== 'available' && <div className="alert alert-warn"><AlertTriangle size={15} /> {selectedExplanation?.limitations || 'No SHAP explanation was returned for this request.'}</div>}
                      {selectedExplanation?.status === 'available' && selectedExplanation.contributions.map((a, i) => (
                        <div key={i} style={{ marginBottom: 12 }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                            <span style={{ fontSize: 12, color: 'var(--text-secondary)', fontFamily: 'JetBrains Mono, monospace' }}>{a.feature}</span>
                            <span style={{ fontSize: 12, fontWeight: 600, fontFamily: 'JetBrains Mono, monospace', color: a.value > 0 ? 'var(--accent-rose)' : 'var(--accent-green)' }}>
                              {a.value > 0 ? '+' : ''}{a.value.toFixed(4)}
                            </span>
                          </div>
                          <div className="progress-bar-wrap">
                            <div className="progress-bar-fill" style={{ width: `${Math.min(100, Math.abs(a.value) * 500)}%`, background: a.value > 0 ? 'linear-gradient(90deg, #fb7185, #f97316)' : 'linear-gradient(90deg, #38bdf8, #34d399)' }} />
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                  {activeTab === 'lime' && (
                    <div>
                      <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 14 }}>
                        {selectedExplanation?.implementation || 'LIME artifact unavailable'} · deterministic seed: {selectedExplanation?.random_seed ?? 'n/a'} · status: {selectedExplanation?.status || 'unavailable'}.
                      </div>
                      {selectedExplanation?.status !== 'available' && <div className="alert alert-warn"><AlertTriangle size={15} /> {selectedExplanation?.limitations || 'No LIME explanation was returned for this request.'}</div>}
                      {selectedExplanation?.status === 'available' && selectedExplanation.contributions.map((a, i) => (
                        <div key={i} style={{ marginBottom: 12 }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                            <span style={{ fontSize: 12, color: 'var(--text-secondary)', fontFamily: 'JetBrains Mono, monospace' }}>{a.feature}</span>
                            <span style={{ fontSize: 12, fontWeight: 600, fontFamily: 'JetBrains Mono, monospace', color: a.value > 0 ? 'var(--accent-rose)' : 'var(--accent-green)' }}>{a.value > 0 ? '+' : ''}{a.value.toFixed(4)}</span>
                          </div>
                          <div className="progress-bar-wrap"><div className="progress-bar-fill" style={{ width: `${Math.min(100, Math.abs(a.value) * 500)}%`, background: a.value > 0 ? 'linear-gradient(90deg, #fb7185, #f97316)' : 'linear-gradient(90deg, #38bdf8, #34d399)' }} /></div>
                        </div>
                      ))}
                      <p style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 14 }}>{selectedExplanation?.limitations}</p>
                    </div>
                  )}

                </div>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
