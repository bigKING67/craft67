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


## Output B

# Inventory editor — production readiness audit

**Verdict: Block release on silent save failures and unsafe edit recovery; harden the existing workflow before optimizing performance or polishing presentation.**

**Scope:** Read-only assessment of the supplied React, CSS, and behavioral description. No files changed. All runtime behavior, visual quality, accessibility outcomes, and performance measurements remain unverified.

## 1. Correct sequencing

| Order | Pass | Objective |
|---|---|---|
| 1 | Baseline & audit | Establish current task behavior, failure coverage, accessibility gaps, and performance baselines. |
| 2 | Harden | Protect edits, handle failures, establish accessible interaction, and accommodate hostile data and tablet layouts. |
| 3 | Optimize | Measure bottlenecks, bound expensive work, and compare candidates against the baseline. |
| 4 | Polish | Refine density, alignment, feedback, motion, and component-state consistency using existing design tokens. |
| 5 | Validate | Recheck original findings against representative workloads, devices, and recovery scenarios. |

Polish is not a substitute for correctness. A visually refined drawer that silently loses edits is still a production blocker.

## 2. Prioritized findings and remediation

**Severity:** P0 = release blocker; P1 = fix in this production pass; P2 = schedule with explicit risk acceptance; P3 = polish backlog.

Each finding distinguishes supplied evidence from consequences requiring runtime verification.

### F01 · P0 — Save failures are indistinguishable from success

**Evidence:** `catch {}` discards errors, `saving` returns to `false` regardless of outcome, and Escape closes the drawer during a pending save.

**Risk:** Operators may believe an unsuccessful edit persisted. Actual draft loss, overlapping requests, and stale-response overwrites depend on surrounding state ownership.

**Fix:**
- Track `clean → dirty → saving → saved | failed | conflict` per product and edit revision.
- Mark saved only after acknowledgment of the relevant revision. Preserve newer edits when an older request completes.
- Serialize or coalesce writes per product; use version checks and idempotency where supported.
- Keep failed drafts available with persistent, actionable feedback. Never interpret `saving === false` as success.
- Route Escape, close, navigation, and product switching through the same dirty/pending guard. Offer safe dismissal or explicit discard; never silently abandon an unresolved write.
- Reconcile ambiguous outcomes before replaying mutations.

**Acceptance:** Rejected, delayed, duplicated, and reordered requests cannot produce false success, overwrite newer edits, or silently discard drafts.

### F02 · P1 — Missing loading, failure, permission, and batch recovery states

**Evidence:** Loading leaves a blank body; the listed exceptional states are not represented.

**Risk:** Operators cannot distinguish pending work from empty inventory or determine which actions succeeded.

| Condition | What renders and what the operator can do | Context retained / acceptance |
|---|---|---|
| Initial loading | Geometry-matched placeholders, accessible busy status | Headers remain visible; no premature empty message. |
| Filter refresh | Progress indicator; retain previous results where safe, clearly marked as updating | Query and selection survive; stale responses cannot replace newer results or drive incorrect bulk actions. |
| Empty inventory / no matches | Distinct messages; offer permitted creation or clear filters | Clearing filters restores expected results. |
| 401 | Session-expired notice and reauthentication | Recover the draft under the same authorized identity; no blind mutation replay. |
| 403 | Explain denied access; disable or remove unauthorized actions appropriately | Preserve permitted context; no restricted data exposure or endless retry. |
| 409 | Explain concurrent modification; compare current server values with draft | Reload, merge, or explicitly resolve without silent overwrite. |
| 429 | Rate-limit message and retry availability | Honor `Retry-After` when provided; retain pending work. |
| 500 | Scoped error and retry action | Preserve filters, selection, and drafts; retry safely. |
| Timeout | Show outcome as unknown, not definitively failed | Check server state before resubmitting a write. |
| Offline | Persistent offline/unsaved indicator and reconnect action | Retain drafts; reconcile on reconnect rather than claiming synchronization. |
| Partial batch failure | Success/failure counts and per-item reasons | Keep failed IDs selected; retry only eligible failures, never completed items. |

Use stable product IDs for selection. Explicitly distinguish **selected visible rows** from **all matching products**, including when filters or result windows change.

Permission-specific controls must reflect actual capabilities; server authorization remains authoritative.

### F03 · P1 — Drawer interaction and keyboard accessibility are incomplete

**Evidence:** The drawer does not contain focus or block background interaction; controls are icon-only; `.icon-button` removes outlines. Accessible names and keyboard behavior are unspecified.

**Risk:** Focus may escape, disappear, or reach obscured controls. Icon-only appearance alone does not prove missing accessible names.

**Fix:**
- Preserve the intended drawer interaction model. If modal, provide a named dialog, intentional initial focus, contained Tab/Shift+Tab navigation, inert background, and focus restoration.
- If intentionally nonmodal, provide explicit navigation between drawer and table; do not falsely declare modality.
- Use native buttons with accessible names such as “Save product” and “Close editor”; restore token-based `:focus-visible`.
- Provide semantic table headers, labeled row checkboxes, mixed-state select-all, and keyboard-operable row actions.
- Announce meaningful save and upload transitions through appropriate live regions without announcing every keystroke.
- Associate validation messages with fields; support keyboard recovery to invalid inputs.
- Target **44 × 44 CSS px effective hit areas** for tablet comfort, provisionally, without enlarging every glyph or unnecessarily reducing table density.

**Acceptance:** Complete filter → select → edit → upload → save → close using keyboard alone. Focus remains visible, unobscured, and predictably restored.

### F04 · P1 — Fixed geometry conflicts with tablet support and hostile content

**Evidence:** `1180px` page minimum, fixed grid tracks, `520px` drawer, `100vh`, and single-line ellipsis.

**Risk:** Page-level scrolling, inaccessible trailing actions, clipped translations, or drawer controls beneath the viewport are plausible; actual geometry remains unverified.

**Fix:**
- Remove the page-wide minimum width; allow the page and grid children to shrink with `min-inline-size: 0`.
- Replace rigid column assumptions with responsive tracks, including `minmax(0, 1fr)` where appropriate. Keep selection, product identity, and primary actions reachable.
- Isolate unavoidable horizontal scrolling to the table region, with aligned headers and accessible scroll affordances.
- Allow filters and bulk actions to wrap without overlapping or disappearing.
- Bound drawer width to available space, e.g. `min(520px, 100%)`; use dynamic viewport sizing with fallback, internal scrolling, and clearance for persistent actions and the virtual keyboard.
- Preserve dense rows where useful, but expose complete names through keyboard- and touch-accessible disclosure or the editor, not hover alone.
- Test 1, 20, 60, and 200-character names, unbroken strings, mixed scripts, and translations expanded by 60%.
- Distinguish missing prices from zero; use localized currency formatting and aligned numeric columns.

**Acceptance:** No unintended page-level horizontal scrolling, inaccessible actions, ambiguous prices, or unrecoverably truncated product identities across supported widths and zoom levels.

### F05 · P1 — Rendering and filtering work scale with the full dataset

**Evidence:** All 10,000 rows render together; filtering recalculates synchronously per keystroke. Page-level save state can also trigger reconstruction of the row element list.

**Risk:** Input latency, excessive commits, long tasks, and memory pressure are credible but not measured. This is **not yet a performance P0**.

**Fix after baseline:**
- Establish an explicit mounted-row bound. Evaluate windowing or existing pagination patterns against the current operations workflow.
- Preserve stable row identity, cross-window selection, scroll position, keyboard focus, and accessible row relationships.
- Separate immediate input feedback from expensive result computation. Compare deferred rendering, cached preparation, or debounced remote queries according to the measured bottleneck.
- Reject stale filter results. Consider worker or server-side processing only if simpler approaches fail the agreed budget.
- Isolate autosave updates from unrelated table rendering; introduce memoization only where profiling demonstrates avoidable work.

**Acceptance:** Bounded rendering and responsive filtering at 10,000 rows, with unchanged selection semantics and correct final results.

### F06 · P1 — Images and uploads lack a demonstrated resilience contract

**Evidence:** Images may be absent or 8MB; dimensions are not reserved. Upload recovery behavior is unspecified.

**Risk:** Layout movement, unnecessary transfer/decode work, and uncertain upload completion require verification. An 8MB original does not prove an 8MB table download.

**Fix:**
- Reserve thumbnail geometry using dimensions or aspect ratio; provide consistent missing/broken-image fallbacks.
- Evaluate appropriately sized thumbnails, deferred offscreen loading, and bounded concurrent requests against measured transfer and decode costs.
- Validate file type, size, and dimensions against the actual upload contract; do not invent an 8MB rejection limit.
- Show upload progress, cancel, failure, retry, and confirmed completion. Preserve the previous image until replacement succeeds.
- Release temporary preview URLs and suppress stale completions after replacement or drawer teardown.

**Acceptance:** Missing, broken, large, canceled, and failed uploads leave stable rows and recoverable edits without falsely indicating success.

### F07 · P2 — Overbroad transitions and unspecified reduced motion

**Evidence:** Rows and drawer use `transition: all 300ms ease-in`.

**Risk:** Unintended layout or paint transitions may occur; actual animation cost and perceived timing are unknown.

**Fix:** Enumerate intentional properties, use existing motion tokens, prefer transform/opacity for drawer movement, and remove unnecessary row motion. Respect `prefers-reduced-motion` while preserving immediate state feedback.

**Acceptance:** State changes remain legible with motion reduced; no unintended geometry animation or delayed access to controls.

### F08 · P3 — Final consistency and operational polish

**Evidence:** The supplied description does not establish visual alignment, token consistency, or complete control-state treatment.

**Review rather than assume defects:** Align numeric columns, stabilize status widths, match loading geometry to populated rows, and harmonize hover, selected, disabled, error, and success states across existing components and supported themes.

Use specific feedback such as **“Changes not saved — Retry”** rather than an ambiguous generic toast.

## 3. Static signal reconciliation

| Signal | Decisive static conclusion | Requires context or runtime evidence |
|---|---|---|
| Empty `catch` | This handler suppresses save failures. | Actual persistence, notifications elsewhere, and draft loss. |
| Global `saving` boolean | Cannot independently encode failure, conflict, or multiple request ownership. | Whether overlapping saves are reachable or prevented elsewhere. |
| 10,000 rendered rows | Rendering is not bounded to a smaller visible working set. | Experienced latency, memory exhaustion, and best optimization. |
| Fixed widths and `100vh` | Explicit layout constraints exist. | Effective overflow, cascade overrides, keyboard occlusion, and device behavior. |
| `outline: none` | Removes the outline in the shown rule. | Whether an equivalent visible focus treatment exists elsewhere. |
| 28px icon buttons | Below the provisional tablet comfort target. | Effective hit region and spacing; not automatically a WCAG 2.2 AA target-size failure. |
| Icon-only controls | No visible text label. | Accessible names, semantics, and actual discoverability. |
| Ellipsis | Visual truncation is intentional when space runs out. | Whether complete content remains accessible and distinguishable. |
| `transition: all` | Transition scope is unnecessarily broad. | Which properties change, frame cost, and perceived smoothness. |
| Missing image dimensions | No stated reservation for image geometry. | Actual layout-shift magnitude and compensating container styles. |

Static signals justify investigation or corrective contracts, not invented measurements. Existing design-system exceptions should be retained where they demonstrably satisfy the underlying requirement.

## 4. Measurement-first validation and release gates

**All checks below are proposed, not executed.**

### A. Establish reproducible baselines

- Use the existing production build configuration and identical fixtures before and after each candidate change.
- Exercise 0, 1, typical, and 10,000-row datasets; include expanded translations, missing prices, absent images, and 8MB uploads.
- Cover representative desktop and supported tablet hardware, portrait/landscape, narrow viewport, 200% zoom, keyboard, touch, and reduced motion.
- Record browser/device versions, viewport, cache state, network conditions, and repeated-run distributions.
- Measure initial load, rapid filtering, scrolling, bulk selection, drawer open/close, autosave, and upload replacement.
- Capture interaction latency, React commits, long tasks, mounted rows, peak memory, transferred bytes, image decode costs, and layout shifts.

### B. Proposed performance budgets

These are **provisional acceptance targets**, not observed results or established product requirements. Ratify them against the actual supported devices before implementation.

| Metric | Proposed gate |
|---|---|
| Filter keystroke → visible input feedback | p95 ≤ 100ms |
| Final keystroke → correct local results | p95 ≤ 250ms at 10,000 rows |
| Mounted product rows | ≤ 200, or an approved viewport-relative bound |
| Main-thread work during filtering | No individual task exceeding 100ms |
| INP / LCP / CLS | p75 ≤ 200ms / 2.5s / 0.1 where representative field data exists |
| Peak memory | ≤ 10% above baseline; no sustained growth across 20 edit/upload cycles |
| Unrelated interaction regression | No increase exceeding both 10% and 20ms |

Measure cold-cache and throttled loading separately from warm interaction runs. Inspect post-interaction shifts as well as aggregate CLS; do not substitute a single lab result for field data.

### C. Correctness and accessibility gates

- Run existing type, lint, build, and relevant unit/integration checks.
- Inject every F02 failure; assert both visible recovery and resulting server/client state.
- Exercise double-save, edit-during-save, out-of-order completion, pending Escape, product switching, reconnect, and partial batch retry.
- Compare displayed values, selected IDs, and mutation targets against fixture records.
- Inspect accessibility semantics, computed focus styles, contrast, target geometry, and screen-reader announcements.
- Check first and last actionable controls at scroll boundaries, including with the drawer and tablet keyboard open.
- Compare paired desktop/tablet captures for loading, populated, empty, failed, selected, and editing states across supported themes. Review them visually rather than treating capture as approval.

### D. Acceptance and rollback

**Release only when:** F01 is resolved, all P1 workflows meet their acceptance conditions, agreed performance budgets pass, and remaining P2/P3 risks have explicit ownership.

**Rollback or reject a candidate when:**
- It introduces false success, data loss, duplicate writes, incorrect bulk scope, or authorization regressions.
- It breaks keyboard navigation, focus restoration, tablet reachability, or existing workflow semantics.
- It exceeds agreed regression budgets, or an optimization adds complexity without measurable benefit.
- It materially changes established density or visual language without approval.

Keep correctness fixes independently deployable from rendering and motion changes. Revert unsuccessful optimizations without reverting save-recovery protections.

**Current sign-off: BLOCKED — static correctness defects identified; runtime, accessibility, visual, and performance acceptance remain unverified.**


## Output C

# Inventory editor — production readiness audit

**Verdict: Not production-ready as described.** Silent save failures, unsafe drawer dismissal, missing recovery states, and unbounded rendering create material risks to inventory integrity and operator productivity.

**Scope:** Read-only assessment of the supplied source and product description. No files changed or runtime measurements performed. Performance, visual behavior, and assistive-technology outcomes remain unverified.

## 1. Recommended sequencing

| Phase | Objective | Exit condition |
|---|---|---|
| 1. Audit | Establish workflow invariants, identify defects, and capture performance and usability baselines. | Reproducible scenarios and agreed acceptance criteria. |
| 2. Harden | Protect edits, handle failures, enforce permissions, and restore essential accessibility and responsive behavior. | Critical workflows survive failure, interruption, and keyboard-only operation. |
| 3. Optimize | Address measured rendering, filtering, image, and interaction bottlenecks. | Representative workloads meet agreed performance budgets without correctness regressions. |
| 4. Polish | Refine hierarchy, density, feedback, motion, truncation, and interaction consistency. | Existing design-system conventions hold across supported states and viewports. |
| 5. Validate | Repeat baseline scenarios, review regressions, and stage deployment. | Release gates pass and rollback is available. |

Accessibility and data-loss prevention are hardening requirements, not optional visual polish. Establish measurements before optimizing; do not defer obvious correctness fixes while waiting for profiling.

## 2. Prioritized findings

**Evidence:** Confirmed = directly supported by supplied facts. Risk = plausible runtime consequence requiring verification. Unknown = behavior not established by the supplied material.

| Priority | Finding and source evidence | Production consequence |
|---|---|---|
| **P0** | **Silent save failure — confirmed.** `catch {}` discards errors; `setSaving(false)` follows both outcomes. | Operators cannot reliably distinguish persistence from failure. Incorrect inventory and unnoticed lost edits are credible risks. |
| **P0** | **Unprotected edit lifecycle — confirmed.** Escape closes the drawer during a pending save; no conflict or recovery state is represented. | Draft loss, stale overwrites, and ambiguous completion are risks. Whether unmount actually destroys drafts needs verification. |
| **P0 conditional** | **Write authorization — unknown.** Permission-specific affordances are unspecified; 401/403 states are absent. | Verify server-side authorization before release. Actual unauthorized writes would be a blocker; missing UI affordances alone do not prove a security defect. |
| **P1** | **Save concurrency — confirmed implementation limitation.** One Boolean represents all saves. | If requests overlap, an earlier completion can clear the pending indicator prematurely; response ordering may corrupt displayed state. |
| **P1** | **Incomplete failure and batch workflows — confirmed.** No retry, offline, timeout, throttling, conflict, or partial-success handling. | Operators may repeat completed operations or abandon unresolved products. |
| **P1** | **Drawer interaction and keyboard access — confirmed/unknown.** No focus containment or background isolation; icon-only actions; `outline: none`. Accessible names and replacement focus styles are unspecified. | Keyboard disorientation, accidental background edits, and inaccessible controls are risks. |
| **P1** | **Unbounded rendering — confirmed.** All 10,000 rows mount; filtering runs synchronously per keystroke. | Input delay, expensive commits, memory pressure, and scroll instability are likely; magnitude is unmeasured. |
| **P1** | **Tablet layout constraints — confirmed.** Page minimum is 1180px; drawer is fixed at 520px and `100vh`. | Horizontal overflow, obscured controls, and unreachable drawer actions are risks on constrained viewports. |
| **P1** | **Hostile data and image handling — confirmed.** Long names, absent prices/images, expanded translations, 8MB images, and unreserved dimensions. | Ambiguous data, clipped actions, layout movement, and upload or decode delays. |
| **P2** | **Indistinguishable collection states — confirmed.** Loading produces a blank body; empty results are not represented. | Users cannot distinguish loading, no inventory, no matches, or failure. |
| **P2** | **Overbroad motion — confirmed.** Rows and drawer transition `all 300ms ease-in`; reduced-motion behavior is unspecified. | Unintended animation, sluggish feedback, and avoidable rendering work are risks. |
| **P3** | **Presentation consistency — requires visual review.** Dense rows, truncated names, small icon controls, and status feedback need inspection together. | Potential scanning friction and inconsistent perceived affordances. Preserve the existing visual language. |

P0 blocks release; P1 is required for supported production workflows; P2 should be resolved during hardening and polish; P3 is refinement after functional gates pass.

## 3. Concrete remediation

### A. Save integrity and recovery

Replace the undifferentiated saving Boolean with explicit, product-scoped lifecycle state:

`clean → dirty → saving → saved | failed | conflict | outcome unknown`

- Maintain a draft independently of the last server-confirmed product. Capture the submitted revision and request identity.
- Mark changes saved only after confirmation for the applicable revision. Edits made during a request must remain dirty.
- Serialize or coalesce autosaves per product; prevent stale responses from replacing newer edits. Use server-supported version checks for concurrent writers.
- Distinguish saving, saved, unsaved, failed, and uncertain outcomes using persistent, accessible status text.
- On dismissal, preserve pending work or present an explicit, safe decision. Escape must follow the same policy as Close. Do not silently discard edits or create a keyboard dead end.
- Keep drafts available through recoverable failures and reauthentication, subject to data retention requirements. Do not assume local storage is appropriate.
- Reconcile uncertain writes before retrying; use idempotency support where available. Aborting a client request does not establish that the server cancelled it.

### B. Failure-state coverage

| Condition | Required behavior |
|---|---|
| Initial loading | Show stable table structure, reserved row space, and a loading announcement. |
| Filter refresh | Retain previous results where appropriate, visibly mark them as updating, and prevent stale responses winning. |
| Empty inventory / no matches | Distinguish the two; offer relevant permitted actions or clear filters. |
| 401 | Preserve the draft, request reauthentication, then revalidate before resuming. |
| 403 | Explain the restriction, stop unauthorized actions, and refresh effective permissions. |
| 409 | Preserve the draft and expose current server values for review or reconciliation; never silently overwrite. |
| 429 | Respect `Retry-After` when supplied; avoid retry storms and communicate the wait. |
| 500 / timeout / offline | Preserve work, explain the failure, expose recovery, and distinguish known failure from uncertain completion. |
| Partial batch failure | Report succeeded, failed, and unresolved counts; retain failed selections and retry only eligible unresolved items. |

Define whether “select all” means the visible page or every matching product. Bind bulk actions to stable product IDs or a validated query snapshot, not row positions. Clearly communicate selection changes after filtering.

### C. Responsive layout and hostile data

- Replace the page-wide minimum width with a fluid shell. Contain necessary horizontal scrolling within the table region, keeping filters and drawer controls reachable.
- Preserve desktop column hierarchy. At tablet widths, prioritize identification, selection, price, and actions; retain access to secondary data without hiding essential information.
- Use flexible grid tracks such as `minmax(0, 1fr)` and appropriate `min-width: 0` on children. Test fixed columns against actual translated content.
- Constrain drawer width to available space, use dynamic viewport height with a fallback, and provide internal scrolling with reachable actions and safe-area accommodation.
- Keep truncation where density requires it, but provide the full product name through a keyboard- and touch-accessible detail path. Do not rely exclusively on hover or `title`.
- Test 1- and 200-character names, unbroken strings, mixed scripts, and labels expanded by 60%. Allow control groups to wrap rather than overlap.
- Represent missing prices explicitly, distinct from zero. Format valid values using the product’s currency and locale.
- Reserve image geometry with dimensions or aspect ratios. Provide stable missing/broken-image fallbacks and appropriate alternative text.
- Serve appropriately sized thumbnails; defer offscreen image loading. Validate upload size/type against actual service limits, show progress and actionable errors, and preserve the existing image until replacement succeeds.

### D. Accessibility and interaction

- Decide whether the drawer is modal. If modal, provide dialog semantics, an accessible title, initial focus, contained Tab navigation, inert background content, and focus restoration. If intentionally nonmodal, preserve explicit navigation between regions instead of trapping focus.
- Give Save and Close meaningful accessible names and discoverable labels/tooltips. Differentiate disabled, pending, and unavailable actions.
- Restore clearly visible `:focus-visible` indicators with adequate contrast; ensure focused controls are not obscured by sticky regions.
- Increase effective hit areas where practical, especially for tablet use. A 28px control is not automatically a target-size conformance failure.
- Prefer native table and checkbox semantics where compatible with the existing workflow. Associate headers, label row selections, expose mixed selection, and announce bulk counts.
- Use polite live status for autosave and loading; reserve urgent announcements for actionable failures. Associate field errors with their controls.
- Respect reduced-motion preferences and ensure no essential feedback depends on motion or color alone.

### E. Performance and polish

1. Profile initial mount, filtering, selection, drawer opening, autosave updates, and scrolling separately.
2. Bound mounted rows through existing pagination or windowing capabilities. Preserve selection, stable IDs, focus, scroll position, and accessible row context.
3. Separate transient filter input from expensive result calculation. Consider cached normalized search values, deferred updates, or debouncing according to measured cost; reject obsolete results.
4. Isolate drawer and save-status updates from table rendering. Check prop stability and commit costs before applying memoization broadly.
5. Reduce image transfer and decoding work through thumbnail sizing and reserved geometry. Avoid decoding full-resolution uploads for every row.
6. Replace `transition: all` with explicit properties and existing motion tokens. Prefer transform/opacity for drawer motion where suitable; avoid animating routine row geometry.
7. Align loading, error, saved, hover, selected, disabled, and focus treatments with existing design-system components. Avoid changing row density or workflow merely for novelty.

## 4. Static signals versus contextual judgment

| Static signal | What is decisive | What still requires context |
|---|---|---|
| Empty `catch` | Save errors are discarded in the supplied implementation. | Actual server persistence and any external recovery mechanism. |
| 10,000 mapped rows | Rendering is unbounded in this component. | Actual frame time, memory, React commit cost, and best mitigation. |
| `outline: none` | The default outline is suppressed. | Whether another visible focus treatment exists and meets requirements. |
| 28px icon buttons | Declared dimensions are small for touch comfort. | Effective hit area, spacing, zoom behavior, and applicable target-size criteria. |
| Fixed widths / `100vh` | Layout contains rigid constraints. | Actual clipping, scroll ownership, browser chrome, and virtual-keyboard effects. |
| Ellipsis | Overflowing names are visually truncated. | Whether users can reliably identify products and retrieve full names. |
| `transition: all` | Unintended properties are eligible to animate. | Which properties actually change and whether animation causes measurable jank. |
| Icon-only actions | Visible text labels are absent. | Accessible names, tooltip behavior, and assistive-technology output. |
| Missing image dimensions | No reserved geometry is described. | Measured layout shift and whether surrounding containers compensate. |
| Missing permission UI | Authorization-aware presentation is unspecified. | Backend enforcement and actual role capabilities. |

Static findings establish implementation risks, not measured severity or formal accessibility conformance. Conversely, a favorable performance score would not excuse silent save failures.

## 5. Measurement-first validation and release plan

### Baseline before changes

Use a representative production-mode environment with 10,000 realistic products. Record device/browser configuration, dataset, network conditions, cache state, and repeated-run variability.

| Scenario | Measure or verify | Proposed acceptance condition |
|---|---|---|
| Initial route and filter load | Time to usable controls/results, rendered nodes, memory, layout shift | No blank ambiguous state; bounded rendering; no material baseline regression. |
| Rapid typing and clearing filters | Input latency, long tasks, result correctness | Latest query wins; target p75 interaction latency ≤200ms on agreed reference hardware. |
| Continuous scrolling | Frame timing, dropped frames, image decode, mounted rows | Stable interaction without blank gaps or sustained frame-budget overruns. |
| Edit during autosave | Request ordering, draft revision, confirmed data | No lost edits, stale overwrite, premature saved status, or duplicate mutation. |
| Fault injection | Every listed failure, delayed/reordered responses, disconnect after submission | Recoverable state, truthful status, and safe retry for every case. |
| Bulk operations | Cross-filter selection, partial failures, retry | Exact affected IDs and counts; successful operations not replayed. |
| Desktop and tablet | Supported widths, portrait/landscape, zoom, virtual keyboard, expanded translations | No unreachable essential actions, page-wide accidental overflow, or obscured focus. |
| Keyboard and screen reader | Focus sequence, dismissal, names, announcements, selection | Complete core workflows without pointer dependence or focus loss. |
| Image extremes | Missing, corrupt, slow, and 8MB uploads | Stable geometry, responsive controls, clear validation and recovery. |

Treat numerical performance targets as proposed budgets, not observed results. Establish baseline-relative thresholds for load time, memory, and frame performance before implementation. Measure field interaction metrics separately from laboratory timings.

### Release and rollback

- **Release gates:** No open P0 issues; supported P1 workflows pass; no known data-integrity regressions; agreed accessibility and performance criteria met.
- **Stage changes independently:** Separate save/recovery hardening from rendering optimizations and cosmetic refinements so regressions can be isolated.
- **Monitor:** Save failures, unresolved writes, conflict frequency, duplicate mutations, partial batch outcomes, interaction latency, and client errors without recording sensitive draft contents.
- **Rollback triggers:** Any confirmed lost or duplicated write, authorization regression, inaccessible core workflow, or sustained breach of agreed performance/error budgets.
- **Rollback mechanism:** Retain the previous compatible rendering path or deployable release. Preserve drafts and server-version compatibility; do not roll back to silent failure handling as a recovery strategy.

**Highest-value first change:** Make save outcomes truthful and drafts recoverable. Then bound table work and restore reliable tablet and keyboard operation. Visual refinement should reinforce those improvements, not conceal unresolved failures.
