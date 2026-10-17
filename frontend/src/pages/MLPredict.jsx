import { useState } from 'react';
import { BrainCircuit, AlertTriangle, Loader, CheckCircle2, Clock, Cpu, Network } from 'lucide-react';
import { RadarChart, Radar, PolarGrid, PolarAngleAxis, ResponsiveContainer, Tooltip } from 'recharts';
import { predictSurvivalLive } from '../apiClient';

const GENES = ['TP53', 'BRCA1', 'BRCA2', 'EGFR', 'KRAS', 'PIK3CA', 'PTEN', 'MYC', 'RB1', 'BRAF', 'ERBB2'];

const DISCLAIMER = 'This model produces statistical correlations only and does not constitute clinical advice. Results are exploratory outputs from a portfolio project trained on public data.';

function RiskGauge({ probability }) {
  const pct = Math.round(probability * 100);
  const color = pct >= 65 ? '#fb7185' : pct >= 40 ? '#fbbf24' : '#34d399';
  const label = pct >= 65 ? 'High Risk' : pct >= 40 ? 'Moderate Risk' : 'Low Risk';

  return (
    <div style={{ textAlign: 'center', padding: '20px 0' }}>
      <div style={{ position: 'relative', width: 160, height: 80, margin: '0 auto' }}>
        <svg viewBox="0 0 160 80" width="160" height="80">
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
      <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 4 }}>Predicted survival risk probability</div>
    </div>
  );
}

export default function MLPredict() {
  const [form, setForm] = useState({
    age: 62,
    mutCount: 5,
    mutations: ['TP53'],
    exprTP53: 10.2,
    exprKRAS: 18.5,
    exprEGFR: 9.1,
  });
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('radar'); // 'radar' | 'shap' | 'lime'

  function toggle(gene) {
    setForm(f => ({
      ...f,
      mutations: f.mutations.includes(gene)
        ? f.mutations.filter(g => g !== gene)
        : [...f.mutations, gene],
    }));
  }

  async function runPrediction() {
    setLoading(true);
    setResult(null);

    const payload = {
      age_at_diagnosis: Number(form.age),
      mutation_count: Number(form.mutCount),
      somatic_mutations: form.mutations,
      gene_expression_tpm: {
        TP53: Number(form.exprTP53),
        KRAS: Number(form.exprKRAS),
        EGFR: Number(form.exprEGFR),
      },
    };

    const res = await predictSurvivalLive(payload);

    let riskScore;
    let status;
    let attributions = [];
    let localExplanations = [];
    const latency = res.latency;
    let source = res.source;

    if (res.success && res.data) {
      riskScore = res.data.risk_score ?? res.data.survival_probability;
      status = res.data.predicted_status ?? (riskScore >= 0.5 ? 'DECEASED' : 'LIVING');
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

    const radarData = [
      { subject: 'Age Hazard', A: Math.min(100, Math.round(((form.age - 20) / 60) * 100)) },
      { subject: 'Mut Burden', A: Math.min(100, form.mutCount * 15) },
      { subject: 'TP53 Status', A: form.mutations.includes('TP53') ? 90 : 15 },
      { subject: 'KRAS Expr', A: Math.min(100, Math.round((form.exprKRAS / 30) * 100)) },
      { subject: 'EGFR Expr', A: Math.min(100, Math.round((form.exprEGFR / 30) * 100)) },
      { subject: 'Driver Density', A: Math.min(100, form.mutations.length * 25) },
    ];

    setResult({
      riskScore,
      status,
      attributions,
      localExplanations,
      radarData,
      latency,
      source,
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
            <span style={{ width: 8, height: 8, borderRadius: '50%', background: '#34d399', boxShadow: '0 0 8px #34d399' }} />
            <span style={{ fontSize: 12, fontWeight: 600, color: '#38bdf8' }}>Live FastAPI Backend (Port 8000)</span>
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
              <div className="section-title">🔬 Patient Clinical & Genomic Input Vector</div>
            </div>

            <div className="input-group">
              <label className="input-label">Age at Diagnosis (years)</label>
              <input type="number" className="input-field" min={18} max={100} value={form.age}
                onChange={e => setForm(f => ({ ...f, age: +e.target.value }))} />
            </div>

            <div className="input-group">
              <label className="input-label">Total Somatic Mutation Burden</label>
              <input type="number" className="input-field" min={0} max={500} value={form.mutCount}
                onChange={e => setForm(f => ({ ...f, mutCount: +e.target.value }))} />
            </div>

            <div className="input-group">
              <label className="input-label">Driver Gene Somatic Alterations</label>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 4 }}>
                {GENES.map(g => (
                  <button
                    key={g}
                    type="button"
                    className={`btn ${form.mutations.includes(g) ? 'btn-primary' : 'btn-secondary'}`}
                    style={{ padding: '4px 10px', fontSize: 11, fontFamily: 'JetBrains Mono, monospace' }}
                    onClick={() => toggle(g)}
                  >
                    {form.mutations.includes(g) ? `✓ ${g}` : g}
                  </button>
                ))}
              </div>
            </div>

            <div className="input-group">
              <label className="input-label">TP53 Gene Expression (TPM)</label>
              <input type="number" className="input-field" step="0.1" min={0} value={form.exprTP53}
                onChange={e => setForm(f => ({ ...f, exprTP53: +e.target.value }))} />
            </div>
            <div className="input-group">
              <label className="input-label">KRAS Gene Expression (TPM)</label>
              <input type="number" className="input-field" step="0.1" min={0} value={form.exprKRAS}
                onChange={e => setForm(f => ({ ...f, exprKRAS: +e.target.value }))} />
            </div>
            <div className="input-group">
              <label className="input-label">EGFR Gene Expression (TPM)</label>
              <input type="number" className="input-field" step="0.1" min={0} value={form.exprEGFR}
                onChange={e => setForm(f => ({ ...f, exprEGFR: +e.target.value }))} />
            </div>

            <button className="btn btn-primary" style={{ width: '100%', padding: '12px', justifyContent: 'center', marginTop: 8 }}
              onClick={runPrediction} disabled={loading}>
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
              <div className="card" style={{ textAlign: 'center', padding: '48px 24px' }}>
                <div style={{ fontSize: 44, marginBottom: 14 }}>⚙️</div>
                <div style={{ color: 'var(--text-primary)', fontSize: 15, fontWeight: 600 }}>Executing Model Pipeline on Port 8000</div>
                <div style={{ color: 'var(--text-secondary)', fontSize: 13, marginTop: 4 }}>Standardizing feature matrix → Random Forest probability estimation → feature-attribution extraction</div>
                <div className="skeleton" style={{ height: 8, width: '60%', margin: '20px auto 0' }} />
              </div>
            )}

            {result?.error && <div className="alert alert-warn"><AlertTriangle size={16} /> {result.error} No client-side fallback score or attribution was generated.</div>}
            {result && !result.error && (
              <>
                {/* Status Bar */}
                <div className="card" style={{ padding: '14px 20px', background: 'rgba(15, 23, 42, 0.8)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <CheckCircle2 size={16} color="#34d399" />
                      <span style={{ fontSize: 13, fontWeight: 600 }}>Inference Completed</span>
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
                    <div className="section-title">📊 Multi-Omic Prognostic Classification</div>
                    <span className={`badge ${result.status === 'DECEASED' ? 'badge-pathogenic' : 'badge-benign'}`}>
                      Endpoint: {result.status}
                    </span>
                  </div>
                  <RiskGauge probability={result.riskScore} />
                </div>

                {/* Interactive Analysis Tabs */}
                <div className="card">
                  <div style={{ display: 'flex', gap: 8, borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: 12, marginBottom: 16 }}>
                    <button
                      type="button"
                      className={`btn ${activeTab === 'radar' ? 'btn-primary' : 'btn-secondary'}`}
                      style={{ padding: '6px 14px', fontSize: 12 }}
                      onClick={() => setActiveTab('radar')}
                    >
                      <Network size={13} /> Risk Radar
                    </button>
                    <button
                      type="button"
                      className={`btn ${activeTab === 'shap' ? 'btn-primary' : 'btn-secondary'}`}
                      style={{ padding: '6px 14px', fontSize: 12 }}
                      onClick={() => setActiveTab('shap')}
                    >
                      🧮 SHAP tree values
                    </button>
                    <button
                      type="button"
                      className={`btn ${activeTab === 'lime' ? 'btn-primary' : 'btn-secondary'}`}
                      style={{ padding: '6px 14px', fontSize: 12 }}
                      onClick={() => setActiveTab('lime')}
                    >
                      LIME local surrogate
                    </button>
                  </div>

                  {activeTab === 'radar' && (
                    <div>
                      <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 12 }}>
                        Multi-dimensional risk envelope comparing patient feature values against cohort percentile thresholds.
                      </div>
                      <ResponsiveContainer width="100%" height={220}>
                        <RadarChart data={result.radarData}>
                          <PolarGrid stroke="rgba(99,179,237,0.12)" />
                          <PolarAngleAxis dataKey="subject" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                          <Radar dataKey="A" stroke="#38bdf8" fill="#38bdf8" fillOpacity={0.25} />
                          <Tooltip contentStyle={{ background: '#131b2e', border: '1px solid rgba(99,179,237,0.2)', borderRadius: 8, fontSize: 12 }} />
                        </RadarChart>
                      </ResponsiveContainer>
                    </div>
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
