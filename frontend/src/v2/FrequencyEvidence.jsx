import './FrequencyEvidence.css';

export default function FrequencyEvidence({ observations = [] }) {
  if (!observations.length) return null;
  return <details className="population-evidence"><summary>{observations.length} population allele-frequency observations</summary>
    <p>Alternate-allele observations are shown separately for each source population. Population differences are not biological contradictions. Counts and denominators are shown only when reported; population dataset versions may be unspecified by the provider.</p>
    <div role="region" aria-label="Population frequency evidence" tabIndex={0} style={{ overflowX: 'auto' }}>
      <table className="data-table"><caption>Population-specific alternate-allele frequencies</caption><thead><tr>
        {['Population', 'Allele', 'Frequency', 'Allele count', 'Allele number', 'Population release', 'Source and retrieval'].map(label => <th key={label} scope="col">{label}</th>)}
      </tr></thead><tbody>{observations.map((row, index) => <tr key={`${row.population}-${row.source_ordinal}-${index}`}>
        <td>{row.population}</td><td>{row.allele}</td><td>{String(row.frequency)}</td>
        <td>{row.allele_count ?? 'Not reported'}</td><td>{row.allele_number ?? 'Not reported'}</td>
        <td>{row.population_dataset_release ?? 'Not supplied by provider'}</td>
        <td><a href={row.provenance.url} target="_blank" rel="noreferrer">{row.provenance.provider} source</a><br />{row.provenance.retrieved_utc}
          <details><summary>Source provenance</summary><pre style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{JSON.stringify(row.provenance, null, 2)}</pre></details></td>
      </tr>)}</tbody></table>
    </div>
  </details>;
}
