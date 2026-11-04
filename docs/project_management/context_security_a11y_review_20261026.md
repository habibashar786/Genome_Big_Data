# Security and native accessibility review — 2026-10-26

**The existing gene-link gate remains blocked: 2,895/49,981 (5.79%) against 5%. SCI-01–SCI-06 remain unsigned and nine fresh schedules remain paused.** No active deployment, scientific activation, training or MLflow promotion occurred.

Use the [latest packet](evidence/context_security_a11y_20261026/scientific_evidence_packet.json), [unsigned decision template](evidence/context_security_a11y_20261026/decision_record.template.json) and [security decisions](evidence/context_security_a11y_20261026/initial-and-native/security-decisions-required.json). All earlier evidence, including the completed candidate performance soak, remains chained and unmodified.

## Findings addressed

CI-SEC-01: the repository's high/critical Trivy configuration excluded unfixed advisories. `ignore-unfixed` is now false; YAML was parsed and checked. No CI workflow run is claimed, and no waiver was added.

SEC-RUNTIME-01: the prior frontend rehearsal used nginx's default root identity/capabilities. Both initial and rebuilt candidates were exercised in isolation with UID/GID 101, all capabilities dropped, no-new-privileges, read-only root and temporary writable runtime directories. `/proc/1/status` confirmed UID 101, zero effective capabilities and NoNewPrivs=1. Seven exact API fixtures and 24 HTTP/security/cache cases passed on each pair. The final [Compose candidate](evidence/context_security_a11y_20261026/final-candidate/compose.json) binds exact image IDs. This hardening is a reviewed candidate override, not an active deployment or a changed image-default user. The harmless nginx warning about its root-only user directive is retained.

A11Y-PAG-01: native Edge's full-page audit found an untyped labelled pagination div. Added `role="group"` and a named-group regression assertion. All 49 frontend tests pass. Native Edge exposes the named group. The final application-scope audit, with the independently scrollable sidebar logo revealed, has zero violations and zero incomplete checks. The earlier obscured-logo contrast check and full-page findings are preserved. The two full-page violation categories originate in extension-injected controls/images; user extensions were not altered. Application-scope success is not a clean whole-browser or independent WCAG certification.

## Native listening and limits

Native Edge accepted 15592 and displayed blocked/pending plus 1 through 3 of 3; 3572 pagination displayed 51 through 100 of 137 with blocked/pending status, and pagination controls remained mounted while loading. Those cases preceded the later semantic group-role repair; 3572 page one and application audit were verified after repair. The user replied “I can listen now” and “yes” to the requested announcement checks. Both responses and the question are preserved verbatim. This is affirmative human listening feedback, not an itemized transcript or independent approval. Native UIA focus repeatedly reported the address bar despite page actions, so reliable native keyboard/focus acceptance remains open. No Computer Use safety stop occurred in this attempt.

37 targeted API/context tests passed in host Python 3.14 with unrelated pytest auto-plugins disabled. The initial sandbox attempt stalled and was stopped. Host tests emitted existing dependency/deprecation and scikit-learn 1.7.2 versus artifact 1.9.1 compatibility warnings; they do not qualify host inference. The isolated API uses the unchanged locked candidate with scikit-learn 1.9.1, and exact context fixtures passed. No host package or persisted model was changed.

## Security decisions still open

The rebuilt frontend's unfiltered Docker Scout scan still has one musl advisory (CVE-2026-107891). The unchanged API image retains the earlier 28 OS advisories, including high zlib. Earlier October 26 supported-repository checks reported zero Debian upgrades and only musl 1.2.6-r3. No applicability finding or security exception is signed. Docker Scout candidate metadata transmission was previously explicitly authorized. No new full-repository secret scan, penetration test, TLS/auth/rate-limit or secret-manager validation is claimed.

Live port mappings were verified loopback-only; `.env` is git-ignored, which is not a comprehensive secret audit. Public exposure remains blocked pending approved TLS/certificate/trust-chain evidence, identity issuer/audience/role rules, per-principal rate budgets/persistence/bypass tests, managed secrets/rotation/fallback removal, network and audit retention controls, and independent security review. Reviewer identities, exact deployment and acceptance decisions remain unassigned.

Both isolated stacks/networks and API/Vite loopback servers are stopped. All 100 live pins, active service identities/start times and paused schedules were verified unchanged. The prior performance soak applies to its recorded frontend/configuration; the new role/non-root candidate has compatibility validation but no repeated soak or independent performance acceptance. All scientific and release approvals remain required before authorized migration/publication/rollback, explicit activation and fresh quality → analytics → training → MLflow → final verification. Scheduling and promotion require separate authorization. Narrator was already running and is left for the user to exit if desired (Windows+Ctrl+Enter).
