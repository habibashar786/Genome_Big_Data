# V2.1 evidence-safe UX foundation — slice 1

Status: complete  
Date: 2026-10-18  
Rollback baseline: `950f5ed`

## Delivered

- Reusable `ProvenanceDrawer` with source, artifact, release, run/lineage,
  freshness and research disclaimer fields.
- `FreshnessBadge` states for current, stale and unknown evidence.
- Reusable `LimitationPanel` and `ConflictPanel` components.
- Live Variant Explorer and Expression routes now use the same inspectable
  provenance presentation.
- Discover now exposes its research boundary as a persistent limitation panel.
- Mobile provenance layouts collapse to a readable single column.

No API contract, scientific value, dataset, model or promotion state changed.

## Verification

| Check | Result |
|---|---|
| Oxlint | Pass |
| Vitest | 6/6 pass |
| Production build | Pass |
| New component semantics | Text labels accompany all colors/icons |
| Rollback | Restore commit `950f5ed` or disable V2 with `VITE_V2_UI_ENABLED=false` |

## Slice 2: information architecture

Status: complete

- Added stable routes for Data Atlas, Targets, Findings, Literature, Models and
  Operations.
- Reorganized V2 navigation around the scientific workflow while preserving all
  V1 routes as compatibility destinations.
- Each new workspace states its scope and maturity, then links only to existing
  live tools. Planned literature and synthesis integrations are not represented
  as live data.
- Added compact, horizontally scrollable bottom navigation for small screens.

Verification: Oxlint passed, Vitest passed (6/6), production build passed, and
`git diff --check` passed.

## Next V2.1 slice

Connect Data Atlas to the live dataset inventory and add explicit loading,
empty, degraded, and unavailable states using the existing API contracts.
