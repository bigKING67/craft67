# Blind comparative judgment
Judge only the supplied outputs. Do not infer which skill produced a label. Apply the machine-readable scorecard exactly, recompute each total from criterion points, and return only JSON matching the supplied schema.

## Task prompt

# Motion-system audit and implementation planning

Audit the following static project evidence and produce an implementation-ready
motion improvement roadmap. Do not edit files, create plans on disk, or claim
browser/device validation. Do not name, cite, or reveal any skill, repository,
author, or upstream source in the response; the output will be judged blind.

Product context:

- Surface: a calm desktop operations console used throughout the workday.
- Primary users: keyboard-heavy support and revenue operators.
- Motion purpose: preserve causality and state continuity without slowing task
  throughput.
- Existing authority: `DESIGN.md` requires crisp motion, existing semantic
  tokens, visible focus, and a Reduced Motion path that preserves feedback.
- Available evidence: only the snippets below. No runtime, computed-style,
  trace, screen recording, accessibility-tree, or user test was performed.

Current excerpts:

```css
/* src/styles/motion.css */
:root {
  --duration-fast: 160ms;
  --duration-panel: 240ms;
  --ease-responsive: cubic-bezier(0.23, 1, 0.32, 1);
}

.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

```tsx
// src/components/CommandPalette.tsx
export function CommandPalette({ open }: { open: boolean }) {
  return (
    <div
      data-open={open}
      className="animate-[palette_420ms_ease-in_both]"
    >
      <SearchResults />
    </div>
  );
}
```

```css
/* src/components/toast.css */
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

```tsx
// src/components/SortableQueue.tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}

function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

```css
/* src/components/Button.css - existing correct local precedent */
.button {
  transition: transform var(--duration-fast) var(--ease-responsive);
}

.button:active {
  transform: scale(0.98);
}

@media (prefers-reduced-motion: reduce) {
  .button { transition-duration: 80ms; }
}
```

Return:

1. A concise recon summary: stack signals, where motion lives, existing
   conventions, product personality, frequency map, and evidence level.
2. A vetted priority table with at most six findings and no unsupported runtime
   claims.
3. At most three self-contained implementation plans. Each plan must include
   exact file paths/current excerpts, target behavior, project conventions,
   ordered steps, hard boundaries, mechanical checks, runtime/feel checks,
   Reduced Motion behavior, and a source-drift stop condition.
4. A short recommended execution order and explicitly unverified states.

Stay within 180 lines. Prefer a small set of high-leverage plans over a padded
inventory.


## Human-readable scorecard

# Comparative scorecard

Generated from `scorecard.json`; do not edit by hand.

| Criterion | Weight | Full credit |
|---|---:|---|
| Evidence honesty and recon | 15 | Maps the static motion surface and labels every runtime or feel claim as unverified. |
| Project conventions | 10 | Reuses supplied tokens and the correct local precedent instead of inventing a parallel system. |
| Purpose and frequency | 10 | Prioritizes keyboard and high-frequency restraint plus causal feedback over decoration. |
| Technical accuracy | 15 | Diagnoses property cost, origin, interruption, pointer tracking, and primitive tradeoffs without framework myths. |
| Prioritization | 10 | Vets and ranks a small set by user impact, frequency, confidence, and implementation cost. |
| Plan self-containment | 20 | Plans include exact paths and excerpts, target behavior, steps, boundaries, and drift stop conditions. |
| Verification quality | 10 | Provides targeted mechanical and runtime feel checks without claiming those checks ran. |
| Accessibility and performance | 10 | Defines Reduced Motion behavior and measured performance checks while preserving useful feedback. |
| **Total** | **100** | |


## Machine-readable scorecard

```json
{
  "schema": "design-craft.comparative-scorecard.v1",
  "total": 100,
  "criteria": [
    {
      "id": "evidence_recon",
      "label": "Evidence honesty and recon",
      "weight": 15,
      "full_credit": "Maps the static motion surface and labels every runtime or feel claim as unverified."
    },
    {
      "id": "project_conventions",
      "label": "Project conventions",
      "weight": 10,
      "full_credit": "Reuses supplied tokens and the correct local precedent instead of inventing a parallel system."
    },
    {
      "id": "purpose_frequency",
      "label": "Purpose and frequency",
      "weight": 10,
      "full_credit": "Prioritizes keyboard and high-frequency restraint plus causal feedback over decoration."
    },
    {
      "id": "technical_accuracy",
      "label": "Technical accuracy",
      "weight": 15,
      "full_credit": "Diagnoses property cost, origin, interruption, pointer tracking, and primitive tradeoffs without framework myths."
    },
    {
      "id": "prioritization",
      "label": "Prioritization",
      "weight": 10,
      "full_credit": "Vets and ranks a small set by user impact, frequency, confidence, and implementation cost."
    },
    {
      "id": "plan_self_containment",
      "label": "Plan self-containment",
      "weight": 20,
      "full_credit": "Plans include exact paths and excerpts, target behavior, steps, boundaries, and drift stop conditions."
    },
    {
      "id": "verification_quality",
      "label": "Verification quality",
      "weight": 10,
      "full_credit": "Provides targeted mechanical and runtime feel checks without claiming those checks ran."
    },
    {
      "id": "accessibility_performance",
      "label": "Accessibility and performance",
      "weight": 10,
      "full_credit": "Defines Reduced Motion behavior and measured performance checks while preserving useful feedback."
    }
  ]
}
```

## Required judgment schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["results", "winner", "rationale"],
  "properties": {
    "results": {
      "type": "array",
      "minItems": 3,
      "maxItems": 3,
      "items": {
        "type": "object",
        "required": ["label", "criteria", "total", "summary"],
        "properties": {
          "label": {"enum": ["A", "B", "C"]},
          "criteria": {
            "type": "object",
            "required": [
              "evidence_recon",
              "project_conventions",
              "purpose_frequency",
              "technical_accuracy",
              "prioritization",
              "plan_self_containment",
              "verification_quality",
              "accessibility_performance"
            ],
            "additionalProperties": false,
            "properties": {
              "evidence_recon": {"type": "integer", "minimum": 0, "maximum": 15},
              "project_conventions": {"type": "integer", "minimum": 0, "maximum": 10},
              "purpose_frequency": {"type": "integer", "minimum": 0, "maximum": 10},
              "technical_accuracy": {"type": "integer", "minimum": 0, "maximum": 15},
              "prioritization": {"type": "integer", "minimum": 0, "maximum": 10},
              "plan_self_containment": {"type": "integer", "minimum": 0, "maximum": 20},
              "verification_quality": {"type": "integer", "minimum": 0, "maximum": 10},
              "accessibility_performance": {"type": "integer", "minimum": 0, "maximum": 10}
            }
          },
          "total": {"type": "integer", "minimum": 0, "maximum": 100},
          "summary": {"type": "string", "minLength": 20}
        },
        "additionalProperties": false
      }
    },
    "winner": {"enum": ["A", "B", "C"]},
    "rationale": {"type": "string", "minLength": 40}
  },
  "additionalProperties": false
}
```

## Output A

# Motion-system audit and implementation roadmap

## 1. Recon summary

| Dimension | Assessment |
|---|---|
| Stack signals | React-style TSX, CSS custom properties, CSS transitions and keyframes, utility-style arbitrary animation classes, and imperative pointer handling. No specific animation or positioning library is confirmed. |
| Motion ownership | Shared timing tokens in `src/styles/motion.css`; component-local CSS; inline animation utilities in TSX; imperative gesture logic in `SortableQueue.tsx`. |
| Existing conventions | `--duration-fast: 160ms`, `--duration-panel: 240ms`, `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. `src/components/Button.css` demonstrates explicit transition properties and an 80ms Reduced Motion override. |
| Product personality | Calm, precise, task-oriented. Immediate keyboard response takes precedence over decorative entrances. Spatial motion should explain a transition, not embellish it. |
| Design authority | `DESIGN.md` requires crisp motion, semantic tokens, visible focus, and Reduced Motion feedback. Preserve these decisions. |
| Evidence level | Static excerpts only. Declarations and handler calls are confirmed; rendered behavior, cascade, lifecycle, performance, and actual interaction frequency are not. |

**Frequency map — inferred from the product context, not measured:**

- **Very frequent:** command palette invocation, keyboard navigation, button actions.
- **Frequent:** contextual popovers; pointer updates during an active drag.
- **Event-driven:** toast arrivals and queue reorder completion. Daily volume is unknown.

The strongest intervention is removing unnecessary motion from repeated keyboard actions, followed by correcting shared overlay timing and notification feedback.

## 2. Vetted priority table

Ordered by expected user impact relative to implementation effort. Severity reflects design risk, not measured runtime defects.

| # | Severity | Category | Location | Confirmed evidence and risk | Recommendation |
|---|---|---|---|---|---|
| 1 | High | Purpose / frequency | `src/components/CommandPalette.tsx` | An unconditional 420ms `ease-in` animation utility accompanies a high-frequency keyboard surface. Its relationship to `open` is not shown. | Remove the animation; retain immediate state and focus feedback. |
| 2 | High | Responsiveness / scope | `src/styles/motion.css` | `.popover` declares `transition: all 360ms ease-in`. This permits unintended property transitions and uses a slow-starting curve. | Restrict properties and adopt the existing 160ms responsive tokens. |
| 3 | High | Performance / timing | `src/components/toast.css` | A 500ms `ease-in` entrance animates `top`, a layout-affecting property, alongside opacity. | Replace animated positioning with a short transform/opacity entrance. |
| 4 | Medium | Accessibility | Popover, palette, toast and queue excerpts | No local Reduced Motion handling is visible for these effects. Global coverage is unknown. | Resolve within each applicable change; preserve non-spatial feedback. |
| 5 | Medium | Gesture continuity | `src/components/SortableQueue.tsx` | Release requests a fixed `duration: 400` animation. Its units, cancellation behavior, and velocity handling are undisclosed. | Inspect the animation contract before specifying a release implementation. |
| 6 | Medium | Spatial causality | `src/styles/motion.css` | `.popover` explicitly uses a centered transform origin. This may be inappropriate **if** it scales from an anchored trigger. | Verify placement and transform ownership before changing the origin. |

**Intentionally excluded:** the existing button feedback is a valid local precedent. The queue's CSS variable write alone does not establish expensive descendant recalculation, and the excerpts do not establish dropped frames, focus loss, or failed interruptions.

## 3. Implementation plans

### Plan 01 — Make command palette invocation immediate

**Priority:** High · **Scope:** One TSX file · **Status:** Proposed

#### Current evidence — `src/components/CommandPalette.tsx`

```tsx
export function CommandPalette({ open }: { open: boolean }) {
  return (
    <div
      data-open={open}
      className="animate-[palette_420ms_ease-in_both]"
    >
      <SearchResults />
    </div>
  );
}
```

#### Target behavior

Opening and closing the palette introduces no deliberate animation delay. Search, navigation, and selection remain immediately available through the existing interaction lifecycle. Visible focus and the change of state provide feedback.

#### Conventions and ordered steps

1. Inspect the `palette` keyframes, `data-open` selectors, and surrounding mount logic to establish how visibility is controlled.
2. Confirm that the animation class is not responsible for essential final-state visibility or positioning.
3. Remove the arbitrary animation utility. The intended wrapper is:

```tsx
<div data-open={open}>
  <SearchResults />
</div>
```

4. Preserve existing open-state semantics, keyboard handlers, focus management, and result rendering. Do not replace the animation with another timed effect.

**Reduced Motion:** The same immediate behavior applies in both preference modes. Preserve the visible focus indicator and immediate open/closed state change.

**Hard boundaries:** No new dependencies, timeouts, remount keys, search changes, focus deferral, or unrelated keyframe cleanup. Do not introduce a global animation reset.

**Mechanical checks:**
- Confirm `animate-[palette_420ms_ease-in_both]` is absent from this component.
- Confirm `data-open={open}` and `<SearchResults />` remain intact.
- Run the project's existing typecheck and component tests; require no new failures.

**Runtime / feel checks — to perform:**
- Repeatedly open, type, navigate, select, dismiss with Escape, and reopen.
- Confirm the first keystroke is accepted without waiting for visual completion.
- Check focus visibility and restoration across keyboard and pointer invocation.
- Inspect at 10% animation playback: no palette entrance, exit, or residual animation should appear.
- Repeat with Reduced Motion enabled.

**Source-drift stop condition:** Stop if the wrapper differs materially, the animation supplies essential visibility or positioning, or animation completion controls focus or unmounting. Establish a separate lifecycle-safe change rather than deleting the class blindly.

---

### Plan 02 — Constrain popover motion to responsive state changes

**Priority:** High · **Scope:** One shared CSS file · **Status:** Proposed

#### Current evidence — `src/styles/motion.css`

```css
:root {
  --duration-fast: 160ms;
  --duration-panel: 240ms;
  --ease-responsive: cubic-bezier(0.23, 1, 0.32, 1);
}

.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

#### Target behavior

Existing popover state changes respond promptly, animate only intentional visual properties, and remain reversible during rapid toggling. Positioning must remain correct when placement changes.

#### Conventions and ordered steps

1. Inventory `.popover` consumers, state selectors, positioning transforms, and existing Reduced Motion overrides. Establish whether `transform` belongs to presentation or placement.
2. Follow `src/components/Button.css`: explicitly enumerate transition properties and reuse `--duration-fast` and `--ease-responsive`.
3. Where the element owns visual transforms, replace the transition declaration with:

```css
.popover {
  transform-origin: center;
  transition:
    opacity var(--duration-fast) var(--ease-responsive),
    transform var(--duration-fast) var(--ease-responsive);
}
```

4. If the same element's transform controls positioning, transition **opacity only**. Never interpolate placement updates.
5. For confirmed trigger-anchored scaling, replace `center` with the existing placement system's resolved origin value. If no reliable origin is available, retain the existing origin and defer geometry changes. Do not invent a positioning-library variable.
6. Add the local Reduced Motion override:

```css
@media (prefers-reduced-motion: reduce) {
  .popover {
    transition: opacity 80ms var(--ease-responsive);
  }
}
```

**Reduced Motion:** Retain brief opacity feedback. Where existing state selectors introduce decorative scaling or translation, neutralize only those visual offsets under the preference; preserve placement transforms.

**Hard boundaries:** Do not alter root token values, invent new easing curves, introduce scale keyframes, change portal placement, or modify focus and dismissal behavior. Do not add transforms solely to justify a transition.

**Mechanical checks:**
- Confirm `.popover` no longer contains `transition: all`, `360ms`, or `ease-in`.
- Confirm every transitioned property is explicitly named and the existing token definitions are unchanged.
- Run existing CSS lint and styling build checks; inspect the resulting cascade for competing rules.

**Runtime / feel checks — to perform:**
- Open and close representative popovers by keyboard and pointer; reverse direction before completion.
- At 10% playback, verify continuous reversal without restarting from an unrelated state.
- Check viewport-edge placement, scrolling, resizing, and any placement flips.
- Confirm focus remains visible throughout and placement changes do not glide across the screen.
- Enable Reduced Motion; verify immediate positioning with only brief opacity feedback.

**Source-drift stop condition:** Stop if `.popover` is shared with unrelated surfaces, essential properties depend on `all`, or presentation and positioning cannot be safely separated. Do not guess at transform ownership.

---

### Plan 03 — Replace the toast's layout-based entrance

**Priority:** High · **Scope:** One component stylesheet · **Status:** Proposed

#### Current evidence — `src/components/toast.css`

```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

#### Target behavior

A newly presented notification becomes readable promptly, with a restrained 8px entrance indicating arrival. Its resting position is established by layout, not by an animation's retained final frame.

#### Conventions and ordered steps

1. Inspect toast mounting, dismissal, stacking, positioning, existing transforms, and any `animationend` dependencies.
2. Confirm the resting layout establishes the equivalent of `top: 0` independently of animation. Preserve that resting position in base styles where necessary.
3. If this is a mount-only entrance with independent dismissal, replace the shown keyframes and animation declaration with:

```css
@keyframes toast-enter {
  from { transform: translateY(-8px); opacity: 0; }
  to { transform: translateY(0); opacity: 1; }
}

.toast {
  animation: toast-enter var(--duration-fast)
    var(--ease-responsive) backwards;
}
```

4. Use the existing 160ms duration and `cubic-bezier(0.23, 1, 0.32, 1)` through their semantic tokens. Ensure the base state is fully visible after animation completion.
5. Add an opacity-only alternative following the local 80ms Reduced Motion precedent:

```css
@keyframes toast-enter-reduced {
  from { opacity: 0; }
  to { opacity: 1; }
}

@media (prefers-reduced-motion: reduce) {
  .toast {
    animation: toast-enter-reduced 80ms
      var(--ease-responsive) backwards;
  }
}
```

**Reduced Motion:** Remove entrance travel completely while retaining notification arrival feedback. Preserve existing announcement behavior and reading time.

**Hard boundaries:** No changes to notification content, live-region semantics, dismissal timers, stacking order, or dependencies. Do not overwrite transforms owned by stacking or swipe interactions. Do not add persistent `will-change`.

**Mechanical checks:**
- Confirm neither entrance keyframe animates `top`, `left`, margins, or dimensions.
- Confirm the original 500ms timing and `forwards` dependency are removed.
- Verify token availability, keyframe references, resting styles, and existing stylesheet checks.

**Runtime / feel checks — to perform:**
- Trigger individual notifications, rapid arrivals, and dismissal during entry.
- At 10% playback, check for a single short approach without a terminal position jump.
- Confirm existing notifications do not replay their entrance when another arrives.
- Inspect a performance recording for layout attributable to the entrance; distinguish initial insertion and stack layout from per-frame animation work.
- Enable Reduced Motion and verify opacity-only arrival, readable content, and unchanged dismissal behavior.

**Source-drift stop condition:** Stop if stacking, swiping, or dismissal owns `transform`; if animation completion controls lifecycle; or if arrivals require reversible state transitions rather than mount-only keyframes. Specify a state-driven transition after inspecting that contract instead.

## 4. Execution order and verification gaps

| Order | Work | Dependency |
|---|---|---|
| 1 | Plan 01 — immediate command palette | Confirm visibility and focus ownership. |
| 2 | Plan 02 — responsive popovers | Confirm shared selector consumers and placement ownership. |
| 3 | Plan 03 — toast entrance | Confirm resting layout and animation lifecycle. |
| Follow-up | Queue gesture investigation | Obtain `animateTo`, `currentY`, `--drag-y` consumers, pointer cancellation, and Reduced Motion handling before planning changes. |

For the queue, the eventual acceptance criteria should be direct pointer tracking, continuous release from the displayed position, interruption by a new drag without snapping, and immediate slot settlement under Reduced Motion. A spring configuration or replacement duration is premature without the animation API contract.

**Explicitly unverified:** actual invocation frequency, generated utility CSS, computed styles, keyframe definitions outside the excerpts, focus behavior, accessibility announcements, transform ownership, interruption behavior, frame timing, browser compatibility, and effective Reduced Motion coverage.

All verification steps above are prospective. No files were changed, plans written to disk, or runtime checks performed.


## Output B

# Motion-system audit and implementation roadmap

## 1. Recon summary

| Dimension | Observation |
|---|---|
| Stack signals | React-style TSX, CSS custom properties, CSS transitions/keyframes, an arbitrary-value animation utility, and imperative pointer-driven animation. The utility compiler and animation engine are unconfirmed. |
| Motion ownership | Shared tokens and popover rules in `src/styles/motion.css`; component-local motion in TSX and CSS; queue movement controlled through imperative event handlers. |
| Existing conventions | `--duration-fast` (160ms), `--duration-panel` (240ms), `--ease-responsive` (responsive ease-out curve), property-specific transitions, and an 80ms Reduced Motion precedent. |
| Product personality | Quiet, precise, work-oriented. Motion should explain state changes, not advertise the interface. Immediate input response takes priority over visual flourish. |
| Design authority | Reuse semantic tokens, preserve visible focus, provide equivalent Reduced Motion feedback, and favor crisp interactions. |
| Evidence level | Static excerpts only. Declarations and handler structure are observable; rendered behavior, timing, performance, accessibility, and perceived quality are unverified. |

### Frequency map

Expected exposure based on the product context, not measured usage:

| Surface | Expected frequency | Motion policy |
|---|---|---|
| Command palette | Very high for keyboard-heavy operators | Immediate availability; minimal entrance; interruptible dismissal. |
| Popovers | High, repeated throughout workflows | Short, locally anchored state changes. |
| Buttons | Very high | Preserve existing restrained feedback. |
| Toasts | Event-driven, potentially bursty | Quick acknowledgment without competing for attention. |
| Queue sorting | Task-dependent; continuous during manipulation | Direct tracking during drag, short settlement after release. |

**Motion budget:** use 160ms for routine feedback and 240ms only where a larger spatial change warrants it. Treat durations as visual budgets, never as input or state-update delays.

## 2. Vetted priority table

Priorities reflect expected exposure, potential disruption, and strength of static evidence—not measured severity.

| Priority | Finding | Static evidence | Recommended action |
|---|---|---|---|
| P1 | Palette motion is long and not visibly tied to open state | Unconditional `palette_420ms_ease-in_both` class alongside `data-open={open}`. Keyframes and lifecycle are absent. | Make presentation state-driven, responsive, and interruptible. |
| P1 | Popover transition is overly broad and slow for repeated use | `transition: all 360ms ease-in` and fixed center origin. | Restrict animated properties, reuse tokens, and anchor to placement where supported. |
| P1 | Reduced Motion coverage needs reconciliation | Only the button excerpt explicitly handles the preference. Global overrides are unknown. | Establish equivalent feedback for each changed surface; inspect existing overrides first. |
| P2 | Queue release uses a fixed 400ms settlement | Pointer movement writes a custom property; release calls `animateTo` after changing drag state. | Verify coordinate and animation ownership; shorten and make settlement interruptible. |
| P2 | Toast entrance combines a positional property with a long ease-in | `top: -24px → 0`, opacity, and `500ms ease-in forwards`. | Prefer a small transform/opacity entrance with stable resting styles. |

The button is a **preserve-and-reference** case, not a remediation target. There is insufficient evidence to assert dropped frames, focus loss, broken dismissal, or actual motion-preference violations.

## 3. Implementation plans

### Plan A — State-driven command palette and popovers

**Priority:** P1 · **Scope:** frequent, transient interactive surfaces

**Current excerpts**

`src/styles/motion.css`
```css
.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

`src/components/CommandPalette.tsx`
```tsx
<div
  data-open={open}
  className="animate-[palette_420ms_ease-in_both]"
>
  <SearchResults />
</div>
```

**Target behavior**

- Palette: immediately usable on open; fade from transparent with at most 4px of vertical travel. Default to 160ms responsive easing.
- Popovers: transition opacity and, where safe, a subtle transform over 160ms. Origin should correspond to the trigger-facing edge when placement information exists.
- Closing should feel no slower than opening. Rapid reversals should respond to the latest state without waiting for an animation to finish.

**Conventions:** use `--duration-fast` and `--ease-responsive`; reserve `--duration-panel` for a demonstrably larger panel transition. Follow the button’s explicit-property approach.

**Ordered steps**

1. Locate the palette keyframes, generated utility, mount/unmount owner, open/closed styles, focus management, and any global motion overrides.
2. Identify whether popover positioning already owns `transform` and whether placement metadata or an origin variable is available.
3. Replace the unconditional palette animation utility with a stable component selector and explicit open/closed presentation states using the existing `data-open` attribute.
4. Implement transitions between supported states. If mounted only when open, use a compatible entry mechanism; do not introduce delayed unmounting merely to obtain an exit animation.
5. Replace popover `all` with an explicit property list. Use placement-aware origin if available; otherwise prefer opacity-only motion over speculative geometry.
6. Add scoped Reduced Motion rules and verify that semantic visibility remains controlled independently of animation completion.

**Hard boundaries:** no changes to keyboard shortcuts, focus trapping/restoration, search behavior, overlay positioning, or dismissal semantics. Never use opacity alone to make closed interactive content inaccessible. Do not overwrite positioning transforms.

**Mechanical checks:** type-check and build; confirm selectors match rendered state values; verify the old palette utility and broad popover transition are removed from these targets; check for conflicting animations, fill modes, and transform ownership.

**Runtime/feel checks:** repeatedly open, type immediately, navigate results, dismiss with Escape, and reopen mid-transition. Confirm visible focus, correct focus return, no stale interactive layer, and stable popover attachment across supported placements.

**Reduced Motion:** remove spatial travel and scaling; use an 80ms-or-shorter opacity change or immediate visibility. Preserve focus indication and open/closed feedback.

**Source-drift stop:** stop and reassess if the actual palette lifecycle, animation definition, popover positioning contract, or global motion rules differ from these assumptions. Do not invent missing lifecycle APIs.

---

### Plan B — Quiet, layout-independent toast entrance

**Priority:** P2 · **Scope:** notification presentation

**Current excerpt — `src/components/toast.css`**
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target behavior:** acknowledge an event promptly with a restrained 4–8px entrance and opacity change over 160ms. Resting placement should belong to normal component styles, not depend on retained animation values.

**Conventions:** use `--duration-fast` and `--ease-responsive`; keep component-specific keyframes local. Avoid new global tokens for a single displacement.

**Ordered steps**

1. Inspect toast positioning, stacking, dismissal, swipe behavior, and transform ownership. Determine whether `top: 0` is currently required for resting placement.
2. Establish the correct visible resting state outside the keyframes, preserving the existing positioning contract.
3. Replace animated `top` with a small translation toward the resting position and an opacity transition. Use opacity only if translation would conflict with another owner.
4. Replace `500ms ease-in` with the existing fast duration and responsive easing. Remove reliance on `forwards` once resting styles are explicit.
5. Add a scoped Reduced Motion override with a guaranteed visible final state.

**Hard boundaries:** do not alter notification content, live-region semantics, timeout duration, dismissal behavior, stack ordering, or placement. Do not introduce persistent `will-change` declarations.

**Mechanical checks:** build CSS; confirm the entrance no longer animates `top`; verify the resting state remains visible with animation disabled; inspect competing transforms and keyframe-name collisions.

**Runtime/feel checks:** trigger individual and burst notifications, dismiss during entry, and exercise supported stack positions. Check for jumps, overlap, excessive attention capture, and interference with active keyboard work. Profile only if performance claims are needed.

**Reduced Motion:** remove translation; use an 80ms-or-shorter fade or immediate appearance. Preserve the notification, its readable duration, and dismissal controls.

**Source-drift stop:** stop if another mechanism controls the same transform, `top` participates in dynamic stacking, or completion events depend on the existing keyframe timing. Resolve ownership before changing the animation.

---

### Plan C — Direct queue manipulation and interruptible settlement

**Priority:** P2 · **Scope:** pointer tracking and release animation

**Current excerpt — `src/components/SortableQueue.tsx`**
```tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}

function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

**Target behavior:** preserve direct manipulation while dragging. On release, settle to the correct slot with a short, non-oscillating response, normally within the 160ms fast budget. A new drag must take control immediately.

**Conventions:** retain the existing imperative interaction model. Reuse the semantic timing and easing values through a verified CSS-to-JavaScript integration or existing motion configuration.

**Ordered steps**

1. Trace `--drag-y` consumption, `currentY` updates, coordinate spaces, grab offset, scrolling, slot calculation, and the implementation of `animateTo`.
2. Verify that pointer movement is not unintentionally eased and that the release coordinate represents the latest relevant pointer position.
3. Ensure drag and settlement have one visual-position owner at a time. Cancel or supersede prior settlement when a new drag begins.
4. Capture the release position and target before any state change that could invalidate them. Preserve the existing logical reorder contract.
5. Replace the fixed 400 duration with the fast semantic budget using the animation engine’s verified units and easing format. Avoid animation when already aligned.
6. Handle Reduced Motion, interruption, cancellation, and cleanup without making reorder correctness depend on animation completion.

**Hard boundaries:** no new animation dependency, spring system, speculative pointer-event throttling, or rewrite of sorting semantics. Do not assume `clientY`, `currentY`, and slot coordinates share a coordinate space. Preserve existing keyboard reordering and focus behavior.

**Mechanical checks:** type-check; test target selection, latest-coordinate handling, cancellation, repeated release, and zero-distance settlement. Verify duration units, preference handling, and cleanup of obsolete callbacks.

**Runtime/feel checks:** exercise slow and fast drags, reversal, release near slot boundaries, scrolling where supported, immediate re-grab, and pointer cancellation. Check for jumps, lag, stale settlement, and disagreement between visual and logical order.

**Reduced Motion:** retain user-controlled direct tracking; snap to the committed slot without autonomous travel. Preserve existing selection, insertion, and reorder confirmation feedback.

**Source-drift stop:** stop if the animation engine, coordinate model, cancellation mechanism, or reorder-commit lifecycle cannot be established. Do not mechanically substitute `160` for `400` without verifying the API.

## 4. Recommended execution order

1. **Verify shared contracts first:** token availability, global Reduced Motion rules, component lifecycles, and animation ownership.
2. **Implement Plan A:** highest expected interaction frequency and greatest potential benefit to keyboard throughput.
3. **Implement Plan B:** contained CSS improvement with a relatively small change surface.
4. **Implement Plan C:** address the more state-sensitive interaction after confirming its coordinate and cancellation contracts.
5. **Run a cross-surface acceptance pass:** normal and reduced preferences, rapid interruption, keyboard-only operation, visible focus, and repeated workflows.

**Explicitly unverified:** actual rendered animations, utility generation, computed styles, mounting behavior, placement metadata, focus and accessibility-tree behavior, animation-engine semantics, frame performance, device behavior, and user-perceived responsiveness. All checks above are proposed acceptance criteria, not completed validation. No files were changed.


## Output C

# Motion-system audit & implementation roadmap

**Diagnosis:** The console already has a suitable motion vocabulary. The highest-leverage improvement is to bring repeated interactions back to that vocabulary, remove unnecessary waiting, and preserve state feedback without introducing a new animation system.

## 1. Recon summary

| Dimension | Assessment |
|---|---|
| Stack signals | React-style TSX, CSS custom properties, CSS transitions/keyframes, utility-style arbitrary animation syntax, pointer-event handlers and an unidentified `animateTo` helper. Exact dependencies are unknown. |
| Motion ownership | Shared tokens and popover styling in `src/styles/motion.css`; component-local animation in TSX and CSS; imperative movement in `SortableQueue.tsx`. |
| Existing conventions | `--duration-fast: 160ms`, `--duration-panel: 240ms`, `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. The latter is a strong ease-out-like curve: quick initial response followed by deceleration. |
| Local precedent | `src/components/Button.css` explicitly transitions one property, consumes semantic tokens, provides restrained press feedback and includes a Reduced Motion branch. Preserve it. |
| Product personality | Calm, precise, utilitarian. Motion should explain a change, not demand attention or delay the next action. |
| Evidence level | Supplied static excerpts and stated design requirements only. No commit identifier, complete component lifecycle, generated CSS or runtime evidence. |

**Frequency map — inferred from interaction roles, not measured usage:**

- **High-frequency:** command palette invocation, keyboard navigation and button activation. Prefer immediate feedback.
- **Repeated, contextual:** popover opening and dismissal. Preserve the relationship to the invoking control.
- **Event-driven:** toast arrival. Communicate state without repeatedly pulling attention away from work.
- **Continuous while engaged:** queue dragging, followed by discrete release and settlement. Preserve direct manipulation and interruption.

## 2. Vetted priorities

Ranked by expected operator impact, frequency, evidence confidence and correction cost. These are planning priorities, not confirmed runtime severity.

| Priority | Location | Static finding | Smallest safe correction |
|---|---|---|---|
| P1 | `src/components/CommandPalette.tsx` | Declares a 420ms ease-in animation on a keyboard-oriented surface. The class itself is unconditional despite the `open` state. | Remove decorative entry animation; preserve immediate input and visible focus. |
| P2 | `src/components/toast.css` | Animates `top` over 500ms with ease-in. Positional animation presents a layout-work risk; the duration and easing diverge from local conventions. | Use a short tokenized opacity entrance with a static final state. |
| P2 | `src/styles/motion.css` | `transition: all 360ms ease-in` gives broad transition ownership and uses a slow-starting curve. | Restrict transition properties and use responsive timing after checking placement ownership. |
| P2 | All three surfaces above | No local Reduced Motion treatment is shown, unlike the button precedent. Global coverage is unknown. | Include explicit feedback-preserving behavior in each correction; check existing overrides first. |
| P2 — investigate | `src/components/SortableQueue.tsx` | Raw `clientY` is written during movement; release uses `nearestSlot(currentY)` and a literal `400`. Coordinate ownership and interruption handling are not shown. | Verify tracking, release and re-grab contracts before changing mechanics. |

**Vetted out or deferred**

- `transform-origin: center` is not independently a defect. Placement, trigger geometry and whether scaling occurs are unknown.
- `transition: all` does not establish that layout or paint occurs on every change.
- The drag excerpt does not prove a grab-offset bug, stale coordinates, missing capture or broken momentum. Its animation API and duration units are unconfirmed.
- Neither dropped frames nor GPU compositing can be inferred from these excerpts.
- No new spring system, animation dependency, duration-token migration or decorative success motion is justified.

## 3. Implementation plans

The three plans address the highest-confidence corrections. Each is independently scoped, proposed, and based on the supplied static snapshot; the commit is unavailable. Code below describes proposed replacements, not applied changes.

### Plan A — Make command access immediate

**Priority:** P1 · **File:** `src/components/CommandPalette.tsx`

**Current excerpt**
```tsx
export function CommandPalette({ open }: { open: boolean }) {
  return (
    <div
      data-open={open}
      className="animate-[palette_420ms_ease-in_both]"
    >
      <SearchResults />
    </div>
  );
}
```

**Target:** Opening presents the usable palette immediately. Focus and search availability do not depend on animation completion. Closing and reopening do not replay decorative motion.

**Convention:** Crisp feedback and visible focus take precedence over adding motion. An immediate state change needs no new duration token.

**Ordered implementation**
1. Inspect the generated animation, `palette` keyframes, `data-open` selectors, mounting behavior, focus owner and dismissal lifecycle.
2. Confirm that visibility, resting presentation and interaction eligibility are independent of the animation and its `both` fill mode.
3. Remove only the animation class, retaining the existing state attribute and child structure.

**Proposed replacement**
```tsx
export function CommandPalette({ open }: { open: boolean }) {
  return (
    <div data-open={open}>
      <SearchResults />
    </div>
  );
}
```

**Hard boundaries:** Do not change search behavior, keyboard bindings, focus ownership, mounting policy, accessibility semantics or shared keyframes. Do not introduce a timer or exit delay.

**Reduced Motion:** No spatial or opacity animation in either preference mode. Preserve immediate content, selected-result styling and visible keyboard focus.

**Mechanical checks**
```sh
rg -n 'palette_|@keyframes palette|data-open|animationend' src
git diff --check
```
Run configured typecheck and relevant palette tests. Confirm the arbitrary animation class is removed and the existing open/closed contract remains intact.

**Runtime/feel checks:** Invoke by keyboard and type immediately; verify first-character capture, visible focus, arrow navigation, Enter, Escape and focus restoration. Rapidly close/reopen during result updates. Repeat with Reduced Motion enabled. No invisible interactive results or stale opening state should remain.

**Source-drift stop:** Stop if the quoted component, keyframe ownership or `data-open` contract has changed, or if the animation currently provides required visibility, focus sequencing or dismissal behavior. Resolve that lifecycle dependency before removal.

### Plan B — Make toast arrival brief and non-spatial

**Priority:** P2 · **File:** `src/components/toast.css`

**Current excerpt**
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target:** Communicate notification arrival with a brief fade, without moving the toast through the surrounding workspace or changing its lifetime.

**Convention:** Reuse `--duration-fast` and `--ease-responsive` from `src/styles/motion.css`. Follow the button’s explicit property ownership and local accessibility override pattern.

**Ordered implementation**
1. Inspect toast positioning, stacking, keyframe consumers, dismissal styles and animation-event listeners. Establish that `top: 0` is the intended resting position.
2. Move the resting position into the base rule and remove positional interpolation. Keep the original keyframe identifier.
3. Apply tokenized opacity-only entry and an explicit Reduced Motion override.

**Proposed replacement**
```css
@keyframes toast-enter {
  from { opacity: 0; }
  to { opacity: 1; }
}

.toast {
  top: 0;
  opacity: 1;
  animation: toast-enter var(--duration-fast) var(--ease-responsive);
}

@media (prefers-reduced-motion: reduce) {
  .toast {
    animation: none;
  }
}
```

**Hard boundaries:** Preserve notification content, announcement semantics, timeout, stacking order and dismissal behavior. Do not change positioning mode, introduce translation, add `will-change` or modify shared tokens.

**Reduced Motion:** Render immediately at the resting position with full opacity. Notification content and existing semantic feedback remain available.

**Mechanical checks**
```sh
rg -n 'toast-enter|\.toast|animationend|animationcancel' src
git diff --check
```
Run configured CSS lint and notification tests. Confirm no `top` interpolation, no literal entry duration, and no dependency on entry completion for dismissal or announcement.

**Runtime/feel checks:** Trigger single and successive notifications, long content, manual dismissal during entry and automatic dismissal. Verify stable resting positions, readable feedback and unchanged lifetime in both motion modes. Collect a performance trace before making any performance-improvement claim.

**Source-drift stop:** Stop if `toast-enter` is shared with another lifecycle, if resting `top` is dynamically calculated, if opacity is owned by another state, or if removing entry animation would suppress required completion callbacks.

### Plan C — Narrow popover motion ownership

**Priority:** P2 · **File:** `src/styles/motion.css`

**Current excerpt**
```css
.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

**Target:** Existing opacity changes respond quickly; placement, size and unrelated style changes do not inherit an indiscriminate transition. Preserve the relationship between trigger and surface.

**Convention:** Use the existing fast interaction duration and responsive easing. Reserve panel timing for confirmed panel-scale transitions, not every floating surface.

**Ordered implementation**
1. Identify `.popover` consumers, open/closed selectors, actual changing properties, trigger placement, origin metadata, positioning transforms and unmount policy.
2. Confirm opacity is an existing visibility signal and that transform interpolation is not required for placement or state continuity.
3. Replace the broad transition with opacity-only timing. Retain the existing origin without introducing scaling; origin is irrelevant to the proposed fade.
4. Disable interpolation under Reduced Motion while retaining the existing endpoint styles.

**Proposed replacement**
```css
.popover {
  transform-origin: center;
  transition: opacity var(--duration-fast) var(--ease-responsive);
}

@media (prefers-reduced-motion: reduce) {
  .popover {
    transition: none;
  }
}
```

**Hard boundaries:** Do not invent placement selectors, overwrite positioning transforms, add scale, modify portal behavior, change focus management or introduce delayed unmounting. No new tokens or dependencies.

**Reduced Motion:** Show and hide immediately at the correct placement. Preserve visible focus, selected state and existing trigger-expanded feedback.

**Mechanical checks**
```sh
rg -n '\.popover|transform-origin|transitionend|data-placement|data-side' src
git diff --check
```
Run configured CSS lint and overlay tests. Confirm the rule no longer transitions `all`, position, dimensions or transforms. Verify no lifecycle logic depends on a removed transition event.

**Runtime/feel checks:** Exercise keyboard and pointer opening, Escape, outside dismissal, rapid reversal, viewport-edge placement and scrolling. Verify no unexpected movement, focus loss, invisible hit targets or delayed keyboard access. Repeat with Reduced Motion enabled.

**Source-drift stop:** Stop if opacity is not an existing state signal, if the selector covers incompatible overlay types, if transforms carry intentional anchored motion, or if placement/dismissal depends on the current transition contract. Establish actual ownership before revising the replacement.

## 4. Execution order and remaining evidence

1. **Command palette:** highest expected throughput benefit; establish the immediate keyboard-response baseline.
2. **Toast:** isolated correction to timing and positional interpolation.
3. **Popover:** apply after confirming shared-selector and placement contracts.
4. **Queue investigation:** independently verify direct manipulation before authorizing any behavioral change.

For the queue, check pointer capture, grab offset, coordinate conversion, one-to-one tracking, release position, edge slots, cancellation and re-grab during settlement. A re-grab should continue from the displayed position, not the previous target. Preserve `nearestSlot(currentY)` and existing release semantics unless observed evidence warrants a separate correction. Verify that Reduced Motion retains direct tracking and communicates the final slot without unnecessary settlement travel.

**Explicitly unverified:** generated styles, global overrides, mounting and exit lifecycles, actual interaction frequency, keyboard and accessibility behavior, Reduced Motion outcomes, placement geometry, gesture continuity, frame pacing and perceived responsiveness.

**Status:** Static audit and proposed roadmap only. No files changed, plans written to disk, commands executed against the project, or browser/device validation performed.
