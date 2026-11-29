## 1. Sequence and verdict

**Audit → harden → optimize → polish → targeted re-audit.** Establish baseline measurements before optimization; address correctness, recovery, accessibility, and tablet constraints before cosmetic refinement.

**Verdict:** Not release-ready: save failures are suppressed, recovery states are absent, and drawer interaction is unsafe; preserve the existing design system and workflow while hardening these boundaries.

**Scope:** Read-only assessment of the supplied snippets and notes. No files changed; no detector, browser, build, profiler, accessibility-tree, network-throttle, or device run occurred. No numerical health score is justified by this partial description.

## 2. Prioritized findings

**Evidence** means directly supplied source behavior. **Hypothesis** means a consequence requiring project inspection or runtime validation. P0 blocks release, P1 is major, P2 is moderate, P3 is polish.

| Priority | Finding and source evidence | Impact / runtime hypothesis |
|---|---|---|
| **P0** | **Failed saves become indistinguishable from completed saves.** `saveProduct` swallows rejection with `catch {}` and then clears `saving`; no error result is propagated. | Operators cannot reliably establish persistence. A false “Saved” message is a hypothesis—the status rendering is not shown—but error suppression is established. |
| **P1** | **Save lifecycle cannot describe concurrency.** A single boolean tracks all saves; Escape closes the drawer during a pending save. | If overlapping saves are possible, the first completion clears the indicator while another remains pending. Stale overwrites and draft loss depend on API ordering and drawer lifecycle. |
| **P1** | **Failure and recovery states are absent.** No 401/403, conflict, throttling, server error, timeout, offline, retry, or partial batch failure representation. | Users lack actionable recovery and may repeat mutations or lose track of batch outcomes. |
| **P1** | **Drawer isolation is missing.** Neither focus nor background interaction is contained. Save and close are icon-only; accessible labels are unspecified. | For a modal editor, keyboard focus and background actions can escape its context. Missing accessible names are a risk, not proven by icon-only presentation. |
| **P1** | **Tablet adaptation is structurally constrained.** `.page` has `min-width: 1180px`; drawer width is fixed at `520px`, height at `100vh`. | At narrower viewport widths the page exceeds available width. Actual clipping, keyboard obstruction, and loss of controls need validation. |
| **P1** | **Large rendering and filtering workload is explicit.** All 10,000 rows mount; filtering recalculates synchronously on every keystroke. | Input stalls, expensive commits, and memory pressure are likely, but their severity has not been measured. |
| **P1** | **Loading is ambiguous.** Initial and filter loads show a blank table body; empty results are not represented. | Operators cannot distinguish loading, no matches, or failure, and may act on unclear selection scope. |
| **P2** | **Hostile content handling is incomplete.** Names span 1–200 characters; prices can be missing; labels expand 60%; names are always ellipsized. | Product identity may become ambiguous; labels and values may overflow. Missing-price rendering is unknown. |
| **P2** | **Image loading and uploads lack specified resilience.** Some images are absent or 8MB; image dimensions are not reserved. | Layout shifts, decode/network cost, and upload failures are plausible; transfer behavior and actual shift require measurement. |
| **P2** | **Focus and touch treatment need verification.** `.icon-button` is `28px × 28px` with `outline: none`; focus-visible behavior is unspecified. | No replacement focus style is shown. Compact targets may impair tablet operation, but 28px alone does not prove a WCAG minimum-target failure. |
| **P2** | **Motion scope is overly broad.** Rows and drawer use `transition: all 300ms ease-in`; reduced-motion handling is unspecified. | Unintended transitions are possible; layout animation or dropped frames depend on which properties actually change. |
| **P3** | **Final presentation consistency remains unverified.** Status copy, truncation disclosure, spacing, and icon alignment are not fully described. | Review against incumbent components after functional fixes; do not invent visual defects from missing screenshots. |

**Preserve:** Stable `row.id` keys, the existing filter/table/drawer workflow, dense desktop scanning, and established component tokens. A React `.map()` is not itself a defect; its unbounded workload is the concern.

## 3. Concrete remediation

### Save correctness, recovery, and permissions
- Replace the boolean-only model with explicit `idle / dirty / saving / saved / error / conflict` states, scoped to product and revision.
- Only acknowledge “Saved” for the server-confirmed revision. An older response must not clear newer dirty edits.
- Serialize or coalesce saves per product; use server-supported version checks for conflicting edits. `finally` can clean up request bookkeeping, but does not solve overlapping saves.
- Preserve the draft and its error when a request fails. Keep retry available without forcing re-entry.
- Guard close, Escape, record switching, and navigation consistently. During a save, either keep the editor open with an explanation or retain the draft and pending operation outside it.
- Do not imply that aborting a client request reverses a server write. On ambiguous completion, reconcile authoritative state before retrying; use idempotency support where available.
- Represent failures explicitly:
  - **401:** Reauthenticate without discarding the draft.
  - **403:** Explain insufficient permission; preserve readable data and offer only authorized actions.
  - **409:** Retain local edits, fetch the current version, and offer a deliberate comparison/reapply path.
  - **429:** Respect `Retry-After`; show when retry is available.
  - **500 / timeout:** Explain failure or uncertain completion; provide safe retry/reconciliation.
  - **Offline:** Mark edits as unsynced. Do not promise persistence or background synchronization unless implemented.
  - **Partial batch failure:** Report succeeded/failed counts and row-level reasons; retry only unresolved eligible items.
- Define bulk selection by stable IDs: visible page, filtered results, or all matching products. State the scope and count; never silently expand it after filtering.
- Reflect permissions in editing and bulk affordances; server authorization remains mandatory.

### Loading, empty states, and hostile data
- Use dimensionally stable loading placeholders initially. During refiltering, retain prior results when safe, mark them as updating, and prevent ambiguous bulk actions.
- Distinguish “No inventory yet” from “No matching products”; offer the appropriate existing action, such as clearing filters.
- Support long and unbroken names with shrinkable grid tracks (`minmax(0, 1fr)` where appropriate) and `min-width: 0`.
- Retain compact ellipsis where useful, but expose the full name through keyboard/touch-accessible detail—not a hover-only tooltip.
- Render missing prices as “Not set” or the established equivalent, never zero. Format valid prices and currencies with locale-aware formatting.
- Allow translated labels and validation messages to wrap; avoid fixed control heights that clip 60% expansion.
- Treat product text as text; validate field lengths, price precision/range, and upload constraints on both client and server.
- Reserve image space with intrinsic dimensions or `aspect-ratio`; provide stable missing/error placeholders.
- Validate upload size, type, and decoded dimensions; show progress, cancellation where supported, failure, and retry. Preserve the previous image until replacement succeeds.
- Use appropriately sized thumbnails and responsive image sources; avoid sending full-size originals to every row.

### Responsive layout and accessibility
- Remove the page-wide minimum width. If columns genuinely require it, constrain horizontal scrolling to the table region rather than the whole route.
- Keep filters, bulk actions, and status usable outside that scroller. Preserve critical identifying columns and explicit access to remaining fields.
- Bound drawer width to the viewport; use dynamic viewport height with a fallback, internal scrolling, and reachable actions under the tablet keyboard.
- At narrow widths, allow the existing drawer to occupy available width without changing the editing workflow.
- Decide drawer semantics explicitly: if modal, use a labelled dialog, move focus in, contain Tab navigation, make the background inert, and restore focus on close.
- If intentionally nonmodal, do not trap focus or claim modality; provide an explicit keyboard route between editor and table.
- Give icon controls accessible names; make Save discoverable with visible text where consistent with the design system.
- Restore a clear `:focus-visible` treatment. Prefer roughly 44px touch hit areas on tablet while retaining existing icon size and density.
- Use native table and button/checkbox semantics where applicable. Add grid-style arrow navigation only if implementing the complete grid interaction model.
- Label row selection by product identity, expose select-all mixed state, and announce selected counts and meaningful save outcomes without announcing every keystroke.
- Associate validation errors with fields; provide accessible image alternatives appropriate to whether the image adds information.
- Honor reduced motion with a non-sliding or immediate drawer transition while preserving visible state feedback.

### Performance and motion
- Measure filtering, React render/commit work, image cost, and layout separately before choosing optimizations.
- Bound mounted rows with existing windowing infrastructure or workflow-compatible pagination; no new dependency is presumed necessary.
- Preserve ID-based selection, focus, scroll position, row semantics, and access to offscreen records when bounding rendering.
- Keep input updates urgent. Cache normalized search data and avoid repeated work; debounce where appropriate and discard stale filter results.
- Deferred rendering alone does not move synchronous filtering off the main thread. Consider chunking, a worker, or server filtering only if measurements justify it.
- Isolate autosave state updates so they do not unnecessarily rerender the full table; use memoization only where measured and with correct dependencies.
- Lazy-load offscreen thumbnails, reserve their dimensions, and clean up upload preview object URLs.
- Replace `transition: all` with intentional properties, preferably `transform`/`opacity` for drawer movement. Do not add blanket `will-change`.

## 4. Static signals: decisive versus contextual

**Decisive from this description**
- Save exceptions are suppressed; the UI lacks the specified failure/recovery states.
- All rows render at once, filtering is synchronous per keystroke, and image space is unreserved.
- The shown page cannot shrink below 1180px; the drawer has no focus/background containment.
- Broad transitions and outline removal exist in the supplied CSS.

**Require project or runtime context**
- `outline: none` proves outline removal, not absent focus visibility if another style supplies it.
- Icon-only controls do not prove missing accessible names; labels must be inspected.
- A 28px target is below a common 44px touch recommendation, but exceeds the WCAG 2.2 AA 24px minimum size; overlap and other conditions still matter.
- Fixed widths can be appropriate inside a scoped table scroller. `100vh` behavior depends on viewport and keyboard conditions.
- `transition: all` is a maintenance hazard, not proof of layout thrashing; changed properties determine cost.
- 10,000 mounted rows indicate risk, not measured latency. An 8MB source image does not establish that every client downloads it.
- CSS Grid does not establish missing table semantics; `ProductRow` markup is unavailable.
- Contrast, theming, bundle size, screen-reader behavior, and permission enforcement cannot be certified from these snippets.

## 5. Measurement-first validation and release gates

**All checks below are proposed, not completed.**
1. **Baseline:** On agreed desktop and tablet hardware, record initial usable-table time, filter input-to-result latency, render/commit duration, long tasks, mounted-row count, image bytes, layout shift, and memory.
2. **Fixtures:** Use 10,000 rows; long/unbroken names; missing prices/images; large uploads; 60% label expansion; supported locales; and permission variants.
3. **Correctness matrix:** Exercise every listed failure, delayed/out-of-order saves, rapid edits, close during save, session expiry, offline recovery, and partial batch retry.
4. **Interaction matrix:** Check keyboard-only use, screen-reader announcements, focus return, selection across filtering/windowing, tablet orientations, on-screen keyboard, zoom, and reduced motion.
5. **Acceptance:** Zero silent save failures, false success states, stale acknowledgments, unintended duplicate mutations, or lost drafts in the tested matrix. Batch retries must preserve successful outcomes.
6. **Accessibility/layout acceptance:** All core tasks complete by keyboard and touch; names, focus, errors, and status are perceivable; no inaccessible drawer actions or page-level overflow at supported widths. Table-only horizontal scrolling may remain.
7. **Performance acceptance:** Agree budgets before changes—for example, p95 local filter response ≤200ms on target hardware and CLS ≤0.1. Compare repeatable before/after distributions, not one favorable run; these are proposed targets, not results.
8. **Rollout/rollback:** Ship separable, reversible changes. Roll back an optimization if it breaks focus, selection, data correctness, or exceeds an agreed regression threshold; never restore silent error handling as the fallback. Pause release for any unresolved P0, then polish using existing tokens and run one focused confirmation pass.
