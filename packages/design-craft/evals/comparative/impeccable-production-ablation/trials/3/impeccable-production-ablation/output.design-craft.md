## 1. Sequence and verdict

**Sequence:** establish baseline and audit → harden correctness, recovery, accessibility, and responsive behavior → optimize measured bottlenecks → polish within the existing design system → validate and stage rollout.

**Verdict:** This surface needs production hardening before cosmetic polish; silent save failures are release-blocking, while large-table performance is a high-priority risk—not measured task failure.

Scope: static assessment of the supplied description only. No files changed; no detector, browser, build, profiler, accessibility-tree, network-throttle, or device execution occurred.

## 2. Prioritized finding ledger and concrete fixes

Severity: **P0** release blocker; **P1** production-hardening priority; **P2** scheduled robustness improvement; **P3** final polish. Runtime consequences below remain hypotheses unless explicitly supplied.

### F1 — P0: Save failures become indistinguishable from completion
- **Source evidence:** `catch {}` discards rejection; both success and failure end with `saving=false`. No failure or recovery state is represented.
- **Runtime unknown:** Whether the drawer interprets `saving=false` as “Saved.” Actual lost edits are not demonstrated, but this callback conceals failed persistence.
- **Fix:** Model dirty, saving, saved, failed, and conflict states per product/revision. Mark “Saved” only after acknowledgement of that revision; retain failed drafts and expose a specific retry action. Return a typed result or propagate failure to the owner; record sanitized diagnostics.
- **Concurrency:** If saves can overlap, a shared boolean can clear prematurely. Serialize/coalesce saves per product, retain edits made during a request, and use server version checks to prevent stale writes. Ignoring stale responses alone does not prevent server overwrites.
- **Acceptance:** Rejected saves never display success; reversed response order cannot overwrite newer edits; the acknowledged revision and displayed row agree.

### F2 — P1: Missing loading, failure, permission, and batch-recovery contracts
- **Source evidence:** Blank initial/filter loading; listed empty/error/retry/partial-failure states are absent. Permission-specific affordances are unspecified.
- **Runtime unknown:** API retry/idempotency support, session recovery, selection scope, and any external draft persistence.
- **Fix — loading/empty:** Initial loading renders a bounded skeleton or progress row with an accessible label. During filtering, retain clearly marked previous results where safe and announce updating. Empty results show “No matching products” plus clear-filters; preserve the query until the user changes it.
- **Fix — 401/403:** Show session-expired/sign-in or permission-denied UI respectively. Preserve recoverable drafts under the product’s security policy; revalidate access before submission. Explain unavailable actions; enforce permissions server-side, not just through hidden controls.
- **Fix — 409:** Show conflict details with local draft and current server values; offer review/merge or explicit discard-and-reload. Never silently overwrite or automatically retry a conflict.
- **Fix — 429/500:** Show actionable rate-limit/service-error messages. Respect `Retry-After`; use bounded backoff where safe. Keep draft, filter, and selection context.
- **Fix — timeout/offline:** Show “Save not confirmed” or “Offline—changes not saved.” Keep drafts; offer reconnection/retry. Reconcile ambiguous timeout outcomes before resending, using idempotency/version support rather than assuming failure.
- **Fix — partial batch:** Show succeeded/failed counts and per-item reasons; preserve failed items for retry and avoid resubmitting confirmed successes. Define “selected visible rows” versus “all matching products,” including behavior when filters change.
- **Acceptance:** Inject every named state; verify rendered message, available action, preserved context, and recovery outcome. Bulk totals and selected IDs must remain correct across filtering and recovery.

### F3 — P1: Drawer and controls lack a complete accessible interaction contract
- **Source evidence:** No focus/background trap; Escape closes during saving; save/close are icon-only; `.icon-button` is `28px × 28px` with `outline: none`. Labels, keyboard behavior, and focus-visible are not described.
- **Runtime unknown:** Other styles may supply focus indicators or enlarged hit areas; icon-only does not itself prove missing accessible names. Closing may or may not destroy a draft.
- **Fix:** For the apparent modal drawer, use the existing dialog pattern: accessible name, initial focus, contained Tab navigation, inert background, and focus restoration to the opener or a stable fallback.
- **Fix:** Route Escape, close, backdrop, and navigation through the same dirty/pending policy. Either retain the save/draft independently while closing or explain a temporary close guard; do not silently discard or pretend aborting a request undoes a committed write.
- **Fix:** Give save/close explicit accessible names and discoverable tooltips; restore token-based `:focus-visible`. Expand effective pointer targets to **at least 44 × 44 CSS px**, provisionally for tablet comfort, without overlapping neighboring targets.
- **Fix:** Use native buttons, labeled selection checkboxes and mixed-state select-all; preserve table/header associations. Do not adopt ARIA grid semantics without implementing its keyboard contract. Announce save status politely and actionable errors without repeated announcement spam.
- **Acceptance:** Complete filter → select → edit → save/recover → close with keyboard and screen reader; focus remains visible and returns correctly, and background controls cannot activate while modal.

### F4 — P1: Fixed page and drawer geometry jeopardize tablet access
- **Source evidence:** `.page { min-width:1180px }`; rigid grid columns; drawer width `520px`, height `100vh`.
- **Runtime unknown:** Actual clipping, scroll containment, viewport coverage, and virtual-keyboard behavior depend on surrounding styles and browser.
- **Fix:** Remove the page-wide minimum; allow the page and filter layout to shrink/wrap. Put unavoidable table overflow inside a labeled, keyboard-reachable data-region scroller rather than the whole document.
- **Fix:** Make column sizing intentional: retain useful minimum widths inside the table, allow text cells to shrink with `min-width:0`/`minmax(0,1fr)`, and keep selection/actions reachable without silently dropping essential fields.
- **Fix:** Constrain the drawer to available inline space, e.g. `inline-size:min(520px,100%)`; anchor its top/bottom and use dynamic viewport sizing with fallback. Give content its own scroll area and reserve clearance for persistent actions and safe-area insets.
- **Acceptance:** Supported tablet orientations, desktop, zoom, and on-screen keyboard retain accessible filters, full drawer controls, and first/last-row actions; horizontal overflow is isolated to the table.

### F5 — P1: Table/filter work has no viewport-bound execution strategy
- **Source evidence:** All 10,000 rows render; filtering recalculates synchronously per keystroke. Parent save-state updates can also revisit the row mapping.
- **Runtime unknown:** Input latency, React commit cost, row complexity, memory, and device-specific failure thresholds.
- **Fix:** Measure first, then choose a bounded row strategy compatible with the existing workflow—prefer established windowing if preserving continuous scrolling, or existing pagination conventions if applicable. Keep selection and drafts keyed by product ID, independent of mounted rows.
- **Fix:** Profile filtering separately. Consider precomputed searchable fields, deferred work, or a worker only where justified; debounce only with an explicit response contract. Deferral alone does not reduce computation, and memoization alone does not bound 10,000 mounted rows.
- **Acceptance:** Meet the proposed performance gates below while preserving selection, focus, scroll position, row semantics, and access to every result. Escalate to P0 only if target-runtime evidence shows task-blocking behavior.

### F6 — P2: Hostile content and uploads lack explicit presentation and lifecycle handling
- **Source evidence:** Names range from 1–200 characters and are ellipsized; prices may be absent; translations expand 60%; images may be missing or 8MB; image dimensions are unreserved.
- **Runtime unknown:** Whether full names are available elsewhere, actual image transfer sizes, upload limits, and measured layout shift.
- **Fix:** Keep compact table truncation, but expose full names through keyboard/touch-accessible details or disclosure—not hover alone. Wrap long/unbroken text in the drawer; test 1, 20, 60, and 200 characters and expanded labels.
- **Fix:** Distinguish missing prices from zero, using explicit “Not set” semantics and locale-aware currency formatting. Do not fabricate default values.
- **Fix:** Reserve thumbnail dimensions/aspect ratio; provide missing/broken-image fallbacks and appropriate alt text. Request display-sized derivatives and lazy-load offscreen thumbnails where appropriate; do not assume an 8MB upload must become an 8MB table image.
- **Fix:** Define client/server file type, size, and dimension limits. Accept 8MB with progress/cancel/retry if supported, or explain the limit before upload. Preserve the existing image until replacement succeeds; clean up preview URLs and abandoned requests.
- **Acceptance:** Hostile fixtures remain readable and operable; rejected/failed uploads preserve draft and prior image; reserved image space prevents image-driven shifts.

### F7 — P3: Broad transitions are an avoidable polish and maintenance risk
- **Source evidence:** Rows and drawer use `transition: all 300ms ease-in`; reduced-motion behavior is unspecified.
- **Runtime unknown:** Which properties actually change, whether layout is animated, and whether existing motion tokens authorize this duration/easing.
- **Fix:** Restrict transitions to intended properties; prefer transform/opacity for drawer motion and targeted color changes for rows. Reuse existing timing/easing tokens; remove unnecessary movement under reduced motion while retaining immediate state feedback.
- **Acceptance:** State changes do not animate unintended geometry; reduced motion works; drawer dismissal and rapid interruption remain correct. Promote severity if testing reveals accessibility or task-blocking effects.

## 3. Static signal reconciliation

**Decisive within the supplied scope**
- F1 proves the save callback suppresses failure.
- F2’s explicit notes establish missing state coverage; this is stronger evidence than merely not seeing it in a short snippet.
- F3 proves the stated drawer behavior and 28px control boxes, not the complete computed accessibility result.
- F5 proves work scales with the complete collection rather than the visible region. It does **not** prove jank or justify a performance P0 by itself.

**Need project or runtime context**
- `outline:none` requires checking replacement focus styles; icon-only controls require checking accessible names.
- Fixed widths require checking containment and supported viewports. Desktop table overflow can be legitimate; page-wide overflow that hides actions is not.
- Ellipsis can be appropriate for density if full values remain accessible.
- `transition:all`, 300ms, and `ease-in` are review signals, not measured animation failures.
- Unreserved images imply CLS risk, not an observed CLS score; 8MB files imply upload/asset risk, not proven network cost.
- A shared `saving` boolean is inadequate **if** concurrent saves are reachable; call ownership must be established.
- Missing descriptions of labels, semantics, and permissions mean verification gaps, not proof that every implementation is absent.

Preserve existing tokens, components, information architecture, density, and workflow. No dependency adoption or visual redesign is required by these findings.

## 4. Measurement-first validation and release plan

All steps below are **proposed, not executed**.

1. **Capture baseline before optimization.**
   - Agree on supported desktop/tablet browsers, minimum hardware, viewports, and existing budgets.
   - Use deterministic 10,000-row fixtures covering F2/F6; record initial mount, typing/filter completion, selection, drawer opening, save, and upload behavior.
   - Measure event-to-paint latency, filter completion, React commits, main-thread long tasks, mounted rows, CLS, transferred image bytes, and memory over repeated workflows.
   - Separate local processing from API latency; use identical fixtures and environments for baseline/candidate comparisons.

2. **Provisional numeric gates—ratify before implementation.**
   - Input-to-next-paint p95 **≤100ms**; settled local-filter result p95 **≤200ms**.
   - No attributable main-thread task **>100ms** during the tested typing/filter workflow; target tasks below 50ms.
   - Mounted product rows **≤200**, including overscan, with every result still reachable.
   - Route CLS **≤0.1**, including loading and image arrival.
   - After 20 drawer/filter/upload cycles, retained heap after collection **≤10% or 10MiB above settled baseline, whichever allowance is smaller**.
   - Non-target p95 timings must regress by neither **>10% nor >20ms**; an optimization must improve its intended metric beyond run-to-run noise.

3. **Verify correctness before visual sign-off.**
   - Run established type/lint/test/build checks after implementation.
   - Exercise F1/F2 request rejection, reordered completion, edits during save, close/unmount, reauthentication, ambiguous timeout, conflicts, and partial batch retry.
   - Check F3/F4 manually with keyboard, screen reader, touch, zoom, tablet orientations, and virtual keyboard; inspect actual semantics, hit areas, and focus.
   - Review F6/F7 hostile content, image loading, reduced motion, and existing theme/state consistency against the current design system.

4. **Stage and rollback independently.**
   - Separate save/recovery changes from row-rendering and visual changes so performance experiments can be reverted without removing data-safety repairs.
   - Block release for false success, lost drafts, stale overwrites, incorrect bulk scope, unauthorized mutation, inaccessible critical actions, or unresolved P0/P1 acceptance failures.
   - Roll back the affected change for budget regressions, new focus/selection failures, rising save errors, or an optimization with no demonstrated benefit.
   - Approve only after finding-specific acceptance evidence and operations-workflow review; track each finding as resolved, partial, or unresolved.

**Current status:** audit complete; implementation, runtime behavior, performance gains, and production readiness remain unverified.
