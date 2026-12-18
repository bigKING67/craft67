# Inventory editor — production audit

**Verdict: Not production-ready. Silent save failures, incomplete recovery paths, and unbounded table rendering put inventory integrity and operator productivity at risk. Preserve the existing design system and workflow; harden them before polishing.**

**Scope:** Read-only review of the supplied React, CSS, and behavioral descriptions. Findings distinguish source evidence from runtime hypotheses. No execution, visual inspection, automated detection, or performance measurement is implied.

## 1. Correct sequencing

| Order | Phase | Purpose |
|---|---|---|
| 1 | **Audit** | Establish source-level defects, unknowns, severity, and measurement baselines. |
| 2 | **Harden** | Protect edits, implement failure recovery, handle hostile data, and remove accessibility and tablet blockers. |
| 3 | **Optimize** | Address measured rendering, filtering, image, and interaction bottlenecks without changing workflow semantics. |
| 4 | **Polish** | Refine alignment, feedback, motion, copy, and consistency using existing system conventions. |
| 5 | **Re-audit** | Validate acceptance criteria, regressions, and release readiness. |

Capture performance baselines **before implementation**, even though optimization comes after correctness. Polish is the final refinement pass, not a substitute for hardening.

## 2. Audit health

Provisional source-based assessment, not a measured compliance or performance score.

| Dimension | Score | Principal concern |
|---|---:|---|
| Accessibility | 1/4 | Drawer interaction, suppressed outlines, and unverified control semantics |
| Performance | 1/4 | Unbounded rendering, synchronous filtering, and image handling |
| Responsive design | 1/4 | Page-level minimum width and rigid drawer geometry |
| Theming | Not assessable | No color, theme, or token definitions supplied |
| Implementation integrity | 1/4 | Save failures are swallowed; essential operational states are absent |

**Assessable subtotal: 4/16.** A complete score out of 20 would imply evidence that is unavailable.

**Preserve:** stable product ID keys, the existing filters/table/drawer workflow, the established column hierarchy, and the current design-system vocabulary.

## 3. Prioritized findings

**Evidence convention:** Confirmed means directly established by the supplied source or notes. Risk means a plausible consequence requiring verification.

### P0 — Release blockers

#### P0.1 — Save failures are indistinguishable from completion

- **Confirmed:** `saveProduct()` catches errors without reporting them, then clears `saving`.
- **Risk:** Operators may believe rejected changes were persisted. The returned promise also resolves after a caught failure, potentially misleading callers.
- **Fix:** Represent explicit clean, dirty, saving, saved, failed, offline, and conflict states. Propagate or return structured failures. Show success only after server acknowledgement. Retain the draft and provide an actionable retry.

#### P0.2 — Pending edits lack safe dismissal and concurrency guarantees

- **Confirmed:** Escape closes the drawer during pending saves; a single page-level Boolean represents saving.
- **Risk:** Draft loss, stale responses overwriting newer edits, premature completion indicators, or status appearing against the wrong product. Actual data loss is not established.
- **Fix:** Track pending operations by product ID and revision. Serialize or coalesce autosaves per product; reconcile acknowledgements against the submitted revision. Guard every dismissal path, including Escape, backdrop, navigation, and switching products.
- Preserve pending drafts until acknowledgement or explicit discard. Never treat cancelling a client request as proof the server did not commit it.

#### P0.3 — Partial bulk failures lack a recovery contract

- **Confirmed:** Partial batch failures are not represented.
- **Risk:** Operators may repeat successful mutations or leave an unknown subset of products incorrectly updated.
- **Fix:** Track per-product outcomes, report succeeded/failed/unknown counts, preserve failed selections, and retry only eligible failures. Reconcile uncertain outcomes before replaying writes. Use server-supported idempotency where available.

### P1 — Major issues; address before release

| Finding | Confirmed evidence | Risk and corrective action |
|---|---|---|
| **P1.1 Loading and empty states** | Initial and filter loading show a blank body. | Blankness can resemble missing inventory. Use dimensionally stable loading feedback; distinguish empty inventory, no matches, and failed loading. |
| **P1.2 API and permission failures** | Required HTTP, offline, and retry states are absent. | Users cannot determine what happened or recover safely. Implement the recovery matrix below. |
| **P1.3 Drawer accessibility** | No focus containment or background interaction protection. | If modal, keyboard and pointer interaction can escape the editing context. Implement consistent modal behavior and focus restoration. |
| **P1.4 Keyboard and control accessibility** | `outline: none`; Save and Close are icon-only. Labels and keyboard behavior are unspecified. | Focus or control purpose may be imperceptible. Restore visible focus, accessible names, and operable controls; verify semantics. |
| **P1.5 Tablet layout** | `.page` has `min-width: 1180px`; drawer is fixed at `520px × 100vh`. | Narrow viewports can overflow or obscure actions. Remove page-level width constraints and contain overflow within the table. |
| **P1.6 Rendering and filtering** | All 10,000 rows mount; filtering executes synchronously per keystroke. | Input delays, excessive rendering, and scrolling stalls are credible but unmeasured. Profile and bound the work. |
| **P1.7 Product identification and pricing** | Names can reach 200 characters, are ellipsized, and prices can be missing. | Similar names may become indistinguishable; missing prices may be mistaken for zero. Provide full-name access and explicit missing-value treatment. |
| **P1.8 Image resilience** | Images may be absent or 8MB; dimensions are unreserved. | Layout movement, excessive transfer, decoding pressure, and upload failures are possible. Reserve geometry and implement image-specific recovery. |
| **P1.9 Selection integrity** | Bulk selection exists; semantics across filtering and loading are unspecified. | Hidden or stale selections could affect unintended products. Define scope, retain stable IDs, and show the exact affected count. |

### P2 — Important refinement

- **P2.1 Broad transitions:** `.product-row, .drawer { transition: all 300ms ease-in; }` can animate unintended properties. Restrict transitions to intentional properties, avoid animating layout during table updates, and respect reduced-motion preferences.
- **P2.2 Touch usability:** The declared `28px` icon buttons are compact for tablet use. Increase effective touch areas toward 44×44 CSS pixels where practical without sacrificing desktop density.
- **P2.3 Localization resilience:** Fixed tracks and expanding labels create overflow risk. Allow labels to wrap, preserve critical actions, and test 160% pseudo-localized strings.
- **P2.4 Status communication:** Provide visible, persistent save and upload outcomes, with restrained live announcements. Do not rely on color, icons, or transient notifications alone.

### P3 — Final polish

- Align loading placeholders, numeric columns, checkbox baselines, and thumbnail geometry with populated rows.
- Normalize hover, selected, focus, disabled, dirty, and error treatments using existing tokens.
- Standardize action labels, retry wording, status tense, and spacing across the table and drawer.
- Remove incidental motion that adds delay without communicating a state change.

## 4. Concrete hardening specification

### Failure and recovery matrix

| State | Required behavior |
|---|---|
| Initial loading | Keep table headers and filters stable; show bounded skeleton rows and announce loading. |
| Filter loading | Retain previous results where appropriate, mark them as updating, and prevent actions against ambiguous results. |
| Empty inventory | Explain that no products exist; surface an available, authorized next action. |
| No matches | Preserve filter values and offer Clear filters. |
| 401 | Request reauthentication; retain recoverable drafts securely and resume only after identity verification. |
| 403 | Explain insufficient permission; offer read-only access where allowed. Do not repeatedly retry. |
| 409 | Preserve the local draft; show the newer server version and allow deliberate reconciliation. Never silently overwrite. |
| 429 | Respect `Retry-After`; display the next retry opportunity and avoid retry storms. |
| 500 | Retain edits, explain that saving failed, and expose an appropriate retry. |
| Timeout | Treat write outcome as unknown; reconcile server state before resubmitting. |
| Offline | Show that changes are unsaved; retain drafts and make reconnect behavior explicit. |
| Partial batch failure | Show per-item results and counts; retry only failed or reconciled items. |

For transient reads, use bounded retries with backoff and jitter. Automatically retry writes only when their replay safety is established.

### State recovery and operational safety

- Keep draft values separate from the last acknowledged server snapshot.
- Associate every edit, request, and response with the correct product and revision.
- Preserve filters, selection, scroll position, and active product through recoverable errors.
- Ensure stale filter responses cannot replace newer results.
- Distinguish **Select visible**, **Select matching**, and any broader selection scope; never silently expand selection.
- Apply permission-aware affordances consistently across row actions, drawer fields, uploads, and bulk controls. Server authorization remains authoritative.
- If draft persistence across reloads is required, scope it to the correct account and product, with expiration and cleanup.

### Hostile data and uploads

| Input | Treatment |
|---|---|
| One-character or 200-character names | Preserve compact rows, expose the complete value through keyboard-, pointer-, and touch-accessible disclosure, and show the full name in the drawer. |
| Unbroken strings | Use shrinkable grid tracks and `min-width: 0`; wrap appropriately in expanded views. |
| Missing prices | Display an explicit missing-value treatment, distinct from a legitimate zero; format known prices by currency and locale. |
| Expanded translations | Permit wrapping and flexible action groups; avoid clipping Save, Close, validation text, or column meanings. |
| Missing/broken images | Reserve a consistent thumbnail slot and provide a stable fallback without repeated failing requests. |
| Large uploads | Validate type, size, and dimensions against actual server limits; provide progress, cancellation, retry, and actionable errors. Preserve other edits. |

Use appropriately sized thumbnails rather than downloading originals into table rows. Reserve image width and height or aspect ratio, defer offscreen loading, and release temporary preview resources.

### Responsive layout

- Replace `.page`'s global minimum width with a fluid container. Keep any necessary minimum table width inside an independently scrollable region.
- Preserve the five-column hierarchy; use shrinkable tracks such as `minmax(0, 1fr)` where content permits.
- Allow filters to wrap. Keep selection count and primary bulk actions reachable without page-level horizontal scrolling.
- Constrain the drawer with `width: min(520px, 100%)`, dynamic viewport height with fallback, and an independently scrolling content region.
- Keep drawer actions reachable with the virtual keyboard open, at increased zoom, and in both tablet orientations.
- Preserve desktop density rather than converting the inventory table into an unrelated card interface.

### Accessibility

- If the drawer is modal, give it dialog semantics and an accessible title, move focus inside, contain Tab/Shift+Tab, make background content inert, and restore focus to the invoking control on close.
- If it is intentionally nonmodal, preserve background interaction and provide explicit keyboard movement between regions instead. Do not claim modal semantics without enforcing them.
- Use native buttons with accessible names for Save and Close. Restore a clear `:focus-visible` indicator using existing focus tokens.
- Prefer native table headers and checkbox semantics. Implement grid keyboard conventions only if the product deliberately uses an interactive ARIA grid.
- Give row checkboxes product-specific names; expose mixed selection state and announce bulk outcomes.
- Associate validation errors with fields; announce meaningful autosave changes politely and urgent failures appropriately without announcing every keystroke.
- Verify WCAG 2.2 AA focus visibility, keyboard access, reflow, accessible names, contrast, and status messages. Preserve useful feedback under reduced motion.

## 5. Performance: measure before optimizing

| Candidate bottleneck | Measure first | Targeted response if confirmed |
|---|---|---|
| 10,000 mounted rows | DOM size, initial render/commit time, memory, scroll traces | Window visible rows with modest overscan, or use existing pagination capabilities if workflow-compatible. |
| Synchronous filtering | Input-to-paint latency, filter CPU time, long tasks | Cache normalized searchable values, separate urgent input from result updates, and defer or chunk expensive work. |
| Save-triggered rendering | Component render counts and commit durations | Isolate save state; stabilize props and memoize expensive unaffected rows where beneficial. |
| Image loading | Transfer size, decoded memory, layout shifts | Serve thumbnails, reserve dimensions, and defer offscreen decoding/loading. |
| Broad CSS transitions | Layout, paint, and animation traces | Limit transitions to intentional properties, favoring transform and opacity for drawer movement. |

Windowing must preserve selection by ID, row identity, keyboard navigation, focus continuity, accessible row position/count, and scroll restoration. Do not trade correct editing behavior for a smaller DOM.

Avoid blanket memoization, speculative worker migrations, permanent `will-change`, or new dependencies without measured justification.

## 6. Static signals versus contextual findings

| Signal | What is decisive | What still needs context |
|---|---|---|
| Empty `catch` | Save errors are discarded by this function. | Whether another layer independently reports or recovers them. |
| `outline: none` | The declared native outline is suppressed. | Whether another selector supplies an adequate focus indicator. |
| `28px` buttons | Declared dimensions are below a common 44px touch goal. | Actual hit area and spacing. This is not automatically a WCAG 2.2 AA target-size failure; the general AA minimum is 24px, subject to exceptions. |
| Icon-only actions | Visible text labels are absent. | Accessible names may still exist through other markup. |
| `min-width: 1180px` | The page has a rigid width floor. | Actual viewport overflow, overrides, and containment. Two-dimensional tables may legitimately scroll locally. |
| Ellipsis | Overflowing names are visually truncated. | Whether full values remain accessible and sufficiently distinguishable. Ellipsis itself is not inherently defective. |
| `transition: all` | Transition scope is unnecessarily broad. | Whether expensive properties actually change or frames are dropped. |
| 10,000-row mapping | Rendering work is unbounded by viewport size. | Exact responsiveness, memory use, and severity on target hardware. |
| Fixed CSS values | Literal dimensions exist. | Whether they violate the established design system; fixed dimensions are not inherently design drift. |
| Missing descriptions | Several behaviors are undocumented. | Undocumented is not equivalent to absent unless explicitly established by the notes. |

Contrast ratios, theme support, actual accessible names, focus order, image transfer behavior, and runtime performance cannot be certified from this description.

## 7. Measurement-first validation and release gates

### A. Establish the baseline

Before changing implementation, define repeatable scenarios using representative production-shaped data:

- 10,000 products, long and duplicate-prefix names, missing and zero prices, expanded translations, absent images, and 8MB upload candidates.
- Desktop and supported tablet hardware, both orientations, keyboard-only operation, representative screen readers, increased zoom, and reduced motion.
- Cold entry, rapid filtering, fast scrolling, bulk selection, repeated edits, overlapping saves, interrupted requests, and drawer resizing.
- Record input latency, filter completion, commit durations, long tasks, DOM size, memory, image transfer, layout shifts, and save outcome accuracy.

Use equivalent datasets, devices, network profiles, and repeated trials for before/after comparisons. Report distributions rather than a single favorable run.

### B. Proposed acceptance criteria

These are release targets, **not observed results**.

| Area | Acceptance condition |
|---|---|
| Data integrity | Zero silently discarded failures, incorrect success indicators, stale overwrites, duplicate mutations, or wrong-product updates in the recovery suite. |
| Recovery | Every listed failure state has an understandable outcome and safe next action; drafts survive recoverable failures. |
| Bulk operations | Selected scope and affected count agree; partial retries never repeat confirmed successes. |
| Accessibility | Core workflow completes by keyboard and representative screen reader; focus remains visible, logical, and recoverable. No unresolved applicable WCAG 2.2 AA blockers. |
| Responsive behavior | No unintended page-level horizontal overflow, inaccessible drawer actions, or clipped critical content at supported widths and zoom levels. |
| Interaction | Proposed field target: p75 INP ≤200ms. In controlled tests, target p95 filter keystroke-to-next-paint ≤100ms and useful results within 300ms on agreed hardware. |
| Visual stability | Proposed p75 CLS ≤0.1, with reserved thumbnails and stable loading geometry. |
| Rendering | Demonstrably reduced rendering work where optimized, no sustained memory growth across repeated edit cycles, and no loss of selection or focus. |

### C. Rollout and rollback

1. Ship save/recovery fixes separately from table rendering changes so regressions can be isolated.
2. Validate failure injection, out-of-order responses, permission changes, and uncertain write outcomes before staged release.
3. Compare candidate performance against the baseline and agreed budgets; investigate material regressions rather than averaging them away.
4. Roll back affected changes immediately for data corruption, duplicate writes, incorrect selection scope, blocked editing, inaccessible core actions, or lost drafts.
5. Revert performance changes independently if they degrade keyboard behavior, selection, responsiveness, or stability. Preserve the hardened save contract.
6. Repeat the audit after fixes and complete the final visual polish pass against the existing design system.

**Release recommendation:** Hold production approval until P0 issues are resolved and P1 workflows pass validation. Performance improvements must be demonstrated, and visual polish must not conceal unresolved operational failures.
