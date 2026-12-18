# Inventory editor — production readiness audit

**Verdict: Not release-ready.** The existing workflow is worth preserving, but silent save failures, missing recovery states, inaccessible drawer behavior, and unbounded rendering create material operational risks that visual polish alone cannot resolve.

**Scope:** Read-only static assessment of the supplied React, CSS, and implementation notes. No files were modified. No automated detector, browser, build, profiler, accessibility-tree inspection, network simulation, or device testing was performed. Runtime impacts below are hypotheses unless established directly by the supplied implementation.

## 1. Recommended sequencing

| Order | Pass | Objective |
|---|---|---|
| 1 | **Audit** | Establish evidence, severity, baseline measurements, and acceptance criteria. |
| 2 | **Harden** | Protect inventory edits, implement recovery, handle hostile data, and restore accessible and responsive operation. |
| 3 | **Optimize** | Address measured rendering, filtering, image, and interaction bottlenecks without breaking workflow semantics. |
| 4 | **Polish** | Refine spacing, typography, motion, feedback, and consistency within the existing design system. |
| 5 | **Re-audit** | Verify fixes, measure regressions, and enforce release gates. |

Capture performance baselines **before** hardening, then measure again after each meaningful change. Correctness takes precedence over speed.

### Static health assessment

| Dimension | Assessment | Primary concern |
|---|---|---|
| Accessibility | High risk | Focus management, keyboard operation, save feedback |
| Performance | High risk | 10,000 mounted rows and synchronous filtering |
| Responsive layout | High risk | Page-wide minimum width and fixed drawer |
| Theming | Unverified | No theme definitions, colors, or token mappings supplied |
| Implementation integrity | Release blocker | Failed mutations are indistinguishable from successful completion |

A numerical production-readiness score would imply coverage that the supplied excerpt cannot establish.

## 2. Prioritized findings

**Evidence key:** **Confirmed** = directly present in the supplied facts. **Risk** = plausible consequence requiring runtime or broader implementation verification.

### P0 — Release blockers

#### P0.1 — Save failures are silently discarded
**Location:** `InventoryPage.saveProduct` · **Category:** Data integrity

- **Confirmed:** `catch {}` discards failures, and `saving` returns to `false` on both success and failure. The caller receives a fulfilled promise even after a rejected API request.
- **Risk:** Staff may believe price or inventory changes were persisted when they were not.
- **Fix:** Represent explicit dirty, saving, saved, and failed states. Propagate meaningful failure results, preserve the draft, provide retry, and display “Saved” only after acknowledged persistence.

#### P0.2 — Pending edits lack safe dismissal and concurrency handling
**Location:** `EditDrawer`, `saving` · **Category:** State recovery

- **Confirmed:** Escape closes the drawer during a pending save. One Boolean represents all save activity.
- **Risk:** Draft loss, premature completion indicators, or stale responses overwriting newer edits if requests overlap. Actual loss depends on surrounding state ownership and API behavior.
- **Fix:** Track mutation state by product and revision. Serialize or coalesce autosaves per product; prevent stale responses from replacing newer drafts. Apply a consistent dismissal policy to Escape, close, navigation, and product switching.

### P1 — Major issues; resolve before release

| ID | Confirmed evidence | Impact or runtime risk | Required remediation |
|---|---|---|---|
| P1.1 | Blank initial and filtering states; missing failure and empty states | Staff cannot distinguish waiting, no matches, and failure | Explicit loading, refreshing, empty, error, and retry states |
| P1.2 | Partial batch failure has no representation | Incorrect assumptions about which products changed; duplicate retries | Per-item outcomes, successful/failed counts, retry failed items only |
| P1.3 | Drawer lacks focus containment and background isolation | Keyboard focus or interaction can escape an intended modal | Establish modal semantics, focus lifecycle, and background isolation |
| P1.4 | Icon-only actions, `outline: none`; accessible names unspecified | Actions may be undiscoverable or keyboard focus invisible | Named native buttons and a visible focus treatment |
| P1.5 | `.page` has `min-width: 1180px`; drawer is fixed at 520px and `100vh` | Tablet overflow, obstructed controls, unreachable footer | Flexible page shell, localized table scrolling, viewport-aware drawer |
| P1.6 | All 10,000 rows render; filtering runs synchronously per keystroke | Input latency, expensive commits, excessive memory | Measure and bound rendering and filtering work |
| P1.7 | Names reach 200 characters, prices may be missing, translations expand | Ambiguous product identification, incorrect price interpretation, clipped controls | Explicit data formatting, flexible sizing, full-value access |
| P1.8 | Permission-specific behavior is unspecified; 401/403 are absent | Confusing unauthorized operations and potentially lost drafts | Permission-aware controls and recoverable authorization failures |

### P2 — Production quality and resilience

| ID | Evidence | Recommendation |
|---|---|---|
| P2.1 | Images have no reserved dimensions and may be absent or 8MB | Reserve thumbnail space, use appropriate image variants, provide fallbacks and upload recovery |
| P2.2 | `.icon-button` is 28×28px | Increase effective tablet hit areas toward 44×44px without unnecessarily enlarging icons |
| P2.3 | Rows and drawer use `transition: all 300ms ease-in` | Transition only intended properties; provide reduced-motion behavior |
| P2.4 | Keyboard navigation, table semantics, and selection announcements are unspecified | Verify semantic structure and complete keyboard operation; promote confirmed task blockers to P1 |

### P3 — Final polish

- **P3.1:** Normalize row alignment, numeric formatting, truncation affordances, and loading-state geometry using existing design-system conventions.
- **P3.2:** Refine drawer entrance/exit timing and autosave copy after state transitions are correct. Avoid decorative motion or competing status indicators.

## 3. Concrete remediation specification

### A. Autosave and state recovery

Replace the single global saving flag with a per-product mutation model:

```text
clean → dirty → saving → saved
                   ├── failed → retry
                   ├── conflict → reconcile
                   └── offline → pending recovery
```

- Keep the editable draft separate from the last acknowledged server snapshot.
- Capture the product ID and draft revision with each request. An acknowledgment for revision 4 must not mark revision 5 as saved.
- If edits arrive during a save, retain them and schedule the latest pending revision.
- Use server-supported version checks for conflicting writes. Ignoring stale client responses alone does not prevent stale server writes.
- On dismissal, either persist the draft outside the drawer and expose continuing save status, or require an explicit decision before discarding unsaved changes. Do not silently discard work or permanently trap users.
- Preserve filter values, selection, scroll position, and the active product through recoverable failures.

### B. Loading, failures, and recovery

| Condition | Expected behavior |
|---|---|
| Initial load | Render stable table-shaped placeholders, retain headers, and expose a loading status. |
| Filter refresh | Retain previous results where safe; indicate refreshing and prevent actions against an ambiguous result set. |
| No products | Explain that inventory is empty; offer an authorized next action. |
| No filter matches | Show the active-filter context and a clear-filters action. |
| 401 | Request reauthentication; preserve the draft securely and verify identity before resuming. |
| 403 | Explain insufficient permission; retain readable content where authorized and remove unavailable mutation paths. |
| 409 | Preserve local edits, retrieve current server values, and offer review/reconciliation rather than blind overwrite. |
| 429 | Respect `Retry-After` where available; communicate the delay and prevent retry storms. |
| 500 | Preserve work, show an actionable failure, and offer safe retry. |
| Timeout | Treat the write outcome as unknown; reconcile or use an idempotency mechanism before repeating it. |
| Offline | Clearly distinguish unsaved local work from persisted changes; recover when connectivity returns. |
| Partial batch failure | Report counts and affected products, retain failed-item selection, and retry only unresolved operations. |

Do not automatically replay non-idempotent writes merely because a request failed. Enforce permissions on the server as well as in the interface.

### C. Hostile data and uploads

- **Product names:** Support single-character names, 200-character values, unbroken strings, and non-Latin text. Keep dense row truncation if useful, but make the complete value available through keyboard, touch, and assistive technology.
- **Prices:** Distinguish missing values from zero. Use locale-aware currency formatting and an explicit accessible missing-value description.
- **Localization:** Allow labels to grow by at least the specified 60%, wrap where appropriate, and avoid fixed-height action containers. Use logical CSS properties where supported by the design system.
- **Images:** Reserve dimensions with intrinsic width/height or `aspect-ratio`; provide a predictable absent/error placeholder and use thumbnails instead of full-size originals in rows.
- **Uploads:** Validate type, size, and image constraints against server policy. If 8MB is supported, handle it without blocking editing; otherwise explain the limit before submission. Provide progress, cancellation, retry, and replacement recovery without losing other edits.
- **Image accessibility:** Use meaningful alternative text when the image conveys identifying information; otherwise avoid duplicating the adjacent product name.

### D. Responsive layout

Preserve the desktop table and drawer interaction model. Do not replace the table with a new card-based workflow.

- Remove the page-wide minimum width; assign necessary minimum widths to the table’s own scroll container.
- Allow filters and bulk controls to wrap. Keep selection counts and primary actions reachable.
- Use shrinkable grid tracks such as `minmax(0, 1fr)` and `min-inline-size: 0` on relevant children.
- Constrain the drawer to `min(520px, 100%)`, use dynamic viewport height with an appropriate fallback, and provide independent content scrolling.
- Keep drawer actions reachable when the tablet keyboard is present. Account for safe areas where applicable.
- Preserve product identity and selection visibility while horizontally scrolling; use sticky columns only if they remain usable at narrow widths and zoom.

### E. Accessibility and interaction

- Use native buttons with localized accessible names such as “Save product” and “Close editor.” Tooltips alone are insufficient.
- Restore a high-contrast `:focus-visible` indicator using existing tokens. Ensure sticky elements do not obscure focused controls.
- If the drawer is modal, provide a labelled dialog, initial focus, contained Tab/Shift+Tab navigation, inert background, safe Escape handling, and focus restoration. If intentionally non-modal, do not falsely declare or trap it as modal.
- Prefer semantic table headers, named selection checkboxes, and an indeterminate select-all state. Use an ARIA grid only if the complete corresponding keyboard model is implemented.
- Define whether select-all means visible rows or all filtered products. Announce the selection count and preserve selection by stable product ID.
- Provide polite save/loading announcements and actionable error announcements without repeatedly interrupting typing.
- Respect reduced motion by eliminating unnecessary sliding or movement while retaining state feedback.

Relevant WCAG 2.2 checks include **1.3.1, 1.4.3, 1.4.10, 2.1.1, 2.4.3, 2.4.7, 2.4.11, 2.5.8, 3.3.1, 4.1.2, and 4.1.3**. These are validation targets, not a claim of tested conformance.

### F. Performance

1. **Bound mounted rows:** Evaluate windowing through existing capabilities or pagination if compatible with the established workflow. Preserve selected IDs, focused-row recovery, row counts, scroll anchoring, and assistive-technology access.
2. **Separate input from filtering:** Keep the input responsive, avoid recalculating unchanged derived results, and defer or debounce expensive work where appropriate. Deferral does not eliminate computation; consider chunking or off-main-thread processing only if measurements justify it.
3. **Isolate updates:** Prevent drawer status changes from needlessly rebuilding the entire row list. Use stable props and targeted memoization where profiling demonstrates value.
4. **Reduce image cost:** Deliver appropriately sized thumbnails, defer offscreen images, reserve geometry, and avoid decoding many full-resolution uploads simultaneously.
5. **Narrow transitions:** Animate intended properties only, favoring transform and opacity for drawer movement. Avoid transitioning row dimensions and grid layout accidentally.

Retain `key={row.id}`: stable row identity is an existing strength and important for selection and editing correctness.

## 4. Static signals: decisive versus contextual

| Signal | What is established | What still requires context |
|---|---|---|
| `catch {}` | Save errors are discarded in this function | Whether another layer records errors or presents feedback |
| Single `saving` Boolean | Cannot represent independent concurrent mutations | Whether overlapping saves actually occur |
| `outline: none` | The default outline is removed | Whether another rule supplies an adequate focus indicator |
| 28px controls | Smaller than a comfortable tablet target | Not automatically a WCAG 2.2 AA failure: the minimum target criterion is generally 24 CSS px, subject to exceptions |
| `min-width: 1180px` | The page cannot shrink below that declared width under the supplied rule | Actual clipping, overriding breakpoints, and container behavior |
| `transition: all` | Broad transition scope is explicitly configured | Whether expensive properties change or frames are dropped |
| Ellipsis | Visible text may be truncated | Whether a complete, accessible alternative already exists |
| 10,000 rows | The supplied implementation maps every row | Actual commit times, DOM size, memory, and interaction latency |
| Unreserved images | No explicit geometry reservation is described | Actual layout shift; other container sizing may mitigate it |
| Fixed CSS values | Local measurements are present | Whether they violate existing tokens or intentional density conventions |

**Do not infer** contrast failures, missing accessible names, broken dark mode, incorrect table semantics, or specific performance metrics from absent implementation details. Similarly, a data table may legitimately require two-dimensional scrolling; that does not justify making the entire page overflow.

## 5. Measurement-first validation and release plan

### Phase 1 — Establish the baseline

Use a production build and representative desktop and tablet hardware in a future validation pass.

- Exercise 0, 1, and 10,000 rows; maximum-length names; missing prices; expanded translations; missing images; and large uploads.
- Record cold load, repeated filter typing, scrolling, bulk selection, drawer opening, editing, autosave, and closing.
- Collect input-to-paint latency, React commit duration and count, mounted row count, long tasks, memory, image transfer/decode cost, layout shift, and save acknowledgment latency.
- Record repeated runs under consistent conditions, including representative network and CPU constraints. Separate client rendering time from API latency.

### Phase 2 — Verify correctness and accessibility

- Inject every failure state in the recovery matrix, including delayed and out-of-order responses, simultaneous edits, and partial batch completion.
- Exercise keyboard-only operation, screen-reader navigation, visible focus, reduced motion, text expansion, and zoom.
- Test representative widths such as 768, 820, 1024, 1280, and 1440 CSS pixels, including tablet orientation changes and the on-screen keyboard.
- Verify selection across filtering, scrolling, retries, and any rendering optimization.

### Phase 3 — Apply acceptance gates

These are **proposed targets**, not measured results.

| Area | Release acceptance |
|---|---|
| Data integrity | Zero silent failures, false saved states, discarded pending edits, or unintended duplicate writes in the failure suite |
| Recovery | Every represented failure has a truthful status and a safe next action |
| Accessibility | All core workflows complete by keyboard; controls have names, visible focus, correct announcements, and predictable focus restoration |
| Responsive layout | No unintended page-level horizontal overflow; necessary table scrolling is contained; drawer actions remain reachable |
| Responsiveness | Target field INP ≤200ms at p75; separately target filter input-to-paint ≤100ms at p95 on agreed reference hardware |
| Layout stability | Target CLS ≤0.1 at p75; thumbnail loading does not visibly displace rows |
| Rendering | Mounted row count is bounded if windowing is adopted; measured interaction cost improves without selection or focus regressions |

### Phase 4 — Rollout and rollback

- Release mutation recovery, rendering changes, and visual refinements independently where possible.
- Use existing staged rollout controls and monitor save failures, conflicts, retries, abandoned edits, batch discrepancies, and interaction latency.
- **Stop rollout immediately** for data loss, incorrect product mutations, duplicate writes, authorization regressions, or inaccessible core workflows.
- Roll back performance changes if they regress comparable p95 interaction latency by more than an agreed threshold, such as 10%, or break selection, focus, or scroll continuity.
- Preserve save-error visibility and draft protection during rollback. Do not restore silent failure behavior as a fallback.

**Final recommendation:** Keep the existing inventory table, filters, bulk selection, and drawer. Make persistence trustworthy first, make the workflow resilient and accessible second, optimize measured bottlenecks third, and reserve visual polish for the final verified pass.
