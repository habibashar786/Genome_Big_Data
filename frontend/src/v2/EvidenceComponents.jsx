import { AlertTriangle, BookOpen, BrainCircuit, CircleDashed, Database, FlaskConical, GitBranch, ShieldAlert } from 'lucide-react';

const STATE_META = {
  observed: { label: 'Observed', icon: Database },
  literature: { label: 'Literature-supported', icon: BookOpen },
  predicted: { label: 'Model-predicted', icon: BrainCircuit },
  hypothesis: { label: 'Hypothesis', icon: FlaskConical },
  conflicting: { label: 'Conflicting', icon: GitBranch },
  missing: { label: 'Missing', icon: CircleDashed },
  blocked: { label: 'Blocked', icon: ShieldAlert },
};

export function EvidenceBadge({ state = 'missing' }) {
  const meta = STATE_META[state] || STATE_META.missing;
  const Icon = meta.icon;
  return <span className={`evidence-badge evidence-${state}`}><Icon size={12} aria-hidden="true" />{meta.label}</span>;
}

export function MetricWithSource({ label, value, state = 'observed', source, freshness, children }) {
  return (
    <article className="v2-metric-card">
      <div className="v2-metric-topline"><EvidenceBadge state={state} /><span>{freshness}</span></div>
      <p className="v2-metric-label">{label}</p>
      <p className="v2-metric-value">{value}</p>
      {children && <p className="v2-metric-detail">{children}</p>}
      <p className="v2-source"><Database size={13} aria-hidden="true" />{source}</p>
    </article>
  );
}

export function ProvenanceSummary({ source, release, run, status = 'observed' }) {
  return (
    <aside className="v2-provenance" aria-label="Evidence provenance">
      <div><EvidenceBadge state={status} /></div>
      <dl>
        <div><dt>Source</dt><dd>{source}</dd></div>
        <div><dt>Release</dt><dd>{release}</dd></div>
        <div><dt>Run</dt><dd className="mono">{run}</dd></div>
      </dl>
    </aside>
  );
}

export function EmptyEvidenceState({ title, children }) {
  return (
    <div className="v2-empty" role="status">
      <AlertTriangle size={20} aria-hidden="true" />
      <div><strong>{title}</strong><p>{children}</p></div>
    </div>
  );
}

