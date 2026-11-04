# V2.1 accessibility and mobile review

Date: 2026-10-19\
Status: implementation checks passed; gate decision pending

## Changes and purpose

- Added a skip-navigation link and focusable main landmark. Route changes focus
  main and reset scrolling so a new workspace opens at its beginning.
- Named primary navigation and replaced click-only variant sort headings with
  keyboard buttons and ascending/descending `aria-sort` states.
- Associated prediction form labels with inputs and named the knowledge input.
- Raised shared muted text to `#94a3b8`; expression chart tick labels use the
  same readable color. Shared foreground/background token pairs meet 4.5:1.

## Verification

| Check | Result and scope |
|---|---|
| Frontend tests | 31/31 pass |
| Structural axe scans | Discover, Data Atlas, variants, expression, five V2 workspace hubs, prediction form, evaluation unavailable, knowledge unavailable, Pipeline and About |
| Keyboard | Gene sorting changes direction; skip link focuses main; expression table opens using Enter; existing search/retry tests pass |
| Contrast | 12 shared text/surface token combinations meet WCAG normal-text AA 4.5:1 |
| Mobile Atlas | 390px viewport, document width 384px; four source cards; readable wrapped metadata and fixed bottom navigation |
| Mobile Expression | 390px viewport; unavailable state is explicit; retry recovered live evidence; 15-row text table opens by keyboard; document width 384px after recovery |
| Mobile Discover | 390px viewport, document width 384px; search, evidence labels and navigation present |
| Route transition | Browser observed `/data`, scrollY 0 and focused main-content |
| Lint/build | Oxlint clean; Vite production build passes |

Screenshots in `evidence/v2-accessibility/`:

- `atlas-mobile.png`
- `expression-mobile-unavailable.png`
- `expression-mobile-table.png`
- `discover-mobile.png` (captured while scrolled; navigation scroll reset was
  subsequently fixed and verified separately)

## Boundaries and remaining review

These are local source-preview results, not a Docker rollout or accessibility
certification. jsdom axe scans exclude color contrast and mock chart rendering.
The contrast regression test covers solid shared palette pairs, not every
gradient, translucent badge, chart, hover state or generated prediction view.
The test run emits a jsdom canvas-support notice; no tests fail.

Screen-reader testing, complete rendered contrast scanning, additional viewport
sizes/cross-browser checks, generated ML/XAI result accessibility and independent
gate review remain. The expression request timed out once before retry recovered;
latency remains an operational observation rather than an availability pass.

The existing Docker application was not rebuilt. No source data, model,
evaluation metric or API contract changed in this slice. Rollback consists of
reverting this slice's frontend changes and rebuilding the prior frontend.
