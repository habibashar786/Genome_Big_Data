# Background security review — 2026-10-26

**The existing gate remains blocked: 2,895/49,981 (5.79%) against 5%.** SCI-01–SCI-06 are unsigned, the draft contract is inactive and all nine fresh schedules remain paused. Native Edge/Narrator validation stays pending while the user works in other windows. No desktop input, active deployment, model training or promotion occurred.

## Finding addressed

SEC-CACHE-01: the expanded boundary probes reproduced a frontend 405 response without Cache-Control. The nginx document location now uses a status-aware header on every response: successful/304 documents retain no-cache and errors receive no-store. Asset caching is unchanged. The original failure is preserved, rather than overwritten.

A separate candidate `genomeflow-context-frontend:cache-errors-20261026` adds one configuration layer to the prior frontend. All 29 static UI files are byte-for-byte identical. Exact image IDs are recorded in the packet. The candidate was tested with non-root execution, a read-only root filesystem, dropped capabilities and no-new-privileges on an internal network with no published ports.

The corrected rehearsal passed 29 expanded boundary checks, 11 existing negative probes, seven exact fixtures and 24 HTTP/cache checks. These cover trusted/untrusted Host handling, allowed/denied/null Origin preflight, read-only context methods, bounded query input, JSON validation, absent API docs/review sink, excluded review recorder, missing source maps, single security/cache headers and the repaired 405 policy. CORS is not authentication; unauthenticated internal context reads remain an explicitly measured boundary, not external deployment acceptance.

## OS findings and independent decisions

Fresh unfiltered Docker Scout scans of the API and fixed frontend retain 29 OS findings: one high, one medium, 26 low and one unspecified. The supported Debian repository simulation offers zero upgrades. Alpine still offers musl r3 while the scanner names r6 fixed. No unsupported repository mixing, risk waiver or suppression was applied.

The [Debian zlib tracker](https://security-tracker.debian.org/tracker/CVE-2026-85091) still labels trixie vulnerable while describing an upstream affected range beginning after the candidate's Python zlib runtime 1.3.1. The linked upstream introduction/fix provide more evidence for qualified source/backport and exposure review, not grounds for automatic dismissal. The [Debian tar tracker](https://security-tracker.debian.org/tracker/CVE-2025-45582) notes disputed upstream behavior. A 47-file candidate first-party import inventory found no tarfile import; transitive/native exposure was not excluded. The Alpine vendor page and linked GNU discussion could not be retrieved; their absence is not evidence of safety.

The unsigned queue retains every finding. Independent reviewers must adjudicate all 29 rows or require supported remediation. External HTTPS/identity/rate-limit/secrets/network/audit acceptance, exact-artifact performance acceptance, native accessibility acceptance and SCI-01–SCI-06 remain open. Explicit migration/release/activation requirements remain in force. The prior six-case headless keyboard replay does not close the native findings.

All rehearsal containers were removed. Active service IDs/images/start times, 100 live data pins and paused schedule state were verified unchanged. No user browser or desktop focus was used.

Evidence: [packet](evidence/context_background_security_20261026/scientific_evidence_packet.json), [finding dispositions](evidence/context_background_security_20261026/finding_dispositions.json), [fresh advisory queue](evidence/context_background_security_20261026/os-review/fresh-os-advisory-review-queue.json), [unsigned decisions](evidence/context_background_security_20261026/decision_record.template.json), [prior background replay](context_background_replay_review_20261026.md).
