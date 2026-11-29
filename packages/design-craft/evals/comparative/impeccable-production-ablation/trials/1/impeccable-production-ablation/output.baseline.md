## 1. Sequence and verdict

**Sequence:** Audit source and establish baselines → harden correctness, recovery, and access → polish within existing design-system patterns → optimize measured bottlenecks → validate and release incrementally. Address obvious structural costs during hardening, but do not substitute performance work for save safety.

**Verdict:** Not production-ready on the supplied evidence: silent save failures and missing recovery states are release blockers; accessibility, tablet constraints, and eager rendering require targeted hardening—not redesign.

This is a read-only assessment of the supplied description. No detector, browser, build, profiler, accessibility-tree, network-throttle, or device run was performed.

## 2. Prioritized findings

Priorities: **P0** = release blocker; **P1** = required production hardening; **P2** = robustness/polish; **P3** = measured refinement. Runtime hypotheses below are risks, not observed outcomes.

| Priority | Finding and source evidence | Runtime hypothesis / verification needed |
|---|---|---|
| **P0** | **Save failures disappear.** `catch {}` suppresses errors; `saving` returns to `false` regardless of outcome. Failure/retry states are absent. | Users may interpret completion as success and leave with unsaved changes. Confirm persistence and status behavior under failed requests. |
| **P0** | **Conflicting and partial writes lack recovery.** No 409 or partial batch failure state is represented. | Stale edits may overwrite newer work, or retries may repeat successful operations; actual risk depends on API concurrency and idempotency guarantees. |
| **P1** | **Save lifecycle is underspecified.** One boolean represents saving; Escape closes the drawer during a pending request. | If requests overlap, the first completion can clear the flag while another is pending. Closing may discard context or edits; unmount and draft behavior need inspection. |
| **P1** | **Drawer interaction is unsafe if modal.** Neither focus nor background interaction is contained; save/close are icon-only; labels and keyboard behavior are undescribed. | Focus may reach obscured controls. Icon-only controls may lack names, but icon-only appearance alone does not establish that. Confirm modal versus nonmodal intent. |
| **P1** | **Focus styling is removed locally.** `.icon-button` has `outline: none`; targets are 28×28px. | Keyboard focus may be invisible unless another style replaces it. Touch operation may be difficult; actual hit area and spacing matter. |
| **P1** | **Core states are missing.** Loading has a blank body; empty, auth, permission, rate-limit, server, timeout, offline, and retry states are absent. | Users cannot reliably distinguish waiting, no results, denied access, and failure, or know whether edits remain safe. |
| **P1** | **Tablet layout has a hard constraint.** `.page` has `min-width: 1180px`; drawer is fixed at 520px and `100vh`. | Narrow viewports likely overflow; drawer controls may be obscured by browser chrome or the on-screen keyboard. Exact impact requires viewport testing. |
| **P1** | **Large synchronous work is explicit.** All 10,000 rows render; filtering recalculates on every keystroke. | Input latency, long tasks, memory pressure, and slow drawer interaction are likely; severity depends on row complexity, hardware, and data. |
| **P1** | **Bulk-selection semantics are not described.** The workflow includes bulk selection and filtering. | Hidden selections, scope confusion, or stale permissions could cause unintended edits. Inspect selection persistence and request construction before classifying as a defect. |
| **P2** | **Hostile content is insufficiently accommodated.** Names reach 200 characters; labels expand 60%; prices/images may be absent; images may be 8MB. Names are always truncated. | Critical distinctions may be hidden; missing prices may be misread; upload/decoding costs may disrupt work. |
| **P2** | **Images reserve no dimensions.** | Layout movement is likely when images load; quantify with actual row/image styling. |
| **P2** | **Motion is broad and unspecified.** Rows and drawer use `transition: all 300ms ease-in`; reduced-motion behavior is undescribed. | Unintended properties may animate or trigger costly work. The declaration alone does not prove dropped frames. |
| **P3** | **Rendering and timing refinements remain unmeasured.** | Extra memoization, caching, overscan tuning, and animation-duration changes need evidence rather than blanket application. |

## 3. Concrete fixes

### Save safety, failures, and recovery
- Replace the boolean-only contract with explicit states: clean, dirty, saving, saved, failed, and conflict; distinguish pending changes from confirmed persistence.
- Preserve the draft on every failure. Associate responses with product ID and draft revision so stale completion cannot mark newer edits saved.
- Serialize/coalesce autosaves per product or use request/version tokens; keep unrelated products independent. Derive pending status from actual requests.
- Use server version checks for concurrent editing. On 409, retain local edits and offer review/reload/merge choices; never silently overwrite.
- Make repeated submissions safe through the API’s idempotency mechanism where supported. A timeout does not prove the server rejected the write.
- Define close behavior: pending saves continue safely outside the drawer, or closing requires an explicit safe choice. Canceling a client request is not undoing a server write.
- Keep a recoverable draft across drawer closure and transient reauthentication. If persistent storage is needed, define retention, user isolation, and sensitive-data rules.
- Track bulk results per product; report succeeded/failed/pending counts and retry only eligible failures. Preserve failed selections and their reasons.
- Store selection by stable IDs, not row positions. Clearly distinguish selected visible rows from all matching rows; disclose hidden selections and confirm mutation scope.

| State | Required behavior |
|---|---|
| Initial loading / filtering | Show labeled progress; preserve headers and layout. Keep prior results where useful, marking them as updating rather than presenting them as current. |
| Empty inventory / no matches | Use distinct messages; offer the relevant creation action only if permitted, or clear/reset filters. |
| 401 | Preserve edits and offer reauthentication; do not loop retries. |
| 403 | Explain insufficient permission; keep permitted read access. Server authorization remains authoritative. |
| 409 | Keep both revision context and local draft; require deliberate conflict resolution. |
| 429 | Respect `Retry-After`; show delayed retry state, with bounded backoff rather than repeated submissions. |
| 500 / timeout / offline | Keep edits, explain uncertainty, and offer safe retry. Reconcile ambiguous writes before resubmission where needed. |
| Partial batch failure | Show item-level results and recovery; never report blanket success or blindly rerun the whole batch. |

### Hostile data and uploads
- Keep truncation for dense rows if required, but provide a keyboard- and touch-accessible way to read the full name; do not rely only on hover or `title`.
- Use `minmax(0, 1fr)`/`min-width: 0` where appropriate; allow surrounding labels and validation messages to wrap. Test unbroken strings and expanded translations.
- Render missing prices explicitly, distinct from zero; use locale-aware number/currency formatting and preserve valid zero values.
- Give absent/broken images a stable fallback. Reserve width/height or aspect ratio before loading.
- Define upload limits from backend requirements. Validate size, dimensions, and supported formats on client and server; do not trust file extensions alone.
- Provide preview, progress, cancel, failure, and retry states. Use bounded upload concurrency, appropriately sized thumbnails, and release temporary object URLs.
- Ensure upload completion and product-save completion have a defined relationship so a product cannot appear saved while its image silently failed.

### Responsive layout and accessibility
- Remove the page-wide minimum width. Keep dense table overflow inside a labeled horizontal-scroll region, with filters and primary actions fitting the viewport.
- Preserve existing columns/workflow; use deliberate column sizing rather than shrinking everything. Do not silently hide operationally important fields.
- Cap drawer width to the viewport, use a dynamic-height strategy with fallback, and make its body scroll while keeping actions reachable.
- Verify whether the drawer is modal. If modal: name it, move focus inside, contain focus, make background content inert, and restore focus on close.
- If nonmodal: do not declare it modal or trap focus; provide clear keyboard entry/exit and prevent it from hiding focused background controls.
- Use native buttons with accessible names and visible focus indicators. Retain recognizable design-system icons, adding visible labels for critical actions where appropriate.
- A 28px target is not automatically a minimum-target failure; increase touch hit areas toward 44px where feasible and verify spacing and non-overlap.
- Use semantic table headers and labeled row-selection checkboxes. Add grid-style arrow navigation only if implementing the complete interaction pattern.
- Announce save/error status without stealing focus; avoid announcing every autosave keystroke. Associate field errors with their controls.
- Replace `transition: all` with intentional properties; honor reduced motion by removing nonessential movement.

### Performance without workflow regression
- Window the 10,000-row rendering using existing project capabilities, or consider compatible pagination if windowing cannot preserve required behavior.
- Preserve selection, edit state, focus, and row identity outside mounted row components. Ensure keyboard and assistive-technology access to offscreen records.
- Separate immediate input updates from expensive filtering. Measure whether debouncing, cached search fields, deferred rendering, or server filtering is appropriate.
- Avoid treating deferred rendering as a reduction in computation. Consider chunking/worker execution only if measured CPU cost warrants the added complexity.
- Serve thumbnail-sized assets, lazy-load offscreen images, and bound decoding/upload work.
- Profile row commits before adding memoization; stable keys already exist and should be preserved.

## 4. Static signals: decisive versus contextual

**Decisive from the description:** swallowed errors, absent recovery states, eager rendering of 10,000 rows, synchronous filtering, page minimum width, unreserved image dimensions, and broad transitions are real implementation facts.

**Require context before asserting impact or compliance failure:**
- `outline: none` requires checking replacement focus styles; icon-only requires checking accessible names.
- 28px controls require measuring effective hit area and spacing—not an automatic accessibility failure.
- Drawer focus containment depends on modal intent; Escape itself is expected behavior, but save/draft handling must be safe.
- Ellipsis is acceptable when full information remains accessible; fixed column sizes can be valid in a contained dense table.
- `100vh`, large images, and `transition: all` signal risks, not measured clipping, transfer size, or frame-rate failures.
- Missing permission affordances do not prove missing server authorization.
- No static signal establishes actual latency, layout-shift scores, screen-reader behavior, or backend data loss.

## 5. Measurement-first validation and release gates

1. **Baseline before changes:** record current route load, first usable rows, input-to-results latency, drawer-open latency, React commit time, long tasks, memory, layout shifts, image bytes, and save completion/error rates.
2. **Use representative fixtures:** 10,000 rows; short/200-character/unbroken names; zero/missing prices; expanded translations; absent, broken, and 8MB images.
3. **Exercise lifecycle races:** rapid edits, overlapping saves, product switching, close/reopen while pending, stale responses, filter changes during bulk operations, and permission changes.
4. **Inject failures in a controlled test environment:** every listed status, lost response after server commit, offline/reconnect, and mixed batch outcomes. Verify persisted state independently of UI status.
5. **Test real interaction coverage:** desktop and supported tablet widths, zoom, touch, on-screen keyboard, keyboard-only flow, reduced motion, and supported screen-reader/browser combinations.
6. **Set budgets before optimization:** agree supported hardware and datasets; candidate targets are p95 input response ≤100ms and filtered results ≤300ms. Measure both, not merely spinner appearance.
7. **Acceptance gates:** no silent failure; no newer draft marked saved by an older response; no unintended duplicate mutation; recoverable conflict/partial failure; correct bulk scope; reachable controls and visible focus; no page-level overflow at supported widths.
8. **Performance gates:** meet agreed latency budgets without accessibility or correctness regressions; confirm bounded rendered rows and no progressive memory growth across repeated edit/upload cycles.
9. **Release incrementally:** separate save-state, layout/accessibility, and rendering changes; canary with privacy-safe telemetry for failures, retries, conflicts, latency, and abandoned dirty drafts.
10. **Rollback conditions:** any lost edit, incorrect success state, duplicate mutation, selection-scope error, blocked keyboard path, or material budget regression. Revert the affected change while retaining safe error reporting and draft recovery; disable unsafe mutations rather than restoring silent failure.
