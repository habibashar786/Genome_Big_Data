# V2-UI-001 implementation evidence

Status: implemented development slice; not deployed to the Docker frontend  
Date: 2026-10-17

## Delivered

- Feature-flagged Discover page. `VITE_V2_UI_ENABLED=false` restores the legacy
  Overview without changing any API.
- Semantic evidence states with visible text and icons: Observed,
  Literature-supported, Model-predicted, Hypothesis, Conflicting, Missing and
  Blocked.
- Reusable evidence metric, provenance and explicit-empty-state components.
- Motion preference provider with Full, Reduced, Focus and Static modes. The
  operating-system reduced-motion preference overrides Full mode.
- SVG DNA/cell scientific scene labelled as illustrative; it contains no
  patient sequence or synthetic scientific result.
- Question-first gene search handing off to the existing live Variant Explorer.
- Route-level lazy loading and an accessible loading state.
- Corrected fixed-sidebar shell sizing for desktop and mobile.

## Verification

| Check | Result |
|---|---|
| Oxlint | Pass, zero warnings |
| Vite production build | Pass |
| Dependency audit | 0 vulnerabilities reported by npm |
| Initial JS chunk | Reduced from about 872.60 kB to 260.39 kB through route splitting |
| Desktop visual inspection | Pass after correcting zero-width main-content defect |
| Mobile inspection at 390 x 844 | Pass; no horizontal overflow; sidebar intentionally hidden |
| Motion control | Static selection sets the document motion mode and persists locally |
| Search handoff | `BRCA1` opens `/variants?gene=BRCA1` and the live query returns BRCA1 evidence |
| Browser console | No warnings or errors on Discover inspection |
| Legacy Docker UI | Unchanged on port 3000; new source preview verified separately on port 5173 |

## Cause and effect observed

- Route lazy loading reduced the initial bundle and removed the Vite large
  initial-chunk warning.
- Browser visual QA found a shell defect that static compilation did not find;
  changing the shell from a grid-plus-margin combination to a fixed-sidebar
  layout restored the full content width.
- Query-string initialization connected the new Discover search to a real live
  evidence route without creating a parallel search implementation.

## Open before V2.1 gate approval

- Run formal axe/WCAG scans and keyboard-only journey testing.
- Capture Lighthouse/Core Web Vitals on the agreed reference machine.
- Add visual-regression image baselines to CI.
- Replace the sidebar's fixed API/test/version footer with live platform status.
- Rebuild the Docker frontend only after the V2.0 evidence packet and rollback
  reference are approved.

