# Inventory editor — production readiness audit

**Verdict: Block release on silent save failures and unsafe edit recovery; harden the existing workflow before optimizing performance or polishing presentation.**

**Scope:** Read-only assessment of the supplied React, CSS, and behavioral description. No files changed. All runtime behavior, visual quality, accessibility outcomes, and performance measurements remain unverified.

## 1. Correct sequencing

| Order | Pass | Objective |
|---|---|---|
| 1 | Baseline & audit | Establish current task behavior, failure coverage, accessibility gaps, and performance baselines. |
| 2 | Harden | Protect edits, handle failures, establish accessible interaction, and accommodate hostile data and tablet layouts. |
| 3 | Optimize | Measure bottlenecks, bound expensive work, and compare candidates against the baseline. |
| 4 | Polish | Refine density, alignment, feedback, motion, and component-state consistency using existing design tokens. |
| 5 | Validate | Recheck original findings against representative workloads, devices, and recovery scenarios. |

Polish is not a substitute for correctness. A visually refined drawer that silently loses edits is still a production blocker.

## 2. Prioritized findings and remediation

**Severity:** P0 = release blocker; P1 = fix in this production pass; P2 = schedule with explicit risk acceptance; P3 = polish backlog.

Each finding distinguishes supplied evidence from consequences requiring runtime verification.

### F01 · P0 — Save failures are indistinguishable from success

**Evidence:** `catch {}` discards errors, `saving` returns to `false` regardless of outcome, and Escape closes the drawer during a pending save.

**Risk:** Operators may believe an unsuccessful edit persisted. Actual draft loss, overlapping requests, and stale-response overwrites depend on surrounding state ownership.

**Fix:**
- Track `clean → dirty → saving → saved | failed | conflict` per product and edit revision.
- Mark saved only after acknowledgment of the relevant revision. Preserve newer edits when an older request completes.
- Serialize or coalesce writes per product; use version checks and idempotency where supported.
- Keep failed drafts available with persistent, actionable feedback. Never interpret `saving === false` as success.
- Route Escape, close, navigation, and product switching through the same dirty/pending guard. Offer safe dismissal or explicit discard; never silently abandon an unresolved write.
- Reconcile ambiguous outcomes before replaying mutations.

**Acceptance:** Rejected, delayed, duplicated, and reordered requests cannot produce false success, overwrite newer edits, or silently discard drafts.

### F02 · P1 — Missing loading, failure, permission, and batch recovery states

**Evidence:** Loading leaves a blank body; the listed exceptional states are not represented.

**Risk:** Operators cannot distinguish pending work from empty inventory or determine which actions succeeded.

| Condition | What renders and what the operator can do | Context retained / acceptance |
|---|---|---|
| Initial loading | Geometry-matched placeholders, accessible busy status | Headers remain visible; no premature empty message. |
| Filter refresh | Progress indicator; retain previous results where safe, clearly marked as updating | Query and selection survive; stale responses cannot replace newer results or drive incorrect bulk actions. |
| Empty inventory / no matches | Distinct messages; offer permitted creation or clear filters | Clearing filters restores expected results. |
| 401 | Session-expired notice and reauthentication | Recover the draft under the same authorized identity; no blind mutation replay. |
| 403 | Explain denied access; disable or remove unauthorized actions appropriately | Preserve permitted context; no restricted data exposure or endless retry. |
| 409 | Explain concurrent modification; compare current server values with draft | Reload, merge, or explicitly resolve without silent overwrite. |
| 429 | Rate-limit message and retry availability | Honor `Retry-After` when provided; retain pending work. |
| 500 | Scoped error and retry action | Preserve filters, selection, and drafts; retry safely. |
| Timeout | Show outcome as unknown, not definitively failed | Check server state before resubmitting a write. |
| Offline | Persistent offline/unsaved indicator and reconnect action | Retain drafts; reconcile on reconnect rather than claiming synchronization. |
| Partial batch failure | Success/failure counts and per-item reasons | Keep failed IDs selected; retry only eligible failures, never completed items. |

Use stable product IDs for selection. Explicitly distinguish **selected visible rows** from **all matching products**, including when filters or result windows change.

Permission-specific controls must reflect actual capabilities; server authorization remains authoritative.

### F03 · P1 — Drawer interaction and keyboard accessibility are incomplete

**Evidence:** The drawer does not contain focus or block background interaction; controls are icon-only; `.icon-button` removes outlines. Accessible names and keyboard behavior are unspecified.

**Risk:** Focus may escape, disappear, or reach obscured controls. Icon-only appearance alone does not prove missing accessible names.

**Fix:**
- Preserve the intended drawer interaction model. If modal, provide a named dialog, intentional initial focus, contained Tab/Shift+Tab navigation, inert background, and focus restoration.
- If intentionally nonmodal, provide explicit navigation between drawer and table; do not falsely declare modality.
- Use native buttons with accessible names such as “Save product” and “Close editor”; restore token-based `:focus-visible`.
- Provide semantic table headers, labeled row checkboxes, mixed-state select-all, and keyboard-operable row actions.
- Announce meaningful save and upload transitions through appropriate live regions without announcing every keystroke.
- Associate validation messages with fields; support keyboard recovery to invalid inputs.
- Target **44 × 44 CSS px effective hit areas** for tablet comfort, provisionally, without enlarging every glyph or unnecessarily reducing table density.

**Acceptance:** Complete filter → select → edit → upload → save → close using keyboard alone. Focus remains visible, unobscured, and predictably restored.

### F04 · P1 — Fixed geometry conflicts with tablet support and hostile content

**Evidence:** `1180px` page minimum, fixed grid tracks, `520px` drawer, `100vh`, and single-line ellipsis.

**Risk:** Page-level scrolling, inaccessible trailing actions, clipped translations, or drawer controls beneath the viewport are plausible; actual geometry remains unverified.

**Fix:**
- Remove the page-wide minimum width; allow the page and grid children to shrink with `min-inline-size: 0`.
- Replace rigid column assumptions with responsive tracks, including `minmax(0, 1fr)` where appropriate. Keep selection, product identity, and primary actions reachable.
- Isolate unavoidable horizontal scrolling to the table region, with aligned headers and accessible scroll affordances.
- Allow filters and bulk actions to wrap without overlapping or disappearing.
- Bound drawer width to available space, e.g. `min(520px, 100%)`; use dynamic viewport sizing with fallback, internal scrolling, and clearance for persistent actions and the virtual keyboard.
- Preserve dense rows where useful, but expose complete names through keyboard- and touch-accessible disclosure or the editor, not hover alone.
- Test 1, 20, 60, and 200-character names, unbroken strings, mixed scripts, and translations expanded by 60%.
- Distinguish missing prices from zero; use localized currency formatting and aligned numeric columns.

**Acceptance:** No unintended page-level horizontal scrolling, inaccessible actions, ambiguous prices, or unrecoverably truncated product identities across supported widths and zoom levels.

### F05 · P1 — Rendering and filtering work scale with the full dataset

**Evidence:** All 10,000 rows render together; filtering recalculates synchronously per keystroke. Page-level save state can also trigger reconstruction of the row element list.

**Risk:** Input latency, excessive commits, long tasks, and memory pressure are credible but not measured. This is **not yet a performance P0**.

**Fix after baseline:**
- Establish an explicit mounted-row bound. Evaluate windowing or existing pagination patterns against the current operations workflow.
- Preserve stable row identity, cross-window selection, scroll position, keyboard focus, and accessible row relationships.
- Separate immediate input feedback from expensive result computation. Compare deferred rendering, cached preparation, or debounced remote queries according to the measured bottleneck.
- Reject stale filter results. Consider worker or server-side processing only if simpler approaches fail the agreed budget.
- Isolate autosave updates from unrelated table rendering; introduce memoization only where profiling demonstrates avoidable work.

**Acceptance:** Bounded rendering and responsive filtering at 10,000 rows, with unchanged selection semantics and correct final results.

### F06 · P1 — Images and uploads lack a demonstrated resilience contract

**Evidence:** Images may be absent or 8MB; dimensions are not reserved. Upload recovery behavior is unspecified.

**Risk:** Layout movement, unnecessary transfer/decode work, and uncertain upload completion require verification. An 8MB original does not prove an 8MB table download.

**Fix:**
- Reserve thumbnail geometry using dimensions or aspect ratio; provide consistent missing/broken-image fallbacks.
- Evaluate appropriately sized thumbnails, deferred offscreen loading, and bounded concurrent requests against measured transfer and decode costs.
- Validate file type, size, and dimensions against the actual upload contract; do not invent an 8MB rejection limit.
- Show upload progress, cancel, failure, retry, and confirmed completion. Preserve the previous image until replacement succeeds.
- Release temporary preview URLs and suppress stale completions after replacement or drawer teardown.

**Acceptance:** Missing, broken, large, canceled, and failed uploads leave stable rows and recoverable edits without falsely indicating success.

### F07 · P2 — Overbroad transitions and unspecified reduced motion

**Evidence:** Rows and drawer use `transition: all 300ms ease-in`.

**Risk:** Unintended layout or paint transitions may occur; actual animation cost and perceived timing are unknown.

**Fix:** Enumerate intentional properties, use existing motion tokens, prefer transform/opacity for drawer movement, and remove unnecessary row motion. Respect `prefers-reduced-motion` while preserving immediate state feedback.

**Acceptance:** State changes remain legible with motion reduced; no unintended geometry animation or delayed access to controls.

### F08 · P3 — Final consistency and operational polish

**Evidence:** The supplied description does not establish visual alignment, token consistency, or complete control-state treatment.

**Review rather than assume defects:** Align numeric columns, stabilize status widths, match loading geometry to populated rows, and harmonize hover, selected, disabled, error, and success states across existing components and supported themes.

Use specific feedback such as **“Changes not saved — Retry”** rather than an ambiguous generic toast.

## 3. Static signal reconciliation

| Signal | Decisive static conclusion | Requires context or runtime evidence |
|---|---|---|
| Empty `catch` | This handler suppresses save failures. | Actual persistence, notifications elsewhere, and draft loss. |
| Global `saving` boolean | Cannot independently encode failure, conflict, or multiple request ownership. | Whether overlapping saves are reachable or prevented elsewhere. |
| 10,000 rendered rows | Rendering is not bounded to a smaller visible working set. | Experienced latency, memory exhaustion, and best optimization. |
| Fixed widths and `100vh` | Explicit layout constraints exist. | Effective overflow, cascade overrides, keyboard occlusion, and device behavior. |
| `outline: none` | Removes the outline in the shown rule. | Whether an equivalent visible focus treatment exists elsewhere. |
| 28px icon buttons | Below the provisional tablet comfort target. | Effective hit region and spacing; not automatically a WCAG 2.2 AA target-size failure. |
| Icon-only controls | No visible text label. | Accessible names, semantics, and actual discoverability. |
| Ellipsis | Visual truncation is intentional when space runs out. | Whether complete content remains accessible and distinguishable. |
| `transition: all` | Transition scope is unnecessarily broad. | Which properties change, frame cost, and perceived smoothness. |
| Missing image dimensions | No stated reservation for image geometry. | Actual layout-shift magnitude and compensating container styles. |

Static signals justify investigation or corrective contracts, not invented measurements. Existing design-system exceptions should be retained where they demonstrably satisfy the underlying requirement.

## 4. Measurement-first validation and release gates

**All checks below are proposed, not executed.**

### A. Establish reproducible baselines

- Use the existing production build configuration and identical fixtures before and after each candidate change.
- Exercise 0, 1, typical, and 10,000-row datasets; include expanded translations, missing prices, absent images, and 8MB uploads.
- Cover representative desktop and supported tablet hardware, portrait/landscape, narrow viewport, 200% zoom, keyboard, touch, and reduced motion.
- Record browser/device versions, viewport, cache state, network conditions, and repeated-run distributions.
- Measure initial load, rapid filtering, scrolling, bulk selection, drawer open/close, autosave, and upload replacement.
- Capture interaction latency, React commits, long tasks, mounted rows, peak memory, transferred bytes, image decode costs, and layout shifts.

### B. Proposed performance budgets

These are **provisional acceptance targets**, not observed results or established product requirements. Ratify them against the actual supported devices before implementation.

| Metric | Proposed gate |
|---|---|
| Filter keystroke → visible input feedback | p95 ≤ 100ms |
| Final keystroke → correct local results | p95 ≤ 250ms at 10,000 rows |
| Mounted product rows | ≤ 200, or an approved viewport-relative bound |
| Main-thread work during filtering | No individual task exceeding 100ms |
| INP / LCP / CLS | p75 ≤ 200ms / 2.5s / 0.1 where representative field data exists |
| Peak memory | ≤ 10% above baseline; no sustained growth across 20 edit/upload cycles |
| Unrelated interaction regression | No increase exceeding both 10% and 20ms |

Measure cold-cache and throttled loading separately from warm interaction runs. Inspect post-interaction shifts as well as aggregate CLS; do not substitute a single lab result for field data.

### C. Correctness and accessibility gates

- Run existing type, lint, build, and relevant unit/integration checks.
- Inject every F02 failure; assert both visible recovery and resulting server/client state.
- Exercise double-save, edit-during-save, out-of-order completion, pending Escape, product switching, reconnect, and partial batch retry.
- Compare displayed values, selected IDs, and mutation targets against fixture records.
- Inspect accessibility semantics, computed focus styles, contrast, target geometry, and screen-reader announcements.
- Check first and last actionable controls at scroll boundaries, including with the drawer and tablet keyboard open.
- Compare paired desktop/tablet captures for loading, populated, empty, failed, selected, and editing states across supported themes. Review them visually rather than treating capture as approval.

### D. Acceptance and rollback

**Release only when:** F01 is resolved, all P1 workflows meet their acceptance conditions, agreed performance budgets pass, and remaining P2/P3 risks have explicit ownership.

**Rollback or reject a candidate when:**
- It introduces false success, data loss, duplicate writes, incorrect bulk scope, or authorization regressions.
- It breaks keyboard navigation, focus restoration, tablet reachability, or existing workflow semantics.
- It exceeds agreed regression budgets, or an optimization adds complexity without measurable benefit.
- It materially changes established density or visual language without approval.

Keep correctness fixes independently deployable from rendering and motion changes. Revert unsuccessful optimizations without reverting save-recovery protections.

**Current sign-off: BLOCKED — static correctness defects identified; runtime, accessibility, visual, and performance acceptance remain unverified.**
