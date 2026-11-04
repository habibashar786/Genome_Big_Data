import { useCallback, useId, useState, useSyncExternalStore } from 'react';
import { fetchContextReview } from '../apiClient';
import { useEvidenceRequest } from '../useEvidenceRequest';

const compactQuery = '(max-width: 1100px)';
function subscribeLayout(callback) {
  const media = window.matchMedia?.(compactQuery);
  media?.addEventListener('change', callback);
  return () => media?.removeEventListener('change', callback);
}
const compactLayout = () => window.matchMedia?.(compactQuery).matches ?? false;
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
function Results({ query, onPage }) {
  const compact = useSyncExternalStore(subscribeLayout, compactLayout, () => false);
  const request = useCallback(() => fetchContextReview(query.id, query.offset), [query.id, query.offset]);
  const state = useEvidenceRequest(JSON.stringify(query), request);
  if (state.loading) return <p role="status">Loading source context…</p>;
  if (state.error) return <p role="alert">{state.error} No source context was substituted.</p>;
  const data = state.data;
  if (!data) return null;
  return <section aria-label="Source context result">
    <p role="status" aria-atomic="true"><strong>Gate blocked · Independent approval pending</strong>
      <span className="sr-only"> VariationID {data.variation_id}. Showing {Math.min(data.offset + 1, data.total_relationships)}–{data.offset + data.relationships.length} of {data.total_relationships} source relationships.</span>
    </p>
    <p>{data.disclaimer}</p>
    <dl className="context-review-metadata">
      <dt>VariationID</dt><dd>{data.variation_id}</dd>
      <dt>Record shape</dt><dd>{data.record_shape}</dd>
      <dt>Coordinate review</dt><dd>{data.coordinate_status}</dd>
      <dt>Review snapshot</dt><dd>{data.snapshot.manifest_sha256}</dd>
    </dl>
    {data.components.map(component => <p key={component.component_ordinal}>
      Component {component.component_ordinal}: VariationID {component.component_variation_id ?? 'Not recorded'} · AlleleID {component.component_allele_id ?? 'Not recorded'}
    </p>)}
    {data.source_loci?.length > 0 && <div><p>Multiple source loci · no preferred locus selected</p>
      {data.source_loci.map((locus, index) => <p key={index}>Chr {locus.chromosome}: {locus.start}–{locus.stop}</p>)}
    </div>}
    {data.total_relationships === 0 ? <p role="status">Source gene list is empty. This does not establish absence of biological effects.</p> : <>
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
      <div className="context-review-pagination">
        <button className="btn btn-secondary" type="button" disabled={data.offset === 0} onClick={() => onPage(Math.max(0, data.offset - 50))}>Previous context page</button>
        <button className="btn btn-secondary" type="button" disabled={data.offset + data.relationships.length >= data.total_relationships} onClick={() => onPage(data.offset + 50)}>Next context page</button>
      </div>
    </>}
  </section>;
}

export default function ContextReview() {
  const inputId = useId();
  const [value, setValue] = useState('');
  const [query, setQuery] = useState(null);
  return <section className="card context-review" aria-label="Source context review">
    <h2>Source context review</h2>
    <p>This separately pinned research snapshot does not change serving results or gene mappings.</p>
    <form onSubmit={event => { event.preventDefault(); setQuery(previous => ({ id: value.trim(), offset: 0, attempt: (previous?.attempt ?? 0) + 1 })); }}>
      <label htmlFor={inputId}>Review VariationID</label>
      <input className="input-field" id={inputId} value={value} pattern="[0-9]+" inputMode="numeric" required onChange={event => setValue(event.target.value)} />
      <button className="btn btn-primary" type="submit">Inspect source context</button>
    </form>
    {query && <Results query={query} onPage={offset => setQuery({ ...query, offset })} />}
  </section>;
}
