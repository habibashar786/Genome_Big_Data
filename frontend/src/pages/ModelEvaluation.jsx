import { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, RefreshCw } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Cell, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { fetchModelEvaluation } from '../apiClient';

const metricLabel = { roc_auc: 'ROC-AUC', accuracy: 'Accuracy', precision: 'Precision', recall: 'Recall', f1: 'F1', brier_score: 'Brier score' };
const modelLabels = { active: 'Existing research model', local_multiomic: 'Local multi-omic preview' };

export default function ModelEvaluation() {
  const modelId = new URLSearchParams(window.location.search).get('model') ?? 'active';
  const validModel = Object.hasOwn(modelLabels, modelId);
  const selectionError = validModel ? null : `Unknown model selection "${modelId}". Choose an existing research model link; no other model was substituted.`;
  const [state, setState] = useState({ loading: true, data: null, error: null });
  const load = async () => {
    if (!validModel) return;
    setState({ loading: true, data: null, error: null });
    try {
      const response = await fetchModelEvaluation(modelId);
      setState({ loading: false, data: response.available ? response.data : null, error: null });
    } catch (error) {
      setState({ loading: false, data: null, error: error.message });
    }
  };
  useEffect(() => {
    if (!validModel) {
      setState({ loading: false, data: null, error: selectionError });
      return;
    }
    let active = true;
    fetchModelEvaluation(modelId)
      .then((response) => {
        if (active) setState({ loading: false, data: response.available ? response.data : null, error: null });
      })
      .catch((error) => {
        if (active) setState({ loading: false, data: null, error: error.message });
      });
    return () => { active = false; };
  }, [modelId, validModel, selectionError]);

  const metrics = state.data ? Object.entries(metricLabel).filter(([key]) => state.data[key] != null).map(([key, label]) => ({ label, value: state.data[key] })) : [];
  const cm = state.data?.confusion_matrix;
  const confusion = cm ? [
    { name: 'True negative', value: cm.true_negatives, color: '#34d399' }, { name: 'False positive', value: cm.false_positives, color: '#fb7185' },
    { name: 'False negative', value: cm.false_negatives, color: '#fbbf24' }, { name: 'True positive', value: cm.true_positives, color: '#38bdf8' },
  ] : [];
  const candidates = state.data?.candidate_comparison || [];
  const rocPoints = state.data?.roc_curve || [];
  const calibration = (state.data?.calibration_curve || []).map(point => ({
    predicted: point.mean_predicted_probability,
    observed: point.observed_frequency,
    ideal: point.mean_predicted_probability,
  }));

  return <div className="page-enter"><div className="page-header"><h1>Model Evaluation Evidence</h1><p>Persisted out-of-fold evaluation only — no dashboard metric is displayed without its run artifact.</p></div><div className="page-body">
    <div className="alert alert-warn"><AlertTriangle size={16} /> Exploratory public/synthetic-data research output. Metrics measure this recorded evaluation procedure; they do not establish clinical validity or utility.</div>
    {validModel ? <p className="v2-source">Requested model: {modelLabels[modelId]} · {modelId}</p> : <nav className="workspace-actions" aria-label="Choose evaluation model"><a href="/evaluation?model=active">Existing research model</a><a href="/evaluation?model=local_multiomic">Local multi-omic preview</a></nav>}
    <button type="button" className="btn btn-secondary" onClick={load} disabled={state.loading || !validModel} style={{ marginBottom: 20 }}><RefreshCw size={14} /> Refresh artifact</button>
    {state.loading && <div className="card">Loading evaluation artifact…</div>}
    {!state.loading && !state.data && <div className="card"><div className="section-title">Evidence artifact unavailable</div><p style={{ color: 'var(--text-secondary)', marginTop: 10 }}>No evaluation artifact is available for this selection. The platform will not substitute mock metrics. Pipeline execution and model promotion require their separate review and activation gates.</p>{state.error && <p role="alert" style={{ color: 'var(--accent-rose)', marginTop: 10 }}>{state.error}</p>}</div>}
    {state.data && <><div className="card" style={{ marginBottom: 20 }}><div className="section-header"><div className="section-title"><CheckCircle2 size={16} /> Artifact-backed run</div><span className="badge badge-info">{state.data.model_type}</span></div><div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>Procedure: {state.data.evaluation_type} · folds: {state.data.cv_folds} · seed: {state.data.random_seed} · samples: {state.data.n_samples} · threshold: {state.data.threshold}</div></div>
    {state.data.model_contract && <p className="v2-source" style={{ overflowWrap: 'anywhere' }}>{state.data.model_contract.label} · {state.data.model_contract.expression_unit} · SHA-256: {state.data.model_contract.model_sha256} · research only, not promoted</p>}
    <div className="content-grid cols-2"><div className="card"><div className="section-title">Classification metrics</div><ResponsiveContainer width="100%" height={250}><BarChart data={metrics}><CartesianGrid stroke="rgba(99,179,237,0.08)" /><XAxis dataKey="label" tick={{ fill: '#94a3b8', fontSize: 11 }} /><YAxis domain={[0, 1]} tick={{ fill: '#94a3b8', fontSize: 11 }} /><Tooltip /><Bar dataKey="value" fill="#38bdf8" radius={[4, 4, 0, 0]} /></BarChart></ResponsiveContainer></div><div className="card"><div className="section-title">Threshold confusion counts</div><ResponsiveContainer width="100%" height={250}><BarChart data={confusion}><CartesianGrid stroke="rgba(99,179,237,0.08)" /><XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 10 }} /><YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} /><Tooltip /><Bar dataKey="value" radius={[4, 4, 0, 0]}>{confusion.map(item => <Cell key={item.name} fill={item.color} />)}</Bar></BarChart></ResponsiveContainer></div></div>
    <div className="content-grid cols-2" style={{ marginTop: 20 }}><div className="card"><div className="section-title">Out-of-fold ROC curve</div><ResponsiveContainer width="100%" height={250}><LineChart data={rocPoints}><CartesianGrid stroke="rgba(99,179,237,0.08)" /><XAxis dataKey="false_positive_rate" type="number" domain={[0, 1]} tick={{ fill: '#94a3b8', fontSize: 11 }} label={{ value: 'False-positive rate', position: 'insideBottom', offset: -4, fill: '#94a3b8', fontSize: 11 }} /><YAxis dataKey="true_positive_rate" type="number" domain={[0, 1]} tick={{ fill: '#94a3b8', fontSize: 11 }} label={{ value: 'True-positive rate', angle: -90, position: 'insideLeft', fill: '#94a3b8', fontSize: 11 }} /><Tooltip /><Line dataKey="true_positive_rate" stroke="#38bdf8" dot={false} strokeWidth={2} /></LineChart></ResponsiveContainer></div><div className="card"><div className="section-title">Calibration curve</div><ResponsiveContainer width="100%" height={250}><LineChart data={calibration}><CartesianGrid stroke="rgba(99,179,237,0.08)" /><XAxis dataKey="predicted" type="number" domain={[0, 1]} tick={{ fill: '#94a3b8', fontSize: 11 }} label={{ value: 'Mean predicted probability', position: 'insideBottom', offset: -4, fill: '#94a3b8', fontSize: 11 }} /><YAxis domain={[0, 1]} tick={{ fill: '#94a3b8', fontSize: 11 }} label={{ value: 'Observed frequency', angle: -90, position: 'insideLeft', fill: '#94a3b8', fontSize: 11 }} /><Tooltip /><Line dataKey="ideal" name="Ideal calibration" stroke="#94a3b8" strokeDasharray="4 4" dot={false} /><Line dataKey="observed" name="Observed" stroke="#a78bfa" dot={{ r: 3 }} strokeWidth={2} /></LineChart></ResponsiveContainer></div></div>
    <div className="card" style={{ marginTop: 20 }}><div className="section-header"><div className="section-title">Candidate comparison (same OOF protocol)</div><span className="badge badge-info">Brier: lower is better</span></div>{candidates.length === 0 ? <p style={{ color: 'var(--text-muted)', fontSize: 13 }}>This legacy artifact predates candidate comparison. Re-run the ML pipeline to regenerate it.</p> : <div style={{ overflowX: 'auto' }}><table className="data-table"><thead><tr><th>Model</th><th>Selected</th><th>ROC-AUC</th><th>Accuracy</th><th>F1</th><th>Brier</th></tr></thead><tbody>{candidates.map(candidate => <tr key={candidate.model_type}><td className="mono">{candidate.model_type}</td><td>{candidate.selected_for_inference ? <span className="badge badge-success">Inference</span> : <span className="badge badge-default">Candidate</span>}</td><td>{Number(candidate.roc_auc).toFixed(3)}</td><td>{Number(candidate.accuracy).toFixed(3)}</td><td>{Number(candidate.f1).toFixed(3)}</td><td>{Number(candidate.brier_score).toFixed(3)}</td></tr>)}</tbody></table></div>}</div></>}
  </div></div>;
}
