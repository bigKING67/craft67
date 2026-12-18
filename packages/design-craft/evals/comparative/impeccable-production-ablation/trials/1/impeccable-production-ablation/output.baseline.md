# Inventory editor — production readiness audit

**Verdict: Not production-ready as described.** Silent save failures, unsafe drawer dismissal, missing recovery states, and unbounded rendering create material risks to inventory integrity and operator productivity.

**Scope:** Read-only assessment of the supplied source and product description. No files changed or runtime measurements performed. Performance, visual behavior, and assistive-technology outcomes remain unverified.

## 1. Recommended sequencing

| Phase | Objective | Exit condition |
|---|---|---|
| 1. Audit | Establish workflow invariants, identify defects, and capture performance and usability baselines. | Reproducible scenarios and agreed acceptance criteria. |
| 2. Harden | Protect edits, handle failures, enforce permissions, and restore essential accessibility and responsive behavior. | Critical workflows survive failure, interruption, and keyboard-only operation. |
| 3. Optimize | Address measured rendering, filtering, image, and interaction bottlenecks. | Representative workloads meet agreed performance budgets without correctness regressions. |
| 4. Polish | Refine hierarchy, density, feedback, motion, truncation, and interaction consistency. | Existing design-system conventions hold across supported states and viewports. |
| 5. Validate | Repeat baseline scenarios, review regressions, and stage deployment. | Release gates pass and rollback is available. |

Accessibility and data-loss prevention are hardening requirements, not optional visual polish. Establish measurements before optimizing; do not defer obvious correctness fixes while waiting for profiling.

## 2. Prioritized findings

**Evidence:** Confirmed = directly supported by supplied facts. Risk = plausible runtime consequence requiring verification. Unknown = behavior not established by the supplied material.

| Priority | Finding and source evidence | Production consequence |
|---|---|---|
| **P0** | **Silent save failure — confirmed.** `catch {}` discards errors; `setSaving(false)` follows both outcomes. | Operators cannot reliably distinguish persistence from failure. Incorrect inventory and unnoticed lost edits are credible risks. |
| **P0** | **Unprotected edit lifecycle — confirmed.** Escape closes the drawer during a pending save; no conflict or recovery state is represented. | Draft loss, stale overwrites, and ambiguous completion are risks. Whether unmount actually destroys drafts needs verification. |
| **P0 conditional** | **Write authorization — unknown.** Permission-specific affordances are unspecified; 401/403 states are absent. | Verify server-side authorization before release. Actual unauthorized writes would be a blocker; missing UI affordances alone do not prove a security defect. |
| **P1** | **Save concurrency — confirmed implementation limitation.** One Boolean represents all saves. | If requests overlap, an earlier completion can clear the pending indicator prematurely; response ordering may corrupt displayed state. |
| **P1** | **Incomplete failure and batch workflows — confirmed.** No retry, offline, timeout, throttling, conflict, or partial-success handling. | Operators may repeat completed operations or abandon unresolved products. |
| **P1** | **Drawer interaction and keyboard access — confirmed/unknown.** No focus containment or background isolation; icon-only actions; `outline: none`. Accessible names and replacement focus styles are unspecified. | Keyboard disorientation, accidental background edits, and inaccessible controls are risks. |
| **P1** | **Unbounded rendering — confirmed.** All 10,000 rows mount; filtering runs synchronously per keystroke. | Input delay, expensive commits, memory pressure, and scroll instability are likely; magnitude is unmeasured. |
| **P1** | **Tablet layout constraints — confirmed.** Page minimum is 1180px; drawer is fixed at 520px and `100vh`. | Horizontal overflow, obscured controls, and unreachable drawer actions are risks on constrained viewports. |
| **P1** | **Hostile data and image handling — confirmed.** Long names, absent prices/images, expanded translations, 8MB images, and unreserved dimensions. | Ambiguous data, clipped actions, layout movement, and upload or decode delays. |
| **P2** | **Indistinguishable collection states — confirmed.** Loading produces a blank body; empty results are not represented. | Users cannot distinguish loading, no inventory, no matches, or failure. |
| **P2** | **Overbroad motion — confirmed.** Rows and drawer transition `all 300ms ease-in`; reduced-motion behavior is unspecified. | Unintended animation, sluggish feedback, and avoidable rendering work are risks. |
| **P3** | **Presentation consistency — requires visual review.** Dense rows, truncated names, small icon controls, and status feedback need inspection together. | Potential scanning friction and inconsistent perceived affordances. Preserve the existing visual language. |

P0 blocks release; P1 is required for supported production workflows; P2 should be resolved during hardening and polish; P3 is refinement after functional gates pass.

## 3. Concrete remediation

### A. Save integrity and recovery

Replace the undifferentiated saving Boolean with explicit, product-scoped lifecycle state:

`clean → dirty → saving → saved | failed | conflict | outcome unknown`

- Maintain a draft independently of the last server-confirmed product. Capture the submitted revision and request identity.
- Mark changes saved only after confirmation for the applicable revision. Edits made during a request must remain dirty.
- Serialize or coalesce autosaves per product; prevent stale responses from replacing newer edits. Use server-supported version checks for concurrent writers.
- Distinguish saving, saved, unsaved, failed, and uncertain outcomes using persistent, accessible status text.
- On dismissal, preserve pending work or present an explicit, safe decision. Escape must follow the same policy as Close. Do not silently discard edits or create a keyboard dead end.
- Keep drafts available through recoverable failures and reauthentication, subject to data retention requirements. Do not assume local storage is appropriate.
- Reconcile uncertain writes before retrying; use idempotency support where available. Aborting a client request does not establish that the server cancelled it.

### B. Failure-state coverage

| Condition | Required behavior |
|---|---|
| Initial loading | Show stable table structure, reserved row space, and a loading announcement. |
| Filter refresh | Retain previous results where appropriate, visibly mark them as updating, and prevent stale responses winning. |
| Empty inventory / no matches | Distinguish the two; offer relevant permitted actions or clear filters. |
| 401 | Preserve the draft, request reauthentication, then revalidate before resuming. |
| 403 | Explain the restriction, stop unauthorized actions, and refresh effective permissions. |
| 409 | Preserve the draft and expose current server values for review or reconciliation; never silently overwrite. |
| 429 | Respect `Retry-After` when supplied; avoid retry storms and communicate the wait. |
| 500 / timeout / offline | Preserve work, explain the failure, expose recovery, and distinguish known failure from uncertain completion. |
| Partial batch failure | Report succeeded, failed, and unresolved counts; retain failed selections and retry only eligible unresolved items. |

Define whether “select all” means the visible page or every matching product. Bind bulk actions to stable product IDs or a validated query snapshot, not row positions. Clearly communicate selection changes after filtering.

### C. Responsive layout and hostile data

- Replace the page-wide minimum width with a fluid shell. Contain necessary horizontal scrolling within the table region, keeping filters and drawer controls reachable.
- Preserve desktop column hierarchy. At tablet widths, prioritize identification, selection, price, and actions; retain access to secondary data without hiding essential information.
- Use flexible grid tracks such as `minmax(0, 1fr)` and appropriate `min-width: 0` on children. Test fixed columns against actual translated content.
- Constrain drawer width to available space, use dynamic viewport height with a fallback, and provide internal scrolling with reachable actions and safe-area accommodation.
- Keep truncation where density requires it, but provide the full product name through a keyboard- and touch-accessible detail path. Do not rely exclusively on hover or `title`.
- Test 1- and 200-character names, unbroken strings, mixed scripts, and labels expanded by 60%. Allow control groups to wrap rather than overlap.
- Represent missing prices explicitly, distinct from zero. Format valid values using the product’s currency and locale.
- Reserve image geometry with dimensions or aspect ratios. Provide stable missing/broken-image fallbacks and appropriate alternative text.
- Serve appropriately sized thumbnails; defer offscreen image loading. Validate upload size/type against actual service limits, show progress and actionable errors, and preserve the existing image until replacement succeeds.

### D. Accessibility and interaction

- Decide whether the drawer is modal. If modal, provide dialog semantics, an accessible title, initial focus, contained Tab navigation, inert background content, and focus restoration. If intentionally nonmodal, preserve explicit navigation between regions instead of trapping focus.
- Give Save and Close meaningful accessible names and discoverable labels/tooltips. Differentiate disabled, pending, and unavailable actions.
- Restore clearly visible `:focus-visible` indicators with adequate contrast; ensure focused controls are not obscured by sticky regions.
- Increase effective hit areas where practical, especially for tablet use. A 28px control is not automatically a target-size conformance failure.
- Prefer native table and checkbox semantics where compatible with the existing workflow. Associate headers, label row selections, expose mixed selection, and announce bulk counts.
- Use polite live status for autosave and loading; reserve urgent announcements for actionable failures. Associate field errors with their controls.
- Respect reduced-motion preferences and ensure no essential feedback depends on motion or color alone.

### E. Performance and polish

1. Profile initial mount, filtering, selection, drawer opening, autosave updates, and scrolling separately.
2. Bound mounted rows through existing pagination or windowing capabilities. Preserve selection, stable IDs, focus, scroll position, and accessible row context.
3. Separate transient filter input from expensive result calculation. Consider cached normalized search values, deferred updates, or debouncing according to measured cost; reject obsolete results.
4. Isolate drawer and save-status updates from table rendering. Check prop stability and commit costs before applying memoization broadly.
5. Reduce image transfer and decoding work through thumbnail sizing and reserved geometry. Avoid decoding full-resolution uploads for every row.
6. Replace `transition: all` with explicit properties and existing motion tokens. Prefer transform/opacity for drawer motion where suitable; avoid animating routine row geometry.
7. Align loading, error, saved, hover, selected, disabled, and focus treatments with existing design-system components. Avoid changing row density or workflow merely for novelty.

## 4. Static signals versus contextual judgment

| Static signal | What is decisive | What still requires context |
|---|---|---|
| Empty `catch` | Save errors are discarded in the supplied implementation. | Actual server persistence and any external recovery mechanism. |
| 10,000 mapped rows | Rendering is unbounded in this component. | Actual frame time, memory, React commit cost, and best mitigation. |
| `outline: none` | The default outline is suppressed. | Whether another visible focus treatment exists and meets requirements. |
| 28px icon buttons | Declared dimensions are small for touch comfort. | Effective hit area, spacing, zoom behavior, and applicable target-size criteria. |
| Fixed widths / `100vh` | Layout contains rigid constraints. | Actual clipping, scroll ownership, browser chrome, and virtual-keyboard effects. |
| Ellipsis | Overflowing names are visually truncated. | Whether users can reliably identify products and retrieve full names. |
| `transition: all` | Unintended properties are eligible to animate. | Which properties actually change and whether animation causes measurable jank. |
| Icon-only actions | Visible text labels are absent. | Accessible names, tooltip behavior, and assistive-technology output. |
| Missing image dimensions | No reserved geometry is described. | Measured layout shift and whether surrounding containers compensate. |
| Missing permission UI | Authorization-aware presentation is unspecified. | Backend enforcement and actual role capabilities. |

Static findings establish implementation risks, not measured severity or formal accessibility conformance. Conversely, a favorable performance score would not excuse silent save failures.

## 5. Measurement-first validation and release plan

### Baseline before changes

Use a representative production-mode environment with 10,000 realistic products. Record device/browser configuration, dataset, network conditions, cache state, and repeated-run variability.

| Scenario | Measure or verify | Proposed acceptance condition |
|---|---|---|
| Initial route and filter load | Time to usable controls/results, rendered nodes, memory, layout shift | No blank ambiguous state; bounded rendering; no material baseline regression. |
| Rapid typing and clearing filters | Input latency, long tasks, result correctness | Latest query wins; target p75 interaction latency ≤200ms on agreed reference hardware. |
| Continuous scrolling | Frame timing, dropped frames, image decode, mounted rows | Stable interaction without blank gaps or sustained frame-budget overruns. |
| Edit during autosave | Request ordering, draft revision, confirmed data | No lost edits, stale overwrite, premature saved status, or duplicate mutation. |
| Fault injection | Every listed failure, delayed/reordered responses, disconnect after submission | Recoverable state, truthful status, and safe retry for every case. |
| Bulk operations | Cross-filter selection, partial failures, retry | Exact affected IDs and counts; successful operations not replayed. |
| Desktop and tablet | Supported widths, portrait/landscape, zoom, virtual keyboard, expanded translations | No unreachable essential actions, page-wide accidental overflow, or obscured focus. |
| Keyboard and screen reader | Focus sequence, dismissal, names, announcements, selection | Complete core workflows without pointer dependence or focus loss. |
| Image extremes | Missing, corrupt, slow, and 8MB uploads | Stable geometry, responsive controls, clear validation and recovery. |

Treat numerical performance targets as proposed budgets, not observed results. Establish baseline-relative thresholds for load time, memory, and frame performance before implementation. Measure field interaction metrics separately from laboratory timings.

### Release and rollback

- **Release gates:** No open P0 issues; supported P1 workflows pass; no known data-integrity regressions; agreed accessibility and performance criteria met.
- **Stage changes independently:** Separate save/recovery hardening from rendering optimizations and cosmetic refinements so regressions can be isolated.
- **Monitor:** Save failures, unresolved writes, conflict frequency, duplicate mutations, partial batch outcomes, interaction latency, and client errors without recording sensitive draft contents.
- **Rollback triggers:** Any confirmed lost or duplicated write, authorization regression, inaccessible core workflow, or sustained breach of agreed performance/error budgets.
- **Rollback mechanism:** Retain the previous compatible rendering path or deployable release. Preserve drafts and server-version compatibility; do not roll back to silent failure handling as a recovery strategy.

**Highest-value first change:** Make save outcomes truthful and drafts recoverable. Then bound table work and restore reliable tablet and keyboard operation. Visual refinement should reinforce those improvements, not conceal unresolved failures.
