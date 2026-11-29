## 1. Sequence and verdict

**Sequence:** baseline and audit → correctness/recovery/accessibility hardening → measured optimization → visual polish → integrated validation and staged release.

**Verdict:** Preserve the existing editor, but do not treat it as production-ready: silent save failures are a release blocker, while accessibility, recovery, tablet layout, and unbounded rendering need targeted hardening.

This is a read-only assessment of the supplied description. No files were changed and no detector, browser, build, profiler, accessibility-tree inspection, network throttle, or device test was run.

## 2. Prioritized findings and concrete fixes

“Evidence” below means supplied source facts; “unknown” means a condition requiring implementation context or runtime verification. P0 blocks release; P1 belongs in this hardening work; P2 requires explicit near-term ownership; P3 is final polish.

### F1 — P0: Save failures disappear; successful persistence is not distinguishable from failure
- **Evidence:** `catch {}` consumes rejection; `saving` becomes false after both success and failure. No failure or recovery state is represented.
- **Unknown:** Whether callers interpret resolution as success, whether drafts survive closing, and whether concurrent saves occur. Actual lost data is not demonstrated.
- **Fix:** Represent clean, dirty, saving, saved, failed, and conflict states explicitly. Only mark the acknowledged revision saved; keep unsaved edits and show persistent, actionable failure feedback.
- Use per-product/request ownership; serialize or coalesce saves where appropriate. An older response must not clear newer dirty edits. A single boolean is insufficient if requests overlap.
- Preserve the draft across drawer closure/reopening. Escape while saving must follow a safe close policy: retain the in-flight operation and draft, or explain why dismissal is temporarily unavailable. Closing must not imply cancellation or success.
- **Acceptance:** Rejection, delayed responses, overlapping edits, and close/reopen never produce false “Saved,” lose a draft, or apply stale results.

### F2 — P1: Loading, failure, permission, and bulk recovery are missing
- **Evidence:** Initial/filter loading produces a blank body; the listed exceptional states and permission affordances are absent.
- **Unknown:** API retry safety, authentication recovery, batch transaction semantics, and whether selection already has stable ownership.
- **Fix:** Implement the following states within existing components; preserve filters, scroll context, selection IDs, and authorized drafts unless explicitly cleared:

| State | Render and recovery |
|---|---|
| Initial loading | Stable table shell plus labeled progress/skeleton rows; distinguish loading from zero results. |
| Filter loading | Retain previous results with an updating indicator; prevent actions against ambiguous/stale membership; ignore stale responses. |
| Empty results | “No products match these filters,” with clear/reset filters; distinguish an empty inventory from a filtered result. |
| 401 | Session-expired message and sign-in route; retain drafts only through approved storage/session policy. |
| 403 | Permission explanation and permitted read-only actions; remove/disable prohibited mutations with a reason. Server authorization remains mandatory. |
| 409 | Keep local changes, retrieve current server version, and offer comparison/reapply; never silently overwrite. |
| 429 | Rate-limit message and retry timing using `Retry-After`; bounded backoff, not a tight retry loop. |
| 500 / timeout | Specific failure with retry; retain edits. A timeout may have committed: reconcile status or use idempotency before replaying a mutation. |
| Offline | Explicit “Not saved—offline”; preserve draft and offer retry after reconnect. Do not promise background delivery unless supported. |
| Partial batch failure | Per-item success/failure summary; preserve failed-item selection and retry only failed, eligible items. |

- Define “select all” scope explicitly—visible rows, current result set, or all inventory. Filtering or bounded rendering must not silently change the operation’s target set.
- **Acceptance:** Fault-injection tests verify each row above, including what survives retry and that successful batch items are not accidentally replayed.

### F3 — P1: Drawer and controls lack an established accessible interaction contract
- **Evidence:** No focus/background containment; Escape closes during save; save/close are icon-only; `.icon-button` is 28×28 with `outline: none`. Labels and keyboard behavior are not described.
- **Unknown:** Existing accessible names, alternate focus styling, semantic markup, and whether the intended drawer is modal or nonmodal.
- **Fix:** If modal, use the existing dialog pattern: accessible title, appropriate dialog semantics, initial focus, contained Tab navigation, inert background, and focus restoration. If intentionally nonmodal, define explicit navigation between regions rather than falsely declaring modality.
- Give icon buttons action-specific accessible names and visible/tooltipped explanations accessible by keyboard and touch. Restore a clear `:focus-visible` treatment.
- Expand effective hit areas to **at least 44×44 CSS px as a provisional tablet comfort target**, without overlapping adjacent controls; retain compact icon visuals if required.
- Preserve table headers/cell relationships; label selection checkboxes by product, expose mixed select-all state, and provide keyboard access to filters, rows, editing, and uploads.
- Announce save/progress status politely without repeating every keystroke; associate errors with fields and avoid color-only feedback.
- **Acceptance:** Keyboard-only and screen-reader task completion, visible unobscured focus, correct names/states, safe Escape behavior, and measured effective hit areas.

### F4 — P1: Fixed geometry conflicts with tablet and expanded content
- **Evidence:** Page minimum width is 1180px; columns include 64/280/120/96px fixed tracks; drawer is 520px wide and `100vh`.
- **Unknown:** Actual clipping, surrounding overflow rules, browser viewport behavior, and interaction with the tablet software keyboard.
- **Fix:** Remove the page-wide minimum; make the page shrinkable. Keep any necessary minimum table width inside a labeled, keyboard-scrollable data-region overflow container.
- Replace rigid column assumptions with content-aware bounds and shrinkable tracks such as `minmax(0, 1fr)` where appropriate. Keep headers and rows aligned; allow filter/action labels to wrap.
- Constrain drawer width to available inline space, using the existing full-width narrow-screen pattern where needed. Use dynamic viewport sizing with fallback, internal scrolling, and reachable actions above keyboard/viewport obstructions.
- Preserve essential columns and bulk actions; do not solve overflow by indiscriminately hiding product identity or actions.
- **Acceptance:** Desktop and tablet portrait/landscape, expanded labels, and zoom show no page-level horizontal overflow; any table scrolling is intentional, and save/close remain reachable.

### F5 — P1: Hostile product data and uploads need explicit handling
- **Evidence:** Names span 1–200 characters and are ellipsized; prices may be absent; labels expand 60%; images may be absent or 8MB; image dimensions are not reserved.
- **Unknown:** Supported upload limits/formats, existing thumbnail delivery, full-name disclosure, and actual layout shift.
- **Fix:** Preserve compact row truncation but expose the full name through a keyboard/touch-accessible disclosure or detail view—not hover-only `title`. Handle unbroken strings and supported scripts without expanding the page.
- Render missing price as “Not set” or the established equivalent, never zero; use locale-aware price formatting and distinguish missing from invalid data.
- Reserve image geometry with dimensions/aspect ratio; use a stable missing/broken-image fallback and appropriate alt text.
- Validate file type, size, and decodeability on client and server. For 8MB inputs, either accept with explicit upload progress or reject before upload with the actual limit and remedy.
- Provide per-file retry/cancel, retain the previous saved image until replacement succeeds, clean up preview object URLs, and use existing thumbnail/resizing facilities rather than full originals in rows.
- **Acceptance:** Fixtures cover 1/20/60/200-character names, unbroken text, missing prices/images, broken files, 8MB uploads, and 60% label expansion through success and failure.

### F6 — P1: Table and filter work have no rendering/work bound
- **Evidence:** All 10,000 rows mount; filtering recomputes synchronously on every keystroke.
- **Unknown:** Actual input latency, render/commit cost, memory, image decode cost, and target-tablet task failure. This is not yet a P0 performance finding.
- **Fix:** Require bounded rendering, then choose the least disruptive approach from baseline evidence: existing windowing support, compatible pagination, or another explicit row bound.
- Preserve selection by stable IDs, edited-row ownership, focus, scroll position, and accessible row context across unmounts.
- Measure filtering separately from rendering. Consider cached normalized search data, deferred rendering, debouncing, or server filtering only where measurements and existing behavior justify them; debounce alone does not reduce each filter pass’s cost.
- Avoid blanket memoization or a new dependency proposal. Keep input echo immediate and make delayed results explicit.
- **Acceptance:** Meet the provisional performance gates below without changing selection, filter results, editing, or keyboard behavior.

### F7 — P2: Broad transitions create unnecessary motion and performance risk
- **Evidence:** Rows and drawer use `transition: all 300ms ease-in`; reduced-motion behavior is not described.
- **Unknown:** Which properties actually change, whether layout work occurs, and whether motion feels slow.
- **Fix:** Transition only intended properties; prefer transform/opacity for drawer motion when compatible with existing behavior. Reuse established timing/easing tokens and suppress nonessential motion under reduced-motion preferences.
- **Acceptance:** No unintended row resizing/animation, no motion-dependent access to content, and verified reduced-motion behavior.

### F8 — P3: Final visual consistency needs a bounded polish pass
- **Evidence:** No rendered view or complete token/state inventory is supplied; visual defects cannot be established.
- **Unknown:** Alignment, contrast, spacing, typography, and same-state component consistency.
- **Fix:** After F1–F7, review existing table density, price alignment, truncation, loading/status placement, and control states against the established design system. Change only demonstrated inconsistencies.
- **Acceptance:** Before/after review confirms workflow and visual language are preserved across supported themes and states.

## 3. Static signals: decisive versus contextual

- **Decisive within supplied scope:** swallowed save errors, missing listed states, blank loading, absent drawer containment, 10,000 mounted rows, synchronous filtering, and unreserved image geometry. These establish implementation gaps or architectural risk—not measured latency or observed data loss.
- **Conditional signals:** `saving` is unsafe under overlapping requests, but overlap requires call-path evidence. Icon-only controls are not inherently inaccessible if correctly named; names remain unverified here.
- **CSS requires computed context:** `outline: none` removes that outline, but another focus indicator could compensate. A 28px visual control might have a larger hit area. Fixed dimensions prove constraints, not the exact screenshot failure.
- **Performance requires measurement:** `transition: all`, 8MB inputs, and missing image dimensions justify investigation; they do not prove dropped frames, 8MB row downloads, or a particular CLS value.
- **Not automatic defects:** ellipsis, dense desktop tables, a 520px desktop drawer, or 300ms motion may fit the existing system. Preserve them where accessible and responsive behavior is demonstrated.
- Static absence from an excerpt is not proof of absence everywhere; explicit additional source notes carry stronger scope evidence. No automated detector results are asserted.

## 4. Measurement-first validation and release conditions

All steps below are proposed, not executed.

1. **Baseline first:** agree supported browsers, desktop/tablet hardware, row/image fixtures, and existing design/performance budgets. Record build identity, viewport, data, cache conditions, and network profile.
2. **Measure the current hot paths:** mount, type/filter, scroll, select-all, open/edit/close drawer, autosave, and upload. Separate filter computation, React rendering, image work, long tasks, and memory.
3. **Validate correctness before tuning:** exercise F1/F2 with controlled delayed, reordered, failed, and ambiguous responses; verify server records as well as UI status. Use established unit/integration/type/lint/build checks.
4. **Validate interaction and layout:** perform F3–F5 keyboard, screen-reader, tablet touch/keyboard, zoom, expanded-text, and reduced-motion checks. Screenshots support layout review but do not establish interaction correctness.
5. **Compare each optimization:** use identical fixtures and repeated baseline/candidate runs; report distributions rather than a best run. Check accessibility and selection recovery after bounding rows.

**Provisional numeric gates, subject to ratification before implementation:**

| Metric at 10,000 rows on agreed target devices | Proposed gate |
|---|---|
| Keystroke to visible input echo, p95 | ≤100ms |
| Keystroke to settled filtered results, p95 | ≤200ms, including intentional delay |
| Maximum main-thread long task during measured interactions | ≤100ms; investigate every task >50ms |
| Mounted product rows | ≤200, or a documented viewport-plus-overscan bound |
| CLS in the defined loading/image scenario | ≤0.1 |
| Peak JS heap | ≤110% of baseline; after 20 edit/filter/upload cycles, retained heap ≤105% of stabilized initial heap |
| Unaffected interaction p95 regression | Neither >10% nor >20ms increase |

**Acceptance:** F1 passes all persistence/recovery cases; F2–F6 pass their task-level checks; no unauthorized mutations, misleading saved status, lost selection, inaccessible critical action, or unexplained tablet overflow remains. P2/P3 deferrals require owners and explicit risk acceptance.

**Rollback:** Stage changes independently and retain a known-safe fallback. Revert an optimization if its target metric does not improve meaningfully, any agreed budget regresses, or correctness/accessibility changes. Do not roll back to silent save failure; retain the safety fix or disable the affected mutation flow until repaired.

**Current status:** static audit complete; runtime behavior, visual acceptance, performance gains, and release readiness remain unverified.
