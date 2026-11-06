import { useCallback, useEffect, useId, useRef, useState } from 'react';
import { useCompactLayout } from '../useCompactLayout';
import { fetchContextReview, fetchContextReviewExport } from '../apiClient';
import { useEvidenceRequest } from '../useEvidenceRequest';

const labels = ['Source entity', 'Entity type', 'Relationship', 'Context', 'Identity review', 'Effects'];
function values(row) {
  return [
    `${row.raw_attributes.Symbol ?? 'Not recorded'} · GeneID ${row.raw_attributes.GeneID ?? 'Not recorded'}`,
    row.entity_type ?? 'Not recorded',
    `${row.raw_attributes.Source ?? 'Not recorded'}: ${row.raw_attributes.RelationshipType ?? 'Not recorded'}`,
    `${row.relationship_context.scope}${row.relationship_context.component_ordinal != null ? ` · Component ${row.relationship_context.component_ordinal}` : ''}`,
    `${row.identity_status}${row.identity_reasons.length ? ` · ${row.identity_reasons.join(', ')}` : ''}`,
    row.effect_status,
  ];
}
function Results({ query, onPage, onAnnounce, statusId }) {
  const request = useCallback(() => fetchContextReview(query.id, query.offset), [query.id, query.offset]);
  const state = useEvidenceRequest(JSON.stringify(query), request);
  const lastPage = useRef(null);
  const data = state.data;
  const currentPage = data && !state.loading ? { id: data.variation_id, offset: data.offset, returned: data.relationships.length, total: data.total_relationships } : lastPage.current;
  const page = currentPage?.id === query.id ? currentPage : null;
  useEffect(() => {
    if (state.loading) onAnnounce('Gate blocked. Independent approval pending. Loading source context.');
    else if (state.error) onAnnounce('Gate blocked. Independent approval pending.'); // The error alert supplies its announcement.
    else if (data) {
      lastPage.current = { id: data.variation_id, offset: data.offset, returned: data.relationships.length, total: data.total_relationships };
      const range = data.total_relationships ? `Showing ${data.offset + 1} through ${data.offset + data.relationships.length} of ${data.total_relationships} source relationships.` : 'Source gene list is empty. This does not establish absence of biological effects.';
      onAnnounce(`Gate blocked. Independent approval pending. VariationID ${data.variation_id}. ${range}`);
    }
  }, [state.loading, state.error, data, onAnnounce]);
  const previousUnavailable = state.loading || !page || page.offset === 0;
  const nextUnavailable = state.loading || !page || page.offset + page.returned >= page.total;
  return <>
    {state.loading ? <p>Loading source context…</p> : state.error ? <p role="alert">{state.error} No source context was substituted.</p> : data ? <ResultContent data={data} /> : null}
    {page?.total > 0 && <div className="context-review-pagination" role="group" aria-label="Source context pagination" aria-busy={state.loading}>
      <button className="btn btn-secondary" type="button" aria-describedby={statusId} aria-disabled={previousUnavailable} onClick={() => { if (!previousUnavailable) onPage(Math.max(0, page.offset - 50)); }}>Previous context page</button>
      <button className="btn btn-secondary" type="button" aria-describedby={statusId} aria-disabled={nextUnavailable} onClick={() => { if (!nextUnavailable) onPage(page.offset + 50); }}>Next context page</button>
    </div>}
  </>;
}

function ResultContent({ data }) {
  const compact = useCompactLayout();
  const [exportState, setExportState] = useState({ loading: false, error: null });
  async function download() {
    if (exportState.loading) return;
    setExportState({ loading: true, error: null });
    try {
      const payload = await fetchContextReviewExport(data.variation_id);
      if (payload.snapshot.manifest_sha256 !== data.snapshot.manifest_sha256) {
        throw new Error('Review snapshot changed. Inspect the variant again before exporting.');
      }
      const url = URL.createObjectURL(new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' }));
      const link = document.createElement('a');
      link.href = url;
      link.download = `research-review-${data.variation_id}.json`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setExportState({ loading: false, error: null, complete: true });
    } catch (error) {
      setExportState({ loading: false, error: error.message });
    }
  }
  return <section aria-label="Source context result">
    <p>{data.disclaimer}</p>
    <button type="button" className="btn btn-secondary" aria-disabled={exportState.loading} onClick={download}>
      {exportState.loading ? 'Preparing review export…' : 'Download complete review JSON'}
    </button>
    <p aria-live="polite">{exportState.loading ? 'Preparing the complete review JSON.' : exportState.complete ? 'Review JSON prepared for download.' : ''}</p>
    {exportState.error && <p role="alert">{exportState.error} No export was downloaded.</p>}
    <section aria-label="Separate acceptance gates">
      <h3>Acceptance gates</h3>
      <p>Research review: engineering candidate. Independent scientific review: pending reviewer.</p>
      <p>Accepted identities: not approved. New gene-analysis and model inputs: not authorized.</p>
      <p>Unresolved identities remain in this review dataset with their original labels. Technical identification does not grant scientific acceptance.</p>
    </section>
    <dl className="context-review-metadata">
      <dt>VariationID</dt><dd>{data.variation_id}</dd>
      <dt>Record shape</dt><dd>{data.record_shape}</dd>
      <dt>Source capture</dt><dd>{data.capture_status}</dd>
      {data.identity_counts && <><dt>Identity states across all relationships</dt><dd>{Object.entries(data.identity_counts).map(([state, count]) => `${state}: ${count}`).join(' · ')}</dd></>}
      <dt>Coordinate review</dt><dd>{data.coordinate_status}</dd>
      <dt>Review snapshot</dt><dd>{data.snapshot.manifest_sha256}</dd>
    </dl>
    {data.components.map(component => <p key={component.component_ordinal}>
      Component {component.component_ordinal}: VariationID {component.component_variation_id ?? 'Not recorded'} · AlleleID {component.component_allele_id ?? 'Not recorded'}
    </p>)}
    {data.source_loci?.length > 0 && <div><p>Multiple source loci · no preferred locus selected</p>
      {data.source_loci.map((locus, index) => <p key={index}>Chr {locus.chromosome}: {locus.start}–{locus.stop}</p>)}
    </div>}
    {data.total_relationships === 0 ? <p>Source gene list is empty. This does not establish absence of biological effects.</p> : <>
      <p>{data.total_relationships} source relationships; showing {data.offset + 1}–{data.offset + data.relationships.length}.</p>
      {compact ? <ul className="context-review-cards" aria-label="Source relationships · effects unassessed">
        {data.relationships.map(row => <li key={row.source_ordinal}>
          <dl>{values(row).map((value, index) => <div key={labels[index]}><dt>{labels[index]}</dt><dd>{value}</dd></div>)}</dl>
        </li>)}
      </ul> : <div className="context-review-table" role="region" aria-label="Source relationship table" tabIndex={0}><table className="data-table">
        <caption>Source relationships · effects unassessed</caption>
        <thead><tr>{labels.map(label => <th scope="col" key={label}>{label}</th>)}</tr></thead>
        <tbody>{data.relationships.map(row => <tr key={row.source_ordinal}>
          {values(row).map((value, index) => <td key={labels[index]}>{value}</td>)}
        </tr>)}</tbody>
      </table></div>}
    </>}
  </section>;
}

export default function ContextReview() {
  const inputId = useId();
  const statusId = useId();
  const [announcement, setAnnouncement] = useState('Gate blocked. Independent approval pending.');
  const [value, setValue] = useState('');
  const [query, setQuery] = useState(null);
  return <section className="card context-review" aria-label="Source context review">
    <h2>Source context review</h2>
    <p>This separately pinned research snapshot does not change serving results or gene mappings.</p>
    <form onSubmit={event => { event.preventDefault(); setQuery(previous => ({ id: value.trim(), offset: 0, attempt: (previous?.attempt ?? 0) + 1 })); }}>
      <label htmlFor={inputId}>Review VariationID</label>
      <input className="input-field" id={inputId} value={value} pattern="[0-9]+" inputMode="numeric" required onChange={event => setValue(event.target.value)} />
      <button className="btn btn-primary" type="submit" aria-describedby={statusId}>Inspect source context</button>
    </form>
    <p className="context-review-status" id={statusId} role="status" aria-live="polite" aria-atomic="true">{announcement}</p>
    {query && <Results query={query} statusId={statusId} onAnnounce={setAnnouncement} onPage={offset => setQuery(previous => ({ ...previous, offset, attempt: previous.attempt + 1 }))} />}
  </section>;
}
