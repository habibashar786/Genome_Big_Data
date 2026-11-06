import { useState, useMemo, useCallback, useId } from 'react';
import { useCompactLayout } from '../useCompactLayout';
import { Link, useSearchParams } from 'react-router-dom';
import { Search, Filter, ChevronUp, ChevronDown, Database } from 'lucide-react';
import { searchVariantsLive } from '../apiClient';
import { ProvenanceDrawer } from '../v2/EvidenceComponents';
import { variantRow } from '../evidenceData';
import { useEvidenceRequest } from '../useEvidenceRequest';
import ContextReview from '../v2/ContextReview';
import FrequencyEvidence from '../v2/FrequencyEvidence';

function sigBadge(sig) {
  if (!sig) return 'badge-default';
  const s = sig.toLowerCase();
  if (s.includes('pathogenic') && !s.includes('likely')) return 'badge-pathogenic';
  if (s.includes('likely pathogenic')) return 'badge-vus';
  if (s.includes('benign') && !s.includes('likely')) return 'badge-benign';
  if (s.includes('likely benign')) return 'badge-benign';
  if (s.includes('vus') || s.includes('uncertain')) return 'badge-uncertain';
  return 'badge-default';
}

const SIG_FILTERS = ['All', 'Pathogenic', 'Likely pathogenic', 'VUS', 'Uncertain significance', 'Benign', 'Likely benign'];
const SORT_FIELDS = { gene: 'Gene', chr: 'Chromosome', pos: 'Position', significance: 'Significance' };

function AlleleValue({ value, label }) {
  if (value.length <= 120) return value;
  return <details className="variant-allele"><summary>Show {label} ({value.length} characters)</summary><pre>{value}</pre></details>;
}

function SortIcon({ col, sortKey, sortDir }) {
  if (sortKey !== col) return <span style={{ opacity: 0.3, fontSize: 10 }}>↕</span>;
  return sortDir === 'asc' ? <ChevronUp size={12} /> : <ChevronDown size={12} />;
}

export default function VariantExplorer() {
  const compact = useCompactLayout();
  const sortId = useId();
  const [searchParams, setSearchParams] = useSearchParams();
  const search = searchParams.get('gene') || '';
  const requestedSignificance = searchParams.get('significance')?.trim() || 'All';
  const sigFilter = SIG_FILTERS.find(value => value.toLowerCase() === requestedSignificance.toLowerCase()) ?? null;
  function setSearch(value) {
    setSearchParams(previous => {
      const next = new URLSearchParams(previous);
      if (value) next.set('gene', value); else next.delete('gene');
      return next;
    }, { replace: true });
  }
  function setSigFilter(value) {
    setSearchParams(previous => {
      const next = new URLSearchParams(previous);
      if (value === 'All') next.delete('significance'); else next.set('significance', value);
      return next;
    }, { replace: true });
  }
  const [sortKey, setSortKey] = useState('gene');
  const [sortDir, setSortDir] = useState('asc');
  const [attempt, setAttempt] = useState(0);
  const request = useCallback(async () => {
    if (sigFilter === null) throw new Error(`Unsupported significance filter "${requestedSignificance}". Choose a listed filter or All to continue.`);
    const response = await searchVariantsLive(search.trim(), sigFilter === 'VUS' ? 'Uncertain significance' : sigFilter, 100);
    if (!response.success) throw new Error(response.error || 'The live variant source is unavailable.');
    return response;
  }, [search, sigFilter, requestedSignificance]);
  const state = useEvidenceRequest(JSON.stringify([search, requestedSignificance, attempt]), request);
  const loadError = state.error;
  const provenance = state.data?.provenance;
  const rawData = useMemo(() => (state.data?.variants || []).map(variantRow), [state.data]);

  const filtered = useMemo(() => {
    let data = rawData;
    if (search.trim()) {
      const q = search.toLowerCase();
      data = data.filter(v =>
        v.gene.toLowerCase().includes(q) ||
        v.chr.toLowerCase().includes(q) ||
        v.significance.toLowerCase().includes(q)
      );
    }
    data = [...data].sort((a, b) => {
      let av = a[sortKey], bv = b[sortKey];
      if (typeof av === 'string') av = av.toLowerCase();
      if (typeof bv === 'string') bv = bv.toLowerCase();
      return sortDir === 'asc' ? (av > bv ? 1 : -1) : (av < bv ? 1 : -1);
    });
    return data;
  }, [rawData, search, sortKey, sortDir]);

  function toggleSort(key) {
    if (sortKey === key) setSortDir(d => d === 'asc' ? 'desc' : 'asc');
    else { setSortKey(key); setSortDir('asc'); }
  }

  const pathCount = rawData.filter(v => v.significance === 'Pathogenic').length;
  const vusCount  = rawData.filter(v => v.significance.toLowerCase().includes('uncertain') || v.significance === 'VUS').length;

  return (
    <div className="page-enter">
      <div className="page-header">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 12 }}>
          <div>
            <h1>Variant Explorer</h1>
            <p>ClinVar pathogenicity classifications · GRCh38 · {state.loading ? 'Loading evidence…' : loadError ? 'Evidence unavailable' : `${filtered.length} variants in view`}</p>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, background: 'rgba(56, 189, 248, 0.1)', padding: '6px 14px', borderRadius: 20, border: '1px solid rgba(56, 189, 248, 0.25)' }}>
            <Database size={13} color="#38bdf8" />
            <span style={{ fontSize: 12, fontWeight: 600, color: '#38bdf8' }}>
              {state.loading ? 'Loading live source…' : provenance?.mode === 'gold' ? `Gold table · ${provenance.source_name}` : 'Live source unavailable'}
            </span>
          </div>
        </div>
      </div>

      <div className="page-body">
        {import.meta.env.VITE_CONTEXT_REVIEW_ENABLED === 'true' && <ContextReview />}
        {provenance && <ProvenanceDrawer source={provenance.source_name} artifact={provenance.source_artifact} release={provenance.source_release} referenceBuild={provenance.reference_build || provenance.genome_build} run={provenance.pipeline_run_id} timestamp={provenance.lineage_recorded_at_utc} disclaimer={provenance.disclaimer} />}
        <p className="v2-source">Counts summarize up to 100 returned rows. Phenotypes are source-reported ClinVar text, including any source missingness labels. Population-specific frequencies are supplied by a separately pinned biological supplement when exact alleles match. Missing or unqueried frequency is not zero.</p>
        <p className="v2-source">Significance filters search source classification text, including combined and conflicting classifications. Original labels are retained; matching a filter does not reclassify a variant. VUS searches Uncertain significance.</p>
        {loadError && <div className="alert alert-warn" role="alert"><Database size={16} /> {loadError} No curated or mock variant panel is substituted. <button className="btn btn-secondary" onClick={() => setAttempt(value => value + 1)}>Retry variants</button></div>}
        {/* Summary badges */}
        {!state.loading && !loadError && <div style={{ display: 'flex', gap: 12, marginBottom: 20, flexWrap: 'wrap' }}>
          <div className="card" style={{ flex: '0 0 auto', padding: '14px 20px', display: 'flex', alignItems: 'center', gap: 12 }}>
            <span style={{ fontSize: 20 }}>⚠️</span>
            <div>
              <div style={{ fontSize: 22, fontWeight: 800, color: 'var(--accent-rose)' }}>{pathCount}</div>
              <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Pathogenic</div>
            </div>
          </div>
          <div className="card" style={{ flex: '0 0 auto', padding: '14px 20px', display: 'flex', alignItems: 'center', gap: 12 }}>
            <span style={{ fontSize: 20 }}>❓</span>
            <div>
              <div style={{ fontSize: 22, fontWeight: 800, color: 'var(--accent-amber)' }}>{vusCount}</div>
              <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>VUS</div>
            </div>
          </div>
          <div className="card" style={{ flex: '0 0 auto', padding: '14px 20px', display: 'flex', alignItems: 'center', gap: 12 }}>
            <span style={{ fontSize: 20 }}>✅</span>
            <div>
              <div style={{ fontSize: 22, fontWeight: 800, color: 'var(--accent-green)' }}>
                {rawData.filter(v => v.significance.toLowerCase().includes('benign')).length}
              </div>
              <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Benign / Likely benign</div>
            </div>
          </div>
        </div>}

        <div className="card">
          {/* Controls */}
          <div style={{ display: 'flex', gap: 12, marginBottom: 20, flexWrap: 'wrap' }}>
            <div style={{ position: 'relative', flex: '1 1 240px' }}>
              <Search size={14} style={{ position: 'absolute', left: 10, top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
              <input
                className="input-field"
                style={{ paddingLeft: 32 }}
                aria-label="Search variants by gene"
                placeholder="Search gene…"
                value={search}
                onChange={e => setSearch(e.target.value)}
              />
            </div>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
              <Filter size={14} style={{ color: 'var(--text-muted)' }} />
              {SIG_FILTERS.map(f => (
                <button
                  key={f}
                  type="button"
                  className={`btn ${sigFilter === f ? 'btn-primary' : 'btn-secondary'}`}
                  style={{ padding: '5px 10px', fontSize: 11 }}
                  onClick={() => setSigFilter(f)}
                >
                  {f}
                </button>
              ))}
            </div>
          </div>

          {compact && <div className="variant-sort-controls">
            <label htmlFor={sortId}>Sort variants by</label>
            <select id={sortId} className="input-field" value={sortKey} onChange={event => { setSortKey(event.target.value); setSortDir('asc'); }}>
              {Object.entries(SORT_FIELDS).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
            </select>
            <button type="button" className="btn btn-secondary" onClick={() => setSortDir(value => value === 'asc' ? 'desc' : 'asc')}>Order: {sortDir === 'asc' ? 'ascending' : 'descending'}</button>
          </div>}
          {compact ? <ul className="context-review-cards variant-card-list" aria-label="Variant results" aria-busy={state.loading}>
            {filtered.map(v => <li key={v.id}>
              <h3>{v.gene}</h3>
              {v.variationId && <Link to={`/evidence-graph?variation_id=${encodeURIComponent(v.variationId)}`}>Inspect evidence for ClinVar {v.variationId}</Link>}
              <dl>
                <div><dt>Chromosome</dt><dd>{v.chr}</dd></div>
                <div><dt>Position</dt><dd>{v.pos?.toLocaleString() ?? 'Not recorded'}</dd></div>
                <div><dt>Reference allele</dt><dd><AlleleValue value={v.ref} label="reference allele" /></dd></div>
                <div><dt>Alternate allele</dt><dd><AlleleValue value={v.alt} label="alternate allele" /></dd></div>
                <div><dt>Significance</dt><dd>{v.significance}</dd></div>
                <div><dt>Associated phenotype</dt><dd>{v.disease}</dd></div>
                <div><dt>Allele frequency</dt><dd>{v.af}<FrequencyEvidence observations={v.populationFrequencies} /><details><summary>Frequency availability</summary><p>{v.afReason}</p></details></dd></div>
              </dl>
            </li>)}
          </ul> : <div className="variant-results-table" role="region" aria-label="Variant results table" tabIndex={0} aria-busy={state.loading}>
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col" aria-sort={sortKey === 'gene' ? (sortDir === 'asc' ? 'ascending' : 'descending') : 'none'}><button type="button" className="sort-button" onClick={() => toggleSort('gene')} aria-label="Sort by Gene">Gene <SortIcon col="gene" sortKey={sortKey} sortDir={sortDir} /></button></th>
                  <th scope="col" aria-sort={sortKey === 'chr' ? (sortDir === 'asc' ? 'ascending' : 'descending') : 'none'}><button type="button" className="sort-button" onClick={() => toggleSort('chr')} aria-label="Sort by Chr">Chr <SortIcon col="chr" sortKey={sortKey} sortDir={sortDir} /></button></th>
                  <th scope="col" aria-sort={sortKey === 'pos' ? (sortDir === 'asc' ? 'ascending' : 'descending') : 'none'}><button type="button" className="sort-button" onClick={() => toggleSort('pos')} aria-label="Sort by Position">Position <SortIcon col="pos" sortKey={sortKey} sortDir={sortDir} /></button></th>
                  <th>Change</th>
                  <th scope="col" aria-sort={sortKey === 'significance' ? (sortDir === 'asc' ? 'ascending' : 'descending') : 'none'}><button type="button" className="sort-button" onClick={() => toggleSort('significance')} aria-label="Sort by Significance">Significance <SortIcon col="significance" sortKey={sortKey} sortDir={sortDir} /></button></th>
                  <th>Associated Phenotype</th>
                  <th scope="col">Population allele frequencies</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map(v => (
                  <tr key={v.id}>
                    <td>
                      <span style={{ fontWeight: 700, color: 'var(--accent-primary)', fontFamily: 'JetBrains Mono, monospace' }}>
                        {v.gene}
                      </span>
                      {v.variationId && <div><Link to={`/evidence-graph?variation_id=${encodeURIComponent(v.variationId)}`}>ClinVar {v.variationId} evidence</Link></div>}
                    </td>
                    <td><span className="badge badge-default">{v.chr}</span></td>
                    <td style={{ fontFamily: 'JetBrains Mono, monospace', fontSize: 12 }}>{v.pos?.toLocaleString() ?? 'Not recorded'}</td>
                    <td>
                      <span style={{ fontFamily: 'JetBrains Mono, monospace', fontSize: 12 }}>
                        <span style={{ color: 'var(--accent-rose)' }}>{v.ref}</span>
                        {' to '}
                        <span style={{ color: 'var(--accent-green)' }}>{v.alt}</span>
                      </span>
                    </td>
                    <td><span className={`badge ${sigBadge(v.significance)}`}>{v.significance}</span></td>
                    <td style={{ fontSize: 12 }}>
                      {v.disease}
                    </td>
                    <td style={{ fontFamily: 'JetBrains Mono, monospace', fontSize: 12, color: 'var(--text-secondary)' }}>
                      {v.af}<FrequencyEvidence observations={v.populationFrequencies} /><details><summary>Frequency availability</summary><p>{v.afReason}</p></details>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>}
            {filtered.length === 0 && (
              <div role="status" style={{ textAlign: 'center', padding: '36px', color: 'var(--text-muted)', fontSize: 13 }}>
                {state.loading ? 'Loading variant evidence…' : loadError ? 'Variant evidence unavailable.' : 'No variants match your query.'}
              </div>
            )}
        </div>
      </div>
    </div>
  );
}
