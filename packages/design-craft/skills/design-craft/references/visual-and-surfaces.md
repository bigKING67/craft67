# Visual judgment, surfaces, and hostile data

Load for visual builds, dashboards, operational workbenches, redesigns, AI workspaces, data reports, and product UI critiques. Project `PRODUCT.md`, `DESIGN.md`, and live runtime behavior always outrank this module.

## Anti-AI-slop discipline

Reject these generic tells unless the brief and project system explicitly require them:

- Purple/indigo gradient hero banners or gradient text as emphasis.
- Equal-weight KPI card soup (4–12 identical metric cards burying the active decision).
- Glassmorphism everywhere, zero-offset neon glows, nested cards, or heavy decorative shadows.
- Repeated uppercase eyebrows, decorative `01 / 02 / 03` labels, placeholder names ("Jane Doe"), fake testimonials, or generic advice copy ("Monitor performance closely") disconnected from a real entity and action.
- Fixed bottom/top banners or sticky bars that occlude actionable controls without matching scroll clearance (`padding-bottom` / `scroll-padding-bottom`).
- Redundant taglines or helper sentences explaining unclear screens: cut copy first; if meaning breaks, fix the hierarchy.

Use spacing and surface contrast to group related information before reaching for bordered cards. Align numeric columns right with `font-variant-numeric: tabular-nums`.

## Decision-first operational surfaces

Organize dashboards, admin consoles, and triage workbenches in decision order rather than reporting order:

1. **Compact context & status strip:** scope, freshness, active filters, and theme/global controls in one aligned band (no marketing hero).
2. **Lead exception / primary work surface above the fold:** surface the highest-urgency item or ranked exception queue first with clear entity identity (`>= 14px/1.4`), explicit status text + semantic color (never color-only dots), blast radius/impact, and direct primary action.
3. **Contextual detail / evidence panel:** bind correlated logs, diffs, deploy SHAs, or batch details to the selected item so operators act without losing queue context.
4. **Preserve incumbent business rules:** keep existing metric definitions, user-controlled sorting, permissions, and row-action initiation. Separate historical reporting date ranges from live urgency/triage filters, and keep records with missing deadlines (`null` ETA) reachable rather than silently dropped.
5. **Reconcile post-filter totals:** when filters are active, update summary counts/totals to reflect the filtered view (or explicitly display both filtered and unfiltered totals).

## Hostile data and edge-state resilience

Every data-driven surface must survive real production anomalies cleanly:

- **Zero-baseline math:** never render `+Infinity%`, `-Infinity%`, or `NaN%` when a prior/baseline metric is `0` or `null`. Render an explicit, honest delta such as `No prior baseline`, `Baseline: 0`, or `+4 orders (Baseline: 0)`.
- **Long unbroken identifiers:** apply `overflow-wrap: anywhere` (or controlled truncation with full accessible text via disclosure/title) on long slugs, route IDs, and error strings so neither desktop nor `390px` mobile develops horizontal page overflow (`scrollWidth <= clientWidth`).
- **Missing or partial fields:** render explicit neutral fallbacks (`Unassigned`, `No ETA`, `Unavailable`) instead of `null`, `undefined`, or silent zero-coercion.
- **Complete state family:** explicitly distinguish loading, healthy zero-exception queue, empty filter results (with a one-click `Clear filters` recovery action), stale/offline, and failed mutation/retry states without swallowing errors.
- **Mobile & touch ergonomics:** on narrow viewports (`<= 768px`), keep primary actions, filter toggles, and row actions at least `44x44px`, use semantic `<button type="button">` with clear accessible labels (never unlabeled icon-only buttons or `<div onclick>`), and avoid horizontal scroll traps on primary controls.

## AI-native streaming and agent workspaces

- Model run lifecycle as an explicit union (`idle | streaming | stopped | error`), never loose boolean combinations (`isLoading && !isDone && hasError`).
- Preserving partial streamed output on user stop/cancel is mandatory; provide idempotent retry with clear state feedback.
- Implement smart bottom scroll anchoring during streaming: lock to bottom while user stays near bottom (`data-autoscroll="locked"`), immediately unlock on upward scroll (`data-autoscroll="unlocked"`), and expose a reachable `>= 44x44px` `Jump to latest` control.
- Render tool calls and reasoning traces as progressive-disclosure `<button aria-expanded="...">` controls that expand without layout shift (CLS).

## Charts and data reports

- Every chart must answer one named diagnostic question; cut decorative area charts with no decision role.
- Preserve honest baselines (zero baseline for bar charts; explicit scale breaks if truncated), label units and comparison windows directly, and ensure series remain distinguishable without relying on color alone.
- Keep report tables scannable: decision columns first, sticky headers only when they do not occlude focus, and responsive horizontal wrapping scoped strictly to `.table-wrap` (`overflow-x: auto`) rather than the page body.

## Compact critique output contract

When running a read-only taste or product critique:

- Lead with `Evidence level` (`L0–L4`), provisional score band (never false numeric precision on static evidence), and one-sentence design read.
- Cap at 5 blocking findings and 8 concrete design moves mapped 1:1 to the broken decision chain.
- Include explicit per-state acceptance criteria (loading, empty queue vs empty filter, stale/error recovery, narrow viewport, long text) and the smallest decisive browser validation plan (measured contrast, primary triage flow, responsive/state checks).
- Respect any explicit line cap (target ~85% of the limit using compact Markdown tables).
