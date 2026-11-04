import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { fetchDatasetInventory } from '../apiClient';
import { EmptyEvidenceState, FreshnessBadge, LimitationPanel } from '../v2/EvidenceComponents';

export default function DataAtlas() {
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState({ loading: true });
  useEffect(() => {
    let active = true;
    fetchDatasetInventory().then(data => {
      if (active) setState({ data });
    }).catch(error => {
      if (active) setState({ error: error.message });
    });
    return () => { active = false; };
  }, [attempt]);

  const degraded = state.data?.datasets.some(dataset => dataset.collections.some(collection => !collection.silver_available || collection.lineage_status !== 'recorded'));
  return <div className="workspace-hub">
    <header className="workspace-hero"><div><p className="workspace-eyebrow">Data foundation</p><h1>Data Atlas</h1><p>Registered sources and local silver collections, retrieved from the live inventory API.</p></div></header>
    {state.loading && <p role="status">Loading dataset inventory…</p>}
    {state.error && <><EmptyEvidenceState title="Dataset inventory unavailable">{state.error}</EmptyEvidenceState><button className="btn btn-secondary" onClick={() => { setState({ loading: true }); setAttempt(value => value + 1); }}>Retry inventory</button></>}
    {state.data && <>
      <p>Inventory checked: {state.data.generated_at_utc}. Source registry: <span className="mono">{state.data.registry_artifact}</span></p>
      {degraded && <EmptyEvidenceState title="Inventory degraded">Some silver collections or lineage records are missing or unreadable. Available source records remain visible below.</EmptyEvidenceState>}
      {state.data.datasets.length === 0 && <EmptyEvidenceState title="No datasets registered">The live registry returned an empty inventory.</EmptyEvidenceState>}
      <section className="atlas-grid" aria-label="Registered datasets">{state.data.datasets.map(dataset => <article className="card" key={dataset.source_id}>
        <h2>{dataset.display_name}</h2><FreshnessBadge state="unknown" />
        <dl className="atlas-fields"><div><dt>Recorded version</dt><dd>{dataset.source_version || 'Not recorded'}</dd></div><div><dt>Reference build</dt><dd>{dataset.reference_build || 'Not recorded'}</dd></div><div><dt>Access</dt><dd>{dataset.access_posture || 'Not recorded'}</dd></div><div><dt>Terms review</dt><dd>{dataset.terms_status || 'Not recorded'}</dd></div></dl>
        <p>Used for: {dataset.used_for?.join(', ') || 'Not recorded'}</p>
        {dataset.collections.map(collection => <section className="atlas-collection" key={collection.name} aria-label={collection.name}>
          <h3>{collection.name}</h3><p>Silver files: {collection.silver_available ? 'Available' : 'Unavailable'} · Lineage: {collection.lineage_status}</p>
          <p>Recorded row flow: {collection.rows_in ?? 'Unknown'} → {collection.rows_out ?? 'Unknown'}</p>
          <p>Silver promotion recorded: {collection.promoted_at_utc || 'Not recorded'}</p><p className="mono">{collection.lineage_artifact}</p>
        </section>)}
      </article>)}</section>
      <LimitationPanel>{state.data.limitations}</LimitationPanel>
    </>}
    <nav className="workspace-actions" aria-label="Live data tools"><Link to="/variants">Explore variants</Link><Link to="/expression">Explore expression</Link><Link to="/knowledge">Review data quality</Link></nav>
  </div>;
}
