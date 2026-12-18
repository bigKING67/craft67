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
