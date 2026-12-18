# Inventory editor — production readiness audit

**Verdict: Block release on silent save failures and unsafe edit recovery; harden the existing workflow before optimizing or polishing it.**

The desktop-first, high-density editor is appropriate for operations staff. Preserve its table, filters, bulk actions, drawer, and existing design system. The priority is making those interactions dependable under real inventory conditions.

**Evidence boundary:** Read-only assessment of the supplied React, CSS, and source descriptions. No files changed. All runtime behavior, performance measurements, visual acceptance, and device compatibility remain unverified.

## 1. Correct sequencing

| Order | Phase | Purpose |
|---|---|---|
| 1 | **Audit + baseline** | Establish correctness gaps, device constraints, state coverage, and performance baselines before implementation. |
| 2 | **Harden** | Protect edits, handle failures, establish accessible interactions, and accommodate hostile data and tablet layouts. |
| 3 | **Optimize** | Measure the hardened implementation, isolate expensive work, and introduce bounded, evidence-backed improvements. |
| 4 | **Polish** | Refine alignment, density, motion, feedback, and interaction states using existing conventions. |
| 5 | **Validate** | Compare against baseline, exercise recovery paths, and enforce release and rollback criteria. |

Accessibility and responsive task completion belong to hardening, not the cosmetic polish backlog.

## 2. Prioritized findings and remediation

**P0** release blocker · **P1** fix in this change · **P2** schedule soon with explicit risk acceptance · **P3** polish backlog.

### P0-01 — Save failures are silently swallowed

**Evidence:** `catch {}` discards the error. Both success and failure reach `setSaving(false)`. The supplied handler does not communicate failure to its caller.

**Risk:** Operators may continue working under the false impression that an inventory change persisted. Whether the UI actually displays “Saved” is unknown.

**Fix:**
- Replace the single saving indicator with explicit `clean → dirty → saving → saved | failed | conflict` states.
- Retain the draft and last acknowledged server version separately.
- Show “Saved” only upon acknowledgement of the latest applicable revision.
- Surface persistent, actionable errors beside the editing controls, not solely in a transient toast.
- Return an explicit result or propagate errors to the state owner. Record sanitized failure diagnostics.

**Accept when:** Rejected saves never appear successful, drafts survive failure, and a successful retry reconciles the displayed row with the server response.

### P0-02 — Pending edits lack safe dismissal and recovery

**Evidence:** Escape closes the drawer during a save. The only shown persistence state is a page-level boolean.

**Risk:** Draft loss, stale responses affecting another product, or premature completion indicators if saves overlap. Actual overlap and data loss are not established.

**Fix:**
- Route Escape, close, backdrop dismissal, product switching, and navigation through one edit-lifecycle policy.
- Close clean drawers immediately. For dirty drafts, offer **Save changes**, **Discard changes**, and **Keep editing**.
- During submission, prevent destructive dismissal or transfer ownership to a persistent, recoverable save controller. Provide a timeout and recovery path rather than an indefinite lock.
- Track product ID, draft revision, request identity, and acknowledged revision. Serialize or coalesce same-product writes; reject stale UI completions.
- Use server-supported version checks and idempotency where available. Cancelling a request does not prove that the server cancelled the write.

**Accept when:** Rapid edits, double submission, switching products, delayed responses, and dismissal cannot silently discard a draft or associate a response with the wrong product.

### P1-03 — Loading, failure, permissions, and batch recovery are incomplete

**Evidence:** Initial and filter loading leave a blank body. The listed empty, failure, and partial-success states are absent.

**Risk:** An operator cannot reliably distinguish loading from zero inventory or determine which products need further action.

**Required state contract:**

| State | Render and recovery | Preserve |
|---|---|---|
| Initial loading | Table-shaped placeholders, headers, accessible loading status | Route and filters |
| Filter loading | Retain previous results with an updating indicator; prevent actions against ambiguous results | Query, selection scope, scroll where applicable |
| Empty inventory | Explicit inventory-empty message; creation action only if authorized | Current workspace |
| No matches | “No products match these filters” and **Clear filters** | Editable filter values |
| 401 | Session-expired notice; reauthenticate and resume safely | Draft and route within security policy |
| 403 | Explain unavailable action; provide authorized read-only behavior or access guidance | Permitted context; protect restricted data |
| 409 | Explain conflict; compare current and server values, reload or explicitly resolve | Local draft and server version |
| 429 | Rate-limit notice; respect `Retry-After`, enable retry when permitted | Draft and operation identity |
| 500 | Persistent scoped failure with **Retry** | Inputs, selection, last valid data |
| Timeout | Indicate uncertain outcome; reconcile before repeating a write | Draft and request identity |
| Offline | Offline and unsaved indicators; resume or retry after reconnection | Recoverable drafts and pending work |
| Partial batch failure | Report successful and failed counts, per-item reasons, **Retry failed items** | Successful outcomes and failed IDs |

Additional requirements:
- Keep loading, error, and saving ownership independent for filters, individual products, uploads, and batches.
- Prevent stale filter responses from replacing newer results.
- Define whether bulk selection means visible rows or all matching results. Display the scope and count before applying operations.
- Enforce permissions on the server; hide or explain unavailable actions consistently in the UI.
- Verify every matrix row with controlled responses, including recovery and preserved context. Never blindly retry non-idempotent mutations.

### P1-04 — Drawer interaction and accessibility are incomplete

**Evidence:** No focus containment or background interaction protection; icon-only actions; `outline: none`; `28px` icon buttons. Accessible names and keyboard behavior are unspecified.

**Risk:** Users may lose focus, operate obscured controls, or struggle to identify and activate actions.

**Fix:**
- Establish whether the drawer is modal. If modal, provide a named dialog, initial focus, focus containment, inert background, and focus restoration to the invoking row.
- If intentionally nonmodal, preserve deliberate keyboard movement between regions; do not falsely declare modal semantics.
- Use native buttons with accessible names such as “Save product” and “Close editor.” Prefer a visible Save label where consistent with existing patterns.
- Restore a conspicuous `:focus-visible` treatment across all controls and supported themes.
- Provide semantic table headers, named selection checkboxes, an indeterminate select-all state, and appropriate keyboard operation. Avoid adopting an ARIA grid without implementing its keyboard contract.
- Announce meaningful save and result changes through a restrained live region; associate field errors with their inputs.
- Preserve focus when rows update or unmount. Ensure focused controls are not covered by fixed drawer actions.
- Target **44 × 44 CSS px effective touch areas** on tablets provisionally, without enlarging every visible glyph or sacrificing desktop density.

**Accept when:** Keyboard-only and screen-reader users can filter, select, edit, upload, recover from errors, and return to the originating context without inaccessible or unintended interactions.

### P1-05 — Global minimum width and fixed geometry threaten tablet usability

**Evidence:** `.page` has `min-width: 1180px`; row tracks include four fixed widths; the drawer is `520px` wide and `100vh` tall.

**Risk:** Document-level scrolling, clipped actions, obscured columns, and inaccessible fields with the tablet keyboard open. Exact failure widths require rendered inspection.

**Fix:**
- Remove the global minimum width; allow the page and nested layout containers to shrink with `min-inline-size: 0`.
- Keep filters and bulk actions outside the table's horizontal scrolling region. Allow controls to wrap without losing their labels or active state.
- Replace rigid row tracks with shared, content-aware column definitions using `minmax()` and sensible minimums. Keep headers aligned with rows.
- Isolate unavoidable horizontal overflow to an accessible table region. Preserve product identity, selection, and access to critical actions.
- Bound drawer width to available space, e.g. `min(520px, 100%)`; use dynamic viewport height with fallback, internal scrolling, and safe-area clearance.
- Keep drawer actions reachable when zoomed, rotated, or using the software keyboard. Reserve scroll clearance beneath sticky controls.

**Accept when:** Desktop and supported tablet widths retain every essential operation without page-level horizontal overflow or unreachable controls.

### P1-06 — Rendering, filtering, and image work lack explicit bounds

**Evidence:** All 10,000 rows render together; filtering is synchronous per keystroke; image dimensions are not reserved; uploads may reach 8 MB.

**Risk:** Expensive mounts, delayed input, unnecessary row reconciliation, memory pressure, image-related shifts, and slow updates. None of these costs has been measured.

**Fix after baseline:**
- Establish an explicit mounted-row bound. Compare existing pagination capabilities with windowing if continuous scrolling is required.
- Preserve stable row IDs, cross-page selection, focus restoration, scroll position, and accessible row metadata.
- Separate input updates from expensive result computation. Evaluate deferred filtering, indexed preparation, or server filtering according to measured costs.
- Profile whether page-level saving updates invalidate unaffected rows before introducing memoization or relocating state.
- Reserve thumbnail dimensions and use appropriately sized previews. Evaluate offscreen loading and image decoding against actual transfer and memory evidence.
- Validate upload size, type, and dimensions against the accepted product contract. Show progress, cancellation, failure, and retry; release temporary preview resources.

**Accept when:** Work is bounded at 10,000 rows, measured interaction budgets are met, and optimization does not break selection or editing semantics.

**Severity remains P1** unless target-runtime evidence demonstrates blocked task completion or exhaustion.

### P2-07 — Hostile data can obscure product identity and values

**Evidence:** Product names are single-line ellipsized; names range from 1–200 characters; prices and images may be absent; translations may expand by 60%.

**Risk:** Operators may confuse similarly named products, misread missing values, or encounter clipped localized controls.

**Fix:**
- Preserve compact table rows, but provide full-name disclosure accessible by keyboard and touch, plus the complete name in the drawer.
- Test 1, 20, 60, and 200-character names, unbroken identifiers, emoji, and supported writing directions.
- Distinguish missing prices from zero. Format monetary values using the product's currency and locale rules; align numeric columns consistently.
- Give missing and failed images a stable, neutral fallback with appropriate alternative text.
- Permit translated labels to wrap or grow; avoid fixed-height text containers. Verify persistent action availability at 160% label length.
- Promote to P1 if truncation prevents accurate identification or completion of a supported workflow.

### P3-08 — Broad transitions and final visual consistency need refinement

**Evidence:** Every row and the drawer use `transition: all 300ms ease-in`.

**Risk:** Unintended property animation and inconsistent feedback. Actual sluggishness and rendering costs are unverified.

**Fix:** Restrict transitions to intentional properties, use existing timing tokens, remove unnecessary row motion, and support `prefers-reduced-motion`. Treat any essential reduced-motion accessibility gap as P1.

Polish shared spacing, column alignment, numeric typography, status copy, and hover/focus/disabled/error states together. Match loading placeholders to loaded geometry. Retain the established visual language and operational density.

## 3. Static signal reconciliation

Static patterns are not equally conclusive. Separate demonstrated implementation defects from contextual review prompts.

| Signal | Decisive conclusion | Requires additional evidence |
|---|---|---|
| Empty `catch` | Failure is discarded in the shown handler | Whether another layer reports or recovers it |
| Shared `saving` boolean | Cannot independently represent concurrent operations | Whether concurrency occurs or is prevented elsewhere |
| 10,000-row mapping | Full-list rendering without a shown bound | Latency, memory, frame rate, device impact |
| Synchronous filtering | Work occurs for each keystroke | Whether it exceeds interaction budgets |
| `min-width: 1180px` | A real minimum-size constraint exists | Actual clipping, enclosing scroll behavior, responsive overrides |
| `outline: none` | Default outline is removed by this rule | Whether another visible focus indicator replaces it |
| `28px` buttons | Declared size is below the proposed tablet comfort target | Effective hit area, spacing and accessibility compliance |
| Icon-only controls | Visible text identification is absent | Accessible names, intended conventions, user comprehension |
| Ellipsis | Visible text may be truncated | Whether full identity is accessible elsewhere |
| `transition: all` | Animation scope is unnecessarily broad | Which properties change, actual animation cost and motion experience |
| Missing image dimensions | No reservation is described | Actual layout shifts and compensating container geometry |

A 28 CSS-pixel target is not automatically a WCAG 2.2 AA target-size failure: the general minimum is 24 CSS pixels, subject to applicable exceptions. The proposed 44-pixel tablet target is a separate comfort standard.

Likewise, fixed dimensions and dense tables are not inherently defects. Retain justified design-system conventions where they satisfy the operational and accessibility requirements. Contrast, theme parity, effective hit areas, and actual focus appearance cannot be certified from these excerpts.

## 4. Measurement-first validation and release gates

### A. Establish a reproducible baseline

Before selecting performance interventions:

- Use equivalent production builds, fixed data fixtures, identical interaction sequences, and representative desktop and tablet hardware.
- Cover 0, 1, typical, and 10,000 rows; rapid filter changes; bulk selection; repeated drawer openings; overlapping edits; absent and 8 MB images.
- Include desktop widths such as 1280 and 1440, tablet portrait and landscape widths such as 768, 820, and 1024 CSS pixels, plus zoom and software-keyboard conditions.
- Compare cold and warm loads, normal and constrained networks, slow responses, and offline recovery.
- Record browser/device versions, cache conditions, fixture identity, sample counts, and variability. Repeat interactions sufficiently to establish meaningful percentiles.
- Attribute delays using interaction traces, React commit measurements, mounted DOM counts, long tasks, image transfers, layout shifts, and memory observations.

### B. Proposed performance acceptance budgets

These are **provisional targets for ratification**, not measured results or existing product commitments.

| Metric | Proposed gate at supported workload |
|---|---|
| Input-to-next-paint during filtering | p95 ≤100 ms |
| Filter-to-correct-results, local data | p95 ≤300 ms |
| Longest main-thread task during typing | ≤100 ms; investigate recurring tasks above 50 ms |
| Mounted product rows | ≤200 for an initial bounded-render candidate; adjust to viewport and overscan evidence |
| INP / LCP / CLS | p75 ≤200 ms / ≤2.5 s / ≤0.1 respectively, where representative field data exists |
| Memory | No sustained retained-growth trend after 20 edit/upload/close cycles; investigate >10% post-cleanup growth |
| Untargeted interaction regression | No increase exceeding both 10% and 20 ms versus comparable baseline |

Separate network wait from local interaction cost. Check post-interaction shifts as well as initial-load CLS. Do not substitute a single laboratory interaction for field INP.

### C. Functional, accessibility, and visual acceptance

- **Persistence:** Inject every failure in P1-03, delayed and out-of-order completions, double saves, unmounts, and reconnects. Reconcile visible data against acknowledged records.
- **Bulk operations:** Change filters during selection, fail a subset, retry, and prove successful items are not applied twice.
- **Accessibility:** Inspect computed names and roles, contrast, keyboard order, focus containment and restoration, target geometry, announcements, and reduced motion with representative assistive technology.
- **Responsive:** Verify first and last actionable controls, tablet rotation, zoom, long translations, drawer scroll boundaries, and pointer hit-testing under fixed elements.
- **Visual consistency:** Compare paired before/after captures across supported themes and loading, empty, error, selection, and editing states. Review alongside existing component equivalents.
- **Engineering:** Run applicable type, lint, unit, integration, and production-build checks. Verify cleanup of requests, subscriptions, and upload preview resources.

### D. Release and rollback conditions

**Release only when:**
- P0 and P1 findings are resolved and verified; remaining P2/P3 risks have explicit owners and acceptance.
- No silent write failure, stale overwrite, duplicate batch mutation, or inaccessible essential action remains.
- Performance passes agreed budgets on supported devices without changing workflow semantics.
- Visual review confirms consistency with the existing design system.

**Rollback or disable the affected change when:**
- Any edit-integrity, authorization, selection, or recovery regression appears.
- A performance intervention fails to improve its target metric or introduces an unacceptable regression elsewhere.
- Bounded rendering breaks keyboard navigation, selection continuity, or product identification.
- Responsive or motion changes make an essential action less accessible.

Keep optimization changes independently reversible. Do not roll back correctness protections merely to recover benchmark performance.

---

**Current disposition: BLOCKED — static findings established; runtime validation incomplete.** The immediate priority is trustworthy save and recovery behavior, followed by accessible tablet operation and measured performance improvements. No redesign or new dependency is required by the available evidence.
