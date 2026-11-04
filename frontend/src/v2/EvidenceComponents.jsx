import { AlertTriangle, BookOpen, BrainCircuit, ChevronDown, CircleDashed, Clock3, Database, FlaskConical, GitBranch, ShieldAlert } from 'lucide-react';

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

export function ReviewStatus({ status = 'unavailable', evidence }) {
  const labels = {
    passed: 'Technical review passed',
    blocked: 'Review blocked',
    failed: 'Review failed',
    pending: 'Review pending',
    unavailable: 'Review status unavailable',
  };
  const resolved = Object.hasOwn(labels, status) ? status : 'unavailable';
  return <aside className="limitation-panel" aria-label="Review status">
    <ShieldAlert size={18} aria-hidden="true" /><div><strong>{labels[resolved]}</strong>
      <p>{evidence || 'No review evidence was returned.'}</p>
      <p>A technical review does not establish scientific validity or authorize model promotion.</p>
    </div>
  </aside>;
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

export function FreshnessBadge({ timestamp, state = 'unknown' }) {
  const resolvedState = ['current', 'stale'].includes(state) ? state : 'unknown';
  const label = resolvedState === 'stale' ? 'Stale' : resolvedState === 'unknown' ? 'Freshness unknown' : 'Current';
  return <span className={`freshness-badge freshness-${resolvedState}`}><Clock3 size={12} aria-hidden="true" />{label}{timestamp ? ` · ${timestamp}` : ''}</span>;
}

export function ProvenanceDrawer({ source, artifact, release, referenceBuild, run, timestamp, disclaimer }) {
  return (
    <details className="provenance-drawer">
      <summary><span><Database size={15} aria-hidden="true" /> Evidence provenance</span><ChevronDown size={15} className="provenance-chevron" aria-hidden="true" /></summary>
      <div className="provenance-content">
        <dl>
          <div><dt>Source</dt><dd>{source || 'Not recorded'}</dd></div>
          <div><dt>Artifact</dt><dd className="mono">{artifact || 'Not recorded'}</dd></div>
          <div><dt>Release</dt><dd>{release || 'Not recorded'}</dd></div>
          <div><dt>Reference build</dt><dd>{referenceBuild || 'Not recorded'}</dd></div>
          <div><dt>Run / lineage</dt><dd className="mono">{run || 'Not recorded'}</dd></div>
        </dl>
        <p className="v2-source">Lineage recorded: {timestamp || 'Not recorded'}</p>
        <FreshnessBadge state="unknown" />
        {disclaimer && <p className="provenance-disclaimer">{disclaimer}</p>}
      </div>
    </details>
  );
}

export function LimitationPanel({ title = 'Limitations', children }) {
  return <aside className="limitation-panel"><ShieldAlert size={18} aria-hidden="true" /><div><strong>{title}</strong><p>{children}</p></div></aside>;
}

export function ConflictPanel({ title = 'Conflicting evidence', children }) {
  return <aside className="conflict-panel"><GitBranch size={18} aria-hidden="true" /><div><strong>{title}</strong><p>{children}</p></div></aside>;
}

export function EmptyEvidenceState({ title, children }) {
  return (
    <div className="v2-empty" role="status">
      <AlertTriangle size={20} aria-hidden="true" />
      <div><strong>{title}</strong><p>{children}</p></div>
    </div>
  );
}
