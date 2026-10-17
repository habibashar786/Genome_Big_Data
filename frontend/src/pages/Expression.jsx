import { useState, useEffect } from 'react';
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  CartesianGrid, Cell,
} from 'recharts';
import { Database } from 'lucide-react';
import { fetchTissueExpressionLive } from '../apiClient';
import { ProvenanceDrawer } from '../v2/EvidenceComponents';

const GENES = ['TP53', 'BRCA1', 'BRCA2', 'EGFR', 'KRAS', 'PIK3CA', 'PTEN', 'MYC', 'RB1', 'BRAF', 'ERBB2'];

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div style={{ background: '#131b2e', border: '1px solid rgba(99,179,237,0.2)', borderRadius: 8, padding: '10px 14px', fontSize: 12 }}>
      <div style={{ color: 'var(--text-primary)', fontWeight: 600, marginBottom: 4 }}>{label}</div>
      {payload.map((p, i) => (
        <div key={i} style={{ color: p.color, fontFamily: 'JetBrains Mono, monospace' }}>
          {p.name}: {Number(p.value).toFixed(2)} TPM
        </div>
      ))}
    </div>
  );
}

export default function Expression() {
  const [selectedGene, setSelectedGene] = useState('TP53');
  const [compareGene, setCompareGene] = useState('BRCA1');
  const [mode, setMode] = useState('single'); // 'single' | 'compare'
  const [liveData, setLiveData] = useState({});
  const [provenance, setProvenance] = useState(null);
  const [loadError, setLoadError] = useState(null);

  useEffect(() => {
    let active = true;
    async function load() {
      const requestedGenes = mode === 'compare' ? [selectedGene, compareGene] : [selectedGene];
      const responses = await Promise.all(requestedGenes.map(gene => fetchTissueExpressionLive(gene)));
      if (!active) return;
      if (responses.every(res => res.success && res.provenance?.mode === 'gold')) {
        const mapped = Object.fromEntries(responses.map((res, index) => [requestedGenes[index], res.records.slice(0, 15).map(r => ({ tissue: r.tissue_name || r.tissue_site_detail || 'Tissue', tpm: Number(r.mean_tpm ?? r.tpm ?? 0) }))]));
        setLiveData(mapped);
        setProvenance(responses[0].provenance);
        setLoadError(null);
      } else {
        setLiveData({});
        setProvenance(responses.find(res => res.provenance)?.provenance || null);
        setLoadError('The requested live expression source is unavailable or has no gold-backed result. No curated reference set is substituted.');
      }
    }
    load();
    return () => { active = false; };
  }, [selectedGene, compareGene, mode]);

  const data = liveData[selectedGene] || [];
  const data2 = liveData[compareGene] || [];

  const mergedData = mode === 'compare'
    ? data.map((d, i) => ({
        tissue: d.tissue,
        [selectedGene]: d.tpm,
        [compareGene]: data2[i]?.tpm ?? 0,
      }))
    : data;

  const maxTpm = Math.max(...data.map(d => d.tpm), 1);

  return (
    <div className="page-enter">
      <div className="page-header">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 12 }}>
          <div>
            <h1>Gene Expression</h1>
            <p>GTEx RNA-seq TPM profiles across human tissues · GRCh38 gene-level grain</p>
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
        {loadError && <div className="alert alert-warn"><Database size={16} /> {loadError}</div>}
        {/* Controls */}
        <div style={{ display: 'flex', gap: 16, marginBottom: 24, flexWrap: 'wrap', alignItems: 'flex-end' }}>
          <div className="input-group" style={{ margin: 0, flex: '0 0 auto' }}>
            <label className="input-label">Primary Gene</label>
            <select
              className="input-field"
              style={{ width: 160 }}
              value={selectedGene}
              onChange={e => setSelectedGene(e.target.value)}
            >
              {GENES.map(g => <option key={g} value={g}>{g}</option>)}
            </select>
          </div>

          <div style={{ display: 'flex', gap: 8 }}>
            <button
              type="button"
              className={`btn ${mode === 'single' ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setMode('single')}
            >
              Single Gene
            </button>
            <button
              type="button"
              className={`btn ${mode === 'compare' ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setMode('compare')}
            >
              Compare
            </button>
          </div>

          {mode === 'compare' && (
            <div className="input-group" style={{ margin: 0, flex: '0 0 auto' }}>
              <label className="input-label">Compare with</label>
              <select
                className="input-field"
                style={{ width: 160 }}
                value={compareGene}
                onChange={e => setCompareGene(e.target.value)}
              >
                {GENES.filter(g => g !== selectedGene).map(g => (
                  <option key={g} value={g}>{g}</option>
                ))}
              </select>
            </div>
          )}
        </div>

        {/* Expression Chart */}
        <div className="card">
          <div className="section-header">
            <div className="section-title">
              {mode === 'single' ? `${selectedGene} Tissue Expression Profile` : `${selectedGene} vs ${compareGene} Comparison`}
            </div>
            <span className="badge badge-info">RNA-seq (TPM)</span>
          </div>

          <ResponsiveContainer width="100%" height={380}>
            <BarChart data={mergedData} margin={{ top: 10, right: 20, left: 10, bottom: 80 }}>
              <CartesianGrid stroke="rgba(99,179,237,0.06)" strokeDasharray="3 3" />
              <XAxis
                dataKey="tissue"
                tick={{ fill: '#64748b', fontSize: 11 }}
                angle={-45}
                textAnchor="end"
                interval={0}
              />
              <YAxis tick={{ fill: '#64748b', fontSize: 11 }} />
              <Tooltip content={<CustomTooltip />} />
              {mode === 'single' ? (
                <Bar dataKey="tpm" name={selectedGene} radius={[4, 4, 0, 0]}>
                  {data.map((d, i) => (
                    <Cell
                      key={i}
                      fill={d.tpm / maxTpm > 0.75 ? '#38bdf8' : d.tpm / maxTpm > 0.4 ? '#818cf8' : '#334155'}
                    />
                  ))}
                </Bar>
              ) : (
                <>
                  <Bar dataKey={selectedGene} name={selectedGene} fill="#38bdf8" radius={[4, 4, 0, 0]} />
                  <Bar dataKey={compareGene} name={compareGene} fill="#fb7185" radius={[4, 4, 0, 0]} />
                </>
              )}
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
