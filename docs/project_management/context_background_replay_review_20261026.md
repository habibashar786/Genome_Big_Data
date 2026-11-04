# Background activation validation — 2026-10-26

The existing gene-link gate remains blocked: 2,895/49,981 (5.79%) against 5%. SCI-01–SCI-06 are unsigned, the draft contract is inactive and nine fresh schedules remain paused.

Six isolated headless Chrome cases passed: three Enter and three Space pagination activations. Each case checked input → Submit → table → Previous → Next keyboard order, focus remaining on Submit for three seconds after results, focus retention on Next while loading, and a repeated key activation during a review-only 750ms page delay. Every case made exactly one offset-50 request and no offset-100 request, remained on the Variants route and retained the blocked/pending status. No page JavaScript errors were observed. Wall-clock action intervals and v3 browser traces are retained.

This did not reproduce the focus reset or extra page advance, and does not establish their cause or close A11Y-COMBINED-01/02. The browser was headless, without Narrator or native desktop input. Headless Edge exited before connecting on both initial and escalated launch attempts; the successful browser identity is recorded in the replay JSON. The native Edge/Narrator replay stays pending as requested while the user works in other windows.

No application focus override, debounce, production change or scientific activation was made. The loopback servers were stopped. All 100 live file pins, active container identities/images/start times and paused schedule state were verified unchanged. Existing OS advisory dispositions, external deployment security and independent performance/scientific/accessibility acceptance remain open.

Evidence: [packet](evidence/context_background_replay_20261026/scientific_evidence_packet.json), [case results and action timestamps](evidence/context_background_replay_20261026/headless-replay.json), [finding dispositions](evidence/context_background_replay_20261026/review_findings.json). Prior native findings remain in the [timestamped review](context_activation_replay_review_20261026.md).
