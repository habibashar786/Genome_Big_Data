import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'motion/react';
import { ArrowRight, BookOpenText, Database, Dna, Search, ShieldCheck, Sparkles } from 'lucide-react';
import ScientificScene from '../v2/ScientificScene';
import { EvidenceBadge, EmptyEvidenceState, LimitationPanel, MetricWithSource } from '../v2/EvidenceComponents';

const WORKFLOWS = [
  { icon: Dna, title: 'Explore a target', text: 'Connect variants, tissue expression, model evidence and provenance.', gene: 'TP53' },
  { icon: Database, title: 'Inspect live evidence', text: 'Open gold-backed genomic records without silent fixture substitution.', to: '/variants' },
  { icon: BookOpenText, title: 'Review knowledge', text: 'Ask questions grounded in allow-listed project evidence.', to: '/knowledge' },
];

export default function Discover() {
  const [query, setQuery] = useState('');
  const navigate = useNavigate();

  function submit(event) {
    event.preventDefault();
    const gene = query.trim().toUpperCase();
    navigate(gene ? `/variants?gene=${encodeURIComponent(gene)}` : '/variants');
  }

  return (
    <div className="v2-discover">
      <section className="v2-hero">
        <div className="v2-hero-copy">
          <div className="v2-eyebrow"><Sparkles size={14} aria-hidden="true" /> GenomeFlow evidence cockpit · V2 preview</div>
          <motion.h1 initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>From genomic evidence to reviewable target hypotheses.</motion.h1>
          <p className="v2-hero-lead">Start with a scientific question. Follow every result back to its dataset, transformation, model and limitation.</p>
          <form className="v2-search" onSubmit={submit} role="search">
            <Search size={20} aria-hidden="true" />
            <label className="sr-only" htmlFor="entity-search">Search gene or target</label>
            <input id="entity-search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search a gene or target, for example TP53" autoComplete="off" />
            <button type="submit">Explore evidence <ArrowRight size={16} aria-hidden="true" /></button>
          </form>
          <div className="v2-query-examples" aria-label="Example searches">
            <span>Try:</span>{['TP53', 'BRCA1', 'EGFR', 'KRAS'].map((gene) => <button key={gene} type="button" onClick={() => setQuery(gene)}>{gene}</button>)}
          </div>
        </div>
        <ScientificScene />
      </section>

      <section className="v2-trust-strip" aria-label="Platform evidence principles">
        <span><ShieldCheck size={16} aria-hidden="true" /> Research-only platform</span>
        <span><EvidenceBadge state="observed" /> Live results identify their source</span>
        <span><EvidenceBadge state="predicted" /> Predictions retain limitations</span>
        <span><EvidenceBadge state="hypothesis" /> Human review required</span>
      </section>

      <section className="v2-section" aria-labelledby="workflow-title">
        <div className="v2-section-heading"><div><span className="v2-kicker">Begin with intent</span><h2 id="workflow-title">Choose a research path</h2></div><p>Infrastructure remains available under Operations; scientific work starts here.</p></div>
        <div className="v2-workflow-grid">
          {WORKFLOWS.map(({ icon: Icon, title, text, gene, to }, index) => (
            <motion.button key={title} className="v2-workflow-card" type="button" onClick={() => navigate(gene ? `/variants?gene=${gene}` : to)} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: index * .06 }}>
              <span className="v2-workflow-icon"><Icon size={20} aria-hidden="true" /></span><strong>{title}</strong><span>{text}</span><span className="v2-card-action">Open workflow <ArrowRight size={14} aria-hidden="true" /></span>
            </motion.button>
          ))}
        </div>
      </section>

      <section className="v2-section" aria-labelledby="evidence-title">
        <div className="v2-section-heading"><div><span className="v2-kicker">Evidence state</span><h2 id="evidence-title">What this preview can prove</h2></div><p>No fixed scientific totals are presented as current results.</p></div>
        <div className="v2-metric-grid">
          <MetricWithSource label="Variant evidence" value="Available on query" state="observed" source="Live gold-backed variant API" freshness="Resolved at request time">Unavailable sources return an explicit empty state.</MetricWithSource>
          <MetricWithSource label="Tissue expression" value="Available by gene" state="observed" source="Live gold-backed expression API" freshness="Resolved at request time">Release and lineage remain visible with results.</MetricWithSource>
          <MetricWithSource label="Model output" value="Research only" state="predicted" source="Persisted model and evaluation artifacts" freshness="Promotion blocked">A prediction is not clinical or causal evidence.</MetricWithSource>
        </div>
        <LimitationPanel title="Research boundary">GenomeFlow organizes public genomic evidence and exploratory model output. It does not provide diagnosis, treatment, efficacy, safety or autonomous target-validation decisions.</LimitationPanel>
        <EmptyEvidenceState title="Literature intelligence is not active yet">PubMed, arXiv and Semantic Scholar content will appear only after source, attribution, deduplication and provenance gates pass.</EmptyEvidenceState>
      </section>
    </div>
  );
}
