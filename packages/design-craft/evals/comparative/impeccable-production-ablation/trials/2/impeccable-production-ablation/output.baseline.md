## 1. Sequence and verdict

**Sequence:** audit source and establish measurement baselines → harden correctness, recovery, and accessibility → polish within existing components and tokens → optimize measured bottlenecks → validate and release incrementally.

**Verdict:** Not production-ready as described: silent save failures, unsafe drawer behavior, missing recovery states, and unbounded rendering put operations work at risk; targeted hardening—not a redesign—is appropriate.

This is a read-only assessment of the supplied description. No detector, browser, build, profiler, accessibility-tree, network, or device validation was performed.

## 2. Prioritized findings

Priorities: **P0** release-blocking correctness risk; **P1** core workflow/access barrier; **P2** resilience and usability; **P3** refinement. Runtime severity remains to be verified.

| Priority | Finding | Source evidence | Runtime hypothesis / uncertainty |
|---|---|---|---|
| P0 | Save failures are silently discarded | `catch {}` suppresses errors; `saving` returns to false without an outcome | Operators may believe rejected edits persisted. The actual status copy and draft retention are unspecified. |
| P0 | Save lifecycle cannot safely represent overlapping requests | A single Boolean represents all save calls; no sequencing or concurrency protection is shown | If saves overlap, one completion can clear “saving” while another remains pending; stale writes depend on request and server behavior. |
| P1 | Drawer dismissal and interaction are unsafe | No focus trap or background blocking; Escape closes during save | Focus may escape or be lost; drafts or save outcomes may become inaccessible. Closing alone does not prove a request is canceled. |
| P1 | Essential result and recovery states are missing | Blank loading body; no empty, authorization, conflict, rate-limit, server, timeout, offline, retry, or partial-batch states | Users cannot distinguish waiting, no matches, and failed work or recover confidently. |
| P1 | Keyboard and control access are incomplete | Icon-only save/close; `.icon-button { outline: none; width: 28px; height: 28px; }`; labels and focus-visible unspecified | Accessible names or replacement focus styles may exist elsewhere; absent replacements would block reliable access. |
| P1 | Tablet layout is constrained by desktop dimensions | `.page { min-width: 1180px; }`; fixed 520px drawer | Narrow layouts likely overflow or obscure controls; exact behavior depends on containers, viewport, and surrounding CSS. |
| P1 | Rendering and input work scale with all rows | 10,000 rows render; filtering recalculates synchronously per keystroke | Input delay, long tasks, memory pressure, and slow commits are likely but unmeasured. |
| P1 | Bulk and permission behavior lacks a recovery contract | Bulk selection exists; partial failures and permission-specific affordances are not represented | Hidden selections, unauthorized attempts, or whole-batch retries could affect unintended records; current selection semantics are unknown. |
| P2 | Hostile content and images are insufficiently accommodated | Names up to 200 characters, missing prices/images, 60% label expansion, 8MB uploads; no image space reservation | Truncation, ambiguous values, shifting rows, and upload failures depend on actual content and media handling. |
| P2 | Motion is overbroad and lacks a described reduced-motion path | Rows and drawer use `transition: all 300ms ease-in` | Layout/paint properties may animate if changed; `all` alone does not prove expensive animation. |
| P3 | Density and feedback need consistency checks | Fixed column sizing, truncated names, icon-only actions, autosave status | Exact spacing, hierarchy, contrast, and copy quality cannot be judged from these snippets. |

## 3. Concrete hardening and polish

### Save integrity and state recovery
- Replace the Boolean-only lifecycle with explicit `clean`, `dirty`, `saving`, `saved`, and `error` states tied to a product and draft revision.
- Retain drafts on every failure. Show “Saved” only after server acknowledgement of the relevant revision; edits made during that request must remain dirty.
- Serialize or coalesce saves per product. Associate responses with revisions and ignore stale UI responses; use server version checks to prevent stale writes.
- Use request-aware cleanup: `finally` helps cleanup but does not by itself solve overlapping requests.
- For pending saves, define one consistent close policy: guard dismissal or allow background completion with a durable status and recoverable draft.
- Apply that policy to Escape, close buttons, backdrop clicks, and route changes. Do not silently swallow dismissal input.
- Warn on navigation with unsaved work. If persistent draft recovery is required, scope storage by user/product and apply retention and sensitive-data rules.
- Separate upload state from product-save state; do not imply an image is saved while its upload is pending or failed.

### Failures and loading
| Condition | Required behavior |
|---|---|
| Initial loading | Stable table-shaped loading state, meaningful status, and no false empty-result message. |
| Filter loading | Keep existing rows where safe, mark results as updating, and discard stale filter responses. |
| Empty results | Distinguish “no products” from “no matches”; preserve filters and provide a clear reset action. |
| 401 / 403 | Offer reauthentication or explain denied access; preserve recoverable work without continuing to expose unauthorized data. |
| 409 conflict | Retain the draft, fetch current data, and offer explicit reconcile/reapply choices; never silently overwrite. |
| 429 | Honor `Retry-After` when supplied, communicate delay, and prevent retry storms. |
| 500 / timeout / offline | Keep the draft and show actionable status. A timeout can have an unknown server outcome: reconcile before retrying unsafe writes. |
| Partial batch failure | Report success/failure counts and per-item reasons; retry only failed eligible items with safe deduplication semantics. |

- Make retry explicit where writes are not safely idempotent; bound automatic retries and use backoff where appropriate.
- Keep selection keyed by stable IDs, not row indexes. Define whether “select all” means visible rows, the page, or all matching results.
- Show selected count and scope after filtering; confirm high-impact bulk actions without changing the established workflow.
- Mirror permissions in affordances and explanations, but enforce every operation on the server.

### Hostile data and uploads
- Preserve the canonical name; truncate only its presentation. Make the full name available through keyboard/touch-accessible details, not hover alone.
- Support long unbroken strings with `min-width: 0` and appropriate wrapping in detail views.
- Format currency with locale and currency context. Display missing prices as “Not set” or an agreed placeholder—not zero.
- Allow translated labels to wrap or expand; test 60% expansion, long values, and applicable right-to-left layouts.
- Reserve image space with dimensions or `aspect-ratio`; provide distinct missing-image and failed-image fallbacks.
- Use appropriately sized thumbnails rather than full upload originals in rows; defer offscreen image work.
- Validate file size, decoded dimensions, and supported formats on client and server. If 8MB is supported, handle it; otherwise explain the limit before upload.
- Provide upload progress, cancellation, retry, and recoverable failure without dropping the rest of the edit.

### Responsive layout and accessibility
- Remove the route-wide minimum width; localize necessary horizontal scrolling to the table, keeping filters and actions reachable.
- Retain the desktop table model. Use flexible column tracks and deliberate minimums rather than compressing every column indiscriminately.
- Constrain the drawer to available inline space; use supported dynamic viewport sizing, safe-area padding, internal scrolling, and a reachable action area.
- Decide drawer modality explicitly. For a modal drawer, supply dialog semantics/name, move focus inside, contain focus, block background interaction, and restore focus on close.
- If the drawer is intentionally nonmodal, do not falsely mark it modal or trap focus; provide clear keyboard movement between editor and table.
- Use real buttons and accessible names for icon-only controls. Restore visible `:focus-visible` treatment using existing design tokens.
- A 28px target is not automatically below the 24px WCAG 2.2 AA size threshold; assess spacing and applicable exceptions. Prefer larger touch hit areas for tablet use without unnecessarily enlarging icons.
- Use native table semantics where suitable. Give row checkboxes product-specific names and expose header selection’s mixed state.
- If an interactive grid model is needed, implement its complete keyboard contract rather than adding grid roles alone.
- Associate field errors with inputs; announce save/status changes politely and urgent errors appropriately without announcing every keystroke.
- Honor reduced motion and limit transitions to properties actually intended to animate.

### Performance
- Measure filtering, React commits, DOM size, image work, and memory independently before assigning exact gains.
- Bound rendered rows through the project’s existing virtualization approach or workflow-compatible pagination; no new dependency is presumed necessary.
- Preserve selection, focus, row identity, scroll position, and table semantics across windowing or paging.
- Avoid filtering the full dataset redundantly: normalize searchable values once, cache by relevant inputs, and profile filter cost.
- Use deferred rendering or a brief debounce if appropriate. These schedule work; they do not make a costly synchronous filter intrinsically cheaper.
- Move costly filtering off the main thread or to the server only if measurements and data-consistency needs justify it.
- Apply memoization only where profiling shows avoidable work and stable props make it effective.

## 4. Static signals: decisive versus contextual

**Decisive from the supplied description**
- Errors are swallowed, required states are absent, all rows mount, filtering runs synchronously, image space is unreserved, and the listed fixed sizing and transition rules exist.
- These justify corrections or investigation without claiming measured latency, layout shift, or data loss.
- The stated drawer behavior and pending-save dismissal policy require a defined, accessible interaction and recovery contract.

**Require project/runtime context**
- `outline: none` is a failure only if no adequate replacement focus indicator exists.
- Icon-only controls are not inherently inaccessible; accessible names and discoverability must be inspected.
- A fixed drawer width can be acceptable with effective viewport constraints elsewhere.
- Ellipsis can be appropriate if full content remains accessible.
- CSS grid does not establish whether markup has correct table semantics.
- Rendering 10,000 rows is a strong risk signal, not a measured performance failure; row complexity and hardware matter.
- `transition: all` is overly permissive, but actual animation cost depends on changing properties.
- Contrast, screen-reader output, target spacing, permission enforcement, save ordering, and backend retry safety cannot be established here.

## 5. Measurement-first validation and release

1. **Baseline before changes:** agree representative desktop/tablet hardware, viewport sizes, network conditions, datasets, and explicit workflow budgets.
2. **Record separately:** route readiness, filter input-to-results latency (median/p95), long tasks, React commit duration, mounted row count, memory, image bytes, and layout shift.
3. **Exercise data extremes:** 10,000 rows, 200-character/unbroken names, missing prices/images, 60% text expansion, supported 8MB uploads, and malformed files.
4. **Test state races:** rapid edits, overlapping saves, response reordering, close/reopen, navigation, filter changes during loading, and selection across result changes.
5. **Inject failures:** each listed response/error condition, reconnects, ambiguous timeouts, and mixed batch outcomes. Verify drafts and acknowledged writes against server state.
6. **Validate access manually:** keyboard-only operation, focus restoration, zoom/reflow, tablet touch, screen-reader semantics/status, and reduced motion; supplement with automated checks.
7. **Accept correctness only when:** no false saved status, silent failure, unintended stale overwrite, lost recoverable draft, or unintended batch target appears in the test matrix.
8. **Accept usability only when:** required controls remain reachable, focus is visible and predictable, content is recoverable from truncation, and no core keyboard workflow is blocked.
9. **Accept performance only when:** agreed p95 budgets hold on target devices with no material regression in editing, selection, accessibility, or scroll behavior; compare against the same baseline.
10. **Release incrementally:** isolate save-state, layout, and rendering changes behind existing rollout controls where available; monitor failure/retry rates and workflow completion without logging sensitive drafts.
11. **Rollback conditions:** any correctness/access regression or breach of agreed performance/error budgets. Disable the responsible change, preserve pending drafts, and pause affected writes if reverting would restore known unsafe behavior.
