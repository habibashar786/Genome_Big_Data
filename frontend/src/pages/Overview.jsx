import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, AreaChart, Area, CartesianGrid,
} from 'recharts';
import { SIGNIFICANCE_DIST, FEATURE_IMPORTANCES } from '../mockData';

const trendData = [
  { month: 'Apr', variants: 8200, subjects: 6100 },
  { month: 'May', variants: 9400, subjects: 6800 },
  { month: 'Jun', variants: 10100,subjects: 7200 },
  { month: 'Jul', variants: 11300,subjects: 7700 },
  { month: 'Aug', variants: 11900,subjects: 8100 },
  { month: 'Sep', variants: 12847,subjects: 8532 },
];

const STATS = [
  { label: 'Total Variants',     value: '12,847',  icon: '🧬', sub: 'GRCh38 standardized',   color: '#38bdf8' },
  { label: 'Pathogenic',         value: '1,203',   icon: '⚠️', sub: '9.4% of variant cohort',color: '#fb7185' },
  { label: 'Genes Analyzed',     value: '284',     icon: '🔬', sub: 'Driver gene panel',      color: '#a78bfa' },
  { label: 'Subjects',           value: '8,532',   icon: '👥', sub: 'Multi-cancer cohort',    color: '#34d399' },
  { label: 'ML AUC (CV)',        value: '0.791',   icon: '🤖', sub: '5-fold stratified CV',   color: '#fbbf24' },
  { label: 'Tests Passing',      value: '94/94',   icon: '✅', sub: 'Plus 2/2 container DAGs', color: '#34d399' },
];

export default function Overview() {
  return (
    <div className="page-enter">
      <div className="page-header">
        <h1>Overview</h1>
        <p>End-to-end genomic analytics platform · GRCh38 · GTEx + ClinVar + cBioPortal + Ensembl</p>
      </div>
      <div className="page-body">
        <div className="alert alert-warn" role="note">Demonstration fixtures: metrics and charts on this legacy Overview are illustrative, including AUC and test counts. They are not current dataset, model or verification results. Roadmap is a static documentation snapshot.</div>

        {/* Stats */}
        <div className="stats-grid">
          {STATS.map(s => (
            <div className="stat-card" key={s.label} style={{ '--accent-color': s.color }}>
              <div className="stat-icon">{s.icon}</div>
              <div className="stat-value">{s.value}</div>
              <div className="stat-label">{s.label} · Fixture</div>
              <div className="stat-trend">{s.sub}</div>
            </div>
          ))}
        </div>

        <div className="content-grid cols-2">
          {/* Variant trend */}
          <div className="card">
            <div className="section-header">
              <div className="section-title">📈 Variant Ingestion Trend · Fixture</div>
            </div>
            <ResponsiveContainer width="100%" height={200}>
              <AreaChart data={trendData} margin={{ top: 4, right: 8, bottom: 0, left: -16 }}>
                <defs>
                  <linearGradient id="varGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#38bdf8" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#38bdf8" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="subjGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#a78bfa" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#a78bfa" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="rgba(99,179,237,0.06)" strokeDasharray="3 3" />
                <XAxis dataKey="month" tick={{ fill: '#475569', fontSize: 11 }} />
                <YAxis tick={{ fill: '#475569', fontSize: 11 }} />
                <Tooltip
                  contentStyle={{ background: '#131b2e', border: '1px solid rgba(99,179,237,0.2)', borderRadius: 8, fontSize: 12 }}
                  labelStyle={{ color: '#e2e8f0' }}
                />
                <Area type="monotone" dataKey="variants" stroke="#38bdf8" fill="url(#varGrad)" strokeWidth={2} name="Variants" />
                <Area type="monotone" dataKey="subjects" stroke="#a78bfa" fill="url(#subjGrad)" strokeWidth={2} name="Subjects" />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          {/* Significance distribution */}
          <div className="card">
            <div className="section-header">
              <div className="section-title">🗂️ Variant Significance Distribution · Fixture</div>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 24 }}>
              <ResponsiveContainer width={160} height={160}>
                <PieChart>
                  <Pie data={SIGNIFICANCE_DIST} dataKey="count" cx="50%" cy="50%" innerRadius={45} outerRadius={72} paddingAngle={3}>
                    {SIGNIFICANCE_DIST.map((d, i) => <Cell key={i} fill={d.color} />)}
                  </Pie>
                  <Tooltip
                    contentStyle={{ background: '#131b2e', border: '1px solid rgba(99,179,237,0.2)', borderRadius: 8, fontSize: 12 }}
                  />
                </PieChart>
              </ResponsiveContainer>
              <div style={{ flex: 1 }}>
                {SIGNIFICANCE_DIST.map(d => (
                  <div key={d.name} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 12, color: 'var(--text-secondary)' }}>
                      <span style={{ width: 10, height: 10, borderRadius: '50%', background: d.color, flexShrink: 0, display: 'inline-block' }} />
                      {d.name}
                    </div>
                    <span style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-primary)', fontFamily: 'JetBrains Mono, monospace' }}>
                      {d.count.toLocaleString()}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>

        <div style={{ marginTop: 20 }}>
          {/* Feature importances */}
          <div className="card">
            <div className="section-header">
              <div className="section-title">🤖 Illustrative Feature Importances · Fixture</div>
              <span className="badge badge-info">Random Forest · 5-fold CV · AUC 0.791</span>
            </div>
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={FEATURE_IMPORTANCES} layout="vertical" margin={{ top: 4, right: 24, bottom: 0, left: 80 }}>
                <XAxis type="number" tick={{ fill: '#475569', fontSize: 11 }} />
                <YAxis type="category" dataKey="feature" tick={{ fill: '#94a3b8', fontSize: 11, fontFamily: 'JetBrains Mono, monospace' }} width={120} />
                <Tooltip
                  contentStyle={{ background: '#131b2e', border: '1px solid rgba(99,179,237,0.2)', borderRadius: 8, fontSize: 12 }}
                />
                <Bar dataKey="importance" radius={[0, 4, 4, 0]}>
                  {FEATURE_IMPORTANCES.map((d, i) => <Cell key={i} fill={d.color} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Phase progress */}
        <div style={{ marginTop: 20 }} className="card">
          <div className="section-header">
            <div className="section-title">🗺️ Build Progress (24-Phase Roadmap)</div>
            <span className="badge badge-success">Static snapshot: phases 0–21 complete</span>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(25, 1fr)', gap: 4, marginTop: 8 }}>
            {Array.from({ length: 25 }, (_, i) => (
              <div
                key={i}
                title={`Phase ${i}`}
                style={{
                  height: 28,
                  borderRadius: 4,
                  background: i <= 21 ? 'var(--accent-primary)' : i === 22 ? 'var(--accent-amber)' : 'var(--bg-surface)',
                  border: `1px solid ${i <= 21 ? 'rgba(56,189,248,0.4)' : i === 22 ? 'rgba(251,191,36,0.4)' : 'var(--border)'}`,
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  fontSize: 9, color: i <= 21 ? '#080c14' : i === 22 ? '#080c14' : 'var(--text-muted)',
                  fontWeight: 700,
                }}
              >
                {i}
              </div>
            ))}
          </div>
          <div style={{ display: 'flex', gap: 16, marginTop: 10, fontSize: 11, color: 'var(--text-muted)' }}>
            <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}><span style={{ width: 10, height: 10, background: 'var(--accent-primary)', borderRadius: 2, display: 'inline-block' }} /> Done</span>
            <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}><span style={{ width: 10, height: 10, background: 'var(--accent-amber)', borderRadius: 2, display: 'inline-block' }} /> Next (Phase 22)</span>
            <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}><span style={{ width: 10, height: 10, background: 'var(--bg-surface)', border: '1px solid var(--border)', borderRadius: 2, display: 'inline-block' }} /> Planned</span>
          </div>
        </div>
      </div>
    </div>
  );
}
