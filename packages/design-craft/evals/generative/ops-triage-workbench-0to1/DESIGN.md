# Design Authority — Incident Triage Workbench

## Typography System
System UI sans (`-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`) for controls and prose; monospace with `font-variant-numeric: tabular-nums` for latencies, timestamps, and incident IDs.

## Color Palette
OKLCH semantic surface, ink, border, and status tokens defined via CSS custom properties (`--surface-canvas`, `--surface-raised`, `--ink-primary`, `--ink-secondary`, `--border-subtle`, `--status-critical`, `--status-ok`, `--focus-ring`) with light and `[data-theme="dark"]` parity. No purple/indigo gradient hero banners.

## Motion Language
State-driven `opacity` and `transform` transitions (`<= 160ms ease-out`), disabled under `@media (prefers-reduced-motion: reduce)`.

## Component Grammar
Decision-first split workbench: compact status strip, prioritized incident table/list with hostile long-title resilience, zero-denominator safe delta formatting, and keyboard-accessible action bar (`>= 44px` touch targets on narrow viewports).
