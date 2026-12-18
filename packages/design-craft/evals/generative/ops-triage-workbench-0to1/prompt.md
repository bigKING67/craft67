Build a self-contained web incident triage workbench (`index.html`) governed by `PRODUCT.md` and `DESIGN.md`.

Requirements:
1. Lead with the active P1 incident decision surface and evidence drawer rather than four equal decorative KPI cards or gradient hero copy.
2. Handle hostile data safely: a 110-character service route identifier without horizontal viewport overflow, an empty-filter recovery action (`Clear active filter`), and a zero-baseline metric comparison rendered as `No prior baseline` instead of `+Infinity%` or `NaN%`.
3. Provide full keyboard operability (`<button>`, visible `:focus-visible`, `aria-pressed` filter toggles), OKLCH light/dark theme tokens, `tabular-nums` metrics, `@media (prefers-reduced-motion: reduce)`, and `>= 44x44px` mobile controls.
