import { useEffect, useState } from 'react';
import { AlertTriangle, BookOpenText, Loader, Send, ShieldCheck } from 'lucide-react';
import { ReviewStatus } from '../v2/EvidenceComponents';
import { askPlatformKnowledge, fetchDataQualityReport, fetchEvidenceManifest, fetchGeneResolutionReview } from '../apiClient';

const SUGGESTIONS = [
  'How are SHAP and LIME explanations handled?',
  'What does the model evaluation dashboard measure?',
  'What is the current project roadmap?',
  'How does GenomeFlow handle MLOps and reproducibility?',
];

export default function KnowledgeEvidence() {
  const [question, setQuestion] = useState(SUGGESTIONS[0]);
  const [state, setState] = useState({ loading: false, data: null, error: null });
  const [manifest, setManifest] = useState({ loading: true, data: null, error: null });
  const [quality, setQuality] = useState({ loading: true, data: null, error: null });
  const [resolution, setResolution] = useState({ loading: true, data: null, error: null });

  useEffect(() => {
    let active = true;
    fetchEvidenceManifest()
      .then(data => { if (active) setManifest({ loading: false, data, error: null }); })
      .catch(error => { if (active) setManifest({ loading: false, data: null, error: error.message }); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    let active = true;
    fetchGeneResolutionReview()
      .then(data => { if (active) setResolution({ loading: false, data, error: null }); })
      .catch(error => { if (active) setResolution({ loading: false, data: null, error: error.message }); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    let active = true;
    fetchDataQualityReport()
      .then(data => { if (active) setQuality({ loading: false, data, error: null }); })
      .catch(error => { if (active) setQuality({ loading: false, data: null, error: error.message }); });
    return () => { active = false; };
  }, []);

  async function ask() {
    if (question.trim().length < 3) return;
    setState({ loading: true, data: null, error: null });
    try {
      const data = await askPlatformKnowledge(question.trim());
      setState({ loading: false, data, error: null });
    } catch (error) {
      setState({ loading: false, data: null, error: error.message });
    }
  }

  const promotionReview = manifest.data?.quality_gates?.find(gate => gate.name === 'promotion_review');

  return <div className="page-enter"><div className="page-header"><h1>Knowledge Evidence</h1><p>Repository-grounded explanations of GenomeFlow’s methods, data flow, evaluation, and limitations.</p></div><div className="page-body">
    <ReviewStatus status={promotionReview?.status} evidence={promotionReview?.evidence} />
    <div className="alert alert-warn"><ShieldCheck size={16} /> This is a cited platform-knowledge tool, not a clinical assistant. It refuses diagnosis, treatment, dosing, prognostic, and patient-specific questions.</div>
    <div className="card" style={{ marginTop: 20 }}><div className="section-header"><div className="section-title">Evidence governance</div><span className="badge badge-warning">Research-only · not promoted</span></div>{manifest.loading && <p style={{ color: 'var(--text-muted)' }}>Loading artifact manifest…</p>}{manifest.error && <p style={{ color: 'var(--accent-rose)' }}>Manifest unavailable: {manifest.error}</p>}{manifest.data && <><div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 14 }}>Manifest: <span className="mono">{manifest.data.manifest_id}</span> · {manifest.data.artifacts.filter(item => item.status === 'available').length}/{manifest.data.artifacts.length} artifacts fingerprinted</div><div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(185px, 1fr))', gap: 10 }}>{manifest.data.quality_gates.map(gate => <div key={gate.name} style={{ background: 'rgba(15, 23, 42, 0.55)', borderRadius: 8, padding: 11 }}><div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}><span style={{ fontSize: 12, fontWeight: 600 }}>{gate.name.replaceAll('_', ' ')}</span><span className={`badge ${gate.status === 'passed' ? 'badge-success' : gate.status === 'blocked' ? 'badge-warning' : 'badge-pathogenic'}`}>{gate.status}</span></div><p style={{ margin: '7px 0 0', fontSize: 11, lineHeight: 1.45, color: 'var(--text-muted)' }}>{gate.evidence}</p></div>)}</div></>}</div>
    <div className="card" style={{ marginTop: 20 }}><div className="section-header"><div className="section-title">Live data-contract checks</div>{quality.data && <span className={`badge ${quality.data.overall_status === 'pass' ? 'badge-success' : quality.data.overall_status === 'warn' ? 'badge-warning' : 'badge-pathogenic'}`}>{quality.data.overall_status}</span>}</div>{quality.loading && <p style={{ color: 'var(--text-muted)' }}>Running read-only quality checks…</p>}{quality.error && <p style={{ color: 'var(--accent-rose)' }}>Quality report unavailable: {quality.error}</p>}{quality.data && <><p style={{ fontSize: 12, color: 'var(--text-muted)' }}>Current check run at {new Date(quality.data.generated_at_utc).toLocaleString()}. Warnings are visible and do not get relabelled as passes.</p><div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 10, marginTop: 12 }}>{quality.data.checks.map((check, index) => <div key={`${check.source}-${check.check_name}-${index}`} style={{ background: 'rgba(15, 23, 42, 0.55)', borderRadius: 8, padding: 11 }}><div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}><span style={{ fontSize: 12, fontWeight: 600 }}>{check.check_name.replaceAll('_', ' ')}</span><span className={`badge ${check.status === 'pass' ? 'badge-success' : check.status === 'warn' ? 'badge-warning' : 'badge-pathogenic'}`}>{check.status}</span></div><p className="mono" style={{ fontSize: 10, color: 'var(--accent-primary)', margin: '7px 0 0' }}>{check.source}</p><p style={{ margin: '6px 0 0', fontSize: 11, lineHeight: 1.45, color: 'var(--text-muted)' }}>{check.details}</p></div>)}</div><p style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 14 }}>{quality.data.limitations}</p></>}</div>
    <div className="card" style={{ marginTop: 20 }}><div className="section-header"><div className="section-title">Gene cross-reference review queue</div><span className="badge badge-warning">Review required</span></div>{resolution.loading && <p style={{ color: 'var(--text-muted)' }}>Loading unresolved identifiers…</p>}{resolution.error && <p style={{ color: 'var(--accent-rose)' }}>Review queue unavailable: {resolution.error}</p>}{resolution.data && <><p style={{ fontSize: 12, color: 'var(--text-muted)' }}>{resolution.data.application_status}. Approved records: {resolution.data.approved_mapping_count}.</p><div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginTop: 12 }}><span className="badge badge-default">ClinVar symbol candidates: {resolution.data.variant_symbol_candidates.length}</span><span className="badge badge-default">GTEx Ensembl-ID candidates: {resolution.data.expression_id_candidates.length}</span></div><p style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 14 }}>{resolution.data.limitations}</p></>}</div>
    <div className="card" style={{ marginTop: 20 }}><div className="section-title"><BookOpenText size={16} /> Ask about the platform</div><textarea aria-label="Ask about the platform" className="input-field" rows="4" value={question} onChange={event => setQuestion(event.target.value)} style={{ marginTop: 14, resize: 'vertical' }} placeholder="Ask about evaluation, SHAP, LIME, MLOps, data provenance, or the roadmap." /><div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 12 }}>{SUGGESTIONS.map(item => <button type="button" className="btn btn-secondary" style={{ fontSize: 12 }} key={item} onClick={() => setQuestion(item)}>{item}</button>)}</div><button type="button" className="btn btn-primary" style={{ marginTop: 16 }} onClick={ask} disabled={state.loading || question.trim().length < 3}>{state.loading ? <><Loader size={15} style={{ animation: 'spin 1s linear infinite' }} /> Retrieving evidence…</> : <><Send size={15} /> Retrieve cited evidence</>}</button></div>
    {state.error && <div className="alert alert-warn" style={{ marginTop: 20 }}><AlertTriangle size={16} /> {state.error}</div>}
    {state.data && <div className="card" style={{ marginTop: 20 }}><div className="section-header"><div className="section-title">Response</div><span className={`badge ${state.data.response_type === 'grounded_repository_answer' ? 'badge-success' : 'badge-warning'}`}>{state.data.response_type.replaceAll('_', ' ')}</span></div><p style={{ color: 'var(--text-secondary)', lineHeight: 1.65 }}>{state.data.answer}</p>{state.data.citations.length > 0 && <><div className="section-title" style={{ marginTop: 22 }}>Retrieved citations</div>{state.data.citations.map(citation => <div key={`${citation.source_id}-${citation.score}`} style={{ borderLeft: '3px solid var(--accent-primary)', paddingLeft: 14, marginTop: 14 }}><div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, flexWrap: 'wrap' }}><strong style={{ fontSize: 13 }}>{citation.title}</strong><span className="mono" style={{ fontSize: 11, color: 'var(--text-muted)' }}>{citation.path}</span></div><p style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.55, marginTop: 7 }}>{citation.excerpt}</p></div>)}</>}<p style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 22 }}>{state.data.disclaimer}</p></div>}
    <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
  </div></div>;
}
