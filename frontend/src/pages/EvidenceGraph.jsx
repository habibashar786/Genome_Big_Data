import { useCallback, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useEvidenceRequest } from '../useEvidenceRequest';
import './EvidenceGraph.css';
import FrequencyEvidence from '../v2/FrequencyEvidence';

async function fetchGraph(id) {
  const response = await fetch(`/api/v1/evidence/graph/${encodeURIComponent(id)}`, { signal: AbortSignal.timeout(15000) });
  if (!response.ok) throw new Error('Pinned graph evidence is unavailable. Restore the review snapshot and retry.');
  const data = await response.json();
  if (data.schema_version !== 'evidence-graph-v1' || data.scientific_approval !== false || data.runtime_activation !== false
      || data.variation_id !== id || !Array.isArray(data.nodes) || !Array.isArray(data.edges) || !Array.isArray(data.issues)) {
    throw new Error('Graph evidence failed validation.');
  }
  return data;
}

function GraphResult({ data }) {
  const [selection, setSelection] = useState(data.nodes[0].id);
  const [filter, setFilter] = useState('all');
  const [zoom, setZoom] = useState(1);
  const selected = data.nodes.find(node => node.id === selection) ?? data.nodes[0];
  const visible = useMemo(() => {
    const matching = data.nodes.filter(node => node.kind === 'variant' || filter === 'all'
      || (filter === 'issues' ? data.issues.some(issue => issue.node_id === node.id) : node.kind === filter));
    const ids = new Set(matching.map(node => node.id));
    for (const edge of data.edges) if (ids.has(edge.target)) ids.add(edge.source);
    return data.nodes.filter(node => ids.has(node.id));
  }, [data, filter]);
  const plotted = visible.slice(0, 17);
  if (!plotted.some(node => node.id === selected.id) && plotted.length > 1) plotted[plotted.length - 1] = selected;
  const parents = data.edges.filter(edge => edge.target === selected.id).map(edge => data.nodes.find(node => node.id === edge.source)).filter(Boolean);
  for (const parent of parents) {
    if (plotted.some(node => node.id === parent.id)) continue;
    const slot = plotted.findLastIndex(node => node.kind !== 'variant' && node.id !== selected.id && !parents.some(item => item.id === node.id));
    if (slot >= 0) plotted[slot] = parent;
  }
  function locate(id) { setSelection(id); setFilter('all'); }
  const positions = Object.fromEntries(plotted.map((node, index) => [node.id,
    index === 0 ? { x: 460, y: 300 } : { x: 460 + 330 * Math.cos((index - 1) * 2 * Math.PI / (plotted.length - 1)),
      y: 300 + 225 * Math.sin((index - 1) * 2 * Math.PI / (plotted.length - 1)) }]));
  const connected = data.edges.filter(edge => edge.source === selected.id || edge.target === selected.id);
  function downloadGraph() {
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = `evidence-graph-${data.variation_id}.json`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return <>
    <div className="graph-summary" role="status">{data.nodes.length} nodes · {data.edges.length} source relationships · {data.issues.length} review issues and gaps. Scientific review pending; runtime activation pending.</div>
    <div className="graph-toolbar">
      <label>Show evidence <select value={filter} onChange={event => setFilter(event.target.value)}>
        <option value="all">All types</option><option value="source_entity">Source entities</option>
        <option value="phenotype">Phenotypes</option><option value="issues">Review issues</option>
        <option value="pathway">Reactome pathways</option><option value="population_frequency">Population frequencies</option>
      </select></label>
      <button type="button" onClick={() => setZoom(value => Math.min(2, value + .25))}>Zoom in</button>
      <button type="button" onClick={() => setZoom(value => Math.max(.75, value - .25))}>Zoom out</button>
      <button type="button" onClick={() => setZoom(1)}>Reset view</button>
      <button type="button" onClick={downloadGraph}>Download graph JSON</button>
    </div>
    <p>Blue: variant or technically identified entity · Amber: unresolved or conflicting · Purple: phenotype · Green: pathway · Teal: population frequency. Select a node to locate its evidence.</p>
    <div className="graph-workspace">
      <div className="graph-canvas" role="region" aria-label="Evidence graph visualization" tabIndex={0}>
        <svg viewBox="0 0 920 600" style={{ width: `${zoom * 100}%`, minWidth: 650 }} aria-label="Variant and source evidence network" role="group">
          <defs><marker id="evidence-arrow" viewBox="0 0 10 10" refX="24" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#91a5bc" /></marker></defs>
          {data.edges.filter(edge => positions[edge.source] && positions[edge.target]).map(edge => <line key={edge.id}
            x1={positions[edge.source].x} y1={positions[edge.source].y} x2={positions[edge.target].x} y2={positions[edge.target].y}
            stroke={edge.status === 'conflict' ? '#fbbf24' : '#91a5bc'} strokeWidth={selected.id === edge.target ? 3 : 1.5}
            strokeDasharray={edge.status === 'identified' || edge.status === 'source_reported' ? undefined : '5 5'} markerEnd="url(#evidence-arrow)" />)}
          {plotted.length <= 6 && data.edges.filter(edge => positions[edge.source] && positions[edge.target]).map(edge => <text key={`label-${edge.id}`}
            x={(positions[edge.source].x + positions[edge.target].x) / 2} y={(positions[edge.source].y + positions[edge.target].y) / 2 - 14}
            textAnchor="middle" fill="#dbeafe" fontSize="12">{edge.label.length > 25 ? `${edge.label.slice(0, 23)}…` : edge.label}<title>{edge.label}</title></text>)}
          {plotted.map(node => <g key={node.id} transform={`translate(${positions[node.id].x},${positions[node.id].y})`}
            role="button" tabIndex={0} aria-label={`${node.label}; ${node.status}; inspect evidence`} aria-pressed={selected.id === node.id}
            className={`graph-node ${node.kind}`} onClick={() => locate(node.id)}
            onKeyDown={event => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); setSelection(node.id); } }}>
            <circle r={node.kind === 'variant' ? 34 : 23} fill={node.kind === 'pathway' ? '#86efac' : node.kind === 'population_frequency' ? '#5eead4' : node.kind === 'phenotype' ? '#c4b5fd' : ['identified', 'captured', 'source_empty'].includes(node.status) ? '#7dd3fc' : '#fbbf24'} stroke={selected.id === node.id ? '#ffffff' : '#17263c'} strokeWidth="3" />
            <text y="4" textAnchor="middle" fill="#101827" fontWeight="700">{node.kind === 'variant' ? 'V' : node.kind === 'pathway' ? 'K' : node.kind === 'population_frequency' ? 'F' : node.kind === 'phenotype' ? 'P' : 'E'}</text>
            <text y={node.kind === 'variant' ? 55 : 43} textAnchor="middle" fill="#f1f5f9" fontSize="12">{node.label.length > 26 ? `${node.label.slice(0, 24)}…` : node.label}</text>
            <title>{node.label} · {node.status}</title>
          </g>)}
        </svg>
      </div>
      <section className="graph-inspector" aria-label="Selected evidence">
        <h2>{selected.label}</h2><p className="mono">{selected.id}</p><p>Type: {selected.kind} · State: {selected.status}</p>
        <p>{data.disclaimer}</p>
        {selected.evidence && <dl>
          <dt>Stable source ID</dt><dd>{selected.evidence.raw_attributes.GeneID ?? 'Not recorded'}</dd>
          <dt>Exact reference identity</dt><dd>{selected.evidence.exact_entity_id ?? 'Unresolved'}</dd>
          <dt>Source symbol</dt><dd>{selected.evidence.raw_attributes.Symbol ?? 'Not recorded'}</dd>
          <dt>Pinned reference symbol</dt><dd>{selected.evidence.reference_evidence?.Symbol ?? 'Not recorded'}</dd>
          <dt>Pinned reference chromosome</dt><dd>{selected.evidence.reference_evidence?.chromosome ?? 'Not recorded'}</dd>
          <dt>Entity type</dt><dd>{selected.evidence.entity_type ?? 'Not established'}</dd>
          <dt>Reference hash</dt><dd>{selected.evidence.reference_sha256}</dd>
          <dt>Review reasons</dt><dd>{selected.evidence.identity_reasons.join('; ') || 'No technical identity discrepancy recorded; scientific acceptance pending.'}</dd>
          <dt>Relationship scope</dt><dd>{selected.evidence.relationship_context.scope}</dd>
        </dl>}
        {selected.external_evidence && <details open><summary>External source evidence and provenance</summary><pre className="graph-provenance">{JSON.stringify(selected.external_evidence, null, 2)}</pre></details>}
        <h3>Connected source evidence</h3>
        <ul>{connected.map(edge => <li key={edge.id}>{edge.label} · {edge.source_kind ?? 'Source not recorded'} · {edge.status} <a href={edge.source_url} target="_blank" rel="noreferrer">{edge.provenance?.provider ?? 'ClinVar'} source</a></li>)}</ul>
      </section>
    </div>
    <p>Drawing shows {plotted.length} of {visible.length} matching nodes to avoid overlapping labels. Every matching node remains selectable below.</p>
    <details><summary>All matching nodes ({visible.length})</summary><ul className="graph-node-list">{visible.map(node => <li key={node.id}><button type="button" onClick={() => locate(node.id)}>{node.label} · {node.status}</button></li>)}</ul></details>
    <section aria-label="Biological knowledge and population evidence"><h2>Biological knowledge and population evidence</h2>
      <p>Supplement status: {data.biological_evidence?.status ?? 'not configured'}. Reactome memberships describe gene products, not demonstrated variant effects.</p>
      {data.biological_evidence?.source_status && <p>Source states: {Object.entries(data.biological_evidence.source_status).map(([name, status]) => `${name}: ${status.replaceAll('_', ' ')}`).join(' · ')}</p>}
      {data.biological_evidence?.coverage && <p>Snapshot coverage: {data.biological_evidence.coverage.total} retained variants. Coverage is bounded; other variants remain explicitly unqueried.</p>}
      {data.biological_evidence?.prior_source_failures?.length > 0 && <p>Retry comparison: recovered sources {data.biological_evidence.retry_comparison?.recovered_sources.join(', ') || 'none'}; still unavailable {data.biological_evidence.retry_comparison?.still_failed_sources.join(', ') || 'none'}. Successful lookup does not imply a matched population observation.</p>}
      <FrequencyEvidence observations={data.biological_evidence?.frequencies} />
      <p>Pathway query coverage: {data.biological_evidence?.pathway_entity_coverage?.queried ?? 0} of {data.biological_evidence?.pathway_entity_coverage?.eligible ?? 0} eligible source entities (bounded at five per variant).</p>
      <details><summary>External snapshot provenance and acquisition states</summary><pre className="graph-provenance">{JSON.stringify({manifest_sha256:data.biological_evidence?.manifest_sha256, artifact_sha256:data.biological_evidence?.artifact_sha256, baseline_manifest_sha256:data.biological_evidence?.baseline_manifest_sha256, acquisition_attempts_sha256:data.biological_evidence?.acquisition_attempts_sha256, prior_source_failures:data.biological_evidence?.prior_source_failures, sources:data.biological_evidence?.sources},null,2)}</pre></details>
    </section>
    <section aria-label="Knowledge comparison and evidence gaps"><h2>Knowledge comparison and evidence gaps</h2>
      <p>{data.comparison_scope}</p>
      <p>Reactome and population-source context can differ in release and scope. Missing or unqueried edges are not negative findings; clinical and functional effects remain unassessed.</p>
      <ul>{data.issues.map((issue, index) => <li key={`${issue.node_id}-${index}`}><button type="button" onClick={() => locate(issue.node_id)}>Locate {data.nodes.find(node => node.id === issue.node_id)?.label ?? issue.node_id}</button> <strong>{issue.kind.replaceAll('_', ' ')}:</strong> {issue.detail}</li>)}</ul>
    </section>
    <details><summary>Snapshot provenance</summary><pre className="graph-provenance">{JSON.stringify({ snapshot: data.snapshot, phenotype_provenance: data.phenotype_provenance, variant_artifact_sha256: data.variant_artifact_sha256 }, null, 2)}</pre></details>
  </>;
}

function QueryResult({ query }) {
  const request = useCallback(() => fetchGraph(query.id), [query.id]);
  const result = useEvidenceRequest(`${query.id}:${query.attempt}`, request);
  return result.loading ? <p role="status">Loading pinned graph evidence…</p> : result.error
    ? <p role="alert">{result.error} No graph was substituted. Submit the query again to retry.</p>
    : result.data ? <GraphResult key={query.id} data={result.data} /> : null;
}

export default function EvidenceGraph() {
  const [params, setParams] = useSearchParams();
  const [value, setValue] = useState(params.get('variation_id') ?? '');
  const [query, setQuery] = useState(() => /^[0-9]+$/.test(params.get('variation_id') ?? '')
    ? { id: params.get('variation_id'), attempt: 0 } : null);
  return <div className="page-enter"><header className="page-header"><h1>Evidence graph</h1><p>Locate source evidence, inspect identity differences, and review what remains unknown.</p></header>
    <div className="page-body"><p>Research review candidate · Scientific approval pending · Runtime activation pending</p>
      <form className="graph-toolbar" onSubmit={event => { event.preventDefault(); const id = value.trim(); setParams({ variation_id: id }, { replace: true }); setQuery(previous => ({ id, attempt: (previous?.attempt ?? 0) + 1 })); }}>
        <label>ClinVar VariationID <input value={value} onChange={event => setValue(event.target.value)} pattern="[0-9]+" inputMode="numeric" required /></label>
        <button type="submit" className="btn btn-primary">Load evidence graph</button>
      </form>
      {!query && <p>Enter a VariationID from the pinned review snapshot. Graphs are built from its recorded relationships, not illustrative connections.</p>}
      {query && <QueryResult query={query} />}
    </div>
  </div>;
}
