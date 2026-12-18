# Design Authority — Persistent Streaming Agent Workspace

## Typography System
System UI sans for transcript prose and controls; `tabular-nums` monospace for elapsed durations, token counts, and tool exit codes.

## Color Palette
CSS custom properties in `oklch(...)` (`--canvas`, `--surface`, `--surface-subtle`, `--ink`, `--ink-muted`, `--border`, `--primary`, `--primary-ink`, `--focus`) with light and dark theme parity.

## Motion Language
Transform/opacity transitions (`<= 160ms ease-out`) plus progressive `document.startViewTransition` gated by `(prefers-reduced-motion: no-preference)`.

## Component Grammar
Truthful execution status badge (`idle | streaming | stopped | error`), fixed-height collapsible tool-call rows, upward-scroll auto-unlock transcript container with non-occluding `Jump to latest` pill, and interruptible Stop/Retry controls.
