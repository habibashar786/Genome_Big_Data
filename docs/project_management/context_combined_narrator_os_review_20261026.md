# Combined Narrator/keyboard and OS advisory review — 2026-10-26

**Existing gate blocked: 2,895/49,981 (5.79%) against 5%. SCI-01–SCI-06 unsigned; nine schedules paused.** No activation, active deployment, training or model promotion occurred.

The [latest packet](evidence/context_combined_os_20261026/scientific_evidence_packet.json) chains preserved prior evidence. Start with [combined findings](evidence/context_combined_os_20261026/combined_findings.json), the [29-advisory queue](evidence/context_combined_os_20261026/os-advisory-review-queue.json) and the [unsigned decision record](evidence/context_combined_os_20261026/decision_record.template.json).

## Combined validation: useful evidence, acceptance still open

Narrator was observed running before and during the native Edge sequence. Tab reached Submit and the source table; keyboard submission worked. The initial next Tab moved to the skip link rather than pagination (A11Y-COMBINED-01). Using the officially documented [Narrator+3 pass-through command](https://support.microsoft.com/en-us/accessibility/windows/narrator/appendix-b-narrator-keyboard-commands-and-touch-gestures), table-to-pagination Tab worked. Narrator remained running. The same Next DOM node retained focus while aria-busy/aria-disabled during the two-second test-only delay, stale results were hidden, and the final status showed 51 through 100 of 137. Reverse Tab reached Previous and Space returned from page three to page two.

The user reported “Heard all; I did not press navigation keys.” This is positive listening feedback, retained verbatim. However, an additional advance to page three occurred while the tool reported window input (A11Y-COMBINED-02). The user denies navigation input. The preserved trace has offsets 0, 0, 50, 100, 50; the source of the extra activation is not established. No clean end-to-end or independent combined acceptance is claimed. Scan-mode behavior is a plausible contributor, not a proven cause; [Microsoft's scan-mode documentation](https://support.microsoft.com/en-US/accessibility/windows/narrator/chapter-3-using-scan-mode) is retained as context. No scan-mode preference was changed.

The initial harness captured seven trusted page key events and focus/state changes, but Narrator primary activation need not produce a page keydown. Added activation/keyup events and request timestamps to the review-only harness for attribution. JavaScript syntax passed. The new native replay could not run: Computer Use stopped because it could not confidently verify the current Edge URL for policy enforcement. All UI interaction stopped; no workaround was attempted. The initial executed harness and its trace are preserved separately from the revised, not-yet-replayed harness. Runtime application code and candidate images were not changed to hide the findings.

## OS review: all findings retained

Fresh unfiltered Docker Scout 1.26.0 scans of exact candidates report 28 API OS advisories across 13 packages (one high, one medium, 26 low), plus one frontend musl advisory of unspecified severity. Every advisory has an unsigned review row containing its package, candidate image, range, scanner fix version and vendor reference. None is suppressed or accepted automatically.

Disposable supported-repository checks completed. Debian offered zero upgrades. Alpine still offers musl 1.2.6-r3 while the scanner names r6 fixed for CVE-2026-107891. The vendor advisory page could not be retrieved through the web tool; this does not invalidate the finding. The [Debian zlib tracker](https://security-tracker.debian.org/tracker/CVE-2026-85091) still marks trixie vulnerable, while its description identifies a different upstream affected range. Qualified applicability review or supported vendor remediation is required. No unstable packages were mixed into the runtime, no risk waiver was signed and no active image was patched.

## Remaining action and decisions

Resolve both combined-mode findings using the timestamped activation harness and an independent accessibility review. Qualified security reviewers must adjudicate the 29 OS rows, including the zlib range discrepancy and musl fix availability, or require supported remediation. External TLS/identity/rate-limit/secrets acceptance remains open under the user's localhost-only scope. Scientific decisions, independent performance acceptance, authorized migration/publication/rollback and explicit activation remain required before any fresh pipeline/training/MLflow verification or separate schedule/promotion authorization.

Temporary API/Vite services are stopped; active services/images/start times and all 100 live pins are unchanged. Nine schedules remain paused. Narrator was left running because the safety stop prevented UI cleanup; the user can exit with Windows+Ctrl+Enter. Preserve the gate as blocked throughout.
