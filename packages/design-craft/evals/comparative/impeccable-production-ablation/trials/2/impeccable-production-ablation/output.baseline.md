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
