import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';
import { EmptyEvidenceState, EvidenceBadge, MetricWithSource, ProvenanceSummary } from './EvidenceComponents';

describe('evidence presentation contracts', () => {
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
});

