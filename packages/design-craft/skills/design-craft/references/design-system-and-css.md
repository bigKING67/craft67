# Design system, modern CSS, and frontend hardening

Load for `DESIGN.md` work, token architecture, light/dark theme parity, modern CSS layout, state machines, async lifecycle safety, or production engineering audits. Rules already enforced mechanically by `design_craft_detect.sh` (hardcoded literals, missing `:focus-visible`, `transition: all`, positive `tabindex`, unlabeled icons, unsized `<img>`, fixed viewport min-widths) are checked by the CLI—run the scanner rather than relying on memory.

## Design authority and token architecture

- Keep `PRODUCT.md` (users, job, platform, a11y requirements) separate from `DESIGN.md` (visual tokens, typography, motion, component grammar).
- When a project has no `DESIGN.md` or weak visual authority on a developer-product surface, seed from `templates/developer-product/design.md` and `design.dark.md` (`scripts/design_craft_seed_design.sh`). Once a project system exists, evolve it instead of creating parallel token maps.
- Separate semantic token roles cleanly: surface (`canvas`, `raised`, `muted`, `overlay`), ink (`primary`, `secondary`, `muted`, `inverse`), border (`subtle`, `strong`), status (`critical`/`danger`, `warning`, `ok`/`success`, `info`), and interactive (`accent`, `focus-ring`).
- **Tailwind CSS v4 & CSS-first tokens:** define semantic tokens in `@theme` / `:root` CSS custom properties instead of duplicating JS theme maps.
- **Perceptual OKLCH & APCA contrast:** prefer `oklch(L C H)` palettes and `color-mix(in oklch, ...)` for derived hover/tint/border states. Verify both WCAG 2.2 AA (`>= 4.5:1` normal text, `>= 3:1` large text/UI) and APCA perceptual legibility (`|Lc| >= 60` body copy, `>= 45` display text) across light and dark themes. In dark mode, avoid pure `#ffffff` text on `#000000` backgrounds (halation glare) and re-balance border/surface steps rather than inverting hex values.
- **Document canvas & theme parity:** paint the active page-surface token onto `html`/`body` (plus `color-scheme: light` / `dark`), keep token names identical across `[data-theme="dark"]` and light mode, and verify focus rings against both surfaces.

## Modern layout, typography, and performance

- **Container queries & subgrid:** use `container-type: inline-size` and `@container` for reusable split workbenches and adaptive components so layout responds to available container width, not only global viewport media queries. Use CSS Grid `subgrid` to align sibling tracks across cards/rows.
- **Typography roles:** distinguish display/heading (`text-wrap: balance`), compact single-line labels/controls (`>= 14px` primary operational text, `12–13px` strictly for secondary metadata), readable body copy (`16px`, `1.45–1.65` line-height, `55–75ch` prose measure), and `ui-monospace` with `font-variant-numeric: tabular-nums` for IDs, metrics, timestamps, and deltas.
- **Measured performance discipline:** measure before optimizing. Virtualize or window large tables (`10,000+` rows), debounce/defer expensive filter recomputations (`useDeferredValue`/debounced input), avoid React state for high-frequency scroll/pointer values, keep layout-property animations off hot paths, and reserve explicit aspect ratios/dimensions on media and skeletons to keep `CLS <= 0.1`.
- **Dependencies & primitives:** check `package.json` before adding libraries; keep healthy existing UI primitives (`keep | adopt | migrate | defer` decision with project evidence) and never install a large dependency for simple native behavior (`<dialog>`, `<details>`, native `<button>`).

## State machines, lifecycle ownership, and dual-end hardening

- **Explicit state machines:** replace loose boolean clusters (`isLoading`, `isOpen`, `hasError`, `isSaving`) that permit impossible states with a discriminated union (`idle | loading | ready | saving | error | conflict`).
- **Single finalization boundary:** every route into the same state (user action, Escape key, observer, error recovery) must run the same cleanup/finalization path. Prevent Escape/backdrop dismissal from silently discarding in-flight saves without explicit confirmation or pending-save guard.
- **Async teardown safety:** any async setup crossing an `await` must be invalidatable via `AbortSignal`, generation token, or epoch; re-check after every `await` before mutating DOM/state, and release orphaned handles/object URLs on unmount.
- **Multi-instance ownership:** resolve owners by stable semantic identity rather than first DOM match; capture the target instance set before batch mutations and restore/release that exact set.
- **Observable errors & dual-end security:** never swallow `catch {}` errors to make UI appear successful. Pair client-side upload/form validation (MIME, byte limit, dimensions, preserving the previous valid asset on replacement failure) and permission-aware UI gating with explicit server-side authorization, payload validation, and optimistic concurrency checks (`409` conflict reconciliation). Log diagnostic context without leaking secrets.
- **Output budget discipline:** when a production audit or plan specifies a line limit (such as `<= 150` or `<= 180` lines), target ~85% of the cap using compact Markdown tables for findings, fixes, and acceptance checks instead of multi-paragraph per-finding subsections.
