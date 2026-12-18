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

# Inventory editor — production readiness audit

**Verdict: Not production-ready.** Preserve the existing editor and design system, but block release on silent save failures and unsafe state recovery; address accessibility, tablet usability, and large-dataset performance before final polish.

**Scope:** Read-only review of the supplied React, CSS, and behavioral descriptions. No files changed. No automated detector, browser, build, profiler, accessibility tree, network simulation, or device testing performed.

## 1. Recommended sequencing

| Order | Phase | Purpose |
|---|---|---|
| 1 | **Audit** | Establish evidence, severity, workflow invariants, and performance baselines. |
| 2 | **Harden** | Fix save integrity, recovery, permissions, hostile data, accessibility, and tablet behavior. |
| 3 | **Optimize** | Address measured rendering, filtering, image, and interaction bottlenecks without breaking hardened behavior. |
| 4 | **Polish** | Refine spacing, alignment, feedback, motion, and consistency using existing design-system primitives. |
| 5 | **Re-audit** | Verify acceptance criteria, regressions, and release readiness. |

Measure before optimizing. Do not spend the first pass polishing a drawer that can conceal failed saves.

## 2. Audit summary

### Provisional health assessment

Scores reflect the supplied evidence, not measured runtime compliance.

| Dimension | Score | Principal concern |
|---|---:|---|
| Accessibility | 1/4 | Drawer interaction, focus visibility, inaccessible-control risks |
| Performance | 1/4 | Unbounded rendering and synchronous filtering |
| Responsive design | 1/4 | Desktop minimum width and rigid drawer geometry |
| Theming | N/A | No token, theme, or color evidence supplied |
| Implementation integrity | 1/4 | Silent failures and incomplete operational states |
| **Assessable subtotal** | **4/16** | **Major production gaps** |

**Implementation integrity verdict:** Fails operational readiness. Visual design-system coherence cannot be determined from these excerpts.

**Finding count:** 2 P0 · 5 P1 · 3 P2 · 1 P3.

### Evidence classification

- **Confirmed:** Directly established by the supplied code or notes.
- **Risk:** A plausible consequence requiring runtime or project-context verification.
- **Unknown:** Insufficient evidence; not automatically a defect.

## 3. Prioritized findings

### P0 — Release blockers

#### P0.1 — Failed saves are silently discarded
**Location:** `InventoryPage.saveProduct`

- **Confirmed:** Empty `catch {}` suppresses errors. Both successful and unsuccessful requests end with `saving === false`.
- **Risk:** Operators may believe edits were persisted when they were rejected.
- **Fix:** Model dirty, saving, saved, failed, conflicting, and uncertain outcomes explicitly. Preserve the draft, communicate the failure, and provide an appropriate recovery action. Display “Saved” only after confirmed persistence.

#### P0.2 — Save lifecycle and drawer dismissal are unsafe
**Location:** `saving` state, `EditDrawer`, Escape handling.

- **Confirmed:** One Boolean represents saving; Escape closes the drawer during a pending save.
- **Risk:** Concurrent saves can misreport completion, stale responses can overwrite newer edits, and dismissal can hide unresolved work. Actual data loss is not established.
- **Fix:** Track mutations per product and edit revision. Serialize or coalesce autosaves, reconcile acknowledgements, and ignore stale responses. Keep drafts outside disposable drawer state. Intercept unsafe dismissal with an explicit recovery or confirmation path.

### P1 — Major issues; resolve before release

| ID | Location and confirmed evidence | Impact or runtime risk | Required action |
|---|---|---|---|
| P1.1 | Table and mutation flows lack loading, error, retry, conflict, and partial-success states. | Blank results are ambiguous; operators cannot reliably recover. | Implement the state matrix below. |
| P1.2 | Drawer lacks focus containment and background isolation; icon buttons remove outlines. | Keyboard users may lose their position or interact behind the drawer. | Establish correct dialog behavior, visible focus, accessible controls, and focus restoration. |
| P1.3 | `.page` has `min-width:1180px`; drawer is `520px × 100vh`. | Tablet overflow, obstructed controls, and inaccessible actions at zoom are likely. | Make the page fluid, constrain horizontal scrolling to the table, and adapt drawer geometry. |
| P1.4 | All 10,000 rows mount; filtering runs synchronously per keystroke. | Input latency, expensive commits, memory pressure, and scroll jank are plausible. | Baseline first; bound rendered work and decouple typing from expensive filtering. |
| P1.5 | Images have no reserved dimensions; some assets are absent or 8MB. | Layout movement, excessive transfer/decode costs, and unreliable upload recovery. | Reserve image space, use appropriate derivatives, and implement upload lifecycle states. |

### P2 — Significant refinement and resilience work

| ID | Confirmed evidence | Recommendation |
|---|---|---|
| P2.1 | Names use single-line ellipsis; content includes long names, missing prices, and expanded translations. | Preserve dense scanning while providing accessible full values, explicit missing states, and expansion-safe layouts. |
| P2.2 | `.product-row, .drawer` use `transition: all 300ms ease-in`. | Restrict animated properties, avoid incidental layout animation, and provide reduced-motion behavior. |
| P2.3 | Icon controls are 28×28px; tablet interaction is unspecified. | Increase effective touch targets using existing spacing and control primitives; verify adjacent-target separation. |

### P3 — Final polish

**P3.1 — Operational consistency:** After behavior stabilizes, normalize numeric alignment, row rhythm, icon alignment, loading placeholders, status wording, and feedback timing against existing components. These are inspection targets, not confirmed visual inconsistencies.

## 4. Concrete hardening requirements

### State recovery and failures

| State | Required behavior |
|---|---|
| Initial loading | Show dimensionally stable placeholders, retain headers, expose busy status. |
| Filter loading | Preserve previous results where safe, mark them as updating, and prevent operations against an ambiguous result set. |
| Empty inventory | Explain that no products exist; offer creation only if permitted. |
| No matches | Preserve filters and provide a clear-filters action. |
| 401 | Request reauthentication; retain recoverable edits securely and restore them only to the appropriate session. |
| 403 | Explain the permission restriction; prevent unauthorized actions without presenting retry as a solution. |
| 409 | Preserve local edits, retrieve the current version, and offer comparison, merge, or explicit reload. Never silently overwrite. |
| 429 | Respect `Retry-After`, communicate the wait, and prevent retry storms. |
| 500 | Preserve drafts and offer bounded retry where safe. |
| Timeout | Treat write outcome as unknown; reconcile with the server before issuing a potentially duplicate mutation. |
| Offline | Show an unsaved/offline state. Queue only where durable, permission-safe reconciliation is supported. |
| Partial batch failure | Report succeeded and failed counts, retain failed IDs and reasons, and retry only eligible failures. |

**Mutation invariants**

- Separate the server-confirmed snapshot from the editable draft.
- Associate saves with product IDs, revisions, and appropriate server-side concurrency or idempotency support.
- Never let an older acknowledgement clear newer dirty state.
- Preserve filters, scroll position, selection, and drawer context through recoverable failures.
- Define selection scope explicitly: visible rows versus all matching products. Never silently change batch scope after filtering.
- Enforce permissions on the server; reflect them consistently in the editor and bulk actions.

### Hostile data and uploads

- **Names:** Test 1-character, 200-character, unbroken, Unicode, and bidirectional values. Keep compact table truncation but expose full names through accessible, keyboard- and touch-reachable details.
- **Prices:** Distinguish missing values from zero. Use localized currency formatting and consistent decimal or end alignment.
- **Translations:** Allow 60% label expansion without clipping critical actions. Permit wrapping in headers, filters, errors, and drawer controls.
- **Images:** Reserve dimensions with intrinsic sizes or aspect ratios. Provide stable missing/broken-image fallbacks and context-appropriate alternative text.
- **Uploads:** Validate file type, dimensions, and size against the actual upload contract. Show progress, cancellation, retry, and failure details. Preserve the existing image until replacement succeeds.
- Render user-provided values as text; avoid unsafe HTML interpolation.

### Responsive layout

Preserve the desktop table and drawer workflow rather than replacing it with an unrelated card layout.

- Remove the page-wide minimum width. Allow the surrounding layout to shrink with `min-width: 0` where needed.
- Put necessary two-dimensional table overflow inside a named, keyboard-accessible scroll region.
- Keep selection, product identification, and essential actions reachable. Use flexible tracks such as `minmax(0, 1fr)` where appropriate.
- Constrain the drawer with `inline-size: min(520px, 100%)` and a dynamic viewport-height strategy with fallback.
- Give the drawer a scrollable content region and reachable actions, including when the tablet keyboard is visible.
- Let filters wrap or reuse existing compact patterns. Preserve active-filter visibility and selection counts.
- Verify tablet portrait and landscape, split-screen widths, text enlargement, and zoom.

### Accessibility and interaction

- If the drawer is modal, provide dialog semantics, an accessible title, deliberate initial focus, contained Tab navigation, background isolation, and focus restoration to the originating control.
- If intentionally nonmodal, do not falsely declare modality or trap focus; provide predictable navigation between editor and table.
- Make Escape follow the same dirty/pending-save policy as Close.
- Use native buttons with verified accessible names such as “Save product” and “Close editor.” Restore a visible `:focus-visible` treatment.
- Give selection checkboxes product-specific names and the header checkbox a meaningful mixed state.
- Prefer native table semantics. If using an interactive ARIA grid, implement its keyboard and focus model completely.
- Announce meaningful autosave progress and completion politely; expose actionable errors without repeatedly interrupting typing.
- Associate validation messages with fields and move focus appropriately after failed submission.
- Target comfortable tablet hit areas, generally 44×44 CSS pixels where feasible, without unnecessarily enlarging dense rows.
- Respect reduced-motion preferences while retaining immediate, understandable state feedback.

Relevant WCAG 2.2 checks include keyboard access, focus order and visibility, focus not obscured, reflow, target size, accessible names, error identification, and status messages.

### Performance

1. **Measure representative interactions:** initial load, rapid filtering, selection, scrolling, drawer edits, autosave transitions, and uploads.
2. **Bound row rendering:** evaluate existing pagination or windowing capabilities. Preserve stable ID keys, row semantics, keyboard focus, selection, and scroll restoration.
3. **Protect typing:** keep input updates urgent; defer expensive result rendering or debounce remote filtering. Cancel or disregard obsolete results. Deferral alone does not eliminate computation.
4. **Reduce unnecessary updates:** isolate drawer/save state from table rendering where profiling justifies it. Maintain immutable row updates and stable props; memoize measured hot paths only.
5. **Optimize images:** use appropriately sized thumbnails, responsive sources, below-fold lazy loading, and bounded concurrent uploads.
6. **Constrain animation:** replace `transition: all` with intentional properties. Prefer transform/opacity for drawer movement when appropriate; avoid animating thousands of rows during routine updates.

## 5. Static signals: decisive versus contextual

| Signal | Audit interpretation |
|---|---|
| Empty `catch {}` | **Decisive:** the shown handler suppresses save failures. |
| One `saving` Boolean | **Decisive limitation:** cannot independently represent multiple pending revisions. Actual overlapping requests require verification. |
| Blank loading body | **Decisive:** missing visible loading representation, as described. |
| `min-width:1180px` | **Decisive constraint:** prevents the page from shrinking below that width. Exact clipping and scrolling depend on its container. |
| 10,000 mounted rows | **Decisive workload:** an architectural scaling concern, not proof of a particular frame rate or latency. |
| `outline:none` | **Decisive removal of native outline:** a focus-visibility failure depends on whether an effective replacement exists elsewhere. |
| 28px icon buttons | **Contextual:** below a comfortable tablet target, but not automatically a WCAG 2.2 AA failure; the general minimum is 24×24 CSS pixels, subject to exceptions. |
| Icon-only actions | **Contextual:** visual icons may have valid accessible names; inspect rendered semantics. |
| Ellipsis | **Contextual:** reasonable in dense tables if distinguishing and retrieving full values remains practical. |
| `transition:all` | **Confirmed maintainability risk:** actual rendering cost depends on which properties change and how frequently. |
| Fixed dimensions / CSS Grid | **Contextual:** neither is inherently incorrect; evaluate overflow, semantics, and supported widths. |
| Missing theme or permission details | **Unknown:** absence from the description does not prove a broken theme or missing authorization. |

**Preserve existing strengths:** stable `row.id` keys, a centralized save entry point, the established table/drawer workflow, and compact product scanning. None requires a redesign.

## 6. Measurement-first validation and release gates

### Establish the baseline

Before implementing performance changes, define representative desktop and lower-powered tablet configurations, production-equivalent data, and repeatable interaction scripts.

Record initial and filtered render times, interaction latency, long tasks, React commit duration, mounted nodes, memory, image transfer/decode costs, layout shifts, and save acknowledgement latency.

Use identical fixtures and conditions for before/after comparisons. Separate cold and warm loads, client processing, and server latency.

### Proposed acceptance criteria

These are proposed release gates, **not observed measurements**.

| Area | Validation | Acceptance |
|---|---|---|
| Save integrity | Failed, delayed, overlapping, reordered, and ambiguous writes; Escape during saves | Zero silently discarded edits, false success indications, or stale acknowledgements clearing newer changes. |
| Recovery | Exercise every failure state and reconnect/retry path | Drafts and context survive; retry does not duplicate confirmed mutations. |
| Bulk operations | Filter changes, mixed permissions, partial success | Exact intended IDs affected; failed items remain recoverable. |
| Keyboard and assistive technology | Complete filter → select → edit → save → close workflow | No unreachable controls, unexpected focus escape, missing names, or unannounced critical errors. |
| Responsive | Desktop, 768px/1024px tablet widths, orientations, zoom, expanded translations | No inaccessible actions or unintended page-wide horizontal scrolling; table overflow remains usable. |
| Interaction performance | Rapid filtering and editing with 10,000 rows | Proposed p75 INP ≤200ms; no material regression in representative tablet interactions. |
| Rendering | Compare scrolling, commits, memory, and mounted nodes | Demonstrably reduced expensive work; bounded rendering if windowing is adopted; no focus or selection regression. |
| Layout stability | Missing, slow, broken, and large images | Reserved image geometry; proposed p75 CLS ≤0.1. |
| Visual consistency | Compare existing components, supported themes, motion preferences | Existing design language retained; readable contrast and visible focus in all supported states. |

### Rollout and rollback

- Ship correctness fixes separately from higher-risk rendering optimizations.
- Use existing release controls to stage changes and retain a known-good rendering path.
- Compare save errors, conflicts, retry rates, batch failures, interaction latency, and task completion against baseline.
- **Block release** for unresolved P0s or major workflow/accessibility regressions.
- **Rollback or disable the affected change** on data-integrity failures, incorrect batch scope, lost drafts, inaccessible editing, or sustained material performance regression.
- Do not roll back to silent save handling as a fallback. If persistence cannot be trusted, temporarily disable affected writes while preserving recoverable drafts.

**Final recommendation:** Harden persistence and recovery first, verify accessibility and tablet workflows, optimize measured bottlenecks, then perform one restrained design-system polish pass and repeat the audit.


## Output B

# Inventory editor — production readiness audit

**Verdict: Block release on silent save failures and unsafe edit recovery; preserve the existing editor, harden its operational states, and measure the 10,000-row workload before optimizing.**

**Evidence boundary:** Read-only assessment of the supplied React, CSS, and behavioral descriptions. No files changed. No automated detection, build, browser, profiling, accessibility, network, or device verification was performed. Runtime impact remains unverified.

## 1. Correct execution sequence

| Order | Pass | Purpose | Exit condition |
|---|---|---|---|
| 1 | **Baseline & audit** | Establish workflow invariants, known defects, device coverage, and performance baselines. | Reproducible scenarios and agreed acceptance criteria. |
| 2 | **Harden** | Protect edits, handle failures, support hostile data, keyboard use, and tablet layouts. | Core operations complete safely and recoverably. |
| 3 | **Optimize** | Address measured rendering, filtering, image, and interaction bottlenecks. | Target metrics improve without correctness regressions. |
| 4 | **Polish** | Refine existing spacing, typography, feedback, motion, and component consistency. | Existing design system is applied consistently across states. |
| 5 | **Validate** | Repeat baseline scenarios and verify release gates. | Evidence supports acceptance or rollback. |

Polish is not a substitute for correctness. Optimization should not conceal broken state management or compromise bulk-selection semantics.

## 2. Prioritized findings

**P0:** release blocker · **P1:** fix in this change · **P2:** schedule soon, with explicit risk acceptance · **P3:** polish backlog.

### F1 — P0 · Save failures are silently discarded

**Evidence:** `catch {}` suppresses rejection. Both successful and failed requests reach `setSaving(false)`. The handler exposes no failure outcome.

**Runtime risk:** Operators may believe inventory changes were persisted when they were not. The exact displayed status is unknown.

**Fix:**
- Replace the boolean-only outcome with explicit `dirty`, `saving`, `saved`, `failed`, `conflict`, and `offline` states.
- Mark a revision saved only after its server acknowledgement. Preserve failed edits and expose a persistent, actionable error.
- Associate requests with product identity and revision; serialize or reconcile overlapping writes and ignore stale responses.
- Provide retry without duplicate mutation, and record failures through existing observability mechanisms.

**Acceptance:** A rejected or stale save never produces a successful status or destroys the latest draft.

### F2 — P0 · Pending edits lack a safe dismissal contract

**Evidence:** Escape closes the drawer during a pending save. No recovery behavior is represented.

**Runtime risk:** Closing, switching products, or navigating away could orphan an edit or conceal its eventual failure. Actual draft destruction is not established.

**Fix:**
- Apply one dismissal policy to Escape, Close, backdrop interaction, product switching, and navigation.
- For dirty edits, offer explicit save, discard, or continue-editing choices.
- During a pending save, prevent destructive dismissal or retain the operation and draft outside the drawer with visible completion and recovery.
- Never interpret request cancellation as proof that the server did not commit.

**Acceptance:** Every dismissal path has a defined outcome; pending and failed work remains recoverable. The blocker is the missing safety guarantee, not Escape itself.

### F3 — P1 · Loading, failure, permissions, and bulk recovery are incomplete

**Evidence:** Loading produces a blank body; empty, authorization, server, connectivity, conflict, and partial-failure states are absent.

**Runtime risk:** Operators cannot reliably distinguish no inventory from unavailable inventory or determine which bulk changes succeeded.

**Fix:** Implement the recovery matrix in Section 3 using existing status, alert, table, and action components.

**Acceptance:** Each state communicates what happened, what survived, and the next safe action.

### F4 — P1 · Drawer and table accessibility are underspecified

**Evidence:** No drawer focus containment or background isolation; icon-only controls; `outline: none`; keyboard behavior and accessible labels are unspecified.

**Runtime risk:** Focus may escape or disappear, controls may be unnamed, and keyboard-only editing may be obstructed.

**Fix:**
- If the drawer is modal, provide a named dialog, initial focus, contained Tab navigation, inert background, and focus restoration to the opener.
- If intentionally nonmodal, retain background access and provide explicit keyboard movement between drawer and table; do not falsely declare modality.
- Use native buttons with accessible names such as “Save product” and “Close editor,” plus visible `:focus-visible` indicators.
- Preserve table headers, row identity, labeled selection checkboxes, and mixed-state select-all semantics. Avoid introducing an ARIA grid without its full keyboard model.
- Announce meaningful save and result-count changes politely; associate field errors with inputs and announce actionable failures.

**Acceptance:** Complete filtering, selection, editing, upload, recovery, and dismissal using keyboard and assistive technology without losing context.

### F5 — P1 · Fixed geometry threatens tablet and zoom workflows

**Evidence:** `.page` requires 1180px; row tracks contain 560px of fixed widths before the flexible track; the drawer is fixed at 520px and `100vh`.

**Runtime risk:** Page-level overflow, obscured controls, compressed content, and inaccessible drawer actions on narrower viewports.

**Fix:**
- Remove the page-level minimum width; allow flex/grid parents and shrinkable cells to use `min-width: 0`.
- Make row tracks content-aware, using `minmax(0, 1fr)` where appropriate. Keep headers and rows on the same column definition.
- Wrap filters and bulk actions; isolate unavoidable horizontal scrolling within the table region, not the entire route.
- Bound drawer width with `min(520px, 100%)`; use dynamic viewport height with fallback, internal scrolling, and reserved space for persistent actions.
- Keep focused controls visible above sticky areas and the tablet software keyboard.

**Acceptance:** Filters, selection, identifiers, prices, and save/close actions remain reachable at supported widths, orientations, and zoom levels.

### F6 — P1 · Rendering and filtering have no workload bound

**Evidence:** All 10,000 rows are mapped into the render tree; filtering recalculates synchronously on every keystroke. Saving state belongs to the page.

**Runtime risk:** Expensive commits, input delay, excessive memory use, and unnecessary row rendering during saves. Their magnitude is unmeasured.

**Fix direction, contingent on profiling:**
- Establish an explicit mounted-row bound through existing pagination or windowing capabilities, preserving the established workflow.
- Separate immediate input updates from expensive result computation; consider deferred processing, debouncing, indexing, or server filtering according to the measured bottleneck.
- Isolate frequently changing save state and stabilize row inputs where profiling identifies avoidable renders.
- Keep selection, drafts, and active-row identity outside disposable row instances. Preserve scroll and keyboard position.

**Acceptance:** Meet the agreed workload budgets in Section 5 without losing selection, focus, filtering correctness, or access to records.

### F7 — P2 · Hostile content and images lack resilience

**Evidence:** Names are always ellipsized; data may include 200-character names, missing prices, expanded translations, absent images, and 8MB files. Image geometry is unreserved.

**Runtime risk:** Products become difficult to distinguish, missing prices may be misinterpreted, and image loading may destabilize layout.

**Fix:** Apply the content and upload contract in Section 3. Promote to P1 if essential product identification, editing, or upload completion is obstructed.

**Acceptance:** Extreme and missing values remain distinguishable, actionable, and geometrically stable.

### F8 — P3 · Motion and finish need a constrained polish pass

**Evidence:** Rows and drawer share `transition: all 300ms ease-in`; reduced-motion behavior is unspecified.

**Runtime risk:** Unintended layout animation, distracting repeated transitions, or sluggish perceived feedback.

**Fix:** Transition only intended properties, prefer transform/opacity for drawer movement, use existing motion tokens, and suppress nonessential motion under `prefers-reduced-motion`. Review numeric alignment, status placement, spacing, and control-state consistency.

**Acceptance:** Feedback remains immediate and understandable without animation. Elevate any confirmed accessibility or interaction obstruction to P1.

## 3. Concrete hardening contract

### Failure and recovery matrix — F1–F3

| Condition | Render and recovery action | Preserve and verify |
|---|---|---|
| Initial loading | Stable table header and dimension-matched loading rows; indicate busy state. | Filters remain available; delayed response replaces placeholders without misleading emptiness. |
| Filter refresh | Retain prior results with an updating indicator; prevent ambiguous bulk actions. | Query, selection policy, and scroll context; older responses cannot overwrite newer results. |
| Empty inventory / no matches | Distinct explanations; offer permitted creation or clear-filters action respectively. | Current filters until deliberately cleared; verify both zero-result cases. |
| 401 | Explain session expiry and offer reauthentication. | Recover authorized drafts after identity verification; never expose another user's data. |
| 403 | Show permission-specific explanation and permitted read-only actions. | Retain only authorized context; verify rejected mutations and role changes. |
| 409 | Show changed server values alongside the draft; offer review, merge, or reload. | Preserve both revisions; verify no silent overwrite. |
| 429 | Explain rate limiting; respect `Retry-After` and provide bounded retry. | Draft and operation identity; verify no retry storm. |
| 500 | Persistent request-specific error with retry. | Last confirmed data and unsaved work; verify failed and successful retries. |
| Timeout | Report uncertain outcome; reconcile server state before repeating a write. | Request identity and draft; verify late success and duplicate prevention. |
| Offline | Show offline and unsaved status; permit safe local editing where supported. | Draft and pending changes; verify reconnect, conflict checks, and recovery. |
| Partial batch failure | Show succeeded/failed counts and per-record reasons; retry only eligible failed records. | Successful changes stay committed; failed IDs remain actionable; verify exact affected records. |

For bulk actions, distinguish **selected rows**, **current page**, and **all matching products**. Define what happens when filters change, represent exclusions explicitly, and never derive the operation solely from mounted DOM rows.

Permission-specific controls should reflect actual capabilities. Hiding or disabling a button does not replace server authorization.

### Hostile data and upload contract — F5, F7

| Input | Required behavior |
|---|---|
| Names of 1, 20, 60, and 200 characters | Retain dense table presentation; expose the complete name through keyboard- and touch-accessible disclosure or the drawer. Handle unbroken strings. |
| Missing price, zero, large currency values | Distinguish missing from zero; use locale-aware formatting, aligned numeric columns, and explicit validation. |
| Labels expanded by 60% | Permit wrapping and flexible action widths; never truncate essential action meaning. Check mixed-direction text where supported. |
| Missing or broken image | Reserve thumbnail dimensions and render a consistent fallback with appropriate alternative text. |
| 8MB upload | Validate supported size/type before submission and on the server; show progress, cancellation, specific errors, and retry without losing other edits. |
| Image-heavy results | Reserve aspect ratios; evaluate thumbnail sizing, offscreen loading, and decode costs against measured demand. Release obsolete preview URLs. |

## 4. Static signal reconciliation

Static findings establish implementation facts, not automatically their user-facing severity.

| Signal | Decisive conclusion | Requires project or runtime context |
|---|---|---|
| Empty `catch` | This handler suppresses rejection. | Whether another layer reports it; actual persisted data loss. |
| Single `saving` boolean | This state cannot independently represent all save outcomes. | Whether concurrent saves occur or external state compensates. |
| Blank loading and absent branches | The described surface lacks explicit state coverage. | Exact visual appearance and surrounding application behavior. |
| 10,000 rendered rows and synchronous filtering | Work scales with the supplied dataset without a rendering bound. | Latency, memory, dropped frames, and whether the task becomes impossible. |
| Fixed widths and `100vh` | The supplied rules impose rigid geometry. | Actual clipping, enclosing scroll behavior, viewport overrides, and keyboard occlusion. |
| `outline: none` and icon-only actions | The default outline is suppressed; visible text labels are absent. | Replacement focus styling and actual accessible names. |
| 28px controls | Declared dimensions are below a proposed tablet comfort target. | Effective hit area, spacing, input mode, and applicable exceptions. |
| Ellipsis, `transition: all`, easing | Broad transitions and truncation are explicitly configured. | Whether full content is accessible, costly properties animate, or motion feels inappropriate. |
| Unreserved image dimensions | No explicit image-space reservation is described. | Actual layout shift and compensating container geometry. |

**Target-size distinction:** WCAG 2.2 AA generally uses a 24×24 CSS-pixel minimum with exceptions. A 28px control is not automatically a violation. For this tablet-supported editor, propose **44×44 CSS pixels of effective hit area** as a comfort floor, subject to design-system approval.

Likewise, existing density, typography, colors, radii, and component styling should not be replaced because of generic stylistic preferences. Verify computed contrast, supported themes, and sibling component consistency before declaring visual defects.

## 5. Measurement-first validation and rollback

All checks below are **planned, not executed**.

### A. Establish the baseline

- Use the same production-build configuration, dataset, browser versions, representative operations desktop, and supported lower-end tablet for before/after comparisons.
- Exercise 0, 1, typical, and 10,000-row datasets, including the hostile inputs above.
- Record cold and warm loads, normal and constrained connectivity, and repeated interaction samples.
- Measure input-to-paint, filter-to-correct-results, React commit duration, mounted rows, long tasks, peak memory, image transfer/decode, CLS, and drawer interaction latency.
- Profile typing, rapid filter replacement, scrolling, bulk selection, opening a drawer, editing during autosave, and repeated uploads.

### B. Provisional performance gates

These are proposed engineering budgets for ratification, **not measured results or universal standards**.

| Metric | Proposed acceptance at 10,000 rows |
|---|---|
| Input-to-paint | p95 ≤100ms |
| Filter-to-correct-results, local computation | p95 ≤300ms |
| Interaction responsiveness | INP ≤200ms at the 75th percentile where representative field data exists |
| Main-thread blocking | No individual interaction-related task above 100ms |
| Mounted product rows | ≤200, or an approved viewport-plus-overscan bound |
| Layout stability | CLS ≤0.10; no disruptive post-interaction movement |
| Peak memory | ≤10% above baseline; no accumulating retained previews or detached rows |
| Non-target interaction regressions | No deterioration exceeding both 10% and 20ms |

Test desktop and tablet independently; a passing average must not conceal a failing device class. Promote F6 to P0 only if evidence establishes release-blocking task failure.

### C. Correctness and usability gates

- Run applicable type checks, lint, production build, and targeted unit/integration tests.
- Inject every failure in the recovery matrix, including out-of-order responses, concurrent edits, expired sessions, and interrupted uploads.
- Verify persisted server values against the intended product IDs and revisions after retries and partial failures.
- Test desktop widths, 1180px boundaries, 1024px and 768px tablet layouts, both orientations, 200% zoom, and narrow reflow.
- Walk the complete workflow with keyboard only; inspect accessible names, focus order, announcements, selection states, and focus restoration.
- Check touch targets, reduced motion, supported themes, text and control contrast, and first/last focused controls beneath fixed elements.
- Capture paired before/after views for loading, loaded, error, conflict, expanded translations, bulk selection, and drawer states. Review actual behavior as well as appearance.
- Repeat cold-cache, constrained-network loading and post-interaction layout-shift checks.

### D. Release and rollback decision

**Accept** only when P0 and P1 findings are resolved, recovery scenarios pass, performance budgets are met or explicitly renegotiated, and the existing design system and workflow remain intact.

**Rollback or isolate** a change if it introduces incorrect writes, lost drafts, duplicate mutations, selection drift, inaccessible controls, unsupported tablet behavior, or material performance regression. Revert optimization complexity that produces no measurable benefit or meaningful simplification.

Keep correctness fixes independent from rendering and motion changes so reverting an optimization cannot restore silent save failures.

**Current sign-off: BLOCKED.** The static evidence identifies release-critical recovery gaps. Runtime performance, accessibility, responsive behavior, and visual consistency remain unverified.


## Output C

# Inventory editor — production readiness audit

## 1. Sequence and verdict

**Sequence: Audit → Harden → Optimize → Polish → Re-audit.**

1. **Audit:** Establish the baseline, distinguish confirmed defects from risks, and define acceptance criteria.
2. **Harden:** Protect data integrity, implement recovery states, and establish accessible, responsive operation.
3. **Optimize:** Measure representative workloads, address demonstrated bottlenecks, and verify improvements.
4. **Polish:** Refine feedback, spacing, truncation, motion, and interaction consistency using existing design tokens.
5. **Re-audit:** Verify the complete workflow against functional, accessibility, performance, and regression criteria.

**Verdict: Not production-ready for reliable inventory editing.** Silent save failures and unsafe editing-state transitions are release blockers; large-data performance and tablet usability require validation and remediation before rollout.

This is a read-only static assessment. No runtime measurements, automated checks, or device testing are represented as completed.

## 2. Prioritized findings

**Evidence key:** **Confirmed** = directly established by the supplied source or notes. **Risk** = plausible runtime consequence requiring verification.

| Priority | Finding | Source evidence | Runtime risk |
|---|---|---|---|
| **P0** | Silent save failure | **Confirmed:** `catch {}` discards errors; `saving` becomes false regardless of outcome. | Operators may believe unsuccessful inventory changes were committed. |
| **P0** | Unsafe save lifecycle | **Confirmed:** One Boolean represents saving; Escape closes the drawer during pending saves. | Lost draft context, incorrect status, overlapping requests, or stale responses if saves overlap. |
| **P0** | Conflict and batch recovery absent | **Confirmed:** No 409 or partial batch failure states. | Overwriting concurrent changes or repeating successful mutations during recovery, depending on API semantics. |
| **P1** | Missing operational states | **Confirmed:** Blank loading body; no empty, authentication, permission, connectivity, or server-error states. | Operators cannot distinguish waiting, no results, and failure. |
| **P1** | Drawer accessibility and interaction | **Confirmed:** No focus containment or background blocking; icon-only actions. | Accidental background edits, disorientation, and inaccessible controls if accessible names are absent. |
| **P1** | Focus visibility | **Confirmed:** `.icon-button` removes outlines; no replacement is shown. | Keyboard users may lose their position. Verify computed styles and global overrides. |
| **P1** | Large-list rendering | **Confirmed:** All 10,000 rows mount; filtering runs synchronously per keystroke. | Slow initial render, input latency, memory pressure, and expensive update cycles. |
| **P1** | Tablet layout | **Confirmed:** Page minimum width of 1180px; fixed 520px drawer with `100vh` height. | Page-level overflow, obscured content, and unreachable controls at small viewport heights. |
| **P1** | Image handling | **Confirmed:** Unreserved dimensions; missing images and 8MB inputs are possible. | Layout shifts, excessive transfer/decode work, and failed uploads without adequate recovery. |
| **P2** | Hostile content | **Confirmed:** Names reach 200 characters, prices may be missing, labels may expand 60%; names are ellipsized. | Ambiguous product identification, misleading prices, and clipped controls. Escalate if identification is unsafe. |
| **P2** | Broad transitions | **Confirmed:** Rows and drawer use `transition: all 300ms ease-in`. | Unintended animations, delayed feedback, and additional rendering work. |
| **P2** | Touch ergonomics | **Confirmed:** Icon buttons are 28×28 CSS pixels. | Mis-taps on tablets, especially with tightly spaced destructive or adjacent actions. |
| **P3** | Visual consistency | **Risk:** Loading, status, fallback, and recovery styling are unspecified. | Inconsistent hierarchy and feedback across otherwise related workflows. |

P0 blocks mutation-enabled release. P1 must be resolved or explicitly gated for affected workflows. P2/P3 should follow without expanding the product scope.

## 3. Hardening and remediation

### A. Save integrity and state recovery — P0

Replace the ambiguous saving Boolean with explicit editor state:

`clean → dirty → saving → saved | failed | conflict | outcome-unknown`

- Associate each save with the product ID, draft revision, and request identity.
- Preserve the last acknowledged server value separately from the current draft.
- Serialize or coalesce autosaves per product; never let an older completion mark newer edits as saved.
- Display **Saved** only after server acknowledgement. Keep failed drafts editable and visibly unsaved.
- Handle Escape, close, backdrop clicks, navigation, and product switching through the same dirty/pending-state policy.
- During a pending save, prevent silent dismissal; offer a safe exit only when draft retention and outcome tracking are guaranteed.
- Use server-supported version checks and idempotency where available. A timeout does not prove a mutation failed.
- Keep autosave status persistent near the editing controls; announce meaningful changes without announcing every keystroke.

For bulk actions, capture the intended selection and operation scope before submission. Track per-item results, retain failed-item selection, and retry only eligible failures. Make “selected on this page” versus “all matching products” explicit.

### B. Operational states and failure handling — P0/P1

| Condition | Required behavior |
|---|---|
| Initial loading | Show a bounded, layout-stable loading treatment with column context and an accessible busy state. |
| Filter refresh | Retain previous results where safe, indicate refreshing, and prevent actions against ambiguous result sets. |
| Empty inventory | Explain that no products exist; expose creation only if permitted. |
| No filter matches | Preserve filters and offer a clear-filter action. |
| 401 | Preserve the draft through authorized reauthentication; resume safely afterward. |
| 403 | Explain unavailable access; disable or omit prohibited actions and refresh permissions. |
| 409 | Preserve local edits, retrieve the current version, and offer explicit review/reconciliation. Never silently overwrite. |
| 429 | Respect `Retry-After` when supplied; communicate when another attempt is appropriate. |
| 500 | Retain work, show actionable failure feedback, and provide a safe retry path. |
| Timeout/offline | Distinguish disconnected from unknown mutation outcome; reconcile before replaying non-idempotent work. |
| Partial batch failure | Report success/failure counts and item-specific reasons; support targeted retry. |

Separate read retries from mutation retries. Use bounded backoff where appropriate, avoid retry storms, and never treat client-side permission controls as authorization enforcement.

### C. Hostile data and uploads — P1/P2

- **Product names:** Allow grid children to shrink with `min-width: 0`; retain compact truncation where useful, but make full names available through keyboard-, pointer-, and touch-accessible detail. Show a stable distinguishing identifier.
- **Missing prices:** Render a localized “Not set” or equivalent, never silently coerce missing values to zero. Preserve valid zero prices and currency precision.
- **Localization:** Test 60% expansion, long uninterrupted strings, translated status messages, and locale-aware numbers. Allow wrapping in labels and action groups rather than shrinking text.
- **Missing images:** Reserve a consistent thumbnail box with explicit dimensions or aspect ratio; provide a neutral fallback and appropriate alternative text.
- **Large uploads:** Validate supported type, dimensions, and size on client and server. Show progress, cancellation where supported, retry, and per-file errors. Preserve the existing image until replacement succeeds.
- **Image delivery:** Use appropriately sized thumbnails rather than full-resolution originals in rows; defer offscreen loading and release temporary preview resources.

### D. Responsive layout — P1

Preserve the desktop table and drawer pattern; change containment and constraints rather than introducing another navigation model.

- Remove the page-wide minimum width. Put necessary horizontal scrolling inside a clearly identifiable table container.
- Give flexible grid tracks meaningful minimums, e.g. `minmax(0, 1fr)`, while preserving usable widths for identifiers, prices, selection, and actions.
- Keep headers and row columns aligned. Preserve access to every column rather than silently dropping operational data.
- Let filters and bulk-action controls wrap without covering selection counts or the primary action.
- Constrain drawer width with `width: min(520px, 100%)`; use border-box sizing, a dynamic viewport-height fallback, and an independently scrollable body.
- Keep drawer actions reachable with the software keyboard open, at increased zoom, and in tablet landscape.
- Use existing breakpoints where available; determine additional thresholds from actual content collisions, not device names.

### E. Accessibility and keyboard operation — P1

- Treat a blocking edit drawer as a labeled modal dialog: move focus inside, contain Tab navigation, make background content inert, and restore focus on close.
- If the intended drawer is nonmodal, retain background access deliberately and provide explicit keyboard movement between regions. Do not mix modal semantics with nonmodal behavior.
- Give Save and Close native button semantics and localized accessible names. Provide visible labels or equivalent discoverable cues for critical actions.
- Restore a clear `:focus-visible` indicator using existing focus tokens; ensure it is not clipped or obscured.
- Prefer approximately 44px touch targets where practical, enlarging hit areas without unnecessarily increasing visual density.
- Use semantic table headers, named selection checkboxes, and a correctly exposed mixed-state select-all control. Avoid adopting ARIA grid behavior unless its complete keyboard contract is implemented.
- Support normal Tab, Enter, Space, and guarded Escape behavior. Preserve logical focus through filtering, selection changes, and row recycling.
- Expose save progress and results through restrained live-region feedback; associate validation errors with fields and provide actionable error summaries.
- Respect reduced-motion preferences. Do not rely on color, icons, hover, or transient notifications alone to communicate state.

### F. Performance and interaction polish — P1/P2

1. **Measure first:** Separate filtering cost, React rendering, DOM/layout work, image decoding, and network delay.
2. **Reduce mounted rows:** Compare bounded pagination with windowing using existing capabilities. Preserve selection by product ID, scroll position, keyboard focus, and accessible row context.
3. **Keep typing responsive:** Separate immediate input updates from expensive result updates. Cache normalized searchable values; defer or debounce expensive work where appropriate.
4. **Avoid redundant computation:** Memoize genuinely expensive derived results, stabilize unchanged row props, and isolate drawer save-status updates from table rendering where measurements justify it.
5. **Control race conditions:** Cancel obsolete reads where supported and ignore stale filter responses. Do not assume aborting a mutation cancels server-side execution.
6. **Narrow transitions:** Replace `transition: all` with explicit properties. Prefer transform/opacity for drawer movement, avoid animating row layout, and use existing motion tokens.
7. **Polish last:** Align status placement, row spacing, loading geometry, error hierarchy, disabled states, and thumbnail fallbacks with the current design system.

## 4. Static signals: decisive versus contextual

| Signal | Audit interpretation |
|---|---|
| Empty `catch` | **Decisive defect:** the shown failure path discards save errors. |
| Missing failure and loading representations | **Decisive coverage gap:** the documented states require explicit handling. |
| 10,000 mounted rows | **Decisive workload fact;** actual responsiveness and the best optimization require measurement. |
| Synchronous filtering | **Decisive execution behavior;** whether it breaches latency budgets is unmeasured. |
| `min-width: 1180px` | **Decisive width constraint;** actual overflow severity depends on viewport and containment. |
| `outline: none` | **Strong warning:** inspect the effective focus indicator before asserting a definitive accessibility failure. |
| Icon-only buttons | **Not inherently inaccessible:** accessible names, operation, and discoverability determine usability. |
| 28px controls | **Not automatically a WCAG 2.2 AA target-size failure:** 28px exceeds the general 24px minimum; spacing and touch usability still matter. |
| Ellipsis | **Contextual:** acceptable for compact browsing when complete, distinguishable information remains accessible. |
| `transition: all` / `100vh` | **Fragility signals:** verify actual animated properties, viewport behavior, and reduced-motion handling. |
| Missing image dimensions | **Confirmed reservation gap:** magnitude of layout shift cannot be inferred statically. |

Static signals identify work to investigate; they do not establish measured performance, complete accessibility conformance, or the presence of server-side protections.

## 5. Measurement-first validation and release gates

The following are **proposed acceptance criteria**, not measured results. Calibrate performance budgets against supported hardware and the existing production baseline before implementation.

| Validation area | Proposed acceptance condition |
|---|---|
| Save correctness | Zero silent failures, false saved confirmations, lost acknowledged edits, or unintended duplicate mutations across the failure matrix. |
| Concurrency | Delayed and out-of-order responses cannot overwrite newer drafts; conflicts require explicit resolution. |
| Bulk operations | Every requested item has an attributable outcome; retry does not repeat confirmed successes. |
| Keyboard/accessibility | Complete filter → select → edit → save → close workflow without a pointer; visible focus, correct announcements, and predictable focus restoration. |
| Responsive behavior | No unintended page-level horizontal scrolling or unreachable actions at supported desktop/tablet sizes, orientations, and zoom levels. |
| Input responsiveness | Target p95 filter-input presentation within 100ms on representative hardware; measure result completion separately. |
| Rendering | Bounded mounted-row count if windowing is adopted; no recurring interaction-blocking long tasks during ordinary filtering and scrolling. |
| Visual stability | Target CLS ≤0.1 for representative loading journeys, with no disruptive row movement from thumbnail arrival. |
| Production responsiveness | Target field p75 INP ≤200ms where sufficient representative telemetry exists. |
| Recovery | Every documented failure has a visible, accessible next action and preserves recoverable user work. |

### Validation procedure

1. **Establish baseline:** Define supported desktop/tablet profiles, representative inventory fixtures, and repeatable cold/warm runs. Record render durations, commit counts, DOM size, memory, input latency, filter completion, image transfer, and layout shifts.
2. **Exercise adverse data:** Include 10,000 rows, 1- and 200-character names, similar prefixes, missing/zero prices, 60% translation expansion, broken images, and 8MB uploads.
3. **Exercise adverse timing:** Simulate slow responses, offline transitions, expired sessions, conflicts, rate limits, partial success, repeated saves, dismissal during save, and product switching.
4. **Verify interaction:** Perform keyboard-only, screen-reader, touch, reduced-motion, zoom, and software-keyboard checks. Inspect semantics and focus behavior, not just screenshots.
5. **Compare incrementally:** Measure each optimization against the same baseline. Reject complexity without material improvement; investigate any significant regression in another workflow.
6. **Release progressively:** Separate save-state hardening, table rendering changes, and visual refinements into independently reversible releases where practical.

### Rollback conditions

- **Immediately halt rollout** for lost edits, false success, duplicate writes, permission violations, or incorrect bulk scope.
- Roll back affected interaction changes for keyboard traps, inaccessible critical actions, or tablet workflows that cannot be completed.
- Roll back performance changes if repeated comparable measurements show a material regression (proposed threshold: >10% in a critical latency metric), broken selection, or unstable focus.
- Keep rollback paths compatible with pending mutations and retained drafts. Never restore silent failure handling as a fallback; restrict editing if no safe mutation path is available.

**Release recommendation:** Ship correctness and recovery protections first, then validated accessibility and tablet fixes, followed by measured list optimizations and restrained visual polish. Preserve the existing inventory workflow throughout.
