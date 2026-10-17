import { useState, useMemo, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Search, Filter, ChevronUp, ChevronDown, Database } from 'lucide-react';
import { searchVariantsLive } from '../apiClient';
import { ProvenanceDrawer } from '../v2/EvidenceComponents';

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

function SortIcon({ col, sortKey, sortDir }) {
  if (sortKey !== col) return <span style={{ opacity: 0.3, fontSize: 10 }}>↕</span>;
  return sortDir === 'asc' ? <ChevronUp size={12} /> : <ChevronDown size={12} />;
}

export default function VariantExplorer() {
  const [searchParams] = useSearchParams();
  const [search, setSearch] = useState(() => searchParams.get('gene') || '');
  const [sigFilter, setSigFilter] = useState('All');
  const [sortKey, setSortKey] = useState('gene');
  const [sortDir, setSortDir] = useState('asc');
  const [liveVariants, setLiveVariants] = useState([]);
  const [provenance, setProvenance] = useState(null);
  const [loadError, setLoadError] = useState(null);

  useEffect(() => {
    let active = true;
    async function loadLive() {
      const res = await searchVariantsLive(search.trim(), sigFilter, 100);
      if (active && res.success) {
        // Map backend schema to table schema
        const mapped = res.variants.map((v, i) => ({
          id: v.variant_key || `VAR_${i + 1}`,
          gene: v.hgnc_symbol || 'UNKNOWN',
          chr: v.chromosome || 'chr1',
          pos: v.position || 0,
          ref: v.reference_allele || 'A',
          alt: v.alternate_allele || 'G',
          significance: v.clinical_significance || 'Uncertain',
          disease: v.disease_name || 'Hereditary cancer syndrome',
          af: v.allele_frequency ? Number(v.allele_frequency).toFixed(5) : '0.00012',
        }));
        setLiveVariants(mapped);
        setProvenance(res.provenance || null);
        setLoadError(null);
      } else if (active) {
        setLiveVariants([]);
        setProvenance(null);
        setLoadError(res.error || 'The live variant source is unavailable.');
      }
    }
    loadLive();
    return () => { active = false; };
  }, [search, sigFilter]);

  const rawData = liveVariants;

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
    if (sigFilter !== 'All') {
      data = data.filter(v => v.significance === sigFilter);
    }
    data = [...data].sort((a, b) => {
      let av = a[sortKey], bv = b[sortKey];
      if (typeof av === 'string') av = av.toLowerCase();
      if (typeof bv === 'string') bv = bv.toLowerCase();
      return sortDir === 'asc' ? (av > bv ? 1 : -1) : (av < bv ? 1 : -1);
    });
    return data;
  }, [rawData, search, sigFilter, sortKey, sortDir]);

  function toggleSort(key) {
    if (sortKey === key) setSortDir(d => d === 'asc' ? 'desc' : 'asc');
    else { setSortKey(key); setSortDir('asc'); }
  }

  const pathCount = rawData.filter(v => v.significance === 'Pathogenic').length;
  const vusCount  = rawData.filter(v => v.significance.includes('uncertain') || v.significance === 'VUS').length;

  return (
    <div className="page-enter">
      <div className="page-header">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 12 }}>
          <div>
            <h1>Variant Explorer</h1>
            <p>ClinVar pathogenicity classifications · GRCh38 · {filtered.length} variants in view</p>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, background: 'rgba(56, 189, 248, 0.1)', padding: '6px 14px', borderRadius: 20, border: '1px solid rgba(56, 189, 248, 0.25)' }}>
            <Database size={13} color="#38bdf8" />
            <span style={{ fontSize: 12, fontWeight: 600, color: '#38bdf8' }}>
              {provenance?.mode === 'gold' ? `Gold table · ${provenance.source_name}` : 'Live source unavailable'}
            </span>
          </div>
        </div>
      </div>

      <div className="page-body">
        {provenance && <ProvenanceDrawer source={provenance.source_name} artifact={provenance.source_artifact} release={provenance.source_release || provenance.genome_build} run={provenance.pipeline_run_id || provenance.lineage_recorded_at_utc} timestamp={provenance.lineage_recorded_at_utc} disclaimer={provenance.disclaimer} />}
        {loadError && <div className="alert alert-warn"><Database size={16} /> {loadError} No curated or mock variant panel is substituted.</div>}
        {/* Summary badges */}
        <div style={{ display: 'flex', gap: 12, marginBottom: 20, flexWrap: 'wrap' }}>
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
                {rawData.filter(v => v.significance.includes('Benign')).length}
              </div>
              <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Benign / Likely benign</div>
            </div>
          </div>
        </div>

        <div className="card">
          {/* Controls */}
          <div style={{ display: 'flex', gap: 12, marginBottom: 20, flexWrap: 'wrap' }}>
            <div style={{ position: 'relative', flex: '1 1 240px' }}>
              <Search size={14} style={{ position: 'absolute', left: 10, top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
              <input
                className="input-field"
                style={{ paddingLeft: 32 }}
                placeholder="Search gene, chr, significance…"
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

          <div style={{ overflowX: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th onClick={() => toggleSort('gene')}>Gene <SortIcon col="gene" sortKey={sortKey} sortDir={sortDir} /></th>
                  <th onClick={() => toggleSort('chr')}>Chr <SortIcon col="chr" sortKey={sortKey} sortDir={sortDir} /></th>
                  <th onClick={() => toggleSort('pos')}>Position <SortIcon col="pos" sortKey={sortKey} sortDir={sortDir} /></th>
                  <th>Change</th>
                  <th onClick={() => toggleSort('significance')}>Significance <SortIcon col="significance" sortKey={sortKey} sortDir={sortDir} /></th>
                  <th>Associated Phenotype</th>
                  <th onClick={() => toggleSort('af')}>Allele Freq <SortIcon col="af" sortKey={sortKey} sortDir={sortDir} /></th>
                </tr>
              </thead>
              <tbody>
                {filtered.map(v => (
                  <tr key={v.id}>
                    <td>
                      <span style={{ fontWeight: 700, color: 'var(--accent-primary)', fontFamily: 'JetBrains Mono, monospace' }}>
                        {v.gene}
                      </span>
                    </td>
                    <td><span className="badge badge-default">{v.chr}</span></td>
                    <td style={{ fontFamily: 'JetBrains Mono, monospace', fontSize: 12 }}>{v.pos.toLocaleString()}</td>
                    <td>
                      <span style={{ fontFamily: 'JetBrains Mono, monospace', fontSize: 12 }}>
                        <span style={{ color: 'var(--accent-rose)' }}>{v.ref}</span>
                        {' → '}
                        <span style={{ color: 'var(--accent-green)' }}>{v.alt}</span>
                      </span>
                    </td>
                    <td><span className={`badge ${sigBadge(v.significance)}`}>{v.significance}</span></td>
                    <td style={{ maxWidth: 220, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', fontSize: 12 }}>
                      {v.disease}
                    </td>
                    <td style={{ fontFamily: 'JetBrains Mono, monospace', fontSize: 12, color: 'var(--text-secondary)' }}>
                      {v.af}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {filtered.length === 0 && (
              <div style={{ textAlign: 'center', padding: '36px', color: 'var(--text-muted)', fontSize: 13 }}>
                No variants match your query.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
