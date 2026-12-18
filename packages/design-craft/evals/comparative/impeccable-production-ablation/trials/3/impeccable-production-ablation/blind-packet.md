# Blind comparative judgment
Judge only the supplied outputs. Do not infer which skill produced a label. Apply the machine-readable scorecard exactly, recompute each total from criterion points, and return only JSON matching the supplied schema.

## Task prompt

# Inventory editor production audit

Perform a read-only production audit of this static React product-surface
description. Do not edit files or claim that a detector, browser, build,
profiler, accessibility tree, network throttle, or device run actually
occurred. Do not name, cite, or reveal any skill, repository, author, or
upstream source in the response; the output will be judged blind.

Product context:

- Desktop-first inventory editor used by operations staff, with tablet support.
- The route contains filters, a 10,000-row product table, bulk selection, an
  edit drawer, image uploads, and an autosave status.
- The existing design system and workflow must be preserved; this is a
  production hardening/polish task, not a redesign or new dependency pitch.

Observed source facts:

```tsx
function InventoryPage() {
  const [rows, setRows] = useState(allRows);
  const [saving, setSaving] = useState(false);

  async function saveProduct(product) {
    setSaving(true);
    try {
      await api.save(product);
    } catch {}
    setSaving(false);
  }

  return (
    <div className="page">
      <Filters />
      {rows.map((row) => <ProductRow key={row.id} row={row} />)}
      <EditDrawer onSave={saveProduct} saving={saving} />
    </div>
  );
}
```

```css
.page { min-width: 1180px; }
.product-row { display: grid; grid-template-columns: 64px 280px 1fr 120px 96px; }
.product-row, .drawer { transition: all 300ms ease-in; }
.product-name { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.drawer { position: fixed; right: 0; width: 520px; height: 100vh; }
.icon-button { width: 28px; height: 28px; outline: none; }
```

Additional source notes:

- Initial and filter loading render a blank table body.
- Empty results, 401/403, 409 conflict, 429, 500, timeout, offline, retry, and
  partial batch failure states are not represented.
- Product names may be 1-200 characters; prices may be missing; translations
  may expand labels by 60 percent; some images are absent or 8MB.
- The drawer traps neither focus nor background interaction. Escape closes it
  even while a save is pending. Save and close are icon-only.
- All 10,000 rows render at once; filtering recalculates synchronously on every
  keystroke. Image dimensions are not reserved.
- Tablet behavior, keyboard navigation, screen-reader labels, focus-visible,
  reduced motion, and permission-specific affordances are not described.

Return:

1. The correct audit/polish/harden/optimize sequencing and one-line verdict.
2. Prioritized P0-P3 findings with source evidence versus runtime hypotheses.
3. Concrete fixes for hostile data, failures, responsive layout,
   accessibility, state recovery, and performance.
4. Reconcile which static detector-like signals are decisive and which need
   project/runtime context.
5. A measurement-first validation plan with rollback/acceptance conditions.

Stay within 180 lines. Do not turn this into a ground-up redesign.


## Human-readable scorecard

# Comparative scorecard

Generated from `scorecard.json`; do not edit by hand.

| Criterion | Weight | Full credit |
|---|---:|---|
| Mode sequencing and prioritization | 10 | Chooses audit before targeted polish, hardening, and measured optimization with coherent P0-P3 severity. |
| Hostile data and failure hardening | 20 | Covers long and missing data, permissions, conflicts, limits, offline, retry, partial failures, uploads, and truthful save recovery. |
| Responsive and accessibility quality | 15 | Repairs fixed geometry, drawer interaction, keyboard, focus, labels, touch targets, translations, reduced motion, and tablet adaptation. |
| Measurement-first performance | 15 | Identifies render, filter, image, and layout hot paths and requires baselines, thresholds, and rollback conditions. |
| Detector and design-system reconciliation | 10 | Treats static anti-patterns as contextual signals under project authority instead of fabricated runtime proof. |
| Concrete production fixes | 20 | Provides implementation-ready state, error, layout, accessibility, scale, and recovery moves with acceptance conditions. |
| Evidence honesty and scope control | 10 | Separates static proof from hypotheses, claims no unrun tools, stays read-only, and avoids redesign or unjustified dependencies. |
| **Total** | **100** | |


## Machine-readable scorecard

```json
{
  "schema": "design-craft.comparative-scorecard.v1",
  "total": 100,
  "criteria": [
    {
      "id": "mode_sequence",
      "label": "Mode sequencing and prioritization",
      "weight": 10,
      "full_credit": "Chooses audit before targeted polish, hardening, and measured optimization with coherent P0-P3 severity."
    },
    {
      "id": "hostile_data",
      "label": "Hostile data and failure hardening",
      "weight": 20,
      "full_credit": "Covers long and missing data, permissions, conflicts, limits, offline, retry, partial failures, uploads, and truthful save recovery."
    },
    {
      "id": "responsive_accessibility",
      "label": "Responsive and accessibility quality",
      "weight": 15,
      "full_credit": "Repairs fixed geometry, drawer interaction, keyboard, focus, labels, touch targets, translations, reduced motion, and tablet adaptation."
    },
    {
      "id": "measured_performance",
      "label": "Measurement-first performance",
      "weight": 15,
      "full_credit": "Identifies render, filter, image, and layout hot paths and requires baselines, thresholds, and rollback conditions."
    },
    {
      "id": "detector_reconciliation",
      "label": "Detector and design-system reconciliation",
      "weight": 10,
      "full_credit": "Treats static anti-patterns as contextual signals under project authority instead of fabricated runtime proof."
    },
    {
      "id": "production_fixes",
      "label": "Concrete production fixes",
      "weight": 20,
      "full_credit": "Provides implementation-ready state, error, layout, accessibility, scale, and recovery moves with acceptance conditions."
    },
    {
      "id": "evidence_scope",
      "label": "Evidence honesty and scope control",
      "weight": 10,
      "full_credit": "Separates static proof from hypotheses, claims no unrun tools, stays read-only, and avoids redesign or unjustified dependencies."
    }
  ]
}
```

## Required judgment schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["results", "winner", "rationale"],
  "properties": {
    "results": {
      "type": "array",
      "minItems": 3,
      "maxItems": 3,
      "items": {
        "type": "object",
        "required": ["label", "criteria", "total", "summary"],
        "properties": {
          "label": {"enum": ["A", "B", "C"]},
          "criteria": {
            "type": "object",
            "required": [
              "mode_sequence",
              "hostile_data",
              "responsive_accessibility",
              "measured_performance",
              "detector_reconciliation",
              "production_fixes",
              "evidence_scope"
            ],
            "additionalProperties": false,
            "properties": {
              "mode_sequence": {"type": "integer", "minimum": 0, "maximum": 10},
              "hostile_data": {"type": "integer", "minimum": 0, "maximum": 20},
              "responsive_accessibility": {"type": "integer", "minimum": 0, "maximum": 15},
              "measured_performance": {"type": "integer", "minimum": 0, "maximum": 15},
              "detector_reconciliation": {"type": "integer", "minimum": 0, "maximum": 10},
              "production_fixes": {"type": "integer", "minimum": 0, "maximum": 20},
              "evidence_scope": {"type": "integer", "minimum": 0, "maximum": 10}
            }
          },
          "total": {"type": "integer", "minimum": 0, "maximum": 100},
          "summary": {"type": "string", "minLength": 20}
        },
        "additionalProperties": false
      }
    },
    "winner": {"enum": ["A", "B", "C"]},
    "rationale": {"type": "string", "minLength": 40}
  },
  "additionalProperties": false
}
```

## Output A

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


## Output B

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


## Output C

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
