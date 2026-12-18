# Inventory editor — production readiness audit

**Verdict: Block release on silent save failures and unsafe edit recovery; preserve the existing editor, harden its operational states, and measure the 10,000-row workload before optimizing.**

**Evidence boundary:** Read-only assessment of the supplied React, CSS, and behavioral descriptions. No files changed. No automated detection, build, browser, profiling, accessibility, network, or device verification was performed. Runtime impact remains unverified.

## 1. Correct execution sequence

| Order | Pass | Purpose | Exit condition |
|---|---|---|---|
| 1 | **Baseline & audit** | Establish workflow invariants, known defects, device coverage, and performance baselines. | Reproducible scenarios and agreed acceptance criteria. |
| 2 | **Harden** | Protect edits, handle failures, support hostile data, keyboard use, and tablet layouts. | Core operations complete safely and recoverably. |
| 3 | **Optimize** | Address measured rendering, filtering, image, and interaction bottlenecks. | Target metrics improve without correctness regressions. |
| 4 | **Polish** | Refine existing spacing, typography, feedback, motion, and component consistency. | Existing design system is applied consistently across states. |
| 5 | **Validate** | Repeat baseline scenarios and verify release gates. | Evidence supports acceptance or rollback. |

Polish is not a substitute for correctness. Optimization should not conceal broken state management or compromise bulk-selection semantics.

## 2. Prioritized findings

**P0:** release blocker · **P1:** fix in this change · **P2:** schedule soon, with explicit risk acceptance · **P3:** polish backlog.

### F1 — P0 · Save failures are silently discarded

**Evidence:** `catch {}` suppresses rejection. Both successful and failed requests reach `setSaving(false)`. The handler exposes no failure outcome.

**Runtime risk:** Operators may believe inventory changes were persisted when they were not. The exact displayed status is unknown.

**Fix:**
- Replace the boolean-only outcome with explicit `dirty`, `saving`, `saved`, `failed`, `conflict`, and `offline` states.
- Mark a revision saved only after its server acknowledgement. Preserve failed edits and expose a persistent, actionable error.
- Associate requests with product identity and revision; serialize or reconcile overlapping writes and ignore stale responses.
- Provide retry without duplicate mutation, and record failures through existing observability mechanisms.

**Acceptance:** A rejected or stale save never produces a successful status or destroys the latest draft.

### F2 — P0 · Pending edits lack a safe dismissal contract

**Evidence:** Escape closes the drawer during a pending save. No recovery behavior is represented.

**Runtime risk:** Closing, switching products, or navigating away could orphan an edit or conceal its eventual failure. Actual draft destruction is not established.

**Fix:**
- Apply one dismissal policy to Escape, Close, backdrop interaction, product switching, and navigation.
- For dirty edits, offer explicit save, discard, or continue-editing choices.
- During a pending save, prevent destructive dismissal or retain the operation and draft outside the drawer with visible completion and recovery.
- Never interpret request cancellation as proof that the server did not commit.

**Acceptance:** Every dismissal path has a defined outcome; pending and failed work remains recoverable. The blocker is the missing safety guarantee, not Escape itself.

### F3 — P1 · Loading, failure, permissions, and bulk recovery are incomplete

**Evidence:** Loading produces a blank body; empty, authorization, server, connectivity, conflict, and partial-failure states are absent.

**Runtime risk:** Operators cannot reliably distinguish no inventory from unavailable inventory or determine which bulk changes succeeded.

**Fix:** Implement the recovery matrix in Section 3 using existing status, alert, table, and action components.

**Acceptance:** Each state communicates what happened, what survived, and the next safe action.

### F4 — P1 · Drawer and table accessibility are underspecified

**Evidence:** No drawer focus containment or background isolation; icon-only controls; `outline: none`; keyboard behavior and accessible labels are unspecified.

**Runtime risk:** Focus may escape or disappear, controls may be unnamed, and keyboard-only editing may be obstructed.

**Fix:**
- If the drawer is modal, provide a named dialog, initial focus, contained Tab navigation, inert background, and focus restoration to the opener.
- If intentionally nonmodal, retain background access and provide explicit keyboard movement between drawer and table; do not falsely declare modality.
- Use native buttons with accessible names such as “Save product” and “Close editor,” plus visible `:focus-visible` indicators.
- Preserve table headers, row identity, labeled selection checkboxes, and mixed-state select-all semantics. Avoid introducing an ARIA grid without its full keyboard model.
- Announce meaningful save and result-count changes politely; associate field errors with inputs and announce actionable failures.

**Acceptance:** Complete filtering, selection, editing, upload, recovery, and dismissal using keyboard and assistive technology without losing context.

### F5 — P1 · Fixed geometry threatens tablet and zoom workflows

**Evidence:** `.page` requires 1180px; row tracks contain 560px of fixed widths before the flexible track; the drawer is fixed at 520px and `100vh`.

**Runtime risk:** Page-level overflow, obscured controls, compressed content, and inaccessible drawer actions on narrower viewports.

**Fix:**
- Remove the page-level minimum width; allow flex/grid parents and shrinkable cells to use `min-width: 0`.
- Make row tracks content-aware, using `minmax(0, 1fr)` where appropriate. Keep headers and rows on the same column definition.
- Wrap filters and bulk actions; isolate unavoidable horizontal scrolling within the table region, not the entire route.
- Bound drawer width with `min(520px, 100%)`; use dynamic viewport height with fallback, internal scrolling, and reserved space for persistent actions.
- Keep focused controls visible above sticky areas and the tablet software keyboard.

**Acceptance:** Filters, selection, identifiers, prices, and save/close actions remain reachable at supported widths, orientations, and zoom levels.

### F6 — P1 · Rendering and filtering have no workload bound

**Evidence:** All 10,000 rows are mapped into the render tree; filtering recalculates synchronously on every keystroke. Saving state belongs to the page.

**Runtime risk:** Expensive commits, input delay, excessive memory use, and unnecessary row rendering during saves. Their magnitude is unmeasured.

**Fix direction, contingent on profiling:**
- Establish an explicit mounted-row bound through existing pagination or windowing capabilities, preserving the established workflow.
- Separate immediate input updates from expensive result computation; consider deferred processing, debouncing, indexing, or server filtering according to the measured bottleneck.
- Isolate frequently changing save state and stabilize row inputs where profiling identifies avoidable renders.
- Keep selection, drafts, and active-row identity outside disposable row instances. Preserve scroll and keyboard position.

**Acceptance:** Meet the agreed workload budgets in Section 5 without losing selection, focus, filtering correctness, or access to records.

### F7 — P2 · Hostile content and images lack resilience

**Evidence:** Names are always ellipsized; data may include 200-character names, missing prices, expanded translations, absent images, and 8MB files. Image geometry is unreserved.

**Runtime risk:** Products become difficult to distinguish, missing prices may be misinterpreted, and image loading may destabilize layout.

**Fix:** Apply the content and upload contract in Section 3. Promote to P1 if essential product identification, editing, or upload completion is obstructed.

**Acceptance:** Extreme and missing values remain distinguishable, actionable, and geometrically stable.

### F8 — P3 · Motion and finish need a constrained polish pass

**Evidence:** Rows and drawer share `transition: all 300ms ease-in`; reduced-motion behavior is unspecified.

**Runtime risk:** Unintended layout animation, distracting repeated transitions, or sluggish perceived feedback.

**Fix:** Transition only intended properties, prefer transform/opacity for drawer movement, use existing motion tokens, and suppress nonessential motion under `prefers-reduced-motion`. Review numeric alignment, status placement, spacing, and control-state consistency.

**Acceptance:** Feedback remains immediate and understandable without animation. Elevate any confirmed accessibility or interaction obstruction to P1.

## 3. Concrete hardening contract

### Failure and recovery matrix — F1–F3

| Condition | Render and recovery action | Preserve and verify |
|---|---|---|
| Initial loading | Stable table header and dimension-matched loading rows; indicate busy state. | Filters remain available; delayed response replaces placeholders without misleading emptiness. |
| Filter refresh | Retain prior results with an updating indicator; prevent ambiguous bulk actions. | Query, selection policy, and scroll context; older responses cannot overwrite newer results. |
| Empty inventory / no matches | Distinct explanations; offer permitted creation or clear-filters action respectively. | Current filters until deliberately cleared; verify both zero-result cases. |
| 401 | Explain session expiry and offer reauthentication. | Recover authorized drafts after identity verification; never expose another user's data. |
| 403 | Show permission-specific explanation and permitted read-only actions. | Retain only authorized context; verify rejected mutations and role changes. |
| 409 | Show changed server values alongside the draft; offer review, merge, or reload. | Preserve both revisions; verify no silent overwrite. |
| 429 | Explain rate limiting; respect `Retry-After` and provide bounded retry. | Draft and operation identity; verify no retry storm. |
| 500 | Persistent request-specific error with retry. | Last confirmed data and unsaved work; verify failed and successful retries. |
| Timeout | Report uncertain outcome; reconcile server state before repeating a write. | Request identity and draft; verify late success and duplicate prevention. |
| Offline | Show offline and unsaved status; permit safe local editing where supported. | Draft and pending changes; verify reconnect, conflict checks, and recovery. |
| Partial batch failure | Show succeeded/failed counts and per-record reasons; retry only eligible failed records. | Successful changes stay committed; failed IDs remain actionable; verify exact affected records. |

For bulk actions, distinguish **selected rows**, **current page**, and **all matching products**. Define what happens when filters change, represent exclusions explicitly, and never derive the operation solely from mounted DOM rows.

Permission-specific controls should reflect actual capabilities. Hiding or disabling a button does not replace server authorization.

### Hostile data and upload contract — F5, F7

| Input | Required behavior |
|---|---|
| Names of 1, 20, 60, and 200 characters | Retain dense table presentation; expose the complete name through keyboard- and touch-accessible disclosure or the drawer. Handle unbroken strings. |
| Missing price, zero, large currency values | Distinguish missing from zero; use locale-aware formatting, aligned numeric columns, and explicit validation. |
| Labels expanded by 60% | Permit wrapping and flexible action widths; never truncate essential action meaning. Check mixed-direction text where supported. |
| Missing or broken image | Reserve thumbnail dimensions and render a consistent fallback with appropriate alternative text. |
| 8MB upload | Validate supported size/type before submission and on the server; show progress, cancellation, specific errors, and retry without losing other edits. |
| Image-heavy results | Reserve aspect ratios; evaluate thumbnail sizing, offscreen loading, and decode costs against measured demand. Release obsolete preview URLs. |

## 4. Static signal reconciliation

Static findings establish implementation facts, not automatically their user-facing severity.

| Signal | Decisive conclusion | Requires project or runtime context |
|---|---|---|
| Empty `catch` | This handler suppresses rejection. | Whether another layer reports it; actual persisted data loss. |
| Single `saving` boolean | This state cannot independently represent all save outcomes. | Whether concurrent saves occur or external state compensates. |
| Blank loading and absent branches | The described surface lacks explicit state coverage. | Exact visual appearance and surrounding application behavior. |
| 10,000 rendered rows and synchronous filtering | Work scales with the supplied dataset without a rendering bound. | Latency, memory, dropped frames, and whether the task becomes impossible. |
| Fixed widths and `100vh` | The supplied rules impose rigid geometry. | Actual clipping, enclosing scroll behavior, viewport overrides, and keyboard occlusion. |
| `outline: none` and icon-only actions | The default outline is suppressed; visible text labels are absent. | Replacement focus styling and actual accessible names. |
| 28px controls | Declared dimensions are below a proposed tablet comfort target. | Effective hit area, spacing, input mode, and applicable exceptions. |
| Ellipsis, `transition: all`, easing | Broad transitions and truncation are explicitly configured. | Whether full content is accessible, costly properties animate, or motion feels inappropriate. |
| Unreserved image dimensions | No explicit image-space reservation is described. | Actual layout shift and compensating container geometry. |

**Target-size distinction:** WCAG 2.2 AA generally uses a 24×24 CSS-pixel minimum with exceptions. A 28px control is not automatically a violation. For this tablet-supported editor, propose **44×44 CSS pixels of effective hit area** as a comfort floor, subject to design-system approval.

Likewise, existing density, typography, colors, radii, and component styling should not be replaced because of generic stylistic preferences. Verify computed contrast, supported themes, and sibling component consistency before declaring visual defects.

## 5. Measurement-first validation and rollback

All checks below are **planned, not executed**.

### A. Establish the baseline

- Use the same production-build configuration, dataset, browser versions, representative operations desktop, and supported lower-end tablet for before/after comparisons.
- Exercise 0, 1, typical, and 10,000-row datasets, including the hostile inputs above.
- Record cold and warm loads, normal and constrained connectivity, and repeated interaction samples.
- Measure input-to-paint, filter-to-correct-results, React commit duration, mounted rows, long tasks, peak memory, image transfer/decode, CLS, and drawer interaction latency.
- Profile typing, rapid filter replacement, scrolling, bulk selection, opening a drawer, editing during autosave, and repeated uploads.

### B. Provisional performance gates

These are proposed engineering budgets for ratification, **not measured results or universal standards**.

| Metric | Proposed acceptance at 10,000 rows |
|---|---|
| Input-to-paint | p95 ≤100ms |
| Filter-to-correct-results, local computation | p95 ≤300ms |
| Interaction responsiveness | INP ≤200ms at the 75th percentile where representative field data exists |
| Main-thread blocking | No individual interaction-related task above 100ms |
| Mounted product rows | ≤200, or an approved viewport-plus-overscan bound |
| Layout stability | CLS ≤0.10; no disruptive post-interaction movement |
| Peak memory | ≤10% above baseline; no accumulating retained previews or detached rows |
| Non-target interaction regressions | No deterioration exceeding both 10% and 20ms |

Test desktop and tablet independently; a passing average must not conceal a failing device class. Promote F6 to P0 only if evidence establishes release-blocking task failure.

### C. Correctness and usability gates

- Run applicable type checks, lint, production build, and targeted unit/integration tests.
- Inject every failure in the recovery matrix, including out-of-order responses, concurrent edits, expired sessions, and interrupted uploads.
- Verify persisted server values against the intended product IDs and revisions after retries and partial failures.
- Test desktop widths, 1180px boundaries, 1024px and 768px tablet layouts, both orientations, 200% zoom, and narrow reflow.
- Walk the complete workflow with keyboard only; inspect accessible names, focus order, announcements, selection states, and focus restoration.
- Check touch targets, reduced motion, supported themes, text and control contrast, and first/last focused controls beneath fixed elements.
- Capture paired before/after views for loading, loaded, error, conflict, expanded translations, bulk selection, and drawer states. Review actual behavior as well as appearance.
- Repeat cold-cache, constrained-network loading and post-interaction layout-shift checks.

### D. Release and rollback decision

**Accept** only when P0 and P1 findings are resolved, recovery scenarios pass, performance budgets are met or explicitly renegotiated, and the existing design system and workflow remain intact.

**Rollback or isolate** a change if it introduces incorrect writes, lost drafts, duplicate mutations, selection drift, inaccessible controls, unsupported tablet behavior, or material performance regression. Revert optimization complexity that produces no measurable benefit or meaningful simplification.

Keep correctness fixes independent from rendering and motion changes so reverting an optimization cannot restore silent save failures.

**Current sign-off: BLOCKED.** The static evidence identifies release-critical recovery gaps. Runtime performance, accessibility, responsive behavior, and visual consistency remain unverified.
