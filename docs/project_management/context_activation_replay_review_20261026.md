# Timestamped activation replay — 2026-10-26

**Gate blocked: 2,895/49,981 (5.79%) against 5%. SCI-01–SCI-06 unsigned; nine schedules paused.** No active rollout, scientific activation, training or model promotion occurred.

Use the [latest packet](evidence/context_activation_replay_20261026/scientific_evidence_packet.json), [timestamp correlation](evidence/context_activation_replay_20261026/timestamp-correlation.json), [finding dispositions](evidence/context_activation_replay_20261026/review_findings.json) and [unsigned decision template](evidence/context_activation_replay_20261026/decision_record.template.json). Prior evidence remains sealed and chained.

## What the replay established

The versioned review-only recorder captured wall-clock/performance timestamps, activation/key events, active-node identity, page-wide focus transitions and request timing. Native actions have separate start/end timestamps. Local snapshots were automatically saved, preserving evidence even after route changes. Narrator was observed running.

The initial screenshot showed a separate training-lab page while UIA described GenomeFlow. No input was sent to that surface. Explicitly activating the returned GenomeFlow Edge window restored a matching screenshot, local URL and recorder version. This is evidence of a capture/foreground inconsistency; it does not by itself explain all prior navigation. The unrelated screenshot was not saved into the evidence packet.

In the verified window, Tab reached Submit. One trusted Enter down/up sequence produced exactly one recorded submit-button activation and one submit event. Two near-simultaneous offset-zero requests followed, consistent with the development StrictMode effect; these are retained, not mistaken for two user activations.

The result appeared, then actual DOM focus moved from Submit to the skip link 458ms later, 941ms after the preceding native action ended. The next recorded Tab was issued 19.298s after that reset and moved from Skip to Discover. The page subsequently navigated to Discover. Therefore the observed Tab was acting on an already-changed focus position; this replay does not show a table-to-pagination Tab-order defect. The actor causing the intervening focus reset and later activation is still unassigned. Correlation windows are diagnostic aids, not proof that Narrator, the application, a human or the input tool caused an event.

## Findings and next controlled test

A11Y-COMBINED-01 is narrowed to an intervening focus-reset problem and remains open. A11Y-COMBINED-02, the earlier extra page advance, remains open: this replay navigated away before a controlled pagination comparison, so no clean negative reproduction is claimed.

The recorder was broadened again to include all app link/button activations, root key events, window focus/blur and visibility changes. Version v3 syntax passed and a local v3 snapshot was saved. A controlled native v3 input sequence was not completed. An idle keyboard/mouse interval was requested to isolate external input; no availability reply was received during the run, so further dependent native input was not issued while waiting. No Computer Use safety stop occurred in this attempt.

No application focus override or debounce was added without a demonstrated application cause. These changes affect only the isolated review harness, not the production entry point or final runtime images. Complete the controlled v3 replay during an idle-input interval, compare normal Narrator activation with documented pass-through, and obtain independent accessibility acceptance. Preserve the original human listening report and all prior anomalous traces.

Temporary API/Vite servers are stopped, active service identities/images/start times and all 100 live pins are unchanged, and nine schedules remain paused. Narrator remains available for user cleanup if still running. The 29 OS advisories, external deployment security, independent performance and scientific approvals remain open under the existing evidence chain. Keep the current gate blocked until independent decisions, release QA and explicit activation requirements are met.
