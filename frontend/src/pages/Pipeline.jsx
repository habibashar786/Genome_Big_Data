import { useEffect, useState } from 'react';
import { PIPELINE_PHASES } from '../mockData';
import { fetchPlatformStatus } from '../apiClient';

const PHASE_COLORS = { done: '#34d399', running: '#fbbf24', failed: '#fb7185', pending: '#475569' };

const ARCH_LAYERS = [
  {
    layer: 'Ingestion Layer',
    color: '#38bdf8',
    items: ['Ensembl REST API', 'ClinVar FTP', 'cBioPortal REST', 'GTEx Portal'],
  },
  {
    layer: 'Bronze (Raw)',
    color: '#a78bfa',
    items: ['Parquet partitioned', 'Lineage sidecars', '_ingest_ts metadata'],
  },
  {
    layer: 'Silver (Validated)',
    color: '#fbbf24',
    items: ['Schema validation', 'GRCh38 normalization', 'Dedup + type cast'],
  },
  {
    layer: 'Gold (Star Schema)',
    color: '#34d399',
    items: ['dim_gene', 'dim_subject', 'fact_mutation', 'fact_expression'],
  },
  {
    layer: 'Analytics + ML',
    color: '#f97316',
    items: ['8 Analytics Views', 'ML Feature Matrix', 'RF Model + SHAP', 'REST API'],
  },
];

export default function Pipeline() {
  const [platform, setPlatform] = useState(null);
  const [platformError, setPlatformError] = useState('');

  useEffect(() => {
    fetchPlatformStatus().then(setPlatform).catch(err => setPlatformError(err.message));
  }, []);

  return (
    <div className="page-enter">
      <div className="page-header">
        <h1>Pipeline Status</h1>
        <p>Airflow TaskFlow DAG · Bronze → Silver → Gold → Spark → DQ → Analytics → ML</p>
      </div>
      <div className="page-body">

        <div className="card" style={{ marginBottom: 20 }}>
          <div className="section-header">
            <div className="section-title">Live Platform Connectivity</div>
            <span className={`badge ${platform?.status === 'healthy' ? 'badge-success' : 'badge-warn'}`}>
              {platform ? `${platform.healthy_services}/${platform.total_services} connected` : platformError || 'checking…'}
            </span>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: 10 }}>
            {(platform?.services || []).map(service => (
              <a key={service.name} href={service.url || undefined} target={service.url ? '_blank' : undefined} rel="noreferrer"
                className="card" style={{ padding: 12, textDecoration: 'none', cursor: service.url ? 'pointer' : 'default' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                  <strong style={{ color: 'var(--text-primary)', textTransform: 'capitalize' }}>{service.name}</strong>
                  <span style={{ color: service.status === 'healthy' ? '#34d399' : '#fb7185' }}>●</span>
                </div>
                <div style={{ color: 'var(--text-muted)', fontSize: 11, marginTop: 6 }}>
                  {service.status} · {service.latency_ms} ms
                </div>
              </a>
            ))}
          </div>
        </div>

        {/* Summary pills */}
        <div style={{ color: 'var(--text-muted)', fontSize: 11, marginBottom: 8 }}>
          Demonstration run snapshot — task durations and record counts below are fixture data; connectivity above is live.
        </div>
        <div style={{ display: 'flex', gap: 12, marginBottom: 24, flexWrap: 'wrap' }}>
          {[
            { label: 'Example Run · Fixture',     value: '57.5s',   color: 'var(--accent-primary)' },
            { label: 'Records In · Fixture',   value: '284,391', color: 'var(--accent-purple)'  },
            { label: 'Records Gold · Fixture', value: '8,532',   color: 'var(--accent-green)'   },
            { label: 'DQ Checks · Fixture',    value: '3 / 3 ✅', color: 'var(--accent-amber)'  },
            { label: 'Current Test Evidence', value: 'Not available', color: 'var(--text-muted)' },
          ].map(p => (
            <div key={p.label} className="card" style={{ flex: '0 0 auto', padding: '12px 20px' }}>
              <div style={{ fontSize: 11, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>{p.label}</div>
              <div style={{ fontSize: 18, fontWeight: 700, color: p.color, fontFamily: 'JetBrains Mono, monospace', marginTop: 2 }}>{p.value}</div>
            </div>
          ))}
        </div>

        <div className="content-grid cols-2">
          {/* DAG task list */}
          <div className="card">
            <div className="section-header">
              <div className="section-title">⚙️ Example Airflow DAG Tasks · Fixture</div>
              <span className="badge badge-success">genomeflow_batch_pipeline</span>
            </div>

            {PIPELINE_PHASES.map((phase, i) => (
              <div key={i} style={{
                display: 'flex', alignItems: 'center', gap: 12,
                padding: '12px 14px', borderRadius: 8, marginBottom: 6,
                background: 'var(--bg-surface)', border: '1px solid var(--border)',
              }}>
                {/* Step number */}
                <div style={{
                  width: 28, height: 28, borderRadius: '50%',
                  background: PHASE_COLORS[phase.status] + '22',
                  border: `2px solid ${PHASE_COLORS[phase.status]}`,
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  fontSize: 11, fontWeight: 700, color: PHASE_COLORS[phase.status],
                  flexShrink: 0,
                }}>
                  {i + 1}
                </div>

                <div style={{ flex: 1 }}>
                  <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-primary)' }}>{phase.name}</div>
                  <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{phase.records}</div>
                </div>

                <div style={{ textAlign: 'right', flexShrink: 0 }}>
                  <div style={{ fontSize: 12, fontFamily: 'JetBrains Mono, monospace', color: 'var(--text-secondary)' }}>{phase.duration}</div>
                  <span className={`badge ${phase.status === 'done' ? 'badge-success' : 'badge-warn'}`} style={{ marginTop: 3 }}>
                    {phase.status}
                  </span>
                </div>
              </div>
            ))}
          </div>

          {/* Architecture layers */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <div className="card">
              <div className="section-header">
                <div className="section-title">🏗️ Data Architecture</div>
                <span className="badge badge-info">Medallion</span>
              </div>
              {ARCH_LAYERS.map((layer, i) => (
                <div key={i} style={{ marginBottom: 12 }}>
                  <div style={{
                    display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6,
                    padding: '6px 10px', borderRadius: 6,
                    background: layer.color + '12', border: `1px solid ${layer.color}30`,
                  }}>
                    <div style={{ width: 10, height: 10, borderRadius: '50%', background: layer.color, flexShrink: 0 }} />
                    <span style={{ fontSize: 12, fontWeight: 700, color: layer.color }}>{layer.layer}</span>
                  </div>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, paddingLeft: 10 }}>
                    {layer.items.map((item, j) => (
                      <span key={j} className="badge badge-default" style={{ fontSize: 10 }}>{item}</span>
                    ))}
                  </div>
                </div>
              ))}
            </div>

            <div className="card">
              <div className="section-header">
                <div className="section-title">📦 Tech Stack</div>
              </div>
              {[
                { cat: 'Orchestration',  items: ['Apache Airflow 3.x', 'TaskFlow API'] },
                { cat: 'Processing',     items: ['PySpark 3.5', 'Apache Kafka', 'DLQ'] },
                { cat: 'Storage',        items: ['Parquet (Delta-style)', 'PostgreSQL (optional)'] },
                { cat: 'ML',             items: ['scikit-learn', 'SHAP', 'joblib'] },
                { cat: 'API',            items: ['FastAPI', 'Pydantic v2', 'CORS'] },
                { cat: 'Quality',        items: ['Pydantic checks', 'See recorded verification evidence'] },
              ].map(row => (
                <div key={row.cat} style={{ display: 'flex', gap: 10, marginBottom: 8, alignItems: 'flex-start' }}>
                  <span style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-muted)', width: 88, flexShrink: 0, textTransform: 'uppercase', letterSpacing: '0.5px', paddingTop: 2 }}>{row.cat}</span>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
                    {row.items.map(it => <span key={it} className="badge badge-default" style={{ fontSize: 10 }}>{it}</span>)}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
