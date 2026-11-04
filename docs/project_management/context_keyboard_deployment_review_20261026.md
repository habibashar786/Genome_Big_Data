# Native keyboard/focus and localhost deployment review — 2026-10-26

**The existing gene-link gate remains blocked: 2,895/49,981 (5.79%) against 5%. SCI-01–SCI-06 remain unsigned; nine schedules remain paused.** No scientific activation, deployment, training or MLflow promotion occurred.

Use the [latest packet](evidence/context_keyboard_deploy_20261026/scientific_evidence_packet.json), [verified summary](evidence/context_keyboard_deploy_20261026/native/verification_summary.json) and [unsigned decision record](evidence/context_keyboard_deploy_20261026/decision_record.template.json). The previous security, browser audit and performance evidence remains chained and unmodified.

## Native keyboard findings and verification

Windows UIA continued reporting address-bar focus despite visible page focus. A review-only harness now records genuine trusted browser key/focus events, active DOM-node identity, status and busy state. It never moves focus and is excluded from the production entry point. Its observer records state transitions without reading user input values. A two-second page-two delay exists only in the separately launched loopback test service, with a zero default and a 3000ms upper bound. It is not production latency or performance evidence.

Initial typing with Narrator active did not reliably reach the form. Narrator was exited using its normal Caps Lock+Escape shortcut; the running-window inventory then showed no Narrator window. The successful sequence is **standard native Edge keyboard mode**, not combined Narrator-mode certification. Prior affirmative human speech feedback remains separate evidence.

The native sequence verified input → submit → scrollable table → Previous → Next, visible focus outlines, Enter submission, unavailable Previous not advancing the page, Next activation, Shift+Tab back to Previous, and Space returning to page one. The saved trace has 9 trusted key events in 30 records. The same Next DOM node stayed focused while busy/aria-disabled, with stale result content removed, then remained focused after showing 51 through 100 of 137. Observed pending interval was 2055.7ms. Captured offsets were 0, 0, 50, 0. The two offset-zero responses are retained and are consistent with the development StrictMode double effect; the initial verifier expected only three requests and was corrected to match the preserved evidence. Request start timestamps were not captured, so per-key network attribution and zero-duplicate-request claims are not made. The state trace confirms the unavailable boundary activation did not advance the page. Blocked/pending and scientific-unapproved state were retained.

This resolves the local standard-keyboard/focus evidence gap without relying on stale UIA focus metadata. Independent accessibility approval, required combined screen-reader-mode checks and broader application acceptance remain open. Runtime application code, final candidate images and prior accessibility repair are unchanged.

## Scoped deployment security

The user explicitly selected “Use localhost candidate checks; external security approval stays open.” On the same pinned, non-root, capability-free, read-only candidate pair, seven exact fixtures, 24 existing HTTP/security/cache cases and 11 additional negative cases passed. Additional probes cover dotfiles/encoded traversal, malformed JSON, a request above the proxy's 1MiB body boundary (413), TRACE rejection (405), overlong request-ID replacement and spoofed forwarding headers. These are scoped negative probes, not a penetration-test certificate or comprehensive secrets audit.

The first probe used `/knowledge/query` instead of the actual `/knowledge/ask`; its 404-versus-422 mismatch was a harness error. The endpoint was corrected and a new isolated run passed. The failed attempt and raw logs remain preserved. No application behavior was weakened to pass the checks.

The internal candidate uses HTTP and permits context reads without identity authentication; absence of HSTS on that local HTTP boundary was verified. It has no independently accepted edge rate limiter or managed-secret deployment. Those are recorded scope boundaries, not accepted external-release controls. External TLS/hostname/certificate chain, identity issuer/audience/roles, per-principal rate policies and persistence, managed secrets/rotation/fallback removal, network/audit policy and independent penetration review remain required before any exposure beyond localhost. Prior 28 API OS advisories and one frontend musl advisory still need supported remediation or qualified independent disposition. No new image scan or waiver is inferred.

Both isolated security attempts cleaned up their containers/networks, the test API/Vite servers are stopped and loopback listeners removed. Active service identities/start times, localhost-only bindings and all 100 live pins are unchanged. Nine schedules remain paused. No runtime application or image changes require claiming a fresh performance result; prior performance evidence retains its exact recorded configuration scope.

Independent SCI-01–SCI-06 and release decisions, approved-rule population QA, authorized migration/publication/rollback and explicit activation remain required before fresh quality → analytics → training → MLflow → final verification. Scheduling and model promotion require separate authorization.
