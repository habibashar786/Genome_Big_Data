# V2.1 manual acceptance record — awaiting execution

Release reference: `evidence/local_compose_20261021/integration_receipt.json`.
Local portal: http://localhost:3000. Do not enter patient or private research data.

Reviewer: **not assigned**\
Reader/version: **not recorded**\
Browser/version: **not recorded**\
Execution date: **not performed**\
Decision: **pending**

| Journey | Expected observable result | Actual result / defect ID |
|---|---|---|
| Open Discover, use Tab and skip link | Link is announced, visible on focus and moves focus to main; navigation/main landmarks distinguishable | Pending |
| Enter TP53 and submit by keyboard | Gene query reaches Variant Explorer; loading is distinct from empty/error; result is readable | Pending |
| Open provenance and sort variants | Disclosure state, source, release/build distinction and unknown freshness are announced; sorting buttons/direction usable | Pending |
| Open Expression, compare two genes and expand table | Labels, comparison controls, table headers and values readable; missing evidence differs from zero | Pending |
| Run default research prediction | Pending/completion/error announcements understandable; submitted inputs and model output read without requiring gauge colours | Pending |
| Switch SHAP and LIME by keyboard | Active view announced through pressed state; signed contributions, unavailable state and limitations readable | Pending |
| Inspect Data Atlas and Knowledge Evidence | Sources, release gaps, terms notes, review blockers and citations can be located and understood | Pending |
| Check narrow viewport / zoom / reduced motion | Focus is visible and not obscured by bottom navigation; content usable without animation or chart-only evidence | Pending |

Record exact failures rather than marking a pass from the expected result.
Complete the remaining filtered-element/focus/hover contrast and second-browser
checks in the same release reference. Independent review must name reviewer,
artifact IDs, unresolved issues and approve/reject/request-changes decision.
