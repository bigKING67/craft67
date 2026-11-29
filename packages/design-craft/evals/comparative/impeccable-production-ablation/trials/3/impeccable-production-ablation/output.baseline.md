## 1. Sequence and verdict

**Sequence:** Audit → harden critical behavior → polish within the existing system → optimize measured bottlenecks → validate and release incrementally. Establish baselines before changes; address performance earlier if it blocks core tasks.

**Verdict:** The supplied source exposes save-integrity, recovery, accessibility, and scale risks; production readiness is not established, but targeted hardening—not a redesign—is appropriate.

This is a read-only assessment of the supplied description. No files were changed and no detector, browser, build, profiler, accessibility-tree, network-throttle, or device run occurred.

## 2. Prioritized findings

Priorities: **P0** release-blocking integrity/security risk; **P1** core-workflow blocker; **P2** resilience/polish gap; **P3** lower-impact refinement. Runtime consequences below remain hypotheses until validated.

| Priority | Finding and source evidence | Runtime hypothesis / boundary |
|---|---|---|
| **P0 gate** | `catch {}` suppresses save failures; `saving` returns to false without an error outcome. No conflict or recovery state is represented. | Users may interpret a failed save as completed and lose edits. Actual data loss and the status wording are not demonstrated. Block release until failure visibly preserves a recoverable draft. |
| **P1** | A single boolean tracks saves, with no shown serialization or request identity. | If saves overlap, an earlier completion can clear the indicator while another request remains pending; stale writes may win. Request ordering and backend safeguards need inspection. |
| **P1** | Drawer traps neither focus nor background interaction; Escape closes during saving; save/close are icon-only. | For a modal editor, focus can escape and background actions remain available. Closing may hide unresolved work; whether it discards drafts is unknown. Accessible names are unverified. |
| **P1** | All 10,000 rows render; filtering recalculates synchronously per keystroke. | Large DOM size and repeated work threaten typing, scrolling, and tablet responsiveness. Severity requires timings, row complexity, and representative hardware. |
| **P1** | `.page` has `min-width: 1180px`; fixed drawer is 520px wide and `100vh` tall. | Narrow tablet views may overflow or conceal controls, especially with browser chrome or a software keyboard. Exact clipping needs layout checks. |
| **P1** | Loading is blank; empty, error, offline, retry, and partial-batch states are absent. | Users cannot reliably distinguish waiting, no matches, failure, or partial completion; retries may duplicate work without API protection. |
| **P1** | Keyboard navigation, permission-specific affordances, and screen-reader labels are not described. | Critical tasks may be inaccessible or show actions the user cannot perform. Missing UI rules do **not** prove missing server authorization. |
| **P2** | `.icon-button` is 28×28px and removes outlines. | Focus may be invisible unless another rule restores it; touch use may be difficult. Size alone does not establish a target-size violation. |
| **P2** | Names truncate; data includes long names, missing prices/images, expanded labels, and 8MB images; image space is unreserved. | Identification, label fit, layout stability, upload reliability, and decode/memory costs are at risk. |
| **P2** | Rows and drawer use `transition: all 300ms ease-in`; reduced-motion behavior is not described. | Unintended layout/paint animation or uncomfortable motion is possible. Cost depends on which properties actually change. |
| **P3** | Status wording, truncation disclosure, and animation consistency are unspecified. | Refine after correctness and access are secure; follow existing tokens and patterns rather than introducing new styling. |

## 3. Concrete hardening and polish

### Save integrity, recovery, and failures
- Replace the boolean-only model with explicit `clean`, `dirty`, `saving`, `saved`, `error`, and `conflict` states tied to a product and draft revision.
- Serialize or coalesce saves per product; ignore stale responses for UI state. Never let an older acknowledgment mark newer edits as saved.
- Use server version checks for concurrent edits where supported. Client request ordering alone cannot prevent overwriting another operator’s changes.
- Preserve the draft until its matching revision is acknowledged. Show “Saved” only after confirmed persistence; expose last-confirmed save time when useful.
- Keep pending work and its outcome visible if closing is allowed. Otherwise intercept Escape, close, and navigation with an accessible pending/unsaved-work flow—not a silent dismissal.
- Persist recoverable drafts only within approved data-handling rules; scope by user/product/version and clear on confirmed save or sign-out.
- Define outcome-specific recovery:
  - **401:** preserve permitted draft state, explain session expiry, reauthenticate before resuming.
  - **403:** explain lack of permission; do not encourage endless retry. Enforce authorization server-side.
  - **409:** retain local edits, fetch current data, and offer comparison/reconciliation; never silently overwrite.
  - **429:** respect `Retry-After`; indicate when retry is available and avoid request storms.
  - **500/timeout:** retain edits and offer retry; a timeout is an unknown outcome, not proof nothing saved.
  - **Offline:** show an explicit unsynced state; queue only if durable replay and conflict semantics are supported.
- Make repeated mutations safe using supported idempotency/version mechanisms. Do not blindly retry writes with uncertain outcomes.
- For bulk actions, report item-level success/failure, retain failed items for review, and retry only eligible failures.
- Make selection scope explicit: selected visible rows versus all filtered results. Store selection by stable IDs, not rendered indexes.

### Loading, empty states, and hostile data
- Initial load: show stable loading structure, a textual status, and `aria-busy` on the relevant region.
- Filter refresh: retain prior rows when safe, mark them updating, and prevent actions against ambiguous/stale result sets.
- Distinguish “no inventory,” “no filter matches,” and “failed to load”; offer relevant reset, retry, or permission guidance.
- Test 1- and 200-character names, unbroken strings, duplicate names, Unicode, and labels expanded by 60%.
- Keep compact rows, but expose the full name through keyboard- and touch-accessible disclosure or the existing detail view; do not rely on hover alone.
- Render missing prices as an explicit unknown/not-set value, never zero. Use locale-aware formatting and distinguish missing from invalid values.
- Reserve image width/height or aspect ratio; provide stable missing/broken-image fallbacks.
- Use appropriately sized thumbnails where available; avoid decoding full-size uploads in every row.
- Validate upload size, supported type, dimensions, and file content server-side; mirror useful checks client-side. State limits before upload and provide progress, cancel/retry, and per-file errors.
- Revoke temporary preview URLs and handle decoding failures without losing the rest of the draft.

### Responsive layout and accessibility
- Remove the page-wide minimum-width constraint at constrained sizes. Keep any necessary horizontal scrolling local to the table, with discoverable overflow.
- Preserve meaningful column minimums; allow flexible tracks with `minmax(0, 1fr)` and `min-width: 0` where needed. Do not hide task-critical data without another accessible route.
- Constrain the drawer to the viewport, e.g. `width: min(520px, 100%)`; use a dynamic viewport-height strategy with fallback, internal scrolling, and reachable actions above keyboard/safe-area obstructions.
- Let filters, labels, and action groups wrap using existing spacing and breakpoint conventions.
- Confirm the drawer’s intended model. For a modal drawer: provide dialog semantics and a visible title, set initial focus, contain focus, make the background inert, and restore focus on close.
- If it is intentionally nonmodal, do not claim modal semantics or trap focus; provide predictable navigation between editor and table.
- Give icon buttons accessible names and tooltips; use native buttons, explicit disabled behavior, and visible focus indicators.
- Prefer existing larger touch-target tokens for tablet use. A 28px target is not automatically nonconforming, but deserves spacing and usability checks.
- Use semantic table headers and associations. Adopt ARIA-grid behavior only if spreadsheet-style interaction is intended and fully implemented.
- Name row-selection controls with product context; expose mixed selection state and bulk-selection scope.
- Announce saves, errors, and upload outcomes through suitable live regions without announcing every keystroke or stealing focus.
- Replace `transition: all` with intentional properties; avoid animating layout where unnecessary and honor reduced-motion preferences.

### Performance without workflow changes
- Profile mount, filter computation, React commits, image work, and scrolling separately before selecting optimizations.
- Evaluate row virtualization using existing capabilities; retain keyboard focus, selection, row identity, and accessible row context across mounting changes.
- Verify browser find, printing/export, and assistive-technology tradeoffs before rollout. Do not silently replace bulk-edit behavior with pagination.
- Keep typing urgent; use deferred rendering or carefully chosen debouncing for expensive filtering. Deferral alone does not make a monolithic synchronous calculation cheap.
- Cache normalized search fields where justified; move filtering to a worker or server only if measured scale and existing architecture warrant it.
- Isolate drawer/save-state updates from unaffected rows; apply memoization and stable props where profiling shows unnecessary commits.
- Lazy-load offscreen images, reserve geometry, and cap thumbnail decode costs.

## 4. What static signals can—and cannot—decide

**Decisive from the supplied facts**
- Save errors are swallowed and no failure outcome is represented.
- The render path maps all rows without windowing.
- Filtering is described as synchronous on every keystroke.
- The layout specifies fixed minimum/width constraints and unreserved images.
- The shown rules remove outlines and transition all changed animatable properties.
- Loading/recovery states and drawer focus/background protections are explicitly absent.

**Require project or runtime context**
- Exact frame rate, input latency, memory use, layout shift, and image-transfer cost.
- Whether other styles restore focus indicators or alter layout at breakpoints.
- Whether icon controls have accessible names elsewhere.
- Whether the drawer is modal, whether closing destroys drafts, and whether saves overlap.
- Server authorization, versioning, idempotency, and upload validation.
- Accessibility compliance of the complete table and any virtualization implementation.

Treat these signals as evidence for targeted investigation—not as a detector score, a complete compliance verdict, or proof of a backend defect.

## 5. Measurement-first validation and release gates

1. **Establish a baseline:** use representative 10,000-row fixtures, realistic images, expanded translations, missing values, and permission variants. Record environment, dataset, cold/warm conditions, and repeated results.
2. **Measure core tasks:** initial usable-table time, input-to-filtered-results latency, main-thread long tasks, React commit duration, scrolling responsiveness, memory growth, layout shift, upload progress, and save acknowledgment latency.
3. **Set budgets before tuning:** agree desktop and supported-tablet targets. Candidate gates: p75 interaction latency ≤200ms, CLS ≤0.1, and no >10% regression in agreed baseline metrics; define sample size and variability tolerance.
4. **Exercise a failure matrix:** each listed HTTP/network state, rapid edits, overlapping responses, timeout-after-commit, double submission, close/navigation during save, session expiry, and partial bulk completion.
5. **Integrity acceptance:** zero false “Saved” states, silent draft loss, stale-response overwrite, or duplicate mutation in controlled cases; every failed/unknown outcome has a visible recovery path.
6. **Access/layout acceptance:** complete filter, select, edit, upload, save, recover, and close tasks by keyboard; verify screen-reader naming/status, focus restoration, zoom, reduced motion, tablet orientations, and software-keyboard reachability.
7. **Performance acceptance:** meet agreed budgets at full scale while preserving selection semantics and assistive-technology usability; speed gains do not excuse task regressions.
8. **Release incrementally:** separate save/recovery, responsive/accessibility, and rendering changes behind existing rollout controls where available; compare errors, task completion, save latency, and support signals.
9. **Rollback conditions:** any integrity failure, authorization regression, inaccessible core action, materially worse task completion, or sustained budget regression. Roll back the implicated change without discarding drafts or queued work; keep unsafe editing disabled if the prior version is also unsafe.

**Release gate:** resolve P0 integrity criteria and core-task P1 blockers; document remaining P2–P3 items with owners and verification dates.
