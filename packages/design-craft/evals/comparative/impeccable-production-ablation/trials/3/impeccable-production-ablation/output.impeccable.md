## 1. Sequence and verdict

**Sequence:** static audit → establish runtime baselines → harden correctness, recovery, accessibility, and tablet behavior → optimize measured bottlenecks → polish within the existing design system → targeted regression audit.

Performance baselines come **before** optimization; final polish comes **after** behavior and layout stabilize.

**Verdict: Not release-ready as described—silent save failures and missing recovery paths are blockers; preserve the existing workflow and design system rather than redesigning the surface.**

**Scope:** Read-only review of the supplied snippets and notes. No files changed; no detector, browser, build, profiler, accessibility-tree, network-throttle, or device execution occurred. “Evidence” below means supplied source evidence; runtime consequences remain hypotheses unless logically established by that evidence.

## 2. Prioritized findings

### P0 — Release blocker

**1. Failed saves are silently discarded from the UI**
- **Evidence:** `saveProduct` catches every rejection with `catch {}` and returns to `saving=false`, without exposing an error or recovery state.
- **Impact:** Operations staff cannot reliably distinguish a completed save from a failed attempt.
- **Runtime hypothesis:** The drawer may dismiss or imply success after failure; its implementation is not supplied. Persisted data loss is not established.
- **Fix:** Represent dirty, queued, saving, saved, and failed states explicitly. Only acknowledge the specific revision confirmed by the server. Preserve unsaved input and provide a safe retry path.

### P1 — Fix before release

**2. A single boolean cannot safely represent overlapping saves**
- **Evidence:** Every invocation independently sets and clears `saving`; closing is permitted while pending.
- **Runtime hypothesis:** If calls overlap, an earlier completion can clear the indicator while another request remains pending; out-of-order writes may overwrite newer edits depending on API behavior.
- **Fix:** Track save state per product/revision, serialize or coalesce writes per product, and enforce server version checks. Do not treat a stale acknowledgement as confirmation of the latest draft.

**3. Drawer interaction is incomplete**
- **Evidence:** No focus containment or background-interaction protection; Escape closes during a save; save and close are icon-only.
- **Runtime hypothesis:** Keyboard users may reach obscured content; closing may hide failures or discard local state. Accessible names are unknown, not proven absent.
- **Fix:** Establish explicit modal versus nonmodal semantics. For a modal drawer, use a labelled dialog, inert background, contained focus, intentional initial focus, and focus return. Provide accessible action names and a safe pending/dirty close policy.

**4. Loading, failure, and recovery states are absent**
- **Evidence:** Initial/filter loading gives a blank body; empty results and all listed failure states are unrepresented.
- **Impact:** Users cannot distinguish waiting, no matches, loss of access, and service failure.
- **Fix:** Add distinct initial loading, refreshing, empty inventory, no-results, recoverable error, and access-denied states. Keep filters, drafts, and safe prior results through failures.

**5. Rendering and filtering have unbounded work relative to the viewport**
- **Evidence:** All 10,000 rows mount; filtering recalculates synchronously on every keystroke.
- **Runtime hypothesis:** Input latency, long tasks, expensive commits, and memory pressure are likely but unmeasured.
- **Fix:** Bound rendered rows through windowing or an existing supported pagination pattern; preserve bulk-selection semantics. Optimize filtering from measurements, not blanket memoization.

**6. Tablet and zoom layouts are structurally constrained**
- **Evidence:** `.page` has `min-width:1180px`; the drawer is fixed at `520px` and `100vh`; the table uses fixed column widths.
- **Runtime hypothesis:** Narrow tablet viewports, zoom, or an on-screen keyboard may obscure actions and force page-level horizontal scrolling. Actual ancestors and overrides are unknown.
- **Fix:** Allow the page shell to shrink, confine necessary horizontal scrolling to the table, and size the drawer to the available viewport. Keep essential actions reachable.

**7. Keyboard, permission, and bulk-operation contracts are unspecified**
- **Evidence:** Keyboard navigation, screen-reader labels, permission-specific affordances, and partial batch failures are not described; `.icon-button` removes the outline.
- **Runtime hypothesis:** Focus may be invisible unless another rule replaces it; selection scope or permission changes may cause unsafe operations.
- **Fix:** Verify semantics and visible focus; explicitly define selection scope and permission states. Treat server authorization as authoritative, not UI visibility.

### P2 — Hardening and next-pass quality

**8. Hostile content and images lack an explicit resilience policy**
- **Evidence:** Names reach 200 characters; labels may expand 60%; prices and images can be missing; images can be 8MB; image space is not reserved.
- **Runtime hypothesis:** Ambiguous truncation, clipped labels, layout movement, and slow image display depend on content and loading behavior.
- **Fix:** Apply the content and upload safeguards below without changing the established table hierarchy.

**9. Motion and pointer targets need refinement**
- **Evidence:** Rows and drawer use `transition: all 300ms ease-in`; icon buttons are 28×28px; reduced-motion behavior is unspecified.
- **Runtime hypothesis:** Layout properties may animate, and tablet targeting may be awkward.
- **Fix:** Transition only intended properties, generally transform/opacity for drawer motion; provide reduced-motion behavior. Enlarge tablet hit areas while preserving visual density.

### P3 — Final polish

**10. Refine feedback consistency after behavior is correct**
- **Evidence:** Loading is blank and autosave is represented only by a boolean; exact visual styling is not supplied.
- **Fix:** Align status wording, spacing, truncation disclosure, and action placement with existing components and tokens. Avoid speculative visual restyling.

## 3. Concrete remediation contracts

### Hostile data and uploads
- Keep long names contained with shrinkable grid children (`min-width:0`) and appropriate `minmax()` tracks. Expose full names in the drawer and through a keyboard/touch-accessible disclosure—not hover alone.
- Wrap long unbroken strings in detail views; preserve table scanability. Test one-character, 200-character, Unicode, and bidirectional content.
- Render missing prices as an explicit “Not set” or established equivalent, never as zero; use locale-aware currency formatting.
- Allow translated labels and validation messages to wrap. Avoid fixed-height controls that clip at 60% expansion or text zoom.
- Reserve image dimensions or aspect ratio; use stable missing/broken-image placeholders. Use meaningful alternative text only when the image adds information beyond adjacent text.
- Serve appropriately sized thumbnails rather than original uploads; defer offscreen images.
- Validate upload type, decoded content, size, and dimensions on the server, with matching client guidance. Define whether 8MB is supported or rejected; show limits before upload.
- Provide upload progress, failure, retry, and cancellation. Preserve the prior image until replacement succeeds; clean up preview resources.

### Failures and state recovery
| Condition | Required behavior |
|---|---|
| Initial loading | Labelled loading state with stable table geometry; not a blank body. |
| Filter refresh | Retain safe previous results with a visible updating state; do not misrepresent them as current matches. |
| No matches | Explain that filters returned no matches; offer clear/reset filters. |
| 401 | Preserve the draft safely, request reauthentication, and revalidate before resuming writes. |
| 403 | Explain the restriction; remove or disable forbidden actions with a reason. Do not retry blindly or keep displaying unauthorized cached data. |
| 409 | Preserve both draft and current server values; offer review/reconciliation rather than automatic overwrite. |
| 429 | Respect `Retry-After`; show queued/waiting status and bound retries. |
| 500 | Keep the draft and show a retryable failure; automatically retry writes only when safe. |
| Timeout | Treat the outcome as unknown: reconcile with the server or use an idempotency key before replaying. |
| Offline | Show “Not saved—offline”; retain draft state and define whether reconnection requires confirmation. |
| Partial batch failure | Report succeeded/failed/skipped counts and row-level reasons; retry only eligible failures. |

- Keep draft state separate from confirmed server data. A failed save must never clear the dirty state.
- Closing the drawer may continue a managed save only if its state and errors remain discoverable outside the drawer. Otherwise explain the pending operation and offer safe choices; do not silently discard.
- Aborting a client request does not prove the server cancelled a write.
- Preserve selection by stable product IDs, not row positions. Define “select visible” versus “select all matching,” including what happens when filters change.
- If drafts must survive reload, use an approved persistence policy scoped to user/product/version; avoid storing sensitive inventory data indiscriminately.

### Responsive layout and accessibility
- Preserve the desktop table. Let filters wrap; keep selection, product identity, and essential actions discoverable on tablet.
- Make the drawer no wider than the viewport; use a dynamic viewport-height strategy with fallback, scrollable content, and reachable actions when the keyboard appears.
- Prefer native table and checkbox semantics where appropriate. CSS Grid does not itself establish accessible table semantics.
- Give each row-selection checkbox a product-specific name and expose mixed select-all state.
- Add visible focus treatment through existing tokens; use native buttons with accessible names for icon actions.
- Announce save/loading outcomes through a restrained status region; link field errors to inputs and avoid announcements on every keystroke.
- Preserve focus when filtering or windowing removes rows; restore drawer focus to its opener or a logical fallback.
- Target generous tablet hit areas, commonly 44×44px, without creating overlapping invisible targets.

### Performance
- Profile initial mount, filter input, selection changes, drawer edits, and scrolling separately.
- Prefer an existing rendering solution; do not introduce a dependency by default. Windowing must retain row identities, counts, focus behavior, and cross-window selection.
- Keep input updates immediate; defer or debounce expensive result computation where justified. Scheduling does not eliminate computation—consider indexing or a worker only if measurements warrant it.
- Cancel or ignore stale filter results if filtering becomes asynchronous.
- Use stable props and selective memoization only where repeated renders are measured. Avoid making every row subscribe to unrelated drawer save state.

## 4. Static signals: decisive versus contextual

| Signal | What the static evidence establishes | What it does **not** establish |
|---|---|---|
| Empty `catch` | No failure is surfaced by this handler. | Whether another layer logs it; actual lost records. |
| 10,000 mapped rows | No rendering bound exists in this snippet. | A measured frame rate, latency, or memory total. |
| `min-width:1180px` | This element cannot shrink below that width under the shown rule. | Exact clipping or overflow behavior in the full layout. |
| `outline:none` | Default outline is suppressed. | Absence of an alternative focus indicator elsewhere. |
| 28px targets | Targets are below common 44px touch guidance. | Automatic WCAG AA failure: 28px can satisfy the 24px minimum, subject to actual geometry. |
| `transition:all` | Any changed animatable property may transition. | That layout animation or dropped frames actually occurs. |
| Fixed drawer dimensions | Width/height are not content- or keyboard-aware as shown. | That fixed dimensions are inherently wrong for this desktop workflow. |
| Ellipsis | Visible product text can be truncated. | A defect if full content remains readily available. |
| Missing descriptions | Required behavior needs verification or implementation. | Proof that every omitted ARIA attribute or stylesheet rule is absent. |

No contrast, bundle-size, theme-compliance, or accessibility-conformance score is defensible from these excerpts. Preserve the useful foundations: stable row keys, the established dense table, and the edit-drawer workflow.

## 5. Measurement-first validation and release gates

**Proposed plan—not executed:**

1. **Record the baseline:** representative 10,000-row data, row complexity, supported desktop/tablet viewport sizes, browser versions, hardware, and network conditions.
2. **Measure task-level behavior:** filter input-to-paint and result latency, long tasks, React render/commit time, mounted row count, memory, scroll stability, image bytes, and layout shifts.
3. **Exercise correctness:** overlapping saves, out-of-order responses, edits during save, close/reopen, permission changes, every listed error, interrupted uploads, and mixed batch outcomes.
4. **Exercise access/layout:** keyboard-only operation, screen-reader naming/status, focus restoration, tablet touch, keyboard-open drawer, 200% text scaling, zoom/reflow, reduced motion, and expanded translations.
5. **Compare in bounded passes:** one batched validation pass, one consolidated correction pass, then confirmation; preserve reproducible fixtures and evidence.

**Acceptance conditions**
- Every failed or uncertain write is visible and recoverable; no silent discard, false “Saved,” stale overwrite, or duplicate retry effect in the test matrix.
- Bulk-selection scope and partial outcomes remain correct across filtering and bounded rendering.
- All core tasks are keyboard-operable with visible focus and correct names; modal behavior is coherent.
- Supported tablet sizes retain reachable actions and readable forms; horizontal overflow is confined to genuinely two-dimensional table content.
- Set budgets before implementation. Proposed starting gates: p95 filter input-to-paint ≤100ms and results ≤300ms on agreed hardware, with no >10% regression in other core tasks. These are targets, not observed results.
- Image arrival does not move row geometry; loading and error states remain understandable under constrained conditions.

**Rollback conditions**
- Stage performance and layout changes independently. Roll back the implicated change for correctness, focus/selection regressions, increased error rates, or budget breaches.
- A rollback must not restore silent save failure. If correctness cannot be maintained, hold the release or disable the affected mutation path with a clear explanation.
- Final acceptance preserves existing tokens, core workflow, and selection semantics; no new dependency is required by this audit.
