# Inventory editor — production audit

**Verdict: Hold production sign-off.** The current implementation can silently lose edits, misrepresent save completion, and leave critical workflows inaccessible; rendering and tablet behavior also present substantial, as-yet-unmeasured risks.

**Scope:** Read-only assessment of the supplied source and product description. No runtime measurements or execution are implied. Preserve the existing design system, table, filters, drawer, and bulk-edit workflow.

## 1. Recommended sequence

| Stage | Purpose | Exit condition |
|---|---|---|
| **Audit** | Establish source-backed defects, workflow invariants, and measurement baselines. | Risks classified; representative fixtures and acceptance criteria agreed. |
| **Harden** | Protect edits, permissions, recovery, accessibility, and hostile-data handling. | Critical workflows remain correct under failure and interruption. |
| **Optimize** | Address measured rendering, filtering, image, and interaction bottlenecks. | Performance budgets met without functional regressions. |
| **Polish** | Refine spacing, truncation, motion, feedback, and responsive details. | Existing visual language holds across supported states and devices. |
| **Re-audit** | Verify the complete workflow against the baseline. | Release gates pass; rollback is available. |

Harden before optimizing: a faster editor that silently loses changes is still unsafe. Establish the performance baseline before either changes, and treat accessibility as a correctness requirement, not finishing polish.

## 2. Prioritized findings

**Evidence key:** **Confirmed** means directly established by the supplied source or notes. **Hypothesis** means a plausible consequence requiring project or runtime verification. Priority reflects workflow impact, not detector severity.

### P0 — Release blockers

| Finding | Source evidence | Risk and required action |
|---|---|---|
| Silent save failure | **Confirmed:** `catch {}` discards errors; `saving` returns to false regardless of outcome. | Users cannot distinguish failure from completion. Retain edits, expose failure, and offer appropriate recovery. |
| Unsafe save lifecycle | **Confirmed:** one Boolean represents saving; Escape closes during pending saves. **Hypothesis:** overlapping requests or drawer unmounts can cause stale status, lost drafts, or overwrites. | Track product, revision, and request identity; explicitly guard dismissal and reconcile completion. |
| Conflict and batch recovery absent | **Confirmed:** no 409 or partial-batch failure states. **Hypothesis:** retries may overwrite newer changes or repeat successful operations, depending on API semantics. | Preserve drafts, distinguish successful and failed records, prevent blind overwrite and replay. |

### P1 — Major workflow and accessibility defects

| Finding | Source evidence | Risk and required action |
|---|---|---|
| Missing operational states | **Confirmed:** blank loading body; missing empty, authorization, throttling, timeout, offline, and server-error states. | Users cannot reliably distinguish waiting, failure, or no results. Implement explicit recoverable states. |
| Drawer interaction | **Confirmed:** no focus containment or background isolation; icon-only controls. Accessible names are unspecified. | Establish modal or nonmodal behavior deliberately; provide keyboard operation, names, and focus restoration. |
| Keyboard visibility | **Confirmed:** `.icon-button` removes outlines. Replacement focus styling is unspecified. | Provide a visible, unobscured focus indicator across all interactive controls. |
| Tablet layout | **Confirmed:** `min-width: 1180px`, fixed 520px drawer, `100vh`. **Hypothesis:** page overflow and obscured controls on smaller viewports. | Localize horizontal scrolling to the table; constrain and independently scroll the drawer. |
| Rendering and filtering | **Confirmed:** 10,000 mounted rows; synchronous filtering per keystroke. **Hypothesis:** long tasks, input lag, excessive memory, and expensive commits. | Profile representative workflows; reduce rendered work and isolate urgent input updates. |
| Permissions | **Confirmed:** permission-specific affordances and 401/403 recovery are unspecified. | Verify server enforcement and align controls, session recovery, and explanations with actual capabilities. |

### P2 — Significant resilience and usability issues

| Finding | Source evidence | Risk and required action |
|---|---|---|
| Hostile content | **Confirmed:** names up to 200 characters, missing prices, expanding translations, single-line ellipsis. | Prevent clipping of essential information; provide reliable access to full values and explicit missing-value semantics. |
| Image handling | **Confirmed:** absent or 8MB images; dimensions not reserved. **Hypothesis:** layout shift, slow decoding, bandwidth and memory pressure. | Reserve geometry, use appropriate thumbnails, and expose upload progress and recovery. |
| Motion | **Confirmed:** `transition: all 300ms ease-in` on rows and drawer; reduced-motion behavior unspecified. | Limit animated properties, avoid unnecessary row transitions, and honor motion preferences. |
| Selection continuity | **Unspecified:** selection behavior across filters, bulk failures, and row unmounts. | Define selection scope and preserve identity independently of rendered rows. |

### P3 — Finishing quality

- Harmonize loading placeholders, error spacing, status wording, icon alignment, and action feedback with existing components.
- Refine transition timing, numeric alignment, and hover/pressed/disabled states after functional issues are resolved.
- Verify visual consistency rather than introducing new colors, typography, navigation, or component families.

## 3. Concrete hardening recommendations

### Save integrity and state recovery

Replace the ambiguous Boolean with explicit save state scoped to the edited record:

`clean → dirty → saving → saved | failed | conflict`

- Keep the editable draft separate from the last acknowledged server version. Only mark the submitted revision saved after a matching acknowledgment.
- Serialize or coalesce autosaves per product. If additional edits occur during a save, retain them as dirty and schedule the next save.
- Ignore stale responses for UI state; use server-supported version checks to prevent stale writes. Client sequencing alone cannot guarantee write ordering.
- During pending or dirty dismissal, preserve the draft and provide a clear wait/discard decision as appropriate. Never silently discard on Escape, navigation, or product switching.
- Treat timeout as an **unknown outcome**, not proof of failure. Reconcile with the server before replaying non-idempotent operations.
- Show persistent, textual `Saving…`, `Saved`, `Unsaved changes`, or `Save failed — Retry` feedback. Never report success from a `finally` block.
- Preserve drafts through reauthentication where safe. Any durable local persistence needs an explicit security, retention, and cleanup policy.

### Loading, failures, and recovery

| State | Required behavior |
|---|---|
| Initial loading | Keep headers and layout stable; show representative placeholders and an accessible loading status. |
| Filter refresh | Keep previous results visibly marked as updating where safe; prevent actions against ambiguous stale results. Discard obsolete responses. |
| Empty results | Distinguish empty inventory from no filter matches; offer clear filters when relevant. |
| 401 / 403 | Recover expired sessions without losing edits; explain denied access separately and prevent unauthorized actions. |
| 409 conflict | Preserve local edits, retrieve the current version, and offer review/reapply or explicit discard. |
| 429 | Respect `Retry-After` when available; avoid retry storms and communicate when retry is possible. |
| 500 / timeout / offline | Retain work, explain the failure, provide retry or reconciliation; bound automatic retries to safe operations. |
| Partial batch failure | Report succeeded/failed counts and record-level reasons; retain failed selections and retry only eligible failures. |

### Hostile data and responsive layout

- Replace the page-wide minimum width with a fluid page and a table-specific overflow container. Retain minimum column widths where operationally necessary.
- Use shrinkable grid tracks such as `minmax(0, 1fr)` and `min-width: 0` on relevant children. Keep headers and rows aligned.
- Preserve compact rows, but expose full product names through an accessible focus/touch mechanism or the existing detail drawer. Do not depend on hover or `title` alone.
- Format prices by locale and currency. Distinguish missing values from zero; use a consistent missing-value label.
- Test 60% label expansion, unbroken strings, mixed scripts, and enlarged text. Allow action groups to wrap before clipping essential controls.
- Constrain the drawer to available width, e.g. `width: min(520px, 100%)`; use dynamic viewport height with a suitable fallback, internal scrolling, and reachable actions.
- Reserve image slots with dimensions or `aspect-ratio`. Provide stable missing/broken-image fallbacks and appropriately sized thumbnails.
- Validate upload size/type against actual service limits, show progress and failure, support retry/cancel where possible, and release temporary preview resources.

### Accessibility and interaction

- If the drawer is modal, give it an accessible dialog name, move focus inside, contain tab navigation, isolate the background, and restore focus to the invoking control on close. If intentionally nonmodal, do not falsely declare it modal.
- Give Save, Close, selection checkboxes, and row actions distinct accessible names. Include product identity where repeated controls otherwise sound identical.
- Restore `:focus-visible` treatment using existing design tokens. Ensure sticky regions do not obscure focused controls.
- The 28px icon buttons are not automatically a target-size violation; inspect actual hit areas and spacing. Prefer larger touch targets on tablets without enlarging the glyphs.
- Preserve native table semantics where possible; associate headers, expose sorting and mixed checkbox state, and support keyboard selection without requiring pointer gestures.
- Announce save and result-count changes politely; surface actionable errors without repeatedly interrupting typing.
- Replace broad transitions with intentional properties such as `transform` and `opacity` where appropriate. Remove nonessential motion under `prefers-reduced-motion`.

### Performance

1. **Measure first:** separate filtering cost, React rendering, DOM/layout work, image decoding, and network latency.
2. **Reduce mounted work:** evaluate windowing using existing capabilities, with modest overscan and stable row IDs. Preserve focus, selection, scroll position, header alignment, and accessible row context.
3. **Protect input responsiveness:** keep input state immediate; defer expensive result rendering. Memoize derived data where dependencies are stable. If filtering itself blocks the main thread, consider chunking, existing worker infrastructure, or server filtering.
4. **Limit unrelated renders:** isolate drawer/save state from the table; preserve row object identity and use memoization only where profiling demonstrates benefit.
5. **Control image cost:** load thumbnail-sized assets, lazy-load offscreen images, reserve space, and avoid decoding full-size uploads for every row.
6. **Preserve bulk semantics:** selection belongs to product IDs or an explicit query scope, not virtualized DOM nodes. Clearly distinguish visible, filtered, and all-inventory selection.

## 4. Static signals versus contextual judgments

| Static signal | What is decisive | What still needs verification |
|---|---|---|
| Empty `catch` | Failure information is discarded locally. | Global error handling, API guarantees, actual persistence outcomes. |
| `outline: none` | Default outline is suppressed. | Alternative focus styling, contrast, and visibility in context. |
| Icon-only controls | Visible text is absent. | Accessible names, tooltips, and actual hit areas. |
| `28px` controls | Declared dimensions are small for touch. | Effective target size, spacing, and applicable accessibility criteria. |
| `1180px` / `520px` / `100vh` | Rigid sizing constraints exist. | Actual overflow, zoom behavior, viewport and keyboard interactions. |
| `transition: all` | Unbounded transition scope. | Which properties actually change and whether frames are dropped. |
| Ellipsis | Long content can be visually truncated. | Whether full information remains reliably accessible. |
| 10,000 rendered rows | Large mounted workload is established. | Actual interaction latency, memory, and the best optimization strategy. |
| Missing described states | Coverage gaps in the supplied surface. | Shared wrappers, API middleware, authorization, and existing system-level recovery. |

A static warning is a reason to investigate, not a measured regression or automatic compliance failure. Conversely, silent error handling warrants correction without waiting for a performance trace.

## 5. Measurement-first validation and release gates

The following are **proposed acceptance targets**, not measured results. Confirm them against supported hardware, existing budgets, and product requirements.

| Validation area | Proposed acceptance condition |
|---|---|
| Baseline | Record production-build route readiness, input-to-result latency, React commit cost, long tasks, DOM size, memory, image transfer, and layout shift before changes. |
| Save correctness | No lost drafts, false success, stale acknowledgments, duplicate mutations, or unauthorized writes in the failure/concurrency matrix. |
| Recovery | Every listed failure has an understandable state and a safe next action; failed batches remain individually recoverable. |
| Responsiveness | Target p75 INP ≤200ms and CLS ≤0.1 where representative field data exists; target p95 filter-input feedback ≤100ms in controlled tests. Measure result completion separately. |
| Rendering | Mounted row count bounded by viewport and overscan if windowed; no repeated interaction-blocking long tasks or progressive memory growth across repeated workflows. |
| Responsive layout | Validate desktop and tablet widths, portrait/landscape, text expansion, zoom, and virtual keyboard. No unintended page overflow or unreachable actions. |
| Accessibility | Complete filter → select → edit → save → close by keyboard and representative screen reader; verify names, focus order/restoration, announcements, contrast, and reduced motion. |
| Visual regression | Compare existing design-system states with loading, empty, error, selected, disabled, long-content, and missing-image fixtures. |

**Test matrix:** use 0, 1, and 10,000 products; rapid typing, scrolling, bulk selection, repeated drawer openings, overlapping saves, delayed/out-of-order responses, session expiry, offline transitions, partial failures, and large uploads. Repeat under representative desktop and tablet resource and network conditions.

**Rollout and rollback:** ship correctness fixes separately from rendering optimizations. Stage performance changes behind existing release controls where available. Compare equivalent datasets and interaction traces before and after each change.

- **Block release** on any reproducible data-loss, authorization, false-success, inaccessible critical-path, or unrecoverable batch defect.
- **Roll back an optimization** if it breaks selection, focus, scroll restoration, data correctness, or materially regresses agreed latency or memory budgets.
- **Do not roll back to silent failures.** Retain save-integrity protections independently; disable an unsafe mutation path if necessary.
- Release only after P0/P1 gates pass, measured results meet agreed budgets, and remaining P2/P3 work has explicit ownership and acceptance.
