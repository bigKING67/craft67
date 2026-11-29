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

**Sequence:** establish baseline and audit → harden correctness, recovery, accessibility, and responsive behavior → optimize measured bottlenecks → polish within the existing design system → validate and stage rollout.

**Verdict:** Not ready for production sign-off: save failures are silently discarded, essential recovery states are absent, and tablet/accessibility contracts are incomplete; the 10,000-row hot path is a serious but unmeasured performance risk.

This is a read-only assessment of the supplied description. No files were edited; no detector, browser, build, profiler, accessibility-tree inspection, network throttle, or device run occurred.

## 2–3. Prioritized findings and concrete repairs

**Priority:** P0 = release-blocking correctness; P1 = fix before sign-off; P2 = schedule soon with explicit risk acceptance; P3 = final polish.  
**Evidence boundary:** “Proven” means established by the supplied source or notes; “unknown” means project/runtime verification is still required.

### F1 — P0: Save failure has no recoverable outcome
- **Proven:** `catch {}` discards errors; `saving` returns to `false` after either success or failure. No failure state is represented.
- **Unknown:** Whether the drawer presents idle as “saved,” retains drafts after closing, or permits overlapping saves. A shared boolean can clear early if concurrent saves occur; concurrency is not proven.
- **Repair:** Track per-product dirty, saving, saved, failed, and conflict states, tied to the submitted revision. Show “Saved” only after acknowledgement of that revision; retain edits made during a request.
- Serialize/coalesce saves per product; prevent stale responses from replacing newer edits. Use server version checks where supported, rather than relying on client response ordering alone.
- Keep failed drafts with “Not saved” and an explicit retry. Preserve ownership across drawer closure/unmount; do not imply that aborting a request cancels a server commit.
- Route Escape, close, navigation, and product switching through one dirty/pending policy: safely retain the draft and pending operation, or explain and confirm potential loss.
- **Acceptance:** Inject rejected, delayed, duplicate, and reordered saves; no false success, lost draft, stale overwrite, or premature “not saving” state.

### F2 — P1: Loading, failure, permissions, and bulk recovery are missing
- **Proven:** Blank initial/filter loading; no empty, 401/403, 409, 429, 500, timeout, offline, retry, or partial-batch states.
- **Unknown:** API retry/idempotency contracts, selection scope, and whether stale data remains actionable.
- **Repair:** Implement the following within existing table, drawer, banner, and status patterns:

| Condition | Render and recovery | Context retained |
|---|---|---|
| Initial/filter loading | Stable skeleton/loading label; during refiltering, retain prior rows with an explicit updating state if safe | Query, filters, draft; prevent ambiguous bulk actions |
| Empty results | “No products match these filters,” with clear/reset filters | Query and filters until user changes them |
| 401 | Session-expired message and sign-in action; pause writes | Draft under approved security/storage policy |
| 403 | Permission explanation; remove/disable unauthorized edit/upload/bulk affordances | Safe read context and recoverable draft; never auto-retry |
| 409 | Conflict comparison and reload/merge decision; no silent overwrite | Local draft and server revision |
| 429 | Rate-limit notice; respect `Retry-After`, bounded backoff | Draft and queued intent; avoid duplicate submission |
| 500/timeout | Specific failure or uncertain-outcome notice; retry/reconcile | Draft and operation identity; confirm outcome before unsafe replay |
| Offline | Offline/unsaved status; explicit reconnect recovery | Draft; do not silently replay destructive bulk work |
| Partial batch failure | Success/failure counts and failed-row reasons; retry failed items only | Successful results plus failed selection and inputs |

- Keep selection keyed by product ID, not rendered index. State whether “select all” means visible, filtered, or all inventory; make hidden selected items/counts explicit.
- Enforce permissions server-side as well as in affordances.
- **Acceptance:** Exercise every row of the matrix; recovery preserves context, never replays successful batch items, and never silently broadens selection.

### F3 — P1: Drawer and controls lack an established accessible interaction contract
- **Proven:** No focus/background containment; Escape closes during saving; icon-only save/close; `.icon-button` is `28px × 28px` with `outline: none`.
- **Unknown:** Accessible names, alternative focus styling, table semantics, contrast, and intended modal versus non-modal behavior.
- **Repair:** If modal, use the existing dialog pattern: named dialog, appropriate initial focus, focus containment, inert background, and focus restoration. Do not add `aria-modal` without matching behavior.
- If intentionally non-modal, preserve background access and provide a predictable keyboard route between table and drawer instead of trapping focus.
- Give icon buttons explicit names such as “Save product” and “Close editor”; restore visible focus. Increase effective tablet targets to at least **44 × 44 CSS pixels**, provisionally pending project standards, without overlapping hit regions.
- Use semantic table headers and named selection checkboxes with mixed-state select-all. Prefer native keyboard behavior; use grid semantics only if the full keyboard model is implemented.
- Announce save/loading outcomes through restrained status updates, not repeated per-keystroke announcements. Connect field errors to inputs.
- **Acceptance:** Keyboard-only and screen-reader completion of filter → select → edit → upload → save → recover; visible, unobscured focus throughout. Apply F1’s close policy.

### F4 — P1: Fixed geometry conflicts with tablet support
- **Proven:** Page minimum width `1180px`; columns `64px 280px 1fr 120px 96px`; fixed `520px` drawer with `100vh`.
- **Unknown:** Actual overflow, clipping, browser-chrome effects, and on-screen-keyboard obstruction on supported tablets.
- **Repair:** Remove the page-level minimum-width requirement. Let filters wrap, give flexible containers `min-width: 0`, and constrain any necessary horizontal scrolling to the table region.
- Make the name column flexible within usable bounds; use `minmax(0, 1fr)` where shrinkage is intended. Retain critical selection and action access rather than hiding columns without a workflow decision.
- Bound drawer width to the available viewport, retaining `520px` as its desktop maximum. Use dynamic viewport sizing with a fallback, an internally scrolling body, and reachable header/footer actions.
- Reserve scroll clearance for fixed/sticky actions; avoid document-wide horizontal scrolling and controls hidden behind the drawer or virtual keyboard.
- **Acceptance:** Desktop and supported tablet portrait/landscape, zoom, long translations, and keyboard-open states preserve editing and bulk workflows.

### F5 — P1: Rendering and filtering have no bounded work strategy
- **Proven:** All 10,000 rows render; filtering recalculates synchronously on every keystroke.
- **Unknown:** Input latency, commit duration, memory, scroll behavior, and the relative cost of filtering versus row rendering.
- **Repair:** Require a bounded mounted-row strategy. After baseline measurement, choose existing pagination or windowing infrastructure that preserves workflow; do not introduce a dependency by default.
- Keep selection and drafts independent of mounted rows. Preserve focus, row identity, scroll position, and accessible row counts when rows are recycled.
- Profile filtering separately. Cache reusable normalization; use deferred/debounced result updates only with immediate input feedback and clear pending state. Scheduling alone does not reduce computation; chunk or offload only if measurement warrants it.
- Apply memoization only to measured repeated work with stable inputs.
- **Acceptance:** Meet the provisional gates below without incorrect results, stale-filter commits, inaccessible rows, or selection loss. Keep P1 unless runtime evidence demonstrates release-blocking task failure.

### F6 — P2: Hostile content and uploads lack defined handling
- **Proven:** Names span 1–200 characters; names are ellipsized; prices may be missing; labels may expand 60%; images may be absent or 8MB; dimensions are not reserved.
- **Unknown:** Whether full names are otherwise accessible, actual image delivery sizes, upload limits, validation, and decoding/layout costs.
- **Repair:** Test short, long, unbroken, and translated text. Retain compact table truncation but expose the full name through a keyboard/touch-accessible disclosure or drawer—not hover alone.
- Wrap labels and validation text. Display missing price as “Not set,” not zero; format valid prices by locale and currency.
- Reserve image dimensions/aspect ratio; show stable absent/broken-image fallbacks and appropriate alternative text. Use thumbnail-sized delivery for rows, not full uploads.
- Define an explicit 8MB policy: accept with suitable limits/progress, or reject before upload with the permitted size stated. Validate type, decoded dimensions, and size server-side too.
- Provide upload progress, failure, retry, and cancellation; retain the previous image until replacement succeeds. Clean up preview object URLs and stale upload ownership.
- **Acceptance:** Fixtures for all stated extremes, failed image decode, interrupted upload, and oversized input produce usable layouts and recoverable edits.

### F7 — P3: Motion needs a scoped polish pass
- **Proven:** Rows and drawer use `transition: all 300ms ease-in`; reduced-motion behavior is unspecified.
- **Unknown:** Which properties change, whether layout is animated, and whether motion is distracting or slow.
- **Repair:** Transition only intentional properties; use existing duration/easing tokens. Prefer transform/opacity for drawer movement and remove unnecessary row transitions. Provide a reduced-motion variant without delaying feedback.
- **Acceptance:** Motion preserves task speed and focus visibility; reduced motion removes nonessential movement. Promote to P1 if required accessibility behavior is confirmed absent.

## 4. Static signal reconciliation

**Decisive from this description**
- The save path suppresses rejection without representing failure: a correctness defect, not a taste judgment.
- Explicitly absent states and drawer containment establish coverage gaps.
- The 10,000-row map and synchronous filter establish an unbounded hot path relative to viewport needs—not measured slowness.
- The numeric widths, `28px` controls, broad transition, and missing image dimensions are real implementation facts requiring review.

**Require project/runtime context**
- `outline: none` does not prove invisible focus if another indicator exists.
- Icon-only does not inherently mean unnamed; accessible names must be checked.
- A global boolean is not proof of a race unless concurrent calls are reachable.
- Fixed widths and ellipsis can be appropriate for dense inventory work; page overflow and inaccessible content are the defects to establish.
- `transition: all` is risky, but not proof of dropped frames; missing dimensions raise shift risk, not a measured CLS result.
- Focus trapping is correct for a modal drawer, not automatically for a non-modal editor.
- Contrast, visual hierarchy, theme consistency, and perceived polish cannot be judged from these fragments.

Existing tokens, shared components, supported devices, and workflow contracts should decide implementation details. Static warnings justify investigation or targeted repairs—not redesign.

## 5. Measurement-first validation and rollout

**All steps below are proposed, not performed.**

1. **Baseline before optimization:** Fix representative fixtures and record supported browser/device versions, viewport, data distribution, and build mode. Include 10,000 rows, 200-character names, 60% label expansion, missing prices/images, and 8MB upload attempts.
2. **Measure distinct paths:** Initial table render, typing/filter completion, bulk selection, drawer opening, save feedback, scrolling, and upload previews. Record input-to-paint and filter completion p95, long tasks, React commits, mounted rows, CLS, and peak/retained memory.
3. **Provisional numeric gates—ratify against actual target hardware:**
   - Input-to-next-paint p95 ≤ **100ms**; final-keystroke-to-filter-result p95 ≤ **200ms**, including any debounce.
   - No main-thread task over **100ms** during filter/edit/scroll scenarios.
   - Mounted product rows ≤ **200**, or a justified viewport-plus-overscan bound agreed before implementation.
   - Route CLS ≤ **0.1**.
   - Peak JS heap ≤ **200MB**; retained heap after 20 drawer/upload cycles ≤ **10MB** above warmed baseline.
   - No unrelated interaction regression beyond **10% and 20ms** together; no peak-memory regression over **10%**.
4. **Correctness testing:** Use controlled fault injection for F1/F2, including timeout after server commit, stale responses, session expiry, permission changes, and partial batch outcomes. Run existing type, lint, test, and production-build checks.
5. **Interaction and visual validation:** Check F3/F4/F6/F7 on desktop and actual supported tablets, including touch, keyboard, screen reader, zoom, reduced motion, and slow/offline recovery. Compare existing component states and themes, not a new visual direction.
6. **Acceptance:** Every P0/P1 finding must be resolved with evidence; P2/P3 deferrals need an owner and explicit risk acceptance. No false saved state, lost draft, unauthorized write, selection drift, or unreachable critical action is acceptable.
7. **Rollout and rollback:** Separate correctness, layout/accessibility, and optimization changes into reversible increments. Stage rollout and monitor save failures, conflicts, retries, duplicate writes, and task latency without logging sensitive drafts.
8. **Rollback conditions:** Immediately halt/revert a change causing data loss, false success, permission failure, or keyboard/task blockage. Revert optimization that breaches agreed gates, materially regresses another path, or provides neither measured benefit nor meaningful simplification. Preserve drafts and never roll back into silently suppressed save failures.

**Current status:** Static audit complete; runtime correctness, accessibility, visual behavior, and performance remain unverified.


## Output B

## 1. Verdict and sequence

**Verdict: Not release-ready as described; save integrity, recovery, drawer accessibility, and large-table behavior need hardening before visual polish.**

**Sequence:** audit and establish baselines → harden correctness, failures, accessibility, and tablet behavior → optimize measured bottlenecks → polish within the existing design system → verify release gates.

Performance measurement starts during audit, not after hardening. Any measured performance issue that prevents editing becomes a release blocker.

This is a read-only assessment of the supplied description. No files were changed and no detector, browser, build, profiler, accessibility-tree, network-throttle, or device run occurred. **Evidence** below means supplied code or notes; **hypothesis** means a consequence requiring verification. Missing descriptions are not proof that every underlying component lacks an implementation.

## 2. Prioritized findings

### P0 — Release blocker

**1. Failed saves have no observable failure path**
- **Evidence:** `saveProduct()` catches and discards errors, then sets `saving` to false. No failure or retry state is represented.
- **Impact:** The user cannot distinguish a failed save from completion through this state. This blocks trustworthy inventory editing.
- **Hypothesis:** The drawer might display “Saved” or discard edits after failure; neither behavior is shown.
- **Fix:** Track dirty, saving, saved, failed, and conflicted states explicitly. Retain the draft on failure; only acknowledge the exact revision confirmed by the server. Offer actionable retry and recovery.

### P1 — Major; resolve before release

**2. Save concurrency and drawer dismissal are unsafe**
- **Evidence:** One boolean represents saving; Escape closes the drawer even during a pending save.
- **Hypothesis:** If saves overlap, the first completion can clear the boolean while another request remains pending. Out-of-order server writes or discarded drafts are possible, not demonstrated.
- **Fix:** Serialize/coalesce saves per product, track revisions and request identities, and keep pending work independent of drawer mounting. Define safe dismissal behavior rather than silently losing edits.

**3. Modal drawer interaction is incomplete**
- **Evidence:** The drawer traps neither focus nor background interaction. Save and close are icon-only; labels and keyboard behavior are unspecified.
- **Impact:** If this is intended as a modal drawer, keyboard and assistive-technology users cannot reliably remain within the editing task.
- **Fix:** Preserve the drawer pattern, but provide dialog naming, initial focus, contained tab order, inert background, and focus restoration. If intentionally nonmodal, do not add false modal semantics; define a usable focus route instead.

**4. Loading, failure, and recovery states are absent**
- **Evidence:** Initial/filter loading has a blank body; empty results and listed failure classes are not represented.
- **Impact:** Loading, no matches, denied access, and broken service become indistinguishable.
- **Fix:** Add explicit states using existing status, banner, skeleton, and inline-error components; preserve filters and recoverable drafts.

**5. Rendering and filtering do unbounded foreground work**
- **Evidence:** All 10,000 rows render; filtering recalculates synchronously for each keystroke.
- **Hypothesis:** Input delay, long tasks, expensive commits, and excessive memory use are likely but unmeasured.
- **Fix:** Bound mounted rows through compatible windowing or existing pagination, then optimize filtering based on traces. Preserve selection, focus, and editing across unmounts.

**6. Layout conflicts with tablet and expanded-content support**
- **Evidence:** `.page` has `min-width: 1180px`; the drawer is fixed at `520px × 100vh`; columns include several fixed widths.
- **Hypothesis:** Narrower viewports will experience page overflow absent containment or overrides; drawer controls may become inaccessible with an on-screen keyboard.
- **Fix:** Keep the page fluid, isolate necessary table overflow, and constrain drawer dimensions to available viewport space.

**7. Bulk-operation correctness is unspecified**
- **Evidence:** Bulk selection exists; partial batch failure and permission-specific affordances are not represented.
- **Hypothesis:** Filter changes, retries, or future virtualization could alter the intended operation set or repeat successful changes.
- **Fix:** Store selection by stable product ID; make selection scope explicit; reconcile outcomes per item and retry only eligible failures.

### P2 — Hardening gaps; promote if they block critical actions

**8. Hostile content and image handling need explicit policies**
- **Evidence:** Names range from 1–200 characters, prices may be missing, labels expand by 60%, images may be absent or 8MB, and image space is not reserved.
- **Hypothesis:** Ambiguous values, hidden identifying text, layout shifts, and slow image handling depend on actual content and rendering.
- **Fix:** Apply the data and upload rules below; reserve image geometry.

**9. Focus, target size, and motion safeguards are incomplete**
- **Evidence:** `.icon-button` is 28px square with `outline: none`; rows and drawer use `transition: all 300ms ease-in`. Alternatives are not described.
- **Hypothesis:** Focus may be invisible unless another style supplies it; actual animated properties and frame cost are unknown.
- **Fix:** Add visible focus states, tablet-friendly hit areas, explicit transition properties, and reduced-motion behavior.

### P3 — Final polish

**10. Refine feedback and alignment after state behavior is correct**
- **Evidence:** Status treatment and detailed visual tokens are not supplied; this is a finishing scope, not a verified visual defect.
- **Fix:** Check numeric alignment, stable status placement, consistent loading/error spacing, and concise action wording against incumbent components. Do not introduce a new visual system.

## 3. Concrete remediation contract

### Hostile data and uploads
- Keep compact row truncation if it supports scanning, but expose full names in the drawer and through keyboard/touch-accessible disclosure—not hover alone.
- Use `min-width: 0` on appropriate grid children and `minmax(0, 1fr)` where shrinking is intended; wrap long unbroken text in detail views.
- Render missing prices as a meaningful “Not set,” never zero. Format valid values with the correct locale and currency.
- Permit translated labels and validation text to wrap; avoid fixed control heights that clip text at larger text sizes.
- Reserve thumbnail width/height or aspect ratio. Supply consistent absent/broken-image fallbacks and appropriate alternative text.
- Use correctly sized thumbnails rather than original uploads in table rows; lazy-load offscreen images without delaying visible ones.
- Validate upload size, type, and decoded dimensions client-side for feedback and server-side for enforcement. An 8MB file is not inherently invalid: apply the product’s actual limits.
- Show upload progress, cancellation, failure, and retry. Preserve the existing image until replacement succeeds; clean up preview object URLs.
- Render names as text, not injected HTML; do not infer an injection vulnerability from the supplied snippet.

### Failures and state recovery
| State | Required behavior |
|---|---|
| Initial loading | Stable table structure and a labeled loading state; no unexplained blank body. |
| Filter loading | Keep prior results visibly marked as updating where safe; ensure actions cannot silently target stale matches. |
| No results | Explain that filters matched nothing; offer clearing filters. Distinguish an empty inventory. |
| 401 | Request reauthentication; preserve drafts safely and restore them only to the correct authenticated context. |
| 403 | Explain the denied action; remove or disable unavailable actions with a reason. Server authorization remains mandatory. |
| 409 | Preserve local changes; fetch the current version and offer comparison/reconciliation rather than silent overwrite. |
| 429 | Respect `Retry-After`, communicate waiting, and avoid retry storms. |
| 500 / timeout | Retain edits and provide retry. A timeout does not prove the server rejected the write; reconcile or use supported idempotency before retrying. |
| Offline | Clearly mark changes unsaved. Queue only if durable, permission-safe replay is supported; otherwise preserve a recoverable draft. |
| Partial batch failure | Report success/failure counts and item-level reasons; retry failed items only and refresh confirmed outcomes. |

- Keep draft state keyed by product and revision. Late responses must not overwrite newer edits or mark them saved.
- When edits occur during a save, queue the latest valid revision and keep the status accurate.
- Define close/Escape behavior for clean, dirty, failed, and pending states. Allow safe background completion with persistent feedback, or offer an explicit wait/discard decision.
- Aborting a request is not proof that its server-side write was canceled.
- Avoid trapping users indefinitely: provide an explicit recovery path when a pending request times out.
- Announce save outcomes through a restrained live region; do not announce every keystroke.

### Responsive layout and accessibility
- Remove the page-wide minimum width; retain a table-specific minimum width inside a labeled horizontal-scroll region if columns genuinely require it.
- Keep filters, bulk actions, drawer controls, and status outside that forced horizontal overflow. Do not hide essential inventory fields arbitrarily.
- Constrain drawer width to the viewport and use dynamic viewport height with a fallback; allow internal scrolling and keep focused controls unobscured.
- Use existing responsive tokens and breakpoints selected from content fit, including tablet portrait/landscape and keyboard-open states.
- Use native buttons with accessible names for save/close. Add visible labels where supported by the existing pattern.
- Restore a strong `:focus-visible` treatment; ensure focus remains visible beneath sticky toolbars and drawer controls.
- Prefer roughly 44px touch hit areas for tablet use while retaining the compact visual icon. **28px alone does not prove a WCAG 2.2 AA target-size failure**; the baseline is 24px subject to exceptions.
- Verify table headers, row/selection labels, select-all mixed state, and the announced selection scope. Use native table semantics unless a fully implemented interactive grid is required.
- With windowing, keep focused content mounted or transfer focus deliberately; expose logical row counts/indices where appropriate and test assistive-technology navigation.
- Replace `transition: all` with only intended properties; prefer transform/opacity for drawer motion where suitable. Reduced motion should remove travel while preserving immediate state feedback.

### Performance
- Measure row render/commit cost, filter execution, DOM size, image transfer/decode cost, and memory before choosing optimizations.
- Window rows with modest overscan and stable ID keys; retain drafts and selection outside row instances. The existing `key={row.id}` is worth preserving.
- Keep the input urgent and result rendering deferrable. Deferring rendering alone does not move an expensive filter computation off the main thread.
- Cache normalized searchable fields; use memoization only for demonstrated repeated work. Consider chunking or a worker only if profiling justifies it.
- Debounce remote requests if applicable, and ignore stale responses. Do not introduce server-side filtering or a new dependency without a demonstrated need.

## 4. Static signals versus contextual judgment

**Decisive from the supplied source:** errors are swallowed; save state is only boolean; loading/failure states are absent as described; all rows mount; filtering is synchronous; image dimensions are unreserved; the listed fixed dimensions and broad transitions exist.

**Decisive need for remediation, but not proof of every consequence:** failure reporting, bounded work, drawer interaction policy, and responsive containment require attention. They do not establish measured data loss, latency, layout shift, or keyboard failure rates.

**Require project/runtime context:**
- `outline: none` is problematic only if no adequate replacement indicator exists.
- Icon-only does not necessarily mean unnamed; inspect rendered accessible names.
- Fixed widths can be valid within a desktop table; page-wide overflow and zoom behavior require verification.
- Ellipsis is not automatically an accessibility failure; access to the full identifying text matters.
- `transition: all` is overly broad, but does not prove layout animation or dropped frames.
- A 10,000-row map is a strong performance risk, not a measured frame-rate result.
- Contrast, dark-mode fidelity, bundle size, actual image requests, and permission enforcement cannot be judged from these excerpts.

Do not assign a numerical accessibility or production-health score from this incomplete evidence.

## 5. Measurement-first validation and release gates

**Proposed plan—not executed:**
1. Capture a baseline on representative operations hardware and supported tablets using a deterministic 10,000-row dataset, long names, missing values, expanded translations, and large/broken images.
2. Record initial usable-table time, p50/p95 input-to-result latency, edit-open latency, long tasks, commit durations, mounted-row count, peak memory, image bytes, and layout shifts.
3. Exercise delayed and reordered saves, every listed failure, duplicate retry, navigation during saving, filter changes during bulk selection, and partial batch outcomes.
4. Test keyboard-only operation, screen-reader naming/announcements, focus return, 200% text enlargement, zoom/reflow, reduced motion, and tablet keyboard occlusion.
5. Compare changes in a bounded regression pass, then confirm corrected failures. Keep performance and correctness changes separable for diagnosis.

**Acceptance conditions:**
- No failed or stale save is labeled saved; newer drafts survive failed, delayed, and reordered responses.
- Each failure has an actionable recovery route; retries cannot duplicate confirmed writes or broaden bulk-operation scope.
- Drawer and table tasks work with keyboard and assistive technology; no hidden focus or inaccessible primary action.
- No page-level horizontal overflow on supported tablet layouts; necessary table overflow remains contained and usable.
- Establish latency budgets before implementation—for example, p95 filter feedback ≤200ms on agreed hardware—and meet them against the same baseline fixtures.
- Mounted-row work stays bounded; image loading does not shift row geometry; no material regression in agreed latency or memory budgets.
- Existing workflow, selection semantics, tokens, and component identity remain intact.

**Rollback conditions:** any draft loss, false save acknowledgement, duplicate mutation, changed selection scope, focus regression, or breached performance budget. Roll back the implicated optimization independently where possible; do not restore silent save failure as a fallback. Keep correctness and recovery fixes in place before further polish.


## Output C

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
