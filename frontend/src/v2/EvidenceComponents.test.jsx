import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';
import { ConflictPanel, EmptyEvidenceState, EvidenceBadge, FreshnessBadge, LimitationPanel, MetricWithSource, ProvenanceDrawer, ProvenanceSummary } from './EvidenceComponents';
import { ReviewStatus } from './EvidenceComponents';

describe('evidence presentation contracts', () => {
  it('keeps review states explicit and never infers promotion from a technical pass', () => {
    for (const [status, label] of [['passed', 'Technical review passed'], ['blocked', 'Review blocked'], ['failed', 'Review failed'], ['pending', 'Review pending'], ['unavailable', 'Review status unavailable']]) {
      const markup = renderToStaticMarkup(<ReviewStatus status={status} evidence="Recorded review evidence" />);
      expect(markup).toContain(label);
      expect(markup).toContain('Recorded review evidence');
      expect(markup).toContain('does not establish scientific validity');
    }
    expect(renderToStaticMarkup(<ReviewStatus status="unknown" />)).toContain('Review status unavailable');
  });
  it('renders each scientific state as visible text rather than color alone', () => {
    for (const [state, label] of [
      ['observed', 'Observed'],
      ['literature', 'Literature-supported'],
      ['predicted', 'Model-predicted'],
      ['hypothesis', 'Hypothesis'],
      ['conflicting', 'Conflicting'],
      ['missing', 'Missing'],
      ['blocked', 'Blocked'],
    ]) {
      expect(renderToStaticMarkup(<EvidenceBadge state={state} />)).toContain(label);
    }
  });

  it('keeps value, source and freshness together', () => {
    const markup = renderToStaticMarkup(
      <MetricWithSource label="Variant evidence" value="Available on query" source="Live variant API" freshness="Request time">No fixture substitution.</MetricWithSource>,
    );
    expect(markup).toContain('Variant evidence');
    expect(markup).toContain('Available on query');
    expect(markup).toContain('Live variant API');
    expect(markup).toContain('Request time');
    expect(markup).toContain('No fixture substitution.');
  });

  it('renders provenance fields and an explicit empty state', () => {
    const provenance = renderToStaticMarkup(<ProvenanceSummary source="ClinVar" release="2026-09" run="run-42" />);
    expect(provenance).toContain('ClinVar');
    expect(provenance).toContain('2026-09');
    expect(provenance).toContain('run-42');

    const empty = renderToStaticMarkup(<EmptyEvidenceState title="Not available">No substitute was generated.</EmptyEvidenceState>);
    expect(empty).toContain('role="status"');
    expect(empty).toContain('No substitute was generated.');
  });

  it('renders inspectable provenance, freshness, limitations and conflicts', () => {
    const drawer = renderToStaticMarkup(<ProvenanceDrawer source="ClinVar" artifact="gold/variants.parquet" release="GRCh38" run="run-42" timestamp="2026-10-18" disclaimer="Research use only." />);
    expect(drawer).toContain('<details');
    expect(drawer).toContain('Evidence provenance');
    expect(drawer).toContain('gold/variants.parquet');
    expect(drawer).toContain('Research use only.');
    expect(drawer).toContain('Freshness unknown');
    expect(drawer).not.toContain('Current');
    expect(renderToStaticMarkup(<FreshnessBadge state="stale" />)).toContain('Stale');
    expect(renderToStaticMarkup(<LimitationPanel>Not clinically validated.</LimitationPanel>)).toContain('Not clinically validated.');
    expect(renderToStaticMarkup(<ConflictPanel>Sources disagree.</ConflictPanel>)).toContain('Sources disagree.');
  });
});
