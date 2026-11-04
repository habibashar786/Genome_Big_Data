export default function About() {
  const phases = [
    { n: 0,  name: 'Project Definition',        status: 'done' },
    { n: 1,  name: 'Dataset Discovery',          status: 'done' },
    { n: 2,  name: 'Genomics Domain',            status: 'done' },
    { n: 3,  name: 'System Architecture',        status: 'done' },
    { n: 4,  name: 'Data Engineering',           status: 'done' },
    { n: 5,  name: 'Data Lake (Bronze/Silver/Gold)', status: 'done' },
    { n: 6,  name: 'SQL & Data Modeling',        status: 'done' },
    { n: 7,  name: 'Apache Spark',               status: 'done' },
    { n: 8,  name: 'Apache Kafka Streaming',     status: 'done' },
    { n: 9,  name: 'Airflow Orchestration',      status: 'done' },
    { n: 10, name: 'Data Quality Framework',     status: 'done' },
    { n: 11, name: 'Analytics Views',            status: 'done' },
    { n: 12, name: 'Machine Learning Pipeline',  status: 'done' },
    { n: 13, name: 'ML Explainability (SHAP)',   status: 'done' },
    { n: 14, name: 'API (FastAPI)',               status: 'done' },
    { n: 15, name: 'React Frontend',             status: 'done' },
    { n: 16, name: 'Docker & docker-compose',    status: 'done' },
    { n: 17, name: 'Testing / CI',               status: 'done' },
    { n: 18, name: 'MLOps',                      status: 'done' },
    { n: 19, name: 'Cloud Architecture',         status: 'done' },
    { n: 20, name: 'Observability',              status: 'done' },
    { n: 21, name: 'Security',                   status: 'done' },
    { n: 22, name: 'GitHub Repository',          status: 'planned' },
    { n: 23, name: 'Recruiter Positioning',      status: 'planned' },
    { n: 24, name: 'Final Scorecard',            status: 'planned' },
  ];

  const statusStyle = { done: { color: '#34d399', icon: '✅' }, active: { color: '#fbbf24', icon: '🔄' }, planned: { color: '#475569', icon: '○' } };

  return (
    <div className="page-enter">
      <div className="page-header">
        <h1>About GenomeFlow</h1>
        <p>End-to-end big data engineering portfolio · 24-phase roadmap · Senior engineer positioning</p>
      </div>
      <div className="page-body">
        <div className="content-grid cols-2">
          <div className="card">
            <div className="section-header">
              <div className="section-title">🧬 Project Overview</div>
            </div>
            <p style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.75, marginBottom: 16 }}>
              <strong style={{ color: 'var(--text-primary)' }}>GenomeFlow</strong> is a local research Big Data Engineering &amp; Genomic Analytics platform built to demonstrate senior-level proficiency across the full data engineering stack — from raw ingestion through ML inference.
            </p>
            <p style={{ fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.75, marginBottom: 16 }}>
              The platform integrates <strong style={{ color: 'var(--accent-primary)' }}>4 real public genomic datasets</strong>: GTEx RNA-seq expression matrices, ClinVar clinical variant classifications, cBioPortal/TCGA cancer cohort data, and Ensembl gene reference annotations — all standardized to GRCh38.
            </p>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
              {[
                { label: 'Reference Genome', value: 'GRCh38' },
                { label: 'Data Sources',     value: '4 public APIs/FTPs' },
                { label: 'Total Tests',      value: 'See verification evidence' },
                { label: 'Pipeline Phases',  value: '24 total' },
                { label: 'ML AUC (CV)',      value: 'See Model Evaluation' },
                { label: 'Driver Gene Panel', value: '11 genes' },
              ].map(s => (
                <div key={s.label} style={{ background: 'var(--bg-surface)', borderRadius: 8, padding: '10px 14px', border: '1px solid var(--border)' }}>
                  <div style={{ fontSize: 10, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>{s.label}</div>
                  <div style={{ fontSize: 15, fontWeight: 700, color: 'var(--text-primary)', marginTop: 2, fontFamily: 'JetBrains Mono, monospace' }}>{s.value}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="card">
            <div className="section-header">
              <div className="section-title">⚠️ Disclaimers & Scope</div>
            </div>
            {[
              { icon: '🔬', title: 'Not clinical software', body: 'All ML outputs are exploratory correlations from a portfolio project. No clinical decisions should be made from this tool.' },
              { icon: '📊', title: 'Public data only', body: 'All data is sourced from public repositories (GTEx, ClinVar, cBioPortal, Ensembl). No private patient data is used.' },
              { icon: '🧠', title: 'Statistical correlations', body: 'The survival model identifies statistical associations between multi-omic features and outcome labels. It does not establish causality.' },
              { icon: '🏗️', title: 'Portfolio project', body: 'This platform is designed to demonstrate senior data engineering skills. Production deployment would require additional validation.' },
            ].map(d => (
              <div key={d.title} style={{ display: 'flex', gap: 10, marginBottom: 14 }}>
                <span style={{ fontSize: 18, flexShrink: 0 }}>{d.icon}</span>
                <div>
                  <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-primary)', marginBottom: 2 }}>{d.title}</div>
                  <div style={{ fontSize: 12, color: 'var(--text-secondary)', lineHeight: 1.6 }}>{d.body}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <p className="v2-source">Roadmap snapshot recorded 2026-10-19 from docs/project_management/roadmap_gantt.md. Cloud completion refers to architecture and IaC only; no AWS deployment is claimed.</p>
        {/* Roadmap */}
        <div style={{ marginTop: 20 }} className="card">
          <div className="section-header">
            <div className="section-title">🗺️ 24-Phase Roadmap</div>
            <div style={{ display: 'flex', gap: 12, fontSize: 12, color: 'var(--text-muted)' }}>
              <span>Static snapshot: phases 0–21 complete</span>
              <span style={{ color: 'var(--accent-amber)' }}>V2.1 development active</span>
              <span>Phases 22–24 planned</span>
            </div>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))', gap: 8 }}>
            {phases.map(p => (
              <div key={p.n} style={{
                display: 'flex', alignItems: 'center', gap: 10, padding: '9px 12px',
                borderRadius: 8, background: 'var(--bg-surface)',
                border: `1px solid ${p.status === 'done' ? 'rgba(52,211,153,0.15)' : p.status === 'active' ? 'rgba(251,191,36,0.25)' : 'var(--border)'}`,
              }}>
                <span style={{ fontSize: 13 }}>{statusStyle[p.status].icon}</span>
                <span style={{ fontSize: 11, color: 'var(--text-muted)', fontFamily: 'JetBrains Mono, monospace', flexShrink: 0 }}>
                  {String(p.n).padStart(2, '0')}
                </span>
                <span style={{ fontSize: 12, color: statusStyle[p.status].color, fontWeight: p.status !== 'planned' ? 600 : 400 }}>
                  {p.name}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
