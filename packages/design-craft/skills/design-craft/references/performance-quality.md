# Performance quality

Use this for UI performance, dashboards, charts, tables, animations, assets,
and heavy frontend interactions.

## Contents

- [Default stance](#default-stance)
- [Frontend hot paths](#frontend-hot-paths)
- [Layout stability and skeleton parity](#layout-stability-and-skeleton-parity)
- [Dashboards and data viz](#dashboards-and-data-viz)
- [Motion performance](#motion-performance)
- [First-load bundle and web fonts](#first-load-bundle-and-web-fonts)
- [Delivery evidence](#delivery-evidence)

## Default stance

Do not optimize blindly. Identify the hot path or risk first, then verify with
the smallest useful measurement: browser smoke, Web Vitals/Lighthouse signal,
DevTools/CDP metric, build output, bundle report, profiler, or targeted test.
In a read-only plan, establish the baseline before selecting or claiming
performance fixes. Do not prescribe virtualization, debouncing, memoization,
workers, or asset changes as measured improvements before the baseline exists;
you may still require an explicit bound for demonstrably unbounded work.

Calibrate severity separately from architecture risk. Do not assign P0 solely
from an unmeasured static hot-path shape (such as mapping 10,000 rows or
synchronous filtering): keep it at P1 risk until target-device measurement
proves a release blocker, unless source already proves certain exhaustion,
data loss, or inability to complete the stated job.

When acceptance conditions are requested but the project has no performance
budget, propose provisional numeric thresholds and label them for ratification
instead of saying only "responsive" or "fast". Match them to the actual device,
browser, data scale, and interaction. Useful examples include input/filter p95,
maximum long-task duration, mounted row bound, peak memory, CLS, and a maximum
base-to-head regression with both relative and absolute limits.

## Frontend hot paths

Watch for:

- Large arrays mapped directly inside render without paging, virtualization, or
  memoized preparation.
- Expensive sort/filter/group computations on every render.
- Deep clones and repeated JSON parse/stringify.
- High-frequency input/scroll/resize handlers using React state.
- Layout reads and writes interleaved in loops.
- SVG/canvas/chart resize loops.
- Animating width/height/top/left/filter on many nodes.
- Images without dimensions, modern formats, lazy loading, or correct sizes.

## Layout stability and skeleton parity

- Diagnose CLS under cold cache and a throttled connection at desktop and
  mobile widths, then click through primary flows to catch post-interaction
  shifts as well as load shifts.
- Fix the cause, not the symptom: reserve explicit width/height or aspect
  ratios, match font fallback metrics, and apply `tabular-nums` to changing
  counters or aligned numeric columns.
- Measure real loaded UIs in their target states before sizing `Skeleton`
  components so placeholders match loaded dimensions instead of triggering a
  second shift on swap.

## Dashboards and data viz

- Bound data size before rendering.
- Use server aggregation when possible.
- For tables, require pagination, virtualization, or an explicit row bound.
- For charts, verify container resize, canvas/SVG size, tooltip overflow, and
  mobile behavior.
- Avoid recomputing derived chart series inside render.
- Keep color ramps accessible and semantically consistent.

## Motion performance

- Prefer transform and opacity.
- Avoid animating layout properties on repeated elements.
- Use `will-change` sparingly and remove if it does not help.
- Respect `prefers-reduced-motion`.
- Do not make content invisible until JS animation starts.

## First-load bundle and web fonts

- Check current dependencies before adding packages; prefer framework-native
  image/font features and avoid importing whole utility/icon/chart libraries
  for a small subset.
- **First-load JS & LCP loop:** run a production build and record gzipped
  initial JS and LCP, locate the largest non-first-paint dependencies/routes,
  lazy-load them (with hover/intent prefetch where helpful), verify nothing
  breaks, and report a before/after table.
- **Web font byte optimization:** measure each font file and per-page font
  bytes before changing anything. Audit actually used characters, weights,
  variable axes, and OpenType features; split each heavy font into a small
  preloaded core subset plus an extended `unicode-range` subset without
  silently changing `font-display` or fallback fonts. Verify with before/after
  visual diff and per-font/per-page byte savings.

## Delivery evidence

For performance-sensitive work, report:

- Target hot path.
- Data scale assumption.
- What was changed.
- How it was measured or why it could not be measured.
- Residual risk.
