# Design Authority — Fulfillment Operations Console

## Typography System
System UI sans for labels and actions; `tabular-nums` monospace for order counts, SLA timers, and delta windows.

## Color Palette
Semantic CSS custom properties (`--bg-page`, `--bg-panel`, `--text-main`, `--text-muted`, `--border-line`, `--accent-action`, `--focus-outline`) in `oklch(...)` across light and dark modes.

## Motion Language
Subtle `140ms ease-out` opacity/transform transitions with `@media (prefers-reduced-motion: reduce)` override.

## Component Grammar
Preserve existing regional fulfillment vocabulary while replacing six decorative summary cards and occluding fixed banners with a decision-led exception queue and scroll-safe bottom clearance.
