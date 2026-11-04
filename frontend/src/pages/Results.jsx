import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import './Results.css';

const features = [
  ['/data','Data Atlas','Inspect dataset provenance, coverage and lineage.','Implemented route'],
  ['/variants','Variant Explorer','Search variants and inspect source evidence.','Implemented route'],
  ['/expression','Expression','Explore tissue expression results.','Implemented route'],
  ['/predict','Research predictions','Run research inference with model limitations.','Implemented route'],
  ['/evaluation','Model evaluation','Inspect recorded validation and explanation evidence.','Implemented route'],
  ['/knowledge','Knowledge evidence','Explore available knowledge and provenance.','Implemented route'],
  ['/pipeline','Pipeline operations','Inspect API-reported pipeline and service state.','Implemented route'],
  ['/targets','Unified target workspace','Integrated target scorecards and tractability.','Planned integration'],
  ['/findings','Saved investigations','Versioned findings and reproducible research snapshots.','Planned integration'],
  ['/literature','Literature intelligence','Publication retrieval and evidence synthesis.','Planned integration'],
  ['/about','Platform architecture','Project scope, architecture and research boundaries.','Implemented route'],
];

export default function Results() {
  const [data,setData] = useState(null);
  const [error,setError] = useState('');
  const [filter,setFilter] = useState('All');
  useEffect(()=>{const controller=new AbortController();fetch('/results/assessment.json',{signal:controller.signal})
    .then(r=>{if(!r.ok)throw new Error('Assessment snapshot unavailable');return r.json();})
    .then(setData).catch(e=>{if(e.name!=='AbortError')setError(e.message);});return()=>controller.abort();},[]);
  if(error)return <div className="outcome"><h1>Assessment unavailable</h1><p role="alert">{error}</p></div>;
  if(!data)return <div className="outcome" role="status">Loading measured results…</div>;
  const n=v=>v.toLocaleString('en-US');
  const identity=data.accepted_identity;
  return <div className="outcome">
    <header className="outcome-hero"><p className="outcome-kicker">GENOMEFLOW / RESEARCH OUTCOME</p>
      <h1>From genomic data<br/>to inspectable evidence.</h1>
      <p className="outcome-lead">Full-population assessment, traceable decisions and a clear view of what is ready for review.</p>
      <div className="outcome-tags"><span>Isolated candidate</span><span>{data.snapshot_label}</span><span>Scientific acceptance pending</span></div>
      <a className="outcome-download" href="/results/assessment.json" download>Download assessment & provenance ↓</a>
    </header>
    <section className="outcome-metrics" aria-label="Measured population">
      {[[n(data.population),'Variants accounted for'],[n(data.relationships),'Source relationships'],[n(identity.accepted_entries),'Technically identified entries'],[n(identity.quarantined_entries),'Quarantined identity entries']].map(([value,label])=><article key={label}><strong>{value}</strong><span>{label}</span></article>)}
    </section>
    <section className="outcome-panel"><p className="outcome-kicker">01 / QUALITY COMPARISON</p><h2>Review readiness and release readiness</h2>
      <p>The proposed review output retains unresolved evidence explicitly. It does not grant gene-resolution credit or activate a scientific release.</p>
      <div className="outcome-table"><table><thead><tr><th>Assessment</th><th>Measured result</th><th>Decision</th></tr></thead><tbody>
        <tr><td>Source accounting</td><td>{n(data.population)} variants; all relationships retained</td><td><span className="outcome-good">Pass</span></td></tr>
        <tr><td>Research review output</td><td>Unresolved records visible with provenance</td><td><span className="outcome-good">Candidate ready</span></td></tr>
        <tr><td>Accepted identity</td><td>{n(identity.quarantined_entries)} issues across {n(identity.affected_variants)} variants</td><td><span className="outcome-hold">Blocked</span></td></tr>
        <tr><td>Conventional gene coverage</td><td>{n(data.legacy_gene_gate.unresolved)} / {n(data.population)} unresolved · {data.legacy_gene_gate.percent.toFixed(4)}% vs 5%</td><td><span className="outcome-hold">Failed</span></td></tr>
        <tr><td>Release alignment & biological effects</td><td>Independent scientific decisions remain open</td><td><span className="outcome-hold">Pending</span></td></tr>
      </tbody></table></div>
      <div className="outcome-note"><strong>Measured improvement:</strong> {data.candidate_gene_links} candidate gene links complete {data.additional_complete_variants} additional variant. Unresolved variants move from {n(data.baseline_unresolved)} to {n(data.legacy_gene_gate.unresolved)}. Overall release remains blocked.</div>
    </section>
    <section className="outcome-panel"><p className="outcome-kicker">02 / EVIDENCE COMPOSITION</p><h2>Keep biological context visible</h2>
      <p>{n(data.source_empty)} source-empty records remain explicit. Non-gene entities retain their types; overlap is not a functional-effect claim.</p>
      <div className="outcome-bars">{Object.entries(data.entity_types).slice(0,5).map(([type,count])=><div key={type}><div><span>{type}</span><strong>{n(count)}</strong></div><progress value={count} max={data.relationships} aria-label={`${type} relationship entries`}/></div>)}</div>
    </section>
    <section className="outcome-panel"><p className="outcome-kicker">03 / PLATFORM CAPABILITIES</p><h2>Explore the platform</h2>
      <p>Implemented routes use the local API when available. These links describe implementation, not current service health. Assessment results above are a recorded snapshot.</p>
      <label className="outcome-filter">Show <select value={filter} onChange={e=>setFilter(e.target.value)}><option>All</option><option>Implemented route</option><option>Planned integration</option></select></label>
      <div className="outcome-features">{features.filter(f=>filter==='All'||f[3]===filter).map(([url,title,description,state])=><article key={url}><small>{state}</small><h3>{title}</h3><p>{description}</p><Link to={url}>{state==='Planned integration'?'View roadmap':'Open workspace'} →</Link></article>)}</div>
      <p className="outcome-note">Chemistry, constrained generative research and the final integrated evidence cockpit remain planned work. This presentation reports the current candidate outcome; it is not a claim of full-project completion.</p>
    </section>
    <footer>Snapshot generated {new Date(data.generated_utc).toLocaleString()} · Research use · No model promotion or automatic gate activation</footer>
  </div>;
}
