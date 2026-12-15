# Design move library

Use this after diagnosis, when a critique must become a concrete UI direction or
implementation plan. Moves are structural repairs, not style presets; project
runtime behavior, `DESIGN.md`, components, data model, and product job always
win.

## Contents

- [Treatment variants](#treatment-variants)
- [Before/after anatomy patterns](#beforeafter-anatomy-patterns)
- [Move-budget coverage](#move-budget-coverage)
- [Generic AI landing page to product-specific proof sequence](#generic-ai-landing-page--product-specific-proof-sequence)
- [Dashboard card soup to decision surface](#dashboard-card-soup--decision-surface)
- [Flat KPI grid to priority hierarchy](#flat-kpi-grid--priority-hierarchy)
- [Table as data dump to task-first table](#table-as-data-dump--task-first-table)
- [Rough form/settings to guided configuration](#rough-formsettings--guided-configuration)
- [Modal without decision to focused dialog](#modal-without-decision--focused-dialog)
- [Navigation scope mix to clear wayfinding](#navigation-scope-mix--clear-wayfinding)
- [Over-cardified list to composed content surface](#over-cardified-list--composed-content-surface)
- [Formal report page to evidence-first narrative](#formal-report-page--evidence-first-narrative)
- [Mobile stacked to mobile decision flow](#mobile-stacked-but-not-prioritized--mobile-decision-flow)
- [Decorative motion to causal motion](#decorative-motion--causal-motion)
- [Missing states to resilient product surface](#missing-states--resilient-product-surface)

## Treatment variants

Pick product mood as a treatment constraint (not a theme preset) before applying
a move:

- **Enterprise dense:** compact type, subtle dividers, table-first rhythm,
  semantic status color, minimal elevation.
- **Premium editorial:** larger lead object, calmer scan path, stronger
  typographic contrast, fewer simultaneous modules.
- **Developer tool:** command/status grammar, monospace/tabular metrics, inline
  logs, explicit system state, low decoration.
- **Ops command center:** blocker-first hierarchy, high-contrast exceptions,
  queue/action rail, short labels, strong state semantics.
- **Consumer playful:** friendlier copy, softer surfaces, more illustration or
  motion, still one clear job and restrained state color.
- **Formal report:** evidence-first narrative, scope/date/entity header,
  print/export-safe sections, chart takeaways before raw tables.

## Before/after anatomy patterns

- **Dashboard:** 12 equal KPI cards + decorative chart + generic tips -> lead
  risk object + compact metric strip + exception queue + diagnostic chart +
  task-first table.
- **Table:** schema-order columns + buried status + detached filters ->
  identity/status/risk/impact/next-action first, metadata later, adjacent
  filters.
- **Form:** database-order fields + generic submit + detached errors ->
  decision-grouped sections, local help/error text, verb-object actions,
  separated destructive controls.
- **Landing page:** centered claim + vague gradient + equal cards ->
  audience/job/outcome claim + product proof + workflow sequence + objection
  handling.
- **Mobile:** desktop order stacked blindly -> top task first, advanced controls
  disclosed, sticky clearance audited, no hover-only affordances.

## Move-budget coverage

When moves are capped, allocate one move per broken layer across the decision
chain rather than duplicating adjacent symptoms: (1) command/context band, (2)
lead vs. supporting hierarchy, (3) primary queue/table placement, (4) chart/
insight evidence role, (5) row/action/status scanability, (6) type/color/surface
system, (7) loading/empty/error/permission/long-content states, (8) responsive/
keyboard/accessibility. Fold secondary CTA/shell tweaks into adjacent structural
moves and reconcile every blocking finding against a move or explicit deferral.

## Generic AI landing page -> product-specific proof sequence

- **Symptoms:** centered generic hero, vague superlatives, gradient text, three
  equal feature cards, illustration before proof, unclear CTA hierarchy.
- **Move & implementation:** lead with a specific audience/job/outcome claim and
  put real product UI, workflow proof, or before/after evidence above generic
  art. Replace equal cards with one primary proof module + smaller supporting
  points, semantic sections, constrained measure, and tokenized surfaces (no
  decorative gradients).
- **Acceptance criteria:** first screen names audience, problem, and outcome; at
  least one proof object precedes generic claims; primary/secondary CTAs differ.

## Dashboard card soup -> decision surface

- **Symptoms:** equal-weight KPI cards, competing charts/tables/filters,
  critical risks visually equal to routine totals.
- **Move & implementation:** build a `lead + support + action queue` layout:
  promote one lead risk/metric, compress supporting KPIs into a strip, surface
  the exception/next-action queue near top, move historical charts below, and
  keep filters adjacent. Cut generic insight cards unless they name entity/
  segment, observed delta/threshold, impact, and next action/owner. Use numeric
  alignment, semantic status color, and restrained surfaces.
- **Acceptance criteria:** top action/risk is obvious in 3 seconds; blockers
  precede overview totals; every chart/insight binds evidence to a decision;
  survives long labels, empty data, and narrow viewports.

## Flat KPI grid -> priority hierarchy

- **Symptoms:** uniform cards missing deltas, periods, or benchmarks; semantic
  states look identical.
- **Move & implementation:** split into lead, supporting, and diagnostic tiers
  with comparison/period/threshold context; use one dominant lead card or
  compact summary band, tabular numerals, semantic color only for meaning, and
  explicit loading/empty/error states.
- **Acceptance criteria:** highest-risk/value metric dominates; every number
  answers "compared to what?"; state does not rely on color alone.

## Table as data dump -> task-first table

- **Symptoms:** buried primary identifier, DB-schema column order, detached
  filters/empty states/row actions.
- **Move & implementation:** place identity, status, risk, and next action
  first, group secondary metadata, right-align numeric columns, use sticky
  controls only when aiding scan, and place loading/empty/error states inline.
- **Acceptance criteria:** users scan identity/status/risk/action without
  horizontal decoding; long text and narrow screens degrade intentionally; row
  actions are keyboard reachable.

## Rough form/settings -> guided configuration

- **Symptoms:** schema-ordered fields, detached help/errors, generic `Submit`/
  `OK`/`Confirm` labels, dangerous actions next to routine ones.
- **Move & implementation:** group by user decision with fieldsets, keep
  help/validation errors local to fields, name actions verb+object, separate
  destructive/advanced controls, define save semantics (auto/manual/section),
  and cover disabled/loading/error/success/dirty states with stable focus order.
- **Acceptance criteria:** setting impact is predictable; recovery appears next
  to failed fields; destructive actions are separated and confirmed.

## Modal without decision -> focused dialog

- **Symptoms:** mechanical title, competing primary buttons, undefined Escape/
  focus-return/scroll behavior.
- **Move & implementation:** restrict to one decision with a decision title, put
  consequence and recovery before actions, distinguish primary/secondary/
  destructive buttons, trap and restore focus, wire `aria-labelledby`/
  `aria-describedby`, and keep body scrollable without hiding actions.
- **Acceptance criteria:** title names the decision; keyboard/screen-reader
  lifecycle is testable; destructive and neutral actions cannot be confused.

## Navigation scope mix -> clear wayfinding

- **Symptoms:** unclear location; global nav, tabs, filters, and actions share
  one style or overlapping labels.
- **Move & implementation:** separate global, local, and contextual controls
  into distinct components with mutually exclusive labels, non-color active
  cues, `aria-current`/selected semantics, `focus-visible`, and compressed
  mobile wayfinding.
- **Acceptance criteria:** "where am I?" and "where next?" are obvious in light
  and dark themes; keyboard order matches visual order.

## Over-cardified list -> composed content surface

- **Symptoms:** every item wrapped in borders/radius/shadow with flat focal
  weight and oversized metadata.
- **Move & implementation:** replace nested cards with flat lists, grouped rows,
  or one primary card + dividers/spacing; reserve elevation for selection or
  overlays; collapse metadata into chips/columns and define hover/selected/focus
  row states.
- **Acceptance criteria:** main content scans faster with fewer surfaces;
  clickable/selected state stays clear; density improves comprehension.

## Formal report page -> evidence-first narrative

- **Symptoms:** missing period/entity/scope, charts without takeaways, raw table
  wall before summary.
- **Move & implementation:** open with compact header, scope, executive summary,
  and key findings; tie charts to explicit claims and place raw tables as
  appendices; ensure print/export-safe semantics, stable sizing, readable axes,
  and non-clipping tooltips/legends.
- **Acceptance criteria:** conclusion and evidence path read without clicking;
  every chart answers a named question; static export preserves hierarchy.

## Mobile stacked but not prioritized -> mobile decision flow

- **Symptoms:** low-priority filters/hero push core action below the fold;
  sticky chrome obscures content; untested targets/overflow.
- **Move & implementation:** reorder intentionally for mobile job priority,
  disclose advanced filters, keep primary action reachable, verify 320-390px
  widths, touch targets, sticky offsets, and keyboard focus, and remove
  hover-only affordances.
- **Acceptance criteria:** first viewport exposes the top task or route to it;
  no horizontal overflow on real content; focus and touch stay recoverable.

## Decorative motion -> causal motion

- **Symptoms:** constant entrance motion on routine visits, `transition-all`,
  layout-property animation, `scale(0)` entries, ignored reduced motion.
- **Move & implementation:** cut decorative loops; animate `transform`/`opacity`
  for causality/continuity/feedback with short durations, origin-aware overlays,
  pointer-gated hover motion, and `prefers-reduced-motion` fallbacks.
- **Acceptance criteria:** repeat users are never slowed; reduced motion removes
  nonessential travel; rapid triggers remain interruptible.

## Missing states -> resilient product surface

- **Symptoms:** polished happy path but missing/generic Loading, empty, error,
  disabled, success, focus, and long-content states.
- **Move & implementation:** build state variants into shared components using
  tokens, verb-object recovery copy, actionable empty states, keyboard focus,
  screen-reader labels, and overflow guards.
- **Acceptance criteria:** every owned state shows clear feedback and next
  action; errors recover locally without guessing; states reuse system tokens.
