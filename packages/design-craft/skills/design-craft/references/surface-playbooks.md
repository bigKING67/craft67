# Surface playbooks

Use this to match visual and interaction grammar to the actual surface job.

## Contents

- [Choose the surface mode](#choose-the-surface-mode)
- [Landing or brand page](#landing-or-brand-page)
- [Dashboard or admin app](#dashboard-or-admin-app)
- [Persistent agent workspace](#persistent-agent-workspace)
- [Data visualization](#data-visualization)
- [Static or special report](#static-or-special-report)
- [Mobile flow](#mobile-flow)
- [Mobile Web platform behavior](#mobile-web-platform-behavior)
- [Native phone or tablet app](#native-phone-or-tablet-app)
- [Forms and settings](#forms-and-settings)
- [Existing redesign](#existing-redesign)

## Choose the surface mode

Choose from the surface itself, not the company category:

- `Persuade`: visitor must understand, decide, and act (landing, pricing,
  campaign, marketing).
- `Operate`: user must complete or monitor a task (apps, dashboards, editors,
  admin, settings, tools).
- `Read`: reader must absorb structured information (docs, guides, changelogs,
  evidence-heavy reports).
- `Experience`: the work itself is the destination (portfolios, galleries,
  showcases; chrome recedes).

`Operate` and `Read` surfaces are code-led: do not propose a comp as the default
first step, because working screens and documents are judged better built than
pictured (an explicit comp request still governs).

## Landing or brand page

Primary job: persuade, explain, convert, or establish taste. Require a strong
design read, expressive hierarchy, proof/contrast/rhythm, and desktop + mobile
browser checks; reject generic hero + three cards + testimonial grids.

## Dashboard or admin app

Primary job: monitor, compare, operate, decide.

- Information architecture and purposeful density beat visual drama; tables need
  scan/sort/filter plus loading/empty/error states; charts need accurate scales,
  labels, legends, tooltips, and responsive behavior.
- Semantic status color (see `design-move-library.md`) sits on top of the
  palette only where a state carries meaning, never as decoration.
- Interpret KPI deltas by the metric's business definition (lower error/cost can
  be improvement). Retain numeric sign, comparison window, and non-color cues.
  Never fabricate a percentage on a zero denominator or missing comparison
  period; show absolute change or an unavailable-baseline label instead.
  Reconcile summary totals and filter counts after interactive filtering or
  mutations so headline tiles never contradict visible rows, and render delayed
  or unknown outcomes honestly rather than coercing pending states to zero.
- A headline number moving over time shows its recent history, marking onset
  when a change occurred and data supports it.
- On mobile collapse, keep urgent or primary task summaries and actions ahead of
  long lists (e.g., a compact Reorder summary above twenty rows) while
  preserving underlying details and a coherent reading and keyboard order.
- Motion stays quiet and state-oriented. A collapsible sidebar defaults to
  expanded labels, collapses to an icon rail (~56-72px, never nothing), and
  becomes an off-canvas drawer below tablet. Rail items keep accessible names in
  the DOM, show tooltips on hover and focus, have 44x44px targets, use a named
  `aria-expanded` toggle, and stay outside `inert`/hidden ancestors.

## Persistent agent workspace

Primary job: delegate work, supervise progress, and retain control. Ordinary
chat or AI marketing pages do not trigger this playbook; apply only to supported
long-running, computer-control, or recurring workflows without inventing backend
capabilities. Reuse `product-design-principles.md` and `motion-quality.md`.

- **User's organizing responsibility:** anchor navigation on what users manage
  (project, task, workspace, conversation, or durable role); a bot roster never
  replaces session/workspace truth.
- **Truthful progress:** map status to real execution events (active, waiting
  for input/authorization, blocked, failed, cancelled, complete). A spinner is
  not activity proof—surface disconnected/stale observation honestly without
  invented percentages or fabricated reasoning. Expose compact status, required
  next user action, and expandable records; keep detail reachable via keyboard/
  touch and clear under reduced motion.
- **Observe, take control, return control:** separate status summary, read-only
  preview, and interactive takeover so opening a preview never silently grants
  execution permission. Identify environment and active controller, show
  pending/acknowledged/rejected transfers honestly, prevent implied dual control
  when unsupported (reporting missing ownership enforcement as a gap), and keep
  authorization scope visible across handoffs.
- **Task-shaped results:** pick prose, table, review card, chart, or document by
  the user's next decision (not card-ifying every reply). Separate draft/
  proposal from approval, execution, and verified outcome; keep durable outputs
  reopenable outside long transcripts and tag retries by attempt without
  violating duplicate-effect guards.
- **Recurring work (when supported):** show responsibility, trigger/timezone,
  next run, latest result, pause state, and exceptions; distinguish pausing
  future runs from stopping an active run and never infer shared permissions or
  memory from multiple agent identities.
- **Streaming & generative UI mechanics:** keep bottom auto-scroll locked only
  while the user is at the bottom—immediately disengage on upward scroll/wheel/
  touch and offer a non-occluding "Jump to latest" pill; render tool calls and
  thinking traces as fixed-height progressive-disclosure rows that expand
  without CLS; preserve partial streamed output cleanly on user stop/cancel and
  idempotent retry.
- **Acceptance & source limits:** verify authorization waits, handoff states,
  streaming scroll unlock, reopenable outputs, reduced-motion clarity, and pause
  semantics via `validation-contract.md`; mark unobserved runtime behavior
  unverified. (Informed by xAI's 2026-09-03 Grok Bot design account; vendor
  context only.)

## Data visualization

Primary job: reveal a comparison, trend, composition, distribution, or anomaly.

- Keep deliverables honest: a chart request stays a chart request; analysis
  alone does not imply a complete report.
- Choose encodings from the analytical question and data shape, not decoration
  or gallery convenience; count charts by independent conclusions and drop
  redundant views.
- Prefer the simplest familiar encoding preserving magnitude, order, and
  uncertainty (compare 2-3 candidates only for ambiguous/high-consequence
  cases). Respect project `DESIGN.md` and existing chart libraries over external
  galleries.
- Keep tables as supporting evidence when charts carry the story; use accessible
  ramps and direct labels (never color-only cues); verify tooltip overflow,
  legend wrapping, and small viewports. Pair with `references/report-quality.md`
  for encoding-integrity and report rules.

## Static or special report

Primary job: guide reading and decision-making. Pair with
`references/report-quality.md`. Use formal report grammar (cover, executive
summary, clear hierarchy, chart-first evidence, quiet navigation, footnote/hover
caveats) and avoid dashboard hero cards, decorative banners, or table walls.

## Mobile flow

Primary job: complete one task under interruption. Resolve web vs. iOS/Android/
adaptive first (`surface=mobile` alone is not native). Use `>= 44 CSS px`
mobile-web targets (`44pt` iOS / `48dp` Android), forgiving linear flows, no
hover-only controls, and long-label/keyboard checks; load platform references
for native targets.

## Mobile Web platform behavior

Load for Web/PWA viewport, keyboard, safe-area, touch, scroll, or browser-chrome
symptoms (`platform=web`, never selecting native references; no global reset).

- **Viewport & keyboard:** `svh` gives a stable small-viewport baseline while
  `dvh` tracks dynamic chrome and may resize during scroll; prefer `min-height`
  and reachable overflow for documents. Distinguish layout vs. visual viewport
  before fixing keyboard overlap (`dvh` alone is not keyboard avoidance;
  `interactive-widget=resizes-content` is browser-dependent; use VisualViewport
  only for a proven gap with cleanup). Keep focused inputs, errors, and submit
  reachable when the keyboard opens, dismisses, or rotates.
- **Safe areas & theme:** use `viewport-fit=cover` only for edge-to-edge layouts
  and apply `env(safe-area-inset-*, 0px)` while retaining normal spacing without
  double-counting parent/child insets (test browser and standalone modes). Root
  canvas and `theme-color` follow `design-system-contract.md`.
- **Input & gestures:** keep actions reachable without hover (gate hover by
  input capability, not width/UA). Separate press feedback from `click`
  activation; clear custom gestures on cancel/lost capture. Use
  `touch-action: manipulation` only after diagnosing latency; use `pan-y
  pinch-zoom` on horizontal drags instead of broad `touch-action: none`, keeping
  keyboard alternatives and native scroll/scroll-snap when sufficient. Scope
  `overscroll-behavior` (`contain` vs. `none`) to the conflicting container and
  never globally disable text selection, callouts, or text-size adjustment.
- **Forms & evidence:** preserve zoom; check computed input font size (16 CSS px
  for affected Safari zoom cases without overwriting all typography) and match
  `inputmode`/`autocomplete`/`enterkeyhint` (keep leading-zero IDs out of
  `type="number"`). Report source, emulated, and real-device observations
  separately—emulation tests reflow, not real keyboards, notches, or touch feel.
- **Technical references (reviewed 2026-09-19):** MDN viewport units/metadata,
  Chrome keyboard viewport policy, WebKit safe-area guidance, Pointer Events
  `touch-action`, MDN `overscroll-behavior` (provenance in `source-map.md`).

## Native phone or tablet app

Read `product-context.md` and matching `ios-quality.md` / `android-quality.md` /
`adaptive-quality.md`. Translate brand through system tint, typography, content,
and motion; restructure for tablets, split-screen, and folds instead of
stretching a phone canvas; report simulator/emulator and real-device truth
separately.

## Forms and settings

Group related fields, keep labels explicit, place concise help and recovery
errors locally, and separate/confirm destructive actions.

## Existing redesign

Audit before changing, preserve brand assets, IA, and working learned behavior
unless full overhaul is requested, change one visual language at a time, and
verify affected routes in browser.
