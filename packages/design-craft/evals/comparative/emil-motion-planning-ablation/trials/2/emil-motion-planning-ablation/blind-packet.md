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

**Direction:** Make motion a short, responsive acknowledgment of state changes. Keep frequent keyboard actions immediate, preserve spatial continuity where it helps orientation, and remove movement that competes with the operator’s next action.

## 1. Recon summary

| Dimension | Assessment |
|---|---|
| Stack signals | React-style TSX, authored CSS, CSS custom properties, utility-style arbitrary animation syntax, and imperative pointer/animation handling. Exact build tooling and animation libraries are unknown. |
| Motion ownership | Shared tokens and popover rules in `src/styles/motion.css`; component-level animation declarations in `CommandPalette.tsx` and `toast.css`; imperative interaction motion in `SortableQueue.tsx`. |
| Existing conventions | `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. The button establishes explicit property transitions, restrained movement, and an 80ms Reduced Motion precedent. |
| Product personality | Calm, precise, utilitarian. Favor immediate response and predictable settling over expressive entrances, bounce, or decorative anticipation. |
| Frequency map | **Highest expected:** keyboard palette invocation and button feedback. **Frequent:** contextual popovers. **Event-driven:** toast notifications. **Task-dependent:** queue sorting, with continuous input during dragging. These are contextual estimates, not usage measurements. |
| Evidence level | Static excerpts only. Declared properties, durations, and control flow are observable; effective styles, actual motion, lifecycle behavior, performance, and perceived responsiveness are not. |

**Design rule:** Reuse the existing motion vocabulary before introducing new tokens. Treat duration as a budget for visual continuity, never as a prerequisite for accepting input or committing state.

## 2. Vetted priorities

Priority reflects expected interaction frequency, implementation risk, and departure from existing conventions—not measured user impact.

| Priority | Finding | Static evidence | Recommended action |
|---|---|---|---|
| P1 | Palette motion is long and not explicitly coupled to open state | Fixed `420ms ease-in` animation class; `open` only appears in a data attribute in the excerpt. | Make presentation state-driven and interruptible; preserve immediate keyboard access. |
| P1 | Popover transitions are overly broad and slow | `transition: all 360ms ease-in` and centered origin. | Transition only intended properties using shared tokens; align origin with verified placement. |
| P1 | Reduced Motion coverage is not demonstrated across affected surfaces | Only the button excerpt contains a preference-specific rule; queue settling uses a JS duration. | Include explicit preference handling in every change, including imperative motion. |
| P2 | Queue release uses a fixed, comparatively long settle | `animateTo(..., { duration: 400 })` follows drag-state clearing. | Establish release-state ownership and implement a short, interruptible settle. |
| P2 | Toast entrance uses positional animation and prolonged acceleration | `top: -24px → 0` over `500ms ease-in`. | Use a smaller translation and opacity entrance with responsive timing. |

The button is a **preserve**, not a remediation target. No evidence establishes dropped frames, focus loss, incorrect snapping, or a missing application-wide accessibility override.

## 3. Implementation plans

### Plan A — Restore immediate, state-driven command palette feedback

**File:** `src/components/CommandPalette.tsx`  
**Current excerpt:**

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

**Target behavior:** Opening acknowledges the invocation immediately. Use a restrained opacity entrance, optionally with up to 4px of translation, over `--duration-fast` with `--ease-responsive`. Closing should be immediate unless an existing presence mechanism supports a short, interruptible exit without delaying dismissal. Reopening must not wait for an earlier animation.

**Conventions:** Retain `data-open`, existing semantic tokens, visible focus, and the established component styling mechanism. Do not introduce another animation dependency.

**Ordered steps**
1. Locate the `palette` keyframes, applicable `data-open` selectors, component callers, mounting behavior, and focus/dismissal owner.
2. Establish whether the palette remains mounted or is conditionally mounted. Select state transitions for persistent DOM or an entrance animation for mount-driven presentation.
3. Remove the fixed arbitrary animation class. Define the presentation through the existing styling mechanism, explicitly limiting animated properties to opacity and, if justified, transform.
4. Ensure the open state is usable immediately and closed content cannot receive unintended focus or pointer input. Preserve the existing focus trap, restoration, and Escape contracts where present.
5. Make rapid open/close changes supersede unfinished presentation motion. Keep search-result updates independent of palette entrance.

**Hard boundaries:** Do not delay focus, search, selection, or dismissal with timers. Do not redesign search behavior, invent a second visibility state, or remove shared keyframes without checking consumers.

**Mechanical checks:** Verify the old `420ms` class is absent; selectors match actual rendered states; token references resolve through the styling pipeline; existing type, build, and component checks pass. Add state-toggle and keyboard lifecycle coverage using existing test infrastructure.

**Runtime/feel checks:** Invoke repeatedly by keyboard, type during entrance, select immediately, Escape during entrance, and reopen before completion. Confirm uninterrupted typing, visible focus, correct restoration, and no stale visual state.

**Reduced Motion:** Remove translation. Use immediate visibility changes or an opacity-only acknowledgment of at most the existing 80ms precedent. Never defer focus or interactivity.

**Source-drift stop:** Stop and reassess if another component owns animation/presence, the keyframes perform nonvisual state work, or actual mounting and focus contracts differ from the excerpt. Do not layer a second animation controller over existing ownership.

### Plan B — Normalize popover and notification motion

**Files:** `src/styles/motion.css`, `src/components/toast.css`  
**Current excerpts:**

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

**Target behavior:** Popovers respond promptly and appear connected to their trigger. Toasts acknowledge events without demanding sustained attention or moving surrounding content as part of their entrance.

**Conventions:** Preserve the shared token definitions. Use `--duration-fast` and `--ease-responsive` for both surfaces initially. Reserve `--duration-panel` for confirmed larger, spatially meaningful transitions rather than treating it as a universal default.

**Ordered steps**
1. Inventory popover consumers, open/closed selectors, placement metadata, positioning transforms, toast stacking rules, keyframe consumers, and animation-completion listeners.
2. Replace `transition: all` with explicit opacity and, only where already appropriate, transform transitions. Do not introduce scale solely to justify a transform origin.
3. Where scale is used, derive the origin from verified trigger placement or existing positioning metadata. If placement is unavailable, prefer opacity-only feedback over guessed geometry.
4. Replace the toast’s animated `top` with a proposed `translateY(-8px) → translateY(0)` and `opacity: 0 → 1`. Keep the resting position in base styles and preserve any existing transform ownership.
5. Apply shared timing tokens. Remove unnecessary persistent animation fill only after confirming that base styles represent the intended resting state.
6. Add scoped Reduced Motion rules and verify that completion-dependent lifecycle logic remains valid when animation is shortened or removed.

**Hard boundaries:** Do not alter global token values, positioning algorithms, notification lifetime, stacking order, live-region semantics, or focus management. Do not overwrite transforms used for positioning or stack displacement.

**Mechanical checks:** Confirm the affected rules contain no `transition: all`, old hardcoded durations, or animated `top`; verify explicit property lists and token references. Check selector specificity, keyframe references, resting-state equivalence, and existing style/build tests.

**Runtime/feel checks:** Exercise keyboard and pointer opening, rapid dismissal and reopening, edge-of-window placement, successive notifications, multiline toasts, and dismissal during entrance. Confirm stable anchoring, readable content, clear focus, and no residual displacement.

**Reduced Motion:** Remove scale and translation from presentation motion. Use immediate state changes or opacity-only feedback up to 80ms. Preserve positioning transforms, message visibility, dismissal, and announcement behavior.

**Source-drift stop:** Stop the affected component change if positioning and presentation share an inseparable transform, keyframes drive lifecycle events, or shared selectors affect materially different surfaces. Resolve ownership before modifying the rule; the other component can proceed independently.

### Plan C — Separate direct manipulation from queue settling

**File:** `src/components/SortableQueue.tsx`  
**Current excerpt:**

```tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}

function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

**Target behavior:** Dragging remains directly coupled to input. On release, commit the intended slot without waiting for a decorative animation, then settle visually using a short responsive transition. A new interaction can interrupt settling without a jump.

**Conventions:** Preserve the existing pointer architecture and animation primitive if suitable. Reuse the fast duration and responsive easing through an established CSS-to-JS token bridge; do not assume `animateTo` accepts CSS values or a particular duration unit.

**Ordered steps**
1. Trace `currentY`, `--drag-y`, coordinate conversion, slot measurement, `setDragging`, reorder persistence, pointer cancellation, and `animateTo` implementation.
2. Establish one authoritative release position in the coordinate system expected by `nearestSlot`. Verify the final pointer sample is included.
3. Keep pointer tracking free from easing and trailing transitions. Preserve the current direct-update path unless profiling later demonstrates a reason to change it.
4. Capture release geometry before drag cleanup can invalidate it. Commit the logical destination through the existing reorder contract, then animate only the residual visual displacement.
5. Target `--duration-fast` equivalent timing with responsive deceleration. Skip zero-distance animation; cancel or supersede an in-flight settle when another interaction starts.
6. Integrate preference handling and cleanup into existing lifecycle utilities. Preserve any keyboard reorder path and its feedback.

**Hard boundaries:** Do not change slot-selection policy, persistence semantics, pointer capture, list order rules, or keyboard commands. Do not add inertia, overshoot, speculative throttling, or per-pointer-move layout measurement.

**Mechanical checks:** Test final-coordinate handling, nearest-slot boundaries, zero-distance release, cancellation, interrupted settling, and exactly-once reorder commits. Verify animation API units, easing compatibility, preference handling, and cleanup on unmount.

**Runtime/feel checks:** Try slow and fast drags, immediate release after movement, reverse direction, repeated grabs during settling, scrolling where supported, and keyboard reorder. Confirm direct tracking, predictable landing, stable focus, and no visible snap-back.

**Reduced Motion:** Preserve direct pointer tracking because it communicates manipulation. Snap residual displacement immediately on release while retaining destination indicators, committed order, focus, and existing non-motion feedback.

**Source-drift stop:** Stop before changing release sequencing if `animateTo` also commits order, `currentY` has an unresolved coordinate contract, or an external drag controller owns settling. Resolve those contracts before selecting an implementation.

## 4. Recommended execution order

1. **Plan A — Command palette:** Address the highest expected keyboard-frequency surface first.
2. **Plan B — Popovers and toasts:** Consolidate declarative motion around existing tokens, checking shared-selector impact before rollout.
3. **Plan C — Sortable queue:** Tackle the more stateful interaction after establishing animation ownership and release semantics.

Include Reduced Motion and interruption checks in each implementation, not as a subsequent cleanup pass. Keep changes independently reversible.

**Explicitly unverified:** Effective CSS and keyframes, mounting and focus behavior, animation API contracts, pointer-coordinate correctness, preference coverage outside the excerpts, actual usage frequency, rendering cost, frame pacing, assistive-technology behavior, and perceived responsiveness. All proposed timings and movement distances are implementation targets pending runtime evaluation, not validated outcomes. No files were modified.


## Output B

# Motion-system audit & implementation roadmap

**Recommendation:** Remove motion from the highest-frequency keyboard interaction, standardize short-lived surface transitions, and make notification feedback responsive without animating layout. Preserve the existing motion vocabulary rather than introducing a new system.

## 1. Recon summary

| Dimension | Assessment |
|---|---|
| Stack signals | React-style TSX, utility-style animation syntax, CSS custom properties, CSS keyframes, Pointer Events and an imperative animation helper. No specific motion library is established. |
| Motion locations | Shared timing tokens and popover rules in `src/styles/motion.css`; component-level CSS, inline utility classes and imperative gesture handlers elsewhere. |
| Existing conventions | `--duration-fast` (160ms), `--duration-panel` (240ms), `--ease-responsive` (`cubic-bezier(0.23, 1, 0.32, 1)`). Explicit transition properties and an 80ms Reduced Motion precedent in `src/components/Button.css`. |
| Product personality | Calm, precise, task-oriented. Motion should explain state changes, not become a recurring visual event. |
| Design authority | Preserve semantic tokens, visible focus, crisp interaction feedback and a meaningful Reduced Motion path. |
| Evidence level | Static excerpts only. Declarations are confirmed; actual rendering, lifecycle, performance and interaction outcomes are unverified. |

### Frequency map

Estimated from product context, not measured usage.

| Surface | Expected frequency | Motion policy |
|---|---|---|
| Command palette | Very high | Immediate state changes; no entrance choreography. |
| Buttons | Very high | Retain existing restrained press feedback. |
| Popovers | High | Short, interruptible, property-specific transitions. |
| Toasts | Occasional to frequent | Prompt, unobtrusive confirmation. |
| Queue sorting | Workflow-dependent | Direct tracking and predictable settling; prioritize placement accuracy. |

## 2. Vetted priority findings

Ordered by expected user impact relative to implementation effort. Locations identify supplied declarations rather than invented source line numbers.

| # | Severity | Location | Confirmed finding | Recommended action |
|---|---|---|---|---|
| 1 | **High** | `src/components/CommandPalette.tsx` | An unconditional `420ms ease-in` animation utility is attached to a likely high-frequency keyboard surface. Its relationship to `open` is unspecified. | Remove decorative animation; preserve immediate state and focus feedback. |
| 2 | **High** | `src/styles/motion.css` | `.popover` declares `transition: all 360ms ease-in`, bypassing existing timing tokens and permitting unintended property transitions. | Restrict transition properties and use the existing 160ms responsive timing. |
| 3 | **High** | `src/components/toast.css` | A 500ms ease-in entrance animates `top`, a layout-affecting property, alongside opacity. | Replace positional keyframes with a short transform/opacity entrance. |
| 4 | **Medium** | `src/components/SortableQueue.tsx` | Release uses a fixed 400-duration animation toward the nearest slot. No interruption or release-velocity handling is visible at this call site. | Inspect the animation helper and drag lifecycle before specifying a replacement. |
| 5 | **Medium** | `src/styles/motion.css`, `src/components/toast.css`, `src/components/SortableQueue.tsx` | No Reduced Motion treatment is visible in these excerpts, despite an established local precedent. Global handling remains unknown. | Verify existing coverage; provide component-specific alternatives where absent. |

**Not promoted to findings:** Center origin is only demonstrably inappropriate if the popover scales from a trigger. The queue's custom-property write is not independently evidence of expensive descendant recalculation. Neither condition is established here.

Retain `src/components/Button.css` unchanged. There is no supported reason to introduce additional decorative animation.

## 3. Implementation plans

### Plan 01 — Make command palette state changes immediate

**Priority:** High · **Scope:** One component

**Current — `src/components/CommandPalette.tsx`**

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

**Target:** No decorative entrance or exit delay. Opening, searching, selection and dismissal should not depend on animation completion.

**Conventions:** Preserve `data-open`, component composition and visible keyboard focus. The existing duration tokens are for purposeful motion; this interaction needs no replacement duration.

**Ordered steps**

1. Inspect the palette keyframes, visibility selectors, mounting behavior and animation-event consumers.
2. Confirm that visibility and focus management operate independently of the animation utility.
3. Remove the animation class, leaving the existing state attribute and children intact:

```tsx
<div data-open={open}>
  <SearchResults />
</div>
```

4. Leave shared keyframe definitions untouched unless their ownership and lack of other consumers are independently established.

**Hard boundaries:** No new timers, fades, delayed unmounting, focus-management rewrites, search changes or result stagger. Do not substitute an unverified hiding mechanism.

**Mechanical checks:** Search the component for `palette_420ms` and confirm zero matches. Confirm `data-open={open}` and `<SearchResults />` remain. Run the project's existing typecheck, lint and relevant component tests.

**Runtime/feel checks:** Open via keyboard and type immediately; verify the first character is accepted. Navigate, dismiss and reopen rapidly. Confirm visible focus, correct focus restoration, no closed-state interaction and no animation-dependent delay. Inspect at 10% animation playback for residual wrapper motion.

**Reduced Motion:** Identical immediate behavior. Open state, selection and focus must remain visually apparent.

**Source-drift stop:** Stop if the utility differs, keyframes provide essential visibility, animation events control lifecycle, or removing the class would expose closed content. Report the actual state-management dependency before proceeding.

---

### Plan 02 — Constrain and accelerate popover transitions

**Priority:** High · **Scope:** One stylesheet, subject to placement verification

**Current — `src/styles/motion.css`**

```css
.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

**Target:** Transition only intentional visual properties over 160ms using the existing responsive curve. Preserve anchoring, placement and immediate keyboard interaction.

**Conventions:** Follow `src/components/Button.css` for explicit property lists and Reduced Motion overrides. Reuse `--duration-fast` (160ms) and `--ease-responsive` (`cubic-bezier(0.23, 1, 0.32, 1)`).

**Ordered steps**

1. Inspect the actual open/closed selectors, placement mechanism and ownership of `transform`.
2. Where `transform` represents visual entrance/exit rather than positioning, replace the existing declaration with:

```css
.popover {
  transform-origin: center;
  transition:
    opacity var(--duration-fast) var(--ease-responsive),
    transform var(--duration-fast) var(--ease-responsive);
}

@media (prefers-reduced-motion: reduce) {
  .popover {
    transition: opacity 80ms var(--ease-responsive);
  }
}
```

3. If positioning owns `transform`, transition only opacity. Never interpolate placement coordinates.
4. If trigger-anchored scaling is confirmed, replace `center` with the verified placement-aware origin supplied by the positioning implementation. Otherwise retain the existing origin.
5. In reduced-motion state selectors, remove decorative displacement or scaling without removing positioning transforms.

**Hard boundaries:** No invented placement variables, new scale effects, global token changes, positioning rewrites or transition-based input locks. Do not animate focus indicators.

**Mechanical checks:** Confirm `.popover` contains no `transition: all`, `360ms` or `ease-in`. Confirm token references resolve to the existing definitions. Run configured stylesheet lint and relevant interaction tests.

**Runtime/feel checks:** Open and close repeatedly, reverse during transition, and exercise keyboard dismissal. Verify immediate focus visibility and input availability. At 10% playback, inspect anchoring near viewport edges and confirm repositioning does not travel between coordinates.

**Reduced Motion:** At most an 80ms opacity transition; no decorative spatial interpolation. State and focus feedback remain visible.

**Source-drift stop:** Stop if open/closed states, transform ownership or placement origin cannot be established, or if the existing rule intentionally transitions other required properties. Do not guess at positioning APIs.

---

### Plan 03 — Replace toast layout animation with restrained feedback

**Priority:** High · **Scope:** One component stylesheet

**Current — `src/components/toast.css`**

```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target:** A short, responsive entrance with 8px of upward starting offset and an opacity change. Final placement belongs to normal component styles, not retained animation state.

**Conventions:** Reuse `--duration-fast` (160ms), `--ease-responsive` (`cubic-bezier(0.23, 1, 0.32, 1)`) and the 80ms reduced-duration precedent from `src/components/Button.css`.

**Ordered steps**

1. Inspect toast positioning, stacking, dismissal, transform ownership and animation-event listeners.
2. Confirm the resting layout independently provides the intended final position. Preserve `top: 0` as a static declaration only if required by the existing positioning model.
3. Where the toast owns its entrance transform and supported browsers allow `@starting-style`, replace the entrance keyframes and animation declaration with:

```css
.toast {
  opacity: 1;
  transform: translateY(0);
  transition:
    opacity var(--duration-fast) var(--ease-responsive),
    transform var(--duration-fast) var(--ease-responsive);
}

@starting-style {
  .toast {
    opacity: 0;
    transform: translateY(-8px);
  }
}

@media (prefers-reduced-motion: reduce) {
  .toast {
    transition: opacity 80ms var(--ease-responsive);
  }

  @starting-style {
    .toast {
      transform: translateY(0);
    }
  }
}
```

4. Preserve existing dismissal selectors and lifecycle. Ensure normal styles remain readable if starting-style support is unavailable.
5. Remove the old keyframes only after verifying there are no other consumers.

**Hard boundaries:** No changes to notification lifetime, ordering, announcements, action buttons or dismissal semantics. Do not overwrite stack-positioning transforms, add dependencies or introduce forced layout reads.

**Mechanical checks:** Confirm no animated `top`, obsolete `toast-enter` references or `500ms ease-in` remain in scope. Verify valid CSS parsing, token resolution and existing notification tests. Check that the resting state does not require animation fill mode.

**Runtime/feel checks:** Trigger single and consecutive notifications, dismiss during entry, and exercise actionable toasts by keyboard. Verify readable feedback, stable stacking and no focus theft. At 10% playback, check the short translation and absence of an end-position snap. Use a performance trace to assess layout activity rather than assuming an improvement.

**Reduced Motion:** An 80ms opacity-only entrance with zero decorative displacement. Preserve notification content, announcements and actions.

**Source-drift stop:** Stop if stacking owns `transform`, animation completion controls dismissal, the supported-browser policy requires another entrance mechanism, or removing `forwards` changes resting placement. Resolve those dependencies before applying the replacement.

## 4. Recommended execution order

| Order | Work | Rationale |
|---|---|---|
| 1 | Command palette | Highest expected repetition; smallest potential change. |
| 2 | Popover | Establishes consistent, token-based transitions for recurring surfaces. |
| 3 | Toast | Improves feedback while eliminating an animated layout property; requires lifecycle verification. |
| Deferred | Sortable queue | Inspect `animateTo`, coordinate handling, pointer cancellation, re-grab behavior and motion preferences before prescribing gesture physics. Preserve nearest-slot accuracy. |

The three plans are independently executable. Validate each before proceeding rather than bundling unrelated motion changes.

**Explicitly unverified:** Actual interaction frequency, generated utility CSS, computed styles, component mount/unmount behavior, focus restoration, accessibility announcements, placement transforms, global Reduced Motion coverage, browser compatibility, gesture interruption and frame performance.

All verification items above are proposed acceptance checks, not completed tests. No files were modified or created.


## Output C

# Motion-system audit and implementation roadmap

**Diagnosis:** The project already has an appropriate motion vocabulary for a calm operations console. The highest-value improvement is to apply it selectively, remove unnecessary motion from frequent keyboard interactions, and preserve continuity where movement communicates state.

## 1. Recon summary

| Dimension | Assessment |
|---|---|
| Stack signals | Web UI, React-style TSX, utility-class animation syntax, CSS custom properties, transitions, keyframes, and imperative pointer handlers. The animation engine behind `animateTo` is unknown. |
| Motion locations | Shared tokens and popover rules in `src/styles/motion.css`; component-local animation in `CommandPalette.tsx`, `toast.css`, and `Button.css`; gesture-driven motion in `SortableQueue.tsx`. |
| Existing conventions | `--duration-fast` (160ms), `--duration-panel` (240ms), and `--ease-responsive` (`cubic-bezier(0.23, 1, 0.32, 1)`, a strong ease-out response). |
| Local precedent | `src/components/Button.css` demonstrates property-specific transitions, semantic tokens, restrained press feedback, and a local Reduced Motion override. Preserve it. |
| Product personality | Quiet, precise, workday-oriented. Motion should acknowledge actions and explain state changes, not demand attention. |
| Evidence level | Static excerpts and supplied design requirements only. No commit identifier, complete component lifecycle, computed styles, runtime observations, or performance measurements. |

**Frequency map — inferred from interaction purpose, not measured usage:**

- **Highest:** keyboard command access and button presses. Prefer immediate response without decorative travel.
- **Repeated:** popovers and contextual controls. Preserve the relationship between trigger and content.
- **Event-driven:** toast notifications. Communicate arrival without competing with the active task.
- **Task-dependent, continuous during use:** queue dragging. Prioritize direct tracking, interruption, and predictable placement.

## 2. Vetted priorities

Ranked by likely user impact, interaction frequency, evidence confidence, and correction cost. Priorities are prospective, not observed incident severities.

| Priority | Location | Static finding | Smallest safe correction |
|---|---|---|---|
| **P1** | `src/components/CommandPalette.tsx` | A 420ms ease-in animation is declared unconditionally on a keyboard-oriented surface. Its actual playback and effect on input are unknown. | Remove decorative wrapper animation; preserve immediate input and visible focus. |
| **P2** | `src/styles/motion.css` | `.popover` owns every transitioning property for 360ms with slow-start easing, outside the semantic timing system. | Restrict transition ownership and use fast, responsive tokens. |
| **P2** | `src/components/toast.css` | Entrance animates `top` over 500ms with ease-in and forwards fill. Positional animation presents a potential layout cost; actual cost is unmeasured. | Eliminate animated `top`; use a short, interruptible opacity entrance. |
| **P2** | Palette, popover, toast, queue excerpts | No explicit Reduced Motion handling is visible in these excerpts. Global coverage is unknown. | Verify existing coverage and provide explicit feedback-preserving behavior within each correction. |
| **P2 — investigate** | `src/components/SortableQueue.tsx` | Raw `clientY` is written during movement; release requests a 400ms nearest-slot animation. Grab-offset handling and interruption ownership are not shown. | Verify coordinate mapping, capture, and mid-settle re-grab before changing gesture mechanics. |

**Candidates deliberately set aside**

- **Popover origin:** `center` is not inherently incorrect. Trigger anchoring, scaling, placement and collision behavior must be established first.
- **Queue momentum:** nearest-slot selection may be intentional. A fling model would change reorder semantics, not merely improve animation.
- **Queue rendering cost:** writing a CSS variable does not establish expensive recalculation or dropped frames.
- **Button retuning:** the existing local precedent does not justify another timing system or a broad button migration.

## 3. Implementation plans

The following three plans cover the highest-confidence corrections. Each is independently scoped and proposed against the supplied excerpts; commit and original line numbers are unavailable. All commands and runtime checks below are **planned, not executed**.

### Plan 1 — Make command access immediate

**Priority:** P1 · **File:** `src/components/CommandPalette.tsx`

**Current block**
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

**Target:** Opening the palette must not require waiting for decorative motion. The search interaction and its visible focus should be available immediately.

**Convention:** For frequent keyboard access, no animation is preferable to introducing another duration. Preserve the existing state contract.

**Ordered implementation**

1. Inspect the `palette` keyframes, generated utility, surrounding mount logic, `data-open` selectors, focus ownership, and animation-event consumers.
2. Confirm that removal will not eliminate required visibility, positioning, dismissal, or lifecycle behavior.
3. Replace the component block with:
```tsx
export function CommandPalette({ open }: { open: boolean }) {
  return (
    <div data-open={open}>
      <SearchResults />
    </div>
  );
}
```
4. Leave unrelated keyframe definitions intact unless their ownership and lack of other consumers are independently confirmed.

**Hard boundaries:** No new dependency, replacement entrance effect, timer, focus-management rewrite, search behavior change, or modification to shared motion tokens.

**Reduced Motion:** The same immediate, non-spatial presentation applies in both preference modes. Visible content, focus indication, and result-selection feedback remain required.

**Mechanical checks**
- `rg -n 'palette_420ms|@keyframes palette|animationend|onAnimationEnd|data-open' src`
- Confirm the arbitrary animation class is absent from the component and its state attribute remains.
- Run the existing typecheck, lint, and command-palette tests identified from project scripts.

**Runtime/feel checks**
- Invoke the shortcut and type immediately; verify the first character is accepted and focus is visible.
- Exercise arrow navigation, selection, Escape, focus restoration, and rapid close/reopen.
- Verify the closed palette cannot intercept keyboard or pointer input. Repeat with Reduced Motion enabled.

**Source-drift stop:** Stop before editing if the wrapper animation now controls visibility, required positioning, focus timing, or unmount completion, or if the supplied state contract has changed.

### Plan 2 — Narrow popover transitions to intentional feedback

**Priority:** P2 · **File:** `src/styles/motion.css`

**Current block**
```css
.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

**Target:** Contextual surfaces respond promptly without accidentally animating unrelated style changes.

**Convention:** Use `--duration-fast` and `--ease-responsive`, following the property's explicit ownership pattern in `src/components/Button.css`.

**Ordered implementation**

1. Inspect all `.popover` consumers, open/closed rules, positioning transforms, and placement-dependent origin values. Establish which properties actually change.
2. Confirm opacity is an intentional state property and that no transform transition is required for the existing interaction.
3. Replace the block with this deliberately narrow transition:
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
4. Preserve the existing origin declaration as an unchanged geometry setting, not as an endorsement of centered scaling. Do not introduce scale or translation.

**Hard boundaries:** No invented state selectors or positioning variables. Do not change placement, focus traps, dismissal, collision handling, shared tokens, or unrelated component styles. If anchored scaling is required, resolve its trigger-relative origin separately before implementation.

**Reduced Motion:** Transition directly between the existing visual states without animated travel or fading. Open content and focus indication remain visible.

**Mechanical checks**
- `rg -n '\.popover|transform-origin|--duration-fast|--ease-responsive' src`
- Confirm the scoped `transition: all` and hard-coded timing are removed.
- Verify positioning declarations are unchanged; run existing CSS lint and relevant component tests.

**Runtime/feel checks**
- Inspect computed transition properties and confirm unrelated geometry and focus styles do not interpolate.
- Open, dismiss, and reopen during entry using both keyboard and pointer.
- Check available placements near viewport edges, focus visibility, Escape, and focus restoration.
- Repeat with Reduced Motion; confirm immediate state feedback without residual spatial animation.

**Source-drift stop:** Stop if the token definitions changed, `.popover` has materially different consumers, opacity is not part of its state contract, or existing transform animation is required for anchored presentation.

### Plan 3 — Replace the toast’s positional entrance with a restrained fade

**Priority:** P2 · **File:** `src/components/toast.css`

**Current block**
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target:** Make notification arrival clear without moving content across the operator’s workspace or coupling visibility to animation completion.

**Convention:** Reuse the fast duration and responsive easing. Prefer a CSS transition that can retarget an existing element rather than replaying fixed entrance keyframes.

**Ordered implementation**

1. Inspect toast positioning, mounting, stacking, dismissal, timer ownership, announcement semantics, and all consumers of `toast-enter`.
2. Confirm `top: 0` is the intended resting value, opacity belongs to this entrance, and supported browsers accept `@starting-style` or an immediate visible fallback.
3. Replace the supplied block with:
```css
.toast {
  top: 0;
  opacity: 1;
  transition: opacity var(--duration-fast) var(--ease-responsive);
}

@starting-style {
  .toast {
    opacity: 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .toast {
    transition: none;
  }
}
```
4. Keep the resting state independently visible. Browsers without starting-style support should present the notification immediately rather than waiting for JavaScript.

**Hard boundaries:** No new animation library, JavaScript entrance timer, speculative transform, stack redesign, changed notification duration, announcement change, or new exit lifecycle. Do not override independently owned positioning.

**Reduced Motion:** Show the notification immediately at its resting position. Preserve message content, existing status styling, announcement behavior, and actionable controls.

**Mechanical checks**
- `rg -n 'toast-enter|\.toast|animationend|onAnimationEnd|@starting-style' src`
- Confirm no remaining references depend on the removed keyframes, no animated `top` remains, and the resting state does not require animation fill.
- Run existing CSS lint, toast tests, and the supported CSS build pipeline.

**Runtime/feel checks**
- Test single, consecutive, stacked, and long-message notifications while typing elsewhere.
- Dismiss during entry and trigger another notification; check for flashes, stale visibility, layout displacement, or focus theft.
- Verify action availability, announcement behavior, and unchanged dismissal timing in both motion modes.
- Inspect a performance trace before making any claim about layout savings or frame pacing.

**Source-drift stop:** Stop if `top` is controlled by stacking or placement logic, the keyframes have other consumers, animation completion drives lifecycle events, or the existing CSS pipeline cannot safely support the proposed progressive enhancement.

## 4. Execution order and remaining uncertainty

1. **Command palette:** highest likely repetition and smallest corrective change.
2. **Popover:** establish consistent transition ownership using existing tokens.
3. **Toast:** remove positional entrance animation after confirming lifecycle and positioning ownership.

Apply and validate each change independently. Keep rollback local to its original block; do not combine these corrections with a token migration.

**Queue follow-up — evidence required before implementation:** Inspect pointer-down capture, grab offset, coordinate conversion, cancellation, the `--drag-y` consumer, and `animateTo`’s interruption API. Test off-center grabs, movement outside bounds, rapid reversals, and re-grabbing mid-settle. A correction must start from the displayed position, retain direct tracking, and preserve `nearestSlot(currentY)` and the existing release response unless evidence authorizes a change. Reduced Motion should retain direct dragging and communicate the final slot without unnecessary settling travel.

**Explicitly unverified:** actual interaction frequency, animation playback, computed styles, perceived responsiveness, keyboard focus behavior, assistive-technology announcements, interruption continuity, global Reduced Motion coverage, browser compatibility, and rendering performance.

**Status:** Static audit complete; all implementation and runtime acceptance checks remain pending. No files changed.
