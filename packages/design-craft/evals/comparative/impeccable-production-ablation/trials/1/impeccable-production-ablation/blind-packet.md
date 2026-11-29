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


## Output B

## 1. Sequence and verdict

**Sequence:** baseline and audit → correctness/recovery/accessibility hardening → measured optimization → visual polish → integrated validation and staged release.

**Verdict:** Preserve the existing editor, but do not treat it as production-ready: silent save failures are a release blocker, while accessibility, recovery, tablet layout, and unbounded rendering need targeted hardening.

This is a read-only assessment of the supplied description. No files were changed and no detector, browser, build, profiler, accessibility-tree inspection, network throttle, or device test was run.

## 2. Prioritized findings and concrete fixes

“Evidence” below means supplied source facts; “unknown” means a condition requiring implementation context or runtime verification. P0 blocks release; P1 belongs in this hardening work; P2 requires explicit near-term ownership; P3 is final polish.

### F1 — P0: Save failures disappear; successful persistence is not distinguishable from failure
- **Evidence:** `catch {}` consumes rejection; `saving` becomes false after both success and failure. No failure or recovery state is represented.
- **Unknown:** Whether callers interpret resolution as success, whether drafts survive closing, and whether concurrent saves occur. Actual lost data is not demonstrated.
- **Fix:** Represent clean, dirty, saving, saved, failed, and conflict states explicitly. Only mark the acknowledged revision saved; keep unsaved edits and show persistent, actionable failure feedback.
- Use per-product/request ownership; serialize or coalesce saves where appropriate. An older response must not clear newer dirty edits. A single boolean is insufficient if requests overlap.
- Preserve the draft across drawer closure/reopening. Escape while saving must follow a safe close policy: retain the in-flight operation and draft, or explain why dismissal is temporarily unavailable. Closing must not imply cancellation or success.
- **Acceptance:** Rejection, delayed responses, overlapping edits, and close/reopen never produce false “Saved,” lose a draft, or apply stale results.

### F2 — P1: Loading, failure, permission, and bulk recovery are missing
- **Evidence:** Initial/filter loading produces a blank body; the listed exceptional states and permission affordances are absent.
- **Unknown:** API retry safety, authentication recovery, batch transaction semantics, and whether selection already has stable ownership.
- **Fix:** Implement the following states within existing components; preserve filters, scroll context, selection IDs, and authorized drafts unless explicitly cleared:

| State | Render and recovery |
|---|---|
| Initial loading | Stable table shell plus labeled progress/skeleton rows; distinguish loading from zero results. |
| Filter loading | Retain previous results with an updating indicator; prevent actions against ambiguous/stale membership; ignore stale responses. |
| Empty results | “No products match these filters,” with clear/reset filters; distinguish an empty inventory from a filtered result. |
| 401 | Session-expired message and sign-in route; retain drafts only through approved storage/session policy. |
| 403 | Permission explanation and permitted read-only actions; remove/disable prohibited mutations with a reason. Server authorization remains mandatory. |
| 409 | Keep local changes, retrieve current server version, and offer comparison/reapply; never silently overwrite. |
| 429 | Rate-limit message and retry timing using `Retry-After`; bounded backoff, not a tight retry loop. |
| 500 / timeout | Specific failure with retry; retain edits. A timeout may have committed: reconcile status or use idempotency before replaying a mutation. |
| Offline | Explicit “Not saved—offline”; preserve draft and offer retry after reconnect. Do not promise background delivery unless supported. |
| Partial batch failure | Per-item success/failure summary; preserve failed-item selection and retry only failed, eligible items. |

- Define “select all” scope explicitly—visible rows, current result set, or all inventory. Filtering or bounded rendering must not silently change the operation’s target set.
- **Acceptance:** Fault-injection tests verify each row above, including what survives retry and that successful batch items are not accidentally replayed.

### F3 — P1: Drawer and controls lack an established accessible interaction contract
- **Evidence:** No focus/background containment; Escape closes during save; save/close are icon-only; `.icon-button` is 28×28 with `outline: none`. Labels and keyboard behavior are not described.
- **Unknown:** Existing accessible names, alternate focus styling, semantic markup, and whether the intended drawer is modal or nonmodal.
- **Fix:** If modal, use the existing dialog pattern: accessible title, appropriate dialog semantics, initial focus, contained Tab navigation, inert background, and focus restoration. If intentionally nonmodal, define explicit navigation between regions rather than falsely declaring modality.
- Give icon buttons action-specific accessible names and visible/tooltipped explanations accessible by keyboard and touch. Restore a clear `:focus-visible` treatment.
- Expand effective hit areas to **at least 44×44 CSS px as a provisional tablet comfort target**, without overlapping adjacent controls; retain compact icon visuals if required.
- Preserve table headers/cell relationships; label selection checkboxes by product, expose mixed select-all state, and provide keyboard access to filters, rows, editing, and uploads.
- Announce save/progress status politely without repeating every keystroke; associate errors with fields and avoid color-only feedback.
- **Acceptance:** Keyboard-only and screen-reader task completion, visible unobscured focus, correct names/states, safe Escape behavior, and measured effective hit areas.

### F4 — P1: Fixed geometry conflicts with tablet and expanded content
- **Evidence:** Page minimum width is 1180px; columns include 64/280/120/96px fixed tracks; drawer is 520px wide and `100vh`.
- **Unknown:** Actual clipping, surrounding overflow rules, browser viewport behavior, and interaction with the tablet software keyboard.
- **Fix:** Remove the page-wide minimum; make the page shrinkable. Keep any necessary minimum table width inside a labeled, keyboard-scrollable data-region overflow container.
- Replace rigid column assumptions with content-aware bounds and shrinkable tracks such as `minmax(0, 1fr)` where appropriate. Keep headers and rows aligned; allow filter/action labels to wrap.
- Constrain drawer width to available inline space, using the existing full-width narrow-screen pattern where needed. Use dynamic viewport sizing with fallback, internal scrolling, and reachable actions above keyboard/viewport obstructions.
- Preserve essential columns and bulk actions; do not solve overflow by indiscriminately hiding product identity or actions.
- **Acceptance:** Desktop and tablet portrait/landscape, expanded labels, and zoom show no page-level horizontal overflow; any table scrolling is intentional, and save/close remain reachable.

### F5 — P1: Hostile product data and uploads need explicit handling
- **Evidence:** Names span 1–200 characters and are ellipsized; prices may be absent; labels expand 60%; images may be absent or 8MB; image dimensions are not reserved.
- **Unknown:** Supported upload limits/formats, existing thumbnail delivery, full-name disclosure, and actual layout shift.
- **Fix:** Preserve compact row truncation but expose the full name through a keyboard/touch-accessible disclosure or detail view—not hover-only `title`. Handle unbroken strings and supported scripts without expanding the page.
- Render missing price as “Not set” or the established equivalent, never zero; use locale-aware price formatting and distinguish missing from invalid data.
- Reserve image geometry with dimensions/aspect ratio; use a stable missing/broken-image fallback and appropriate alt text.
- Validate file type, size, and decodeability on client and server. For 8MB inputs, either accept with explicit upload progress or reject before upload with the actual limit and remedy.
- Provide per-file retry/cancel, retain the previous saved image until replacement succeeds, clean up preview object URLs, and use existing thumbnail/resizing facilities rather than full originals in rows.
- **Acceptance:** Fixtures cover 1/20/60/200-character names, unbroken text, missing prices/images, broken files, 8MB uploads, and 60% label expansion through success and failure.

### F6 — P1: Table and filter work have no rendering/work bound
- **Evidence:** All 10,000 rows mount; filtering recomputes synchronously on every keystroke.
- **Unknown:** Actual input latency, render/commit cost, memory, image decode cost, and target-tablet task failure. This is not yet a P0 performance finding.
- **Fix:** Require bounded rendering, then choose the least disruptive approach from baseline evidence: existing windowing support, compatible pagination, or another explicit row bound.
- Preserve selection by stable IDs, edited-row ownership, focus, scroll position, and accessible row context across unmounts.
- Measure filtering separately from rendering. Consider cached normalized search data, deferred rendering, debouncing, or server filtering only where measurements and existing behavior justify them; debounce alone does not reduce each filter pass’s cost.
- Avoid blanket memoization or a new dependency proposal. Keep input echo immediate and make delayed results explicit.
- **Acceptance:** Meet the provisional performance gates below without changing selection, filter results, editing, or keyboard behavior.

### F7 — P2: Broad transitions create unnecessary motion and performance risk
- **Evidence:** Rows and drawer use `transition: all 300ms ease-in`; reduced-motion behavior is not described.
- **Unknown:** Which properties actually change, whether layout work occurs, and whether motion feels slow.
- **Fix:** Transition only intended properties; prefer transform/opacity for drawer motion when compatible with existing behavior. Reuse established timing/easing tokens and suppress nonessential motion under reduced-motion preferences.
- **Acceptance:** No unintended row resizing/animation, no motion-dependent access to content, and verified reduced-motion behavior.

### F8 — P3: Final visual consistency needs a bounded polish pass
- **Evidence:** No rendered view or complete token/state inventory is supplied; visual defects cannot be established.
- **Unknown:** Alignment, contrast, spacing, typography, and same-state component consistency.
- **Fix:** After F1–F7, review existing table density, price alignment, truncation, loading/status placement, and control states against the established design system. Change only demonstrated inconsistencies.
- **Acceptance:** Before/after review confirms workflow and visual language are preserved across supported themes and states.

## 3. Static signals: decisive versus contextual

- **Decisive within supplied scope:** swallowed save errors, missing listed states, blank loading, absent drawer containment, 10,000 mounted rows, synchronous filtering, and unreserved image geometry. These establish implementation gaps or architectural risk—not measured latency or observed data loss.
- **Conditional signals:** `saving` is unsafe under overlapping requests, but overlap requires call-path evidence. Icon-only controls are not inherently inaccessible if correctly named; names remain unverified here.
- **CSS requires computed context:** `outline: none` removes that outline, but another focus indicator could compensate. A 28px visual control might have a larger hit area. Fixed dimensions prove constraints, not the exact screenshot failure.
- **Performance requires measurement:** `transition: all`, 8MB inputs, and missing image dimensions justify investigation; they do not prove dropped frames, 8MB row downloads, or a particular CLS value.
- **Not automatic defects:** ellipsis, dense desktop tables, a 520px desktop drawer, or 300ms motion may fit the existing system. Preserve them where accessible and responsive behavior is demonstrated.
- Static absence from an excerpt is not proof of absence everywhere; explicit additional source notes carry stronger scope evidence. No automated detector results are asserted.

## 4. Measurement-first validation and release conditions

All steps below are proposed, not executed.

1. **Baseline first:** agree supported browsers, desktop/tablet hardware, row/image fixtures, and existing design/performance budgets. Record build identity, viewport, data, cache conditions, and network profile.
2. **Measure the current hot paths:** mount, type/filter, scroll, select-all, open/edit/close drawer, autosave, and upload. Separate filter computation, React rendering, image work, long tasks, and memory.
3. **Validate correctness before tuning:** exercise F1/F2 with controlled delayed, reordered, failed, and ambiguous responses; verify server records as well as UI status. Use established unit/integration/type/lint/build checks.
4. **Validate interaction and layout:** perform F3–F5 keyboard, screen-reader, tablet touch/keyboard, zoom, expanded-text, and reduced-motion checks. Screenshots support layout review but do not establish interaction correctness.
5. **Compare each optimization:** use identical fixtures and repeated baseline/candidate runs; report distributions rather than a best run. Check accessibility and selection recovery after bounding rows.

**Provisional numeric gates, subject to ratification before implementation:**

| Metric at 10,000 rows on agreed target devices | Proposed gate |
|---|---|
| Keystroke to visible input echo, p95 | ≤100ms |
| Keystroke to settled filtered results, p95 | ≤200ms, including intentional delay |
| Maximum main-thread long task during measured interactions | ≤100ms; investigate every task >50ms |
| Mounted product rows | ≤200, or a documented viewport-plus-overscan bound |
| CLS in the defined loading/image scenario | ≤0.1 |
| Peak JS heap | ≤110% of baseline; after 20 edit/filter/upload cycles, retained heap ≤105% of stabilized initial heap |
| Unaffected interaction p95 regression | Neither >10% nor >20ms increase |

**Acceptance:** F1 passes all persistence/recovery cases; F2–F6 pass their task-level checks; no unauthorized mutations, misleading saved status, lost selection, inaccessible critical action, or unexplained tablet overflow remains. P2/P3 deferrals require owners and explicit risk acceptance.

**Rollback:** Stage changes independently and retain a known-safe fallback. Revert an optimization if its target metric does not improve meaningfully, any agreed budget regresses, or correctness/accessibility changes. Do not roll back to silent save failure; retain the safety fix or disable the affected mutation flow until repaired.

**Current status:** static audit complete; runtime behavior, visual acceptance, performance gains, and release readiness remain unverified.


## Output C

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
