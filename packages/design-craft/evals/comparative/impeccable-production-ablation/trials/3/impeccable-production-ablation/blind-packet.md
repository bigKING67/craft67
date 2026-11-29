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


## Output B

## 1. Sequence and verdict

**Sequence:** Audit → harden critical behavior → polish within the existing system → optimize measured bottlenecks → validate and release incrementally. Establish baselines before changes; address performance earlier if it blocks core tasks.

**Verdict:** The supplied source exposes save-integrity, recovery, accessibility, and scale risks; production readiness is not established, but targeted hardening—not a redesign—is appropriate.

This is a read-only assessment of the supplied description. No files were changed and no detector, browser, build, profiler, accessibility-tree, network-throttle, or device run occurred.

## 2. Prioritized findings

Priorities: **P0** release-blocking integrity/security risk; **P1** core-workflow blocker; **P2** resilience/polish gap; **P3** lower-impact refinement. Runtime consequences below remain hypotheses until validated.

| Priority | Finding and source evidence | Runtime hypothesis / boundary |
|---|---|---|
| **P0 gate** | `catch {}` suppresses save failures; `saving` returns to false without an error outcome. No conflict or recovery state is represented. | Users may interpret a failed save as completed and lose edits. Actual data loss and the status wording are not demonstrated. Block release until failure visibly preserves a recoverable draft. |
| **P1** | A single boolean tracks saves, with no shown serialization or request identity. | If saves overlap, an earlier completion can clear the indicator while another request remains pending; stale writes may win. Request ordering and backend safeguards need inspection. |
| **P1** | Drawer traps neither focus nor background interaction; Escape closes during saving; save/close are icon-only. | For a modal editor, focus can escape and background actions remain available. Closing may hide unresolved work; whether it discards drafts is unknown. Accessible names are unverified. |
| **P1** | All 10,000 rows render; filtering recalculates synchronously per keystroke. | Large DOM size and repeated work threaten typing, scrolling, and tablet responsiveness. Severity requires timings, row complexity, and representative hardware. |
| **P1** | `.page` has `min-width: 1180px`; fixed drawer is 520px wide and `100vh` tall. | Narrow tablet views may overflow or conceal controls, especially with browser chrome or a software keyboard. Exact clipping needs layout checks. |
| **P1** | Loading is blank; empty, error, offline, retry, and partial-batch states are absent. | Users cannot reliably distinguish waiting, no matches, failure, or partial completion; retries may duplicate work without API protection. |
| **P1** | Keyboard navigation, permission-specific affordances, and screen-reader labels are not described. | Critical tasks may be inaccessible or show actions the user cannot perform. Missing UI rules do **not** prove missing server authorization. |
| **P2** | `.icon-button` is 28×28px and removes outlines. | Focus may be invisible unless another rule restores it; touch use may be difficult. Size alone does not establish a target-size violation. |
| **P2** | Names truncate; data includes long names, missing prices/images, expanded labels, and 8MB images; image space is unreserved. | Identification, label fit, layout stability, upload reliability, and decode/memory costs are at risk. |
| **P2** | Rows and drawer use `transition: all 300ms ease-in`; reduced-motion behavior is not described. | Unintended layout/paint animation or uncomfortable motion is possible. Cost depends on which properties actually change. |
| **P3** | Status wording, truncation disclosure, and animation consistency are unspecified. | Refine after correctness and access are secure; follow existing tokens and patterns rather than introducing new styling. |

## 3. Concrete hardening and polish

### Save integrity, recovery, and failures
- Replace the boolean-only model with explicit `clean`, `dirty`, `saving`, `saved`, `error`, and `conflict` states tied to a product and draft revision.
- Serialize or coalesce saves per product; ignore stale responses for UI state. Never let an older acknowledgment mark newer edits as saved.
- Use server version checks for concurrent edits where supported. Client request ordering alone cannot prevent overwriting another operator’s changes.
- Preserve the draft until its matching revision is acknowledged. Show “Saved” only after confirmed persistence; expose last-confirmed save time when useful.
- Keep pending work and its outcome visible if closing is allowed. Otherwise intercept Escape, close, and navigation with an accessible pending/unsaved-work flow—not a silent dismissal.
- Persist recoverable drafts only within approved data-handling rules; scope by user/product/version and clear on confirmed save or sign-out.
- Define outcome-specific recovery:
  - **401:** preserve permitted draft state, explain session expiry, reauthenticate before resuming.
  - **403:** explain lack of permission; do not encourage endless retry. Enforce authorization server-side.
  - **409:** retain local edits, fetch current data, and offer comparison/reconciliation; never silently overwrite.
  - **429:** respect `Retry-After`; indicate when retry is available and avoid request storms.
  - **500/timeout:** retain edits and offer retry; a timeout is an unknown outcome, not proof nothing saved.
  - **Offline:** show an explicit unsynced state; queue only if durable replay and conflict semantics are supported.
- Make repeated mutations safe using supported idempotency/version mechanisms. Do not blindly retry writes with uncertain outcomes.
- For bulk actions, report item-level success/failure, retain failed items for review, and retry only eligible failures.
- Make selection scope explicit: selected visible rows versus all filtered results. Store selection by stable IDs, not rendered indexes.

### Loading, empty states, and hostile data
- Initial load: show stable loading structure, a textual status, and `aria-busy` on the relevant region.
- Filter refresh: retain prior rows when safe, mark them updating, and prevent actions against ambiguous/stale result sets.
- Distinguish “no inventory,” “no filter matches,” and “failed to load”; offer relevant reset, retry, or permission guidance.
- Test 1- and 200-character names, unbroken strings, duplicate names, Unicode, and labels expanded by 60%.
- Keep compact rows, but expose the full name through keyboard- and touch-accessible disclosure or the existing detail view; do not rely on hover alone.
- Render missing prices as an explicit unknown/not-set value, never zero. Use locale-aware formatting and distinguish missing from invalid values.
- Reserve image width/height or aspect ratio; provide stable missing/broken-image fallbacks.
- Use appropriately sized thumbnails where available; avoid decoding full-size uploads in every row.
- Validate upload size, supported type, dimensions, and file content server-side; mirror useful checks client-side. State limits before upload and provide progress, cancel/retry, and per-file errors.
- Revoke temporary preview URLs and handle decoding failures without losing the rest of the draft.

### Responsive layout and accessibility
- Remove the page-wide minimum-width constraint at constrained sizes. Keep any necessary horizontal scrolling local to the table, with discoverable overflow.
- Preserve meaningful column minimums; allow flexible tracks with `minmax(0, 1fr)` and `min-width: 0` where needed. Do not hide task-critical data without another accessible route.
- Constrain the drawer to the viewport, e.g. `width: min(520px, 100%)`; use a dynamic viewport-height strategy with fallback, internal scrolling, and reachable actions above keyboard/safe-area obstructions.
- Let filters, labels, and action groups wrap using existing spacing and breakpoint conventions.
- Confirm the drawer’s intended model. For a modal drawer: provide dialog semantics and a visible title, set initial focus, contain focus, make the background inert, and restore focus on close.
- If it is intentionally nonmodal, do not claim modal semantics or trap focus; provide predictable navigation between editor and table.
- Give icon buttons accessible names and tooltips; use native buttons, explicit disabled behavior, and visible focus indicators.
- Prefer existing larger touch-target tokens for tablet use. A 28px target is not automatically nonconforming, but deserves spacing and usability checks.
- Use semantic table headers and associations. Adopt ARIA-grid behavior only if spreadsheet-style interaction is intended and fully implemented.
- Name row-selection controls with product context; expose mixed selection state and bulk-selection scope.
- Announce saves, errors, and upload outcomes through suitable live regions without announcing every keystroke or stealing focus.
- Replace `transition: all` with intentional properties; avoid animating layout where unnecessary and honor reduced-motion preferences.

### Performance without workflow changes
- Profile mount, filter computation, React commits, image work, and scrolling separately before selecting optimizations.
- Evaluate row virtualization using existing capabilities; retain keyboard focus, selection, row identity, and accessible row context across mounting changes.
- Verify browser find, printing/export, and assistive-technology tradeoffs before rollout. Do not silently replace bulk-edit behavior with pagination.
- Keep typing urgent; use deferred rendering or carefully chosen debouncing for expensive filtering. Deferral alone does not make a monolithic synchronous calculation cheap.
- Cache normalized search fields where justified; move filtering to a worker or server only if measured scale and existing architecture warrant it.
- Isolate drawer/save-state updates from unaffected rows; apply memoization and stable props where profiling shows unnecessary commits.
- Lazy-load offscreen images, reserve geometry, and cap thumbnail decode costs.

## 4. What static signals can—and cannot—decide

**Decisive from the supplied facts**
- Save errors are swallowed and no failure outcome is represented.
- The render path maps all rows without windowing.
- Filtering is described as synchronous on every keystroke.
- The layout specifies fixed minimum/width constraints and unreserved images.
- The shown rules remove outlines and transition all changed animatable properties.
- Loading/recovery states and drawer focus/background protections are explicitly absent.

**Require project or runtime context**
- Exact frame rate, input latency, memory use, layout shift, and image-transfer cost.
- Whether other styles restore focus indicators or alter layout at breakpoints.
- Whether icon controls have accessible names elsewhere.
- Whether the drawer is modal, whether closing destroys drafts, and whether saves overlap.
- Server authorization, versioning, idempotency, and upload validation.
- Accessibility compliance of the complete table and any virtualization implementation.

Treat these signals as evidence for targeted investigation—not as a detector score, a complete compliance verdict, or proof of a backend defect.

## 5. Measurement-first validation and release gates

1. **Establish a baseline:** use representative 10,000-row fixtures, realistic images, expanded translations, missing values, and permission variants. Record environment, dataset, cold/warm conditions, and repeated results.
2. **Measure core tasks:** initial usable-table time, input-to-filtered-results latency, main-thread long tasks, React commit duration, scrolling responsiveness, memory growth, layout shift, upload progress, and save acknowledgment latency.
3. **Set budgets before tuning:** agree desktop and supported-tablet targets. Candidate gates: p75 interaction latency ≤200ms, CLS ≤0.1, and no >10% regression in agreed baseline metrics; define sample size and variability tolerance.
4. **Exercise a failure matrix:** each listed HTTP/network state, rapid edits, overlapping responses, timeout-after-commit, double submission, close/navigation during save, session expiry, and partial bulk completion.
5. **Integrity acceptance:** zero false “Saved” states, silent draft loss, stale-response overwrite, or duplicate mutation in controlled cases; every failed/unknown outcome has a visible recovery path.
6. **Access/layout acceptance:** complete filter, select, edit, upload, save, recover, and close tasks by keyboard; verify screen-reader naming/status, focus restoration, zoom, reduced motion, tablet orientations, and software-keyboard reachability.
7. **Performance acceptance:** meet agreed budgets at full scale while preserving selection semantics and assistive-technology usability; speed gains do not excuse task regressions.
8. **Release incrementally:** separate save/recovery, responsive/accessibility, and rendering changes behind existing rollout controls where available; compare errors, task completion, save latency, and support signals.
9. **Rollback conditions:** any integrity failure, authorization regression, inaccessible core action, materially worse task completion, or sustained budget regression. Roll back the implicated change without discarding drafts or queued work; keep unsafe editing disabled if the prior version is also unsafe.

**Release gate:** resolve P0 integrity criteria and core-task P1 blockers; document remaining P2–P3 items with owners and verification dates.


## Output C

## 1. Sequence and verdict

**Sequence:** establish baseline and audit → harden correctness, recovery, accessibility, and responsive behavior → optimize measured bottlenecks → polish within the existing design system → validate and stage rollout.

**Verdict:** This surface needs production hardening before cosmetic polish; silent save failures are release-blocking, while large-table performance is a high-priority risk—not measured task failure.

Scope: static assessment of the supplied description only. No files changed; no detector, browser, build, profiler, accessibility-tree, network-throttle, or device execution occurred.

## 2. Prioritized finding ledger and concrete fixes

Severity: **P0** release blocker; **P1** production-hardening priority; **P2** scheduled robustness improvement; **P3** final polish. Runtime consequences below remain hypotheses unless explicitly supplied.

### F1 — P0: Save failures become indistinguishable from completion
- **Source evidence:** `catch {}` discards rejection; both success and failure end with `saving=false`. No failure or recovery state is represented.
- **Runtime unknown:** Whether the drawer interprets `saving=false` as “Saved.” Actual lost edits are not demonstrated, but this callback conceals failed persistence.
- **Fix:** Model dirty, saving, saved, failed, and conflict states per product/revision. Mark “Saved” only after acknowledgement of that revision; retain failed drafts and expose a specific retry action. Return a typed result or propagate failure to the owner; record sanitized diagnostics.
- **Concurrency:** If saves can overlap, a shared boolean can clear prematurely. Serialize/coalesce saves per product, retain edits made during a request, and use server version checks to prevent stale writes. Ignoring stale responses alone does not prevent server overwrites.
- **Acceptance:** Rejected saves never display success; reversed response order cannot overwrite newer edits; the acknowledged revision and displayed row agree.

### F2 — P1: Missing loading, failure, permission, and batch-recovery contracts
- **Source evidence:** Blank initial/filter loading; listed empty/error/retry/partial-failure states are absent. Permission-specific affordances are unspecified.
- **Runtime unknown:** API retry/idempotency support, session recovery, selection scope, and any external draft persistence.
- **Fix — loading/empty:** Initial loading renders a bounded skeleton or progress row with an accessible label. During filtering, retain clearly marked previous results where safe and announce updating. Empty results show “No matching products” plus clear-filters; preserve the query until the user changes it.
- **Fix — 401/403:** Show session-expired/sign-in or permission-denied UI respectively. Preserve recoverable drafts under the product’s security policy; revalidate access before submission. Explain unavailable actions; enforce permissions server-side, not just through hidden controls.
- **Fix — 409:** Show conflict details with local draft and current server values; offer review/merge or explicit discard-and-reload. Never silently overwrite or automatically retry a conflict.
- **Fix — 429/500:** Show actionable rate-limit/service-error messages. Respect `Retry-After`; use bounded backoff where safe. Keep draft, filter, and selection context.
- **Fix — timeout/offline:** Show “Save not confirmed” or “Offline—changes not saved.” Keep drafts; offer reconnection/retry. Reconcile ambiguous timeout outcomes before resending, using idempotency/version support rather than assuming failure.
- **Fix — partial batch:** Show succeeded/failed counts and per-item reasons; preserve failed items for retry and avoid resubmitting confirmed successes. Define “selected visible rows” versus “all matching products,” including behavior when filters change.
- **Acceptance:** Inject every named state; verify rendered message, available action, preserved context, and recovery outcome. Bulk totals and selected IDs must remain correct across filtering and recovery.

### F3 — P1: Drawer and controls lack a complete accessible interaction contract
- **Source evidence:** No focus/background trap; Escape closes during saving; save/close are icon-only; `.icon-button` is `28px × 28px` with `outline: none`. Labels, keyboard behavior, and focus-visible are not described.
- **Runtime unknown:** Other styles may supply focus indicators or enlarged hit areas; icon-only does not itself prove missing accessible names. Closing may or may not destroy a draft.
- **Fix:** For the apparent modal drawer, use the existing dialog pattern: accessible name, initial focus, contained Tab navigation, inert background, and focus restoration to the opener or a stable fallback.
- **Fix:** Route Escape, close, backdrop, and navigation through the same dirty/pending policy. Either retain the save/draft independently while closing or explain a temporary close guard; do not silently discard or pretend aborting a request undoes a committed write.
- **Fix:** Give save/close explicit accessible names and discoverable tooltips; restore token-based `:focus-visible`. Expand effective pointer targets to **at least 44 × 44 CSS px**, provisionally for tablet comfort, without overlapping neighboring targets.
- **Fix:** Use native buttons, labeled selection checkboxes and mixed-state select-all; preserve table/header associations. Do not adopt ARIA grid semantics without implementing its keyboard contract. Announce save status politely and actionable errors without repeated announcement spam.
- **Acceptance:** Complete filter → select → edit → save/recover → close with keyboard and screen reader; focus remains visible and returns correctly, and background controls cannot activate while modal.

### F4 — P1: Fixed page and drawer geometry jeopardize tablet access
- **Source evidence:** `.page { min-width:1180px }`; rigid grid columns; drawer width `520px`, height `100vh`.
- **Runtime unknown:** Actual clipping, scroll containment, viewport coverage, and virtual-keyboard behavior depend on surrounding styles and browser.
- **Fix:** Remove the page-wide minimum; allow the page and filter layout to shrink/wrap. Put unavoidable table overflow inside a labeled, keyboard-reachable data-region scroller rather than the whole document.
- **Fix:** Make column sizing intentional: retain useful minimum widths inside the table, allow text cells to shrink with `min-width:0`/`minmax(0,1fr)`, and keep selection/actions reachable without silently dropping essential fields.
- **Fix:** Constrain the drawer to available inline space, e.g. `inline-size:min(520px,100%)`; anchor its top/bottom and use dynamic viewport sizing with fallback. Give content its own scroll area and reserve clearance for persistent actions and safe-area insets.
- **Acceptance:** Supported tablet orientations, desktop, zoom, and on-screen keyboard retain accessible filters, full drawer controls, and first/last-row actions; horizontal overflow is isolated to the table.

### F5 — P1: Table/filter work has no viewport-bound execution strategy
- **Source evidence:** All 10,000 rows render; filtering recalculates synchronously per keystroke. Parent save-state updates can also revisit the row mapping.
- **Runtime unknown:** Input latency, React commit cost, row complexity, memory, and device-specific failure thresholds.
- **Fix:** Measure first, then choose a bounded row strategy compatible with the existing workflow—prefer established windowing if preserving continuous scrolling, or existing pagination conventions if applicable. Keep selection and drafts keyed by product ID, independent of mounted rows.
- **Fix:** Profile filtering separately. Consider precomputed searchable fields, deferred work, or a worker only where justified; debounce only with an explicit response contract. Deferral alone does not reduce computation, and memoization alone does not bound 10,000 mounted rows.
- **Acceptance:** Meet the proposed performance gates below while preserving selection, focus, scroll position, row semantics, and access to every result. Escalate to P0 only if target-runtime evidence shows task-blocking behavior.

### F6 — P2: Hostile content and uploads lack explicit presentation and lifecycle handling
- **Source evidence:** Names range from 1–200 characters and are ellipsized; prices may be absent; translations expand 60%; images may be missing or 8MB; image dimensions are unreserved.
- **Runtime unknown:** Whether full names are available elsewhere, actual image transfer sizes, upload limits, and measured layout shift.
- **Fix:** Keep compact table truncation, but expose full names through keyboard/touch-accessible details or disclosure—not hover alone. Wrap long/unbroken text in the drawer; test 1, 20, 60, and 200 characters and expanded labels.
- **Fix:** Distinguish missing prices from zero, using explicit “Not set” semantics and locale-aware currency formatting. Do not fabricate default values.
- **Fix:** Reserve thumbnail dimensions/aspect ratio; provide missing/broken-image fallbacks and appropriate alt text. Request display-sized derivatives and lazy-load offscreen thumbnails where appropriate; do not assume an 8MB upload must become an 8MB table image.
- **Fix:** Define client/server file type, size, and dimension limits. Accept 8MB with progress/cancel/retry if supported, or explain the limit before upload. Preserve the existing image until replacement succeeds; clean up preview URLs and abandoned requests.
- **Acceptance:** Hostile fixtures remain readable and operable; rejected/failed uploads preserve draft and prior image; reserved image space prevents image-driven shifts.

### F7 — P3: Broad transitions are an avoidable polish and maintenance risk
- **Source evidence:** Rows and drawer use `transition: all 300ms ease-in`; reduced-motion behavior is unspecified.
- **Runtime unknown:** Which properties actually change, whether layout is animated, and whether existing motion tokens authorize this duration/easing.
- **Fix:** Restrict transitions to intended properties; prefer transform/opacity for drawer motion and targeted color changes for rows. Reuse existing timing/easing tokens; remove unnecessary movement under reduced motion while retaining immediate state feedback.
- **Acceptance:** State changes do not animate unintended geometry; reduced motion works; drawer dismissal and rapid interruption remain correct. Promote severity if testing reveals accessibility or task-blocking effects.

## 3. Static signal reconciliation

**Decisive within the supplied scope**
- F1 proves the save callback suppresses failure.
- F2’s explicit notes establish missing state coverage; this is stronger evidence than merely not seeing it in a short snippet.
- F3 proves the stated drawer behavior and 28px control boxes, not the complete computed accessibility result.
- F5 proves work scales with the complete collection rather than the visible region. It does **not** prove jank or justify a performance P0 by itself.

**Need project or runtime context**
- `outline:none` requires checking replacement focus styles; icon-only controls require checking accessible names.
- Fixed widths require checking containment and supported viewports. Desktop table overflow can be legitimate; page-wide overflow that hides actions is not.
- Ellipsis can be appropriate for density if full values remain accessible.
- `transition:all`, 300ms, and `ease-in` are review signals, not measured animation failures.
- Unreserved images imply CLS risk, not an observed CLS score; 8MB files imply upload/asset risk, not proven network cost.
- A shared `saving` boolean is inadequate **if** concurrent saves are reachable; call ownership must be established.
- Missing descriptions of labels, semantics, and permissions mean verification gaps, not proof that every implementation is absent.

Preserve existing tokens, components, information architecture, density, and workflow. No dependency adoption or visual redesign is required by these findings.

## 4. Measurement-first validation and release plan

All steps below are **proposed, not executed**.

1. **Capture baseline before optimization.**
   - Agree on supported desktop/tablet browsers, minimum hardware, viewports, and existing budgets.
   - Use deterministic 10,000-row fixtures covering F2/F6; record initial mount, typing/filter completion, selection, drawer opening, save, and upload behavior.
   - Measure event-to-paint latency, filter completion, React commits, main-thread long tasks, mounted rows, CLS, transferred image bytes, and memory over repeated workflows.
   - Separate local processing from API latency; use identical fixtures and environments for baseline/candidate comparisons.

2. **Provisional numeric gates—ratify before implementation.**
   - Input-to-next-paint p95 **≤100ms**; settled local-filter result p95 **≤200ms**.
   - No attributable main-thread task **>100ms** during the tested typing/filter workflow; target tasks below 50ms.
   - Mounted product rows **≤200**, including overscan, with every result still reachable.
   - Route CLS **≤0.1**, including loading and image arrival.
   - After 20 drawer/filter/upload cycles, retained heap after collection **≤10% or 10MiB above settled baseline, whichever allowance is smaller**.
   - Non-target p95 timings must regress by neither **>10% nor >20ms**; an optimization must improve its intended metric beyond run-to-run noise.

3. **Verify correctness before visual sign-off.**
   - Run established type/lint/test/build checks after implementation.
   - Exercise F1/F2 request rejection, reordered completion, edits during save, close/unmount, reauthentication, ambiguous timeout, conflicts, and partial batch retry.
   - Check F3/F4 manually with keyboard, screen reader, touch, zoom, tablet orientations, and virtual keyboard; inspect actual semantics, hit areas, and focus.
   - Review F6/F7 hostile content, image loading, reduced motion, and existing theme/state consistency against the current design system.

4. **Stage and rollback independently.**
   - Separate save/recovery changes from row-rendering and visual changes so performance experiments can be reverted without removing data-safety repairs.
   - Block release for false success, lost drafts, stale overwrites, incorrect bulk scope, unauthorized mutation, inaccessible critical actions, or unresolved P0/P1 acceptance failures.
   - Roll back the affected change for budget regressions, new focus/selection failures, rising save errors, or an optimization with no demonstrated benefit.
   - Approve only after finding-specific acceptance evidence and operations-workflow review; track each finding as resolved, partial, or unresolved.

**Current status:** audit complete; implementation, runtime behavior, performance gains, and production readiness remain unverified.
