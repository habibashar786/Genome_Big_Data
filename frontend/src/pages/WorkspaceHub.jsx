import { Link, useLocation } from 'react-router-dom';
import { Database, Microscope, Network, BookOpenText, BrainCircuit, Activity } from 'lucide-react';

const WORKSPACES = {
  '/data': {
    eyebrow: 'Data foundation', title: 'Data Atlas', icon: Database,
    summary: 'Explore governed genomic, transcriptomic, phenotype, and clinical collections from source to analytical layer.',
    actions: [{ to: '/variants', label: 'Explore variants' }, { to: '/expression', label: 'Explore expression' }],
    capabilities: ['Dataset catalog and freshness', 'Lineage and processing history', 'Cohort and assay coverage'],
  },
  '/targets': {
    eyebrow: 'Discovery workspace', title: 'Targets', icon: Microscope,
    summary: 'Prioritize genes and proteins using genetic evidence, expression context, phenotype links, and tractability signals.',
    actions: [{ to: '/knowledge', label: 'Review evidence' }, { to: '/predict', label: 'Run prediction' }],
    capabilities: ['Target scorecards', 'Evidence convergence', 'Safety and tractability context'],
  },
  '/findings': {
    eyebrow: 'Scientific synthesis', title: 'Findings', icon: Network,
    summary: 'Turn pipeline outputs into traceable findings with explicit confidence, limitations, and conflicting evidence.',
    actions: [{ to: '/evidence-graph', label: 'Open evidence graph' }, { to: '/evaluation', label: 'Inspect evaluation' }],
    capabilities: ['Evidence-backed claims', 'Cross-dataset synthesis', 'Conflict and limitation review'],
  },
  '/literature': {
    eyebrow: 'Research intelligence', title: 'Literature', icon: BookOpenText,
    summary: 'Connect platform findings to current publications while preserving source, date, and retrieval provenance.',
    actions: [{ to: '/knowledge', label: 'Browse knowledge evidence' }],
    capabilities: ['PubMed, arXiv, and Semantic Scholar', 'Entity-linked reading lists', 'Citation-ready provenance'],
  },
  '/models': {
    eyebrow: 'AI and validation', title: 'Models', icon: BrainCircuit,
    summary: 'Compare predictive models, understand explanations, and inspect validation evidence before scientific use.',
    actions: [{ to: '/predict', label: 'Open predictions' }, { to: '/evaluation', label: 'Compare models' }],
    capabilities: ['Model registry and versions', 'Explainability artifacts', 'Performance and drift evidence'],
  },
  '/operations': {
    eyebrow: 'Platform control', title: 'Operations', icon: Activity,
    summary: 'Monitor ingestion, transformation, model, API, and observability services across the GenomeFlow platform.',
    actions: [{ to: '/pipeline', label: 'View pipeline status' }],
    capabilities: ['Pipeline health and runs', 'Service-level observability', 'Operational evidence and alerts'],
  },
};

export default function WorkspaceHub() {
  const { pathname } = useLocation();
  const workspace = WORKSPACES[pathname] ?? WORKSPACES['/data'];
  const Icon = workspace.icon;

  return (
    <div className="workspace-hub">
      <header className="workspace-hero">
        <div className="workspace-icon" aria-hidden="true"><Icon size={28} /></div>
        <div>
          <p className="workspace-eyebrow">{workspace.eyebrow}</p>
          <h1>{workspace.title}</h1>
          <p>{workspace.summary}</p>
        </div>
      </header>
      <section className="workspace-panel" aria-labelledby="available-now">
        <div>
          <p className="workspace-eyebrow">V2.1 route foundation</p>
          <h2 id="available-now">Available now</h2>
          <p>This workspace is being assembled from validated GenomeFlow capabilities. Use the live tools below while its unified experience is completed.</p>
        </div>
        <div className="workspace-actions">
          {workspace.actions.map((action) => <Link key={action.to} to={action.to}>{action.label}</Link>)}
        </div>
      </section>
      <section className="workspace-capabilities" aria-label={`${workspace.title} planned capabilities`}>
        {workspace.capabilities.map((capability, index) => (
          <article key={capability}><span>0{index + 1}</span><h3>{capability}</h3><p>Evidence-aware integration planned for this V2 workspace.</p></article>
        ))}
      </section>
    </div>
  );
}
