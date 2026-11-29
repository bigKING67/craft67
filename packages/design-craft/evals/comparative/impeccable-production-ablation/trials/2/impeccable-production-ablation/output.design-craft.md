## 1. Sequence and verdict

**Sequence:** establish baseline and audit → harden correctness, recovery, accessibility, and responsive behavior → optimize measured bottlenecks → polish within the existing design system → validate and stage rollout.

**Verdict:** Not ready for production sign-off: save failures are silently discarded, essential recovery states are absent, and tablet/accessibility contracts are incomplete; the 10,000-row hot path is a serious but unmeasured performance risk.

This is a read-only assessment of the supplied description. No files were edited; no detector, browser, build, profiler, accessibility-tree inspection, network throttle, or device run occurred.

## 2–3. Prioritized findings and concrete repairs

**Priority:** P0 = release-blocking correctness; P1 = fix before sign-off; P2 = schedule soon with explicit risk acceptance; P3 = final polish.  
**Evidence boundary:** “Proven” means established by the supplied source or notes; “unknown” means project/runtime verification is still required.

### F1 — P0: Save failure has no recoverable outcome
- **Proven:** `catch {}` discards errors; `saving` returns to `false` after either success or failure. No failure state is represented.
- **Unknown:** Whether the drawer presents idle as “saved,” retains drafts after closing, or permits overlapping saves. A shared boolean can clear early if concurrent saves occur; concurrency is not proven.
- **Repair:** Track per-product dirty, saving, saved, failed, and conflict states, tied to the submitted revision. Show “Saved” only after acknowledgement of that revision; retain edits made during a request.
- Serialize/coalesce saves per product; prevent stale responses from replacing newer edits. Use server version checks where supported, rather than relying on client response ordering alone.
- Keep failed drafts with “Not saved” and an explicit retry. Preserve ownership across drawer closure/unmount; do not imply that aborting a request cancels a server commit.
- Route Escape, close, navigation, and product switching through one dirty/pending policy: safely retain the draft and pending operation, or explain and confirm potential loss.
- **Acceptance:** Inject rejected, delayed, duplicate, and reordered saves; no false success, lost draft, stale overwrite, or premature “not saving” state.

### F2 — P1: Loading, failure, permissions, and bulk recovery are missing
- **Proven:** Blank initial/filter loading; no empty, 401/403, 409, 429, 500, timeout, offline, retry, or partial-batch states.
- **Unknown:** API retry/idempotency contracts, selection scope, and whether stale data remains actionable.
- **Repair:** Implement the following within existing table, drawer, banner, and status patterns:

| Condition | Render and recovery | Context retained |
|---|---|---|
| Initial/filter loading | Stable skeleton/loading label; during refiltering, retain prior rows with an explicit updating state if safe | Query, filters, draft; prevent ambiguous bulk actions |
| Empty results | “No products match these filters,” with clear/reset filters | Query and filters until user changes them |
| 401 | Session-expired message and sign-in action; pause writes | Draft under approved security/storage policy |
| 403 | Permission explanation; remove/disable unauthorized edit/upload/bulk affordances | Safe read context and recoverable draft; never auto-retry |
| 409 | Conflict comparison and reload/merge decision; no silent overwrite | Local draft and server revision |
| 429 | Rate-limit notice; respect `Retry-After`, bounded backoff | Draft and queued intent; avoid duplicate submission |
| 500/timeout | Specific failure or uncertain-outcome notice; retry/reconcile | Draft and operation identity; confirm outcome before unsafe replay |
| Offline | Offline/unsaved status; explicit reconnect recovery | Draft; do not silently replay destructive bulk work |
| Partial batch failure | Success/failure counts and failed-row reasons; retry failed items only | Successful results plus failed selection and inputs |

- Keep selection keyed by product ID, not rendered index. State whether “select all” means visible, filtered, or all inventory; make hidden selected items/counts explicit.
- Enforce permissions server-side as well as in affordances.
- **Acceptance:** Exercise every row of the matrix; recovery preserves context, never replays successful batch items, and never silently broadens selection.

### F3 — P1: Drawer and controls lack an established accessible interaction contract
- **Proven:** No focus/background containment; Escape closes during saving; icon-only save/close; `.icon-button` is `28px × 28px` with `outline: none`.
- **Unknown:** Accessible names, alternative focus styling, table semantics, contrast, and intended modal versus non-modal behavior.
- **Repair:** If modal, use the existing dialog pattern: named dialog, appropriate initial focus, focus containment, inert background, and focus restoration. Do not add `aria-modal` without matching behavior.
- If intentionally non-modal, preserve background access and provide a predictable keyboard route between table and drawer instead of trapping focus.
- Give icon buttons explicit names such as “Save product” and “Close editor”; restore visible focus. Increase effective tablet targets to at least **44 × 44 CSS pixels**, provisionally pending project standards, without overlapping hit regions.
- Use semantic table headers and named selection checkboxes with mixed-state select-all. Prefer native keyboard behavior; use grid semantics only if the full keyboard model is implemented.
- Announce save/loading outcomes through restrained status updates, not repeated per-keystroke announcements. Connect field errors to inputs.
- **Acceptance:** Keyboard-only and screen-reader completion of filter → select → edit → upload → save → recover; visible, unobscured focus throughout. Apply F1’s close policy.

### F4 — P1: Fixed geometry conflicts with tablet support
- **Proven:** Page minimum width `1180px`; columns `64px 280px 1fr 120px 96px`; fixed `520px` drawer with `100vh`.
- **Unknown:** Actual overflow, clipping, browser-chrome effects, and on-screen-keyboard obstruction on supported tablets.
- **Repair:** Remove the page-level minimum-width requirement. Let filters wrap, give flexible containers `min-width: 0`, and constrain any necessary horizontal scrolling to the table region.
- Make the name column flexible within usable bounds; use `minmax(0, 1fr)` where shrinkage is intended. Retain critical selection and action access rather than hiding columns without a workflow decision.
- Bound drawer width to the available viewport, retaining `520px` as its desktop maximum. Use dynamic viewport sizing with a fallback, an internally scrolling body, and reachable header/footer actions.
- Reserve scroll clearance for fixed/sticky actions; avoid document-wide horizontal scrolling and controls hidden behind the drawer or virtual keyboard.
- **Acceptance:** Desktop and supported tablet portrait/landscape, zoom, long translations, and keyboard-open states preserve editing and bulk workflows.

### F5 — P1: Rendering and filtering have no bounded work strategy
- **Proven:** All 10,000 rows render; filtering recalculates synchronously on every keystroke.
- **Unknown:** Input latency, commit duration, memory, scroll behavior, and the relative cost of filtering versus row rendering.
- **Repair:** Require a bounded mounted-row strategy. After baseline measurement, choose existing pagination or windowing infrastructure that preserves workflow; do not introduce a dependency by default.
- Keep selection and drafts independent of mounted rows. Preserve focus, row identity, scroll position, and accessible row counts when rows are recycled.
- Profile filtering separately. Cache reusable normalization; use deferred/debounced result updates only with immediate input feedback and clear pending state. Scheduling alone does not reduce computation; chunk or offload only if measurement warrants it.
- Apply memoization only to measured repeated work with stable inputs.
- **Acceptance:** Meet the provisional gates below without incorrect results, stale-filter commits, inaccessible rows, or selection loss. Keep P1 unless runtime evidence demonstrates release-blocking task failure.

### F6 — P2: Hostile content and uploads lack defined handling
- **Proven:** Names span 1–200 characters; names are ellipsized; prices may be missing; labels may expand 60%; images may be absent or 8MB; dimensions are not reserved.
- **Unknown:** Whether full names are otherwise accessible, actual image delivery sizes, upload limits, validation, and decoding/layout costs.
- **Repair:** Test short, long, unbroken, and translated text. Retain compact table truncation but expose the full name through a keyboard/touch-accessible disclosure or drawer—not hover alone.
- Wrap labels and validation text. Display missing price as “Not set,” not zero; format valid prices by locale and currency.
- Reserve image dimensions/aspect ratio; show stable absent/broken-image fallbacks and appropriate alternative text. Use thumbnail-sized delivery for rows, not full uploads.
- Define an explicit 8MB policy: accept with suitable limits/progress, or reject before upload with the permitted size stated. Validate type, decoded dimensions, and size server-side too.
- Provide upload progress, failure, retry, and cancellation; retain the previous image until replacement succeeds. Clean up preview object URLs and stale upload ownership.
- **Acceptance:** Fixtures for all stated extremes, failed image decode, interrupted upload, and oversized input produce usable layouts and recoverable edits.

### F7 — P3: Motion needs a scoped polish pass
- **Proven:** Rows and drawer use `transition: all 300ms ease-in`; reduced-motion behavior is unspecified.
- **Unknown:** Which properties change, whether layout is animated, and whether motion is distracting or slow.
- **Repair:** Transition only intentional properties; use existing duration/easing tokens. Prefer transform/opacity for drawer movement and remove unnecessary row transitions. Provide a reduced-motion variant without delaying feedback.
- **Acceptance:** Motion preserves task speed and focus visibility; reduced motion removes nonessential movement. Promote to P1 if required accessibility behavior is confirmed absent.

## 4. Static signal reconciliation

**Decisive from this description**
- The save path suppresses rejection without representing failure: a correctness defect, not a taste judgment.
- Explicitly absent states and drawer containment establish coverage gaps.
- The 10,000-row map and synchronous filter establish an unbounded hot path relative to viewport needs—not measured slowness.
- The numeric widths, `28px` controls, broad transition, and missing image dimensions are real implementation facts requiring review.

**Require project/runtime context**
- `outline: none` does not prove invisible focus if another indicator exists.
- Icon-only does not inherently mean unnamed; accessible names must be checked.
- A global boolean is not proof of a race unless concurrent calls are reachable.
- Fixed widths and ellipsis can be appropriate for dense inventory work; page overflow and inaccessible content are the defects to establish.
- `transition: all` is risky, but not proof of dropped frames; missing dimensions raise shift risk, not a measured CLS result.
- Focus trapping is correct for a modal drawer, not automatically for a non-modal editor.
- Contrast, visual hierarchy, theme consistency, and perceived polish cannot be judged from these fragments.

Existing tokens, shared components, supported devices, and workflow contracts should decide implementation details. Static warnings justify investigation or targeted repairs—not redesign.

## 5. Measurement-first validation and rollout

**All steps below are proposed, not performed.**

1. **Baseline before optimization:** Fix representative fixtures and record supported browser/device versions, viewport, data distribution, and build mode. Include 10,000 rows, 200-character names, 60% label expansion, missing prices/images, and 8MB upload attempts.
2. **Measure distinct paths:** Initial table render, typing/filter completion, bulk selection, drawer opening, save feedback, scrolling, and upload previews. Record input-to-paint and filter completion p95, long tasks, React commits, mounted rows, CLS, and peak/retained memory.
3. **Provisional numeric gates—ratify against actual target hardware:**
   - Input-to-next-paint p95 ≤ **100ms**; final-keystroke-to-filter-result p95 ≤ **200ms**, including any debounce.
   - No main-thread task over **100ms** during filter/edit/scroll scenarios.
   - Mounted product rows ≤ **200**, or a justified viewport-plus-overscan bound agreed before implementation.
   - Route CLS ≤ **0.1**.
   - Peak JS heap ≤ **200MB**; retained heap after 20 drawer/upload cycles ≤ **10MB** above warmed baseline.
   - No unrelated interaction regression beyond **10% and 20ms** together; no peak-memory regression over **10%**.
4. **Correctness testing:** Use controlled fault injection for F1/F2, including timeout after server commit, stale responses, session expiry, permission changes, and partial batch outcomes. Run existing type, lint, test, and production-build checks.
5. **Interaction and visual validation:** Check F3/F4/F6/F7 on desktop and actual supported tablets, including touch, keyboard, screen reader, zoom, reduced motion, and slow/offline recovery. Compare existing component states and themes, not a new visual direction.
6. **Acceptance:** Every P0/P1 finding must be resolved with evidence; P2/P3 deferrals need an owner and explicit risk acceptance. No false saved state, lost draft, unauthorized write, selection drift, or unreachable critical action is acceptable.
7. **Rollout and rollback:** Separate correctness, layout/accessibility, and optimization changes into reversible increments. Stage rollout and monitor save failures, conflicts, retries, duplicate writes, and task latency without logging sensitive drafts.
8. **Rollback conditions:** Immediately halt/revert a change causing data loss, false success, permission failure, or keyboard/task blockage. Revert optimization that breaches agreed gates, materially regresses another path, or provides neither measured benefit nor meaningful simplification. Preserve drafts and never roll back into silently suppressed save failures.

**Current status:** Static audit complete; runtime correctness, accessibility, visual behavior, and performance remain unverified.
