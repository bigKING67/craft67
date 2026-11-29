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

## 1. Recon summary

- **Stack signals:** React/TSX, CSS transitions/keyframes, an arbitrary-value animation utility, and imperative pointer handlers. The utility framework and `animateTo` implementation are not identified.
- **Motion locations:** shared tokens and popover styling in `src/styles/motion.css`; palette animation in `src/components/CommandPalette.tsx`; toast keyframes in `src/components/toast.css`; gesture handling in `src/components/SortableQueue.tsx`.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. `src/components/Button.css` correctly uses explicit properties, semantic tokens, subtle press feedback, and an 80ms Reduced Motion override. Preserve it.
- **Product personality:** calm, crisp, workday tooling. Prefer immediate keyboard responses and short causal transitions; avoid decorative entrances, stagger, and bounce.
- **Frequency map — inferred, not measured:** palette and buttons likely high-frequency; popovers recurring; toasts event-driven; queue sorting task-dependent. Actual daily counts are unknown.
- **Evidence level:** supplied static excerpts only. Findings concern declarations and visible control flow—not observed latency, frame drops, focus failures, or complete accessibility behavior. No additional project files were inspected.

## 2. Vetted priorities

Priority reflects likely leverage in this product, not measured runtime severity.

| # | Priority | Location | Supported finding | Recommended action |
|---|---|---|---|---|
| 1 | P1 | `src/components/CommandPalette.tsx` | Declares a 420ms `ease-in` animation on a keyboard-centric surface. The class is unconditional; actual playback depends on unseen keyframes and lifecycle. | Remove palette motion; make open/close and input availability immediate. |
| 2 | P1 | `src/styles/motion.css` | `.popover` uses `transition: all 360ms ease-in`, bypassing existing tokens and potentially transitioning unrelated properties. | Limit transitions to intended visual properties; use the 160ms responsive tokens. |
| 3 | P1 | `src/components/toast.css` | Entrance animates `top` for 500ms with `ease-in`. Whether `top` affects layout here depends on unseen positioning. | Replace positional animation with transform/opacity and shorten to 160ms. |
| 4 | P2 | `src/components/SortableQueue.tsx` | Release requests a fixed 400ms settle. The excerpt does not establish cancellation, coordinate conversion, or velocity handling. | Specify a short, interruptible settle and verify the underlying animation contract before implementation. |
| 5 | P2 | Palette, popover, toast, queue excerpts | No local Reduced Motion path is shown for these surfaces; only the button demonstrates one. A global override may exist. | Inspect existing coverage, then provide explicit non-spatial feedback paths without suppressing state or focus. |

**Not promoted to findings:** centered popover origin is wrong only if a trigger-anchored scale is actually used. The custom-property drag write alone does not establish descendant invalidation or a performance defect. There is no evidence supporting additional decorative motion.

## 3. Implementation plans

### Plan A — Make command-palette interaction immediate

**Scope/current evidence — `src/components/CommandPalette.tsx`:**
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

**Target behavior:** no entrance, exit, or result-row animation for palette interaction. Opening, typing, navigation, selection, and closing must not wait for motion.

**Project conventions:** respect `DESIGN.md` requirements for crisp response, visible focus, and preserved feedback. The token-based button in `src/components/Button.css` remains unchanged; a frequent keyboard surface need not animate simply because tokens exist.

**Ordered steps**
1. Inspect the complete component, its open-state visibility rules, the `palette` keyframes, and existing focus/lifecycle handling.
2. Remove `className="animate-[palette_420ms_ease-in_both]"`; retain `data-open={open}` and `SearchResults`.
3. Ensure existing open/closed visibility does not depend on the removed animation or its fill mode. If it does, stop and obtain a narrowly scoped visibility/lifecycle amendment before editing.
4. Preserve immediate focus entry, focus return, Escape handling, and result updates. Do not add timers or animation-completion dependencies.

**Hard boundaries:** no search, ranking, shortcut, markup, or focus-model redesign. No dependencies. Do not delete shared keyframes without checking all consumers.

**Mechanical checks:** verify the palette utility is absent; inspect remaining palette animation/transition rules; run the project's declared typecheck and relevant tests after discovering their actual commands. Test that closing leaves no interactive hidden palette.

**Runtime/feel checks — to perform:** repeatedly open, type immediately, navigate results, select, and press Escape. Confirm no delayed input, replayed entrance, hidden focus target, or stale result transition; verify focus returns correctly.

**Reduced Motion:** identical immediate behavior. Visible focus, selected-result styling, and open/closed state remain feedback; no replacement fade is required.

**Source-drift stop:** stop if the component differs materially from this excerpt, the animation controls visibility, or focus/unmount logic depends on animation completion. Do not infer missing behavior.

### Plan B — Normalize popover and toast entrances

**Scope/current evidence — `src/styles/motion.css`:**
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

**Current evidence — `src/components/toast.css`:**
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target behavior:** popovers respond over 160ms using explicit properties; toasts enter over 160ms from `translateY(-24px)` to `translateY(0)` with opacity `0 → 1`. No added dismissal delay or decorative scaling.

**Project conventions:** reuse `--duration-fast` and `--ease-responsive` exactly; leave `--duration-panel` unchanged. Follow `src/components/Button.css`'s explicit-property transition and local Reduced Motion pattern, including its established 80ms duration.

**Ordered steps**
1. Inspect popover open/closed states, positioning transforms, toast positioning, and existing Reduced Motion overrides. Confirm shared tokens reach both surfaces.
2. Replace the popover declaration with:
   ```css
   transition: transform var(--duration-fast) var(--ease-responsive),
               opacity var(--duration-fast) var(--ease-responsive);
   ```
   Retain existing endpoints. If only opacity changes, omit `transform`; do not invent movement.
3. Leave `transform-origin: center` unchanged unless inspection confirms trigger-anchored scaling. In that case, use the positioning system's verified origin value; stop for an amendment if none exists.
4. Replace toast keyframe `top` declarations with `transform: translateY(-24px)` and `transform: translateY(0)`. Set animation to `toast-enter var(--duration-fast) var(--ease-responsive) forwards`.
5. Preserve the toast's final static position: if the keyframe currently supplies its only `top: 0`, move that value to its base rule. Do not overwrite another transform or stack-positioning animation.
6. Add local Reduced Motion overrides: popover opacity-only transition at `80ms var(--ease-responsive)` with spatial animation disabled; toast opacity-only keyframes at `80ms var(--ease-responsive)`. Keep static positioning transforms intact.

**Hard boundaries:** only these two files unless an amendment is approved. No positioning-system replacement, new library, toast lifetime changes, or unrelated token/button edits. Retain one-shot toast keyframes only if they are genuinely entrance-only; do not apply them to stack reordering.

**Mechanical checks:** confirm removal of `transition: all`, animated `top`, and the 360/500ms `ease-in` declarations in these rules. Verify Reduced Motion rules win in the cascade. Run declared CSS checks/build and relevant component tests; inspect transform ownership and keyframe consumers.

**Runtime/feel checks — to perform:** open/close popovers rapidly, resize/reposition them, and test keyboard focus. Trigger multiple toasts, dismiss during entry, and check stacking. At normal and slowed playback, confirm no position snap, transform collision, replay on unrelated updates, or blocked interaction.

**Reduced Motion:** no animated spatial change; retain the short opacity response and all messages, actions, and focus indicators. Validate preference changes while surfaces are open.

**Source-drift stop:** stop if either selector/keyframe has materially changed, positioning owns the same transform, existing toast reuse requires retargetable motion, or visibility depends on an unaccounted animation. Revise the plan rather than composing transforms blindly.

### Plan C — Make queue release short and safely interruptible

**Scope/current evidence — `src/components/SortableQueue.tsx`:**
```tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}

function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

**Target behavior:** direct pointer tracking remains unsmoothed. Release settles from the currently rendered position to the nearest slot over **160ms**, using `cubic-bezier(0.23, 1, 0.32, 1)`, with no bounce. A new drag immediately takes control from the current visual position.

**Project conventions:** derive settle timing/easing from the existing `--duration-fast` and `--ease-responsive` through the project's existing JS/token bridge, if present. Do not introduce parallel timing tokens. Preserve visible focus and existing reorder feedback.

**Ordered steps**
1. Inspect `animateTo`, `currentY`, pointer-down/cancel handlers, the `--drag-y` consumer, coordinate conversion, and reorder commit timing. Establish duration units, easing support, animation ownership, and cancellation semantics.
2. Confirm pointer coordinates and slot coordinates share a coordinate space after scroll and grab-offset handling. Do not change the custom-property write solely on a presumed performance benefit.
3. Replace the 400ms settle with the verified API equivalent of 160ms and the responsive curve. Keep order commitment independent of visual completion; prevent duplicate commits.
4. On a new pointer-down during settlement, capture the current rendered position, cancel the old settle, and initialize the next drag from that position. Prevent stale completion callbacks from overwriting the new drag.
5. Preserve existing pointer capture/cancel cleanup. Add tests for rapid release/re-grab and canceled gestures; do not add velocity or spring behavior without a separately approved interaction change.
6. Use the existing motion-preference subscription. Under Reduced Motion, cancel settlement and place the item directly in its destination; retain direct user-controlled tracking.

**Hard boundaries:** this file only unless review identifies a required helper change and approves its exact path. No new animation dependency, drag-system rewrite, reorder algorithm change, or guessed `animateTo` options. Keyboard reordering must not acquire a new delay.

**Mechanical checks:** test the duration/easing adapter, cancellation, stale callbacks, coordinate consistency, and exactly-once order commitment. Test Reduced Motion at release and during settlement. Run declared typecheck and queue tests.

**Runtime/feel checks — to perform:** drag slowly and quickly, release between slots, re-grab mid-settle, scroll during dragging, and cancel outside the queue. Confirm no pickup jump, old-target pullback, overshoot, or delayed keyboard reorder. Verify destination/focus feedback remains clear with Reduced Motion.

**Reduced Motion:** no automatic settle travel. Final placement, selection/focus, and existing reorder announcements remain immediate; a preference change cancels active automatic motion.

**Source-drift stop:** stop if the excerpt has changed, `animateTo` lacks interruption/easing support, its units cannot be established, coordinates are inconsistent, or shared helpers require edits. Report the missing contract and revise this plan before implementation.

## 4. Execution order and unverified states

1. **Plan A:** highest likely throughput benefit and smallest intended change.
2. **Plan B:** consolidate passive surface motion using existing conventions.
3. **Plan C:** inspect the gesture contract first; implement only after its prerequisites are confirmed.

The plans do not require one another to land. No files were edited and no plans were written to disk.

**Explicitly unverified:** actual animation playback; palette keyframes and mount behavior; computed styles/token availability; popover anchoring; toast positioning, reuse, and stacking; drag coordinate/animation contracts; global Reduced Motion coverage; focus and accessibility semantics; browser support; frame performance; device behavior; user frequency and perceived feel. All runtime checks above are proposed acceptance checks, not completed validation.


## Output B

## 1. Recon summary

- **Stack signals:** TSX components, CSS custom properties and keyframes, plus utility-style arbitrary animation syntax. The snippets do not establish the framework version or animation library.
- **Motion locations:** shared motion styles, component CSS, a command-palette class, and imperative pointer/release handling.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive`. The button demonstrates explicit-property transitions, restrained movement, and an 80ms Reduced Motion override.
- **Authority:** `DESIGN.md` requires crisp motion, semantic tokens, visible focus, and Reduced Motion feedback.
- **Product personality:** calm, precise, interruption-light. Motion should explain changes, not delay commands or compete with sustained keyboard work.
- **Frequency map — planning assumptions, not measurements:** palette and popovers are recurring interactions; toasts are event-driven and potentially bursty; dragging updates continuously during a gesture, with one settle per release.
- **Evidence level:** static excerpts only. Timing and property declarations are observable; rendered effects, interaction correctness, performance, and accessibility outcomes are unverified.

## 2. Vetted priorities

| Priority | Finding supported by excerpts | Why address it | Scope |
|---|---|---|---|
| P1 | Palette declares `420ms ease-in`; `open` sets an attribute but does not visibly gate animation in this excerpt. | The timing diverges from shared conventions. Opening/reopening and closed-state behavior need explicit contracts. No claim that these currently fail. | Plan 1 |
| P1 | Popover uses `transition: all 360ms ease-in` and a centered origin. | `all` permits unintended properties to animate; timing is outside the existing tokens. Origin should reflect the actual anchor if scaling remains. | Plan 1 |
| P1 | Drag release requests a fixed 400ms settle; pointer movement writes raw `clientY`. | Release timing diverges from tokens. Coordinate consumption, interruption, and keyboard equivalence require inspection before changing behavior. | Plan 3 |
| P2 | Toast animates `top` and opacity for 500ms with `ease-in`. | Replace positional-property animation with bounded transform motion and faster feedback. Actual layout/paint cost is not established. | Plan 2 |
| P1, cross-cutting | Only the button excerpt shows Reduced Motion handling. | Each changed surface needs an explicit reduced path. This is an evidence gap, not proof that global coverage is absent. | All plans |

## 3. Implementation plans

### Plan 1 — Normalize palette and popover state transitions

**Files and exact current excerpts**

`src/styles/motion.css`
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

`src/components/CommandPalette.tsx`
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

**Target behavior and conventions**
- Palette entrance: opacity plus at most 4px vertical translation, using `--duration-fast` and `--ease-responsive`.
- Popover entrance: opacity plus at most 4px translation from the anchored direction; avoid adding scale. Transition only the intended properties.
- Closing must disable interaction immediately; any retained visual exit must not delay focus restoration or subsequent commands.
- Preserve semantic tokens, existing positioning ownership, and visible keyboard focus.

**Ordered steps**
1. Read the full files and trace palette keyframes, `data-open` selectors, mounting, portal/overlay logic, focus management, and popover positioning.
2. Establish which layer owns presence and closed-state semantics. Keep a single owner; do not introduce a second visibility system.
3. Replace the palette’s literal animation class with state-driven motion in the established styling system. Animate entry only when opening; do not replay on result updates.
4. Replace the popover’s `all` transition with explicit opacity/transform transitions using the existing fast/easing tokens.
5. Preserve any positioning transform: use an existing inner visual layer or another supported composition mechanism rather than overwrite it.
6. Add Reduced Motion overrides and focused state-transition tests.

**Hard boundaries:** no token-value changes, search debounce, command execution delay, overlay redesign, or speculative focus rewrite. Do not add exit-presence infrastructure solely for decoration.

**Mechanical checks:** existing lint/type/build checks; verify the old palette literal and popover `all` declaration are gone; inspect generated CSS and selector precedence; test open → close → reopen and result updates without animation replay. Assert closed content is not keyboard-interactive under the established presence model.

**Runtime/feel checks — future:** rapid keyboard invocation, Escape, focus return, command activation during entrance, anchored placement, and reopen during an unfinished transition. Confirm motion does not gate input.

**Reduced Motion:** remove translation; use an 80ms opacity-only change or immediate visibility when required by presence handling. Keep focus and open/closed feedback; follow an existing reduced-duration token if one is found.

**Source-drift stop:** stop and re-scope if full-file inspection reveals different motion definitions, competing visibility owners, positioning-transform conflicts, or missing focus/closed-state infrastructure that cannot be preserved with a local change.

### Plan 2 — Make toast arrival short and non-displacing

**File and exact current excerpt**

`src/components/toast.css`
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target behavior and conventions**
- Enter from `translateY(-8px)` and opacity 0 to the established resting transform and opacity 1.
- Use `--duration-fast` and `--ease-responsive`; final placement must come from base layout, not animation fill.
- Keep notification feedback legible without extending display lifetime or stealing focus.

**Ordered steps**
1. Inspect the complete toast styles and rendering owner for positioning, transform usage, stacking, entrance triggers, dismissal, and existing reduced rules.
2. Establish the current resting position in base styles; do not assume removing the animated `top: 0` preserves it.
3. Replace `top` keyframes with transform/opacity keyframes. If transform already has an owner, use the established composition or inner-layer pattern.
4. Replace literal duration/easing with the shared tokens. Ensure base styles represent the fully visible state so animation completion is not required for visibility.
5. Add reduced keyframes and tests for insertion, rerender, and removal behavior.

**Hard boundaries:** no changes to notification order, dwell timers, live-region semantics, dismissal actions, or stack-reflow policy. Do not add reflow animation or assert compositor execution.

**Mechanical checks:** confirm entrance keyframes no longer animate `top`; verify resting positioning and transform composition; run existing style/build checks; test that ordinary rerenders do not restart arrival.

**Runtime/feel checks — future:** single arrival, bursts, multiline content, dismissal during arrival, and action-button focus. Inspect for flashes, overlap, or obscured controls without assuming those defects currently exist.

**Reduced Motion:** opacity-only entrance at 80ms, with no translated start position. Preserve message visibility, announcements, and existing timers.

**Source-drift stop:** stop if `top` controls essential placement, transforms drive stack positioning, or another renderer owns entrance timing; revise the change around that ownership before implementation.

### Plan 3 — Preserve direct drag tracking; shorten and interrupt release settling

**File and exact current excerpt**

`src/components/SortableQueue.tsx`
```tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}

function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

**Target behavior and conventions**
- Pointer tracking remains immediate, without easing or added smoothing.
- Release settles to the chosen slot using `--duration-fast` and the responsive easing, translated through the actual animation API.
- A new gesture cancels or retargets settling from the current visual position without a jump.
- Logical order and keyboard feedback must not wait for decorative animation completion.

**Ordered steps**
1. Trace `--drag-y`, `currentY`, coordinate conversion, slot calculation, `animateTo` units/easing/cancellation, and reorder commit ownership.
2. Verify how the latest pointer position reaches release logic. Preserve the existing coordinate contract; raw `clientY` alone does not establish a defect.
3. Locate an existing JS token bridge. Reuse it; otherwise introduce the smallest local resolver for the existing CSS tokens, converting units for the confirmed API rather than duplicating a literal 160.
4. Replace the fixed release duration and map the easing correctly. Ensure no transition smooths active pointer tracking.
5. Add interruption handling using the existing controller API. Preserve commit ordering, pointer cancellation, and cleanup.
6. Audit the existing keyboard reorder path and preserve equivalent destination feedback. If absent, scope that accessibility work explicitly rather than inventing shortcuts in this motion patch.

**Hard boundaries:** no changes to sorting rules, slot thresholds, pointer coordinates, autoscroll, persistence, or gesture activation without separate evidence. No new animation dependency.

**Mechanical checks:** existing type/lint/tests; token-unit and easing conversion tests; release uses the latest position; cancel/re-grab leaves no stale completion callback; reorder commits once; cleanup prevents animation updates after teardown.

**Runtime/feel checks — future:** short/long moves, scrolling while dragging, release outside the queue, cancellation, immediate re-grab, and keyboard reorder with visible focus. Confirm direct tracking and no post-release input lock.

**Reduced Motion:** keep direct pointer-following feedback; snap to the destination without animated settling. Preserve insertion indicators, logical-order feedback, focus, and existing announcements. Test preference changes during an active settle.

**Source-drift stop:** stop if animation units, coordinate ownership, cancellation, or commit timing differ from the assumed contract; do not patch `400` in isolation.

## 4. Recommended execution order and unverified states

1. **Inspect ownership and existing reduced rules first**, without broadening the implementation scope.
2. **Plan 1:** normalize the highest-frequency command surfaces and their state contracts.
3. **Plan 2:** apply the small, isolated toast improvement.
4. **Plan 3:** implement after coordinate, animation, and reorder ownership are understood.
5. Run mechanical checks, then the proposed runtime checks in normal and Reduced Motion modes.

**Explicitly unverified:** actual animation playback, palette keyframes, generated utility CSS, mounting/presence behavior, focus trapping/restoration, announcement behavior, popover anchoring, toast positioning/stacking, drag coordinate correctness, keyboard sorting, animation-library semantics, frame performance, and device/browser feel. No files were edited and no runtime validation was performed.


## Output C

## 1. Recon summary

**Reading this as a calm desktop operations console for keyboard-heavy operators: motion should explain state changes, never gate the next action.**

- **Stack signals:** React-style TSX, CSS transitions/keyframes/custom properties, a utility-style arbitrary animation class, and an imperative `animateTo` call. The utility compiler and animation library are unknown.
- **Motion locations:** shared tokens and popovers in `src/styles/motion.css`; palette entry in `src/components/CommandPalette.tsx`; toast entry in `src/components/toast.css`; drag/release logic in `src/components/SortableQueue.tsx`.
- **Conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. That curve is strongly ease-out-like, not ease-in-out.
- **Correct local precedent:** `src/components/Button.css` scopes its transition to `transform`, uses existing tokens, and provides an 80ms Reduced Motion branch. Preserve it; do not interpret its small press response as approval for shortened large-travel animations.
- **Personality:** crisp, restrained, causal; no decorative bounce, stagger, or delayed interactivity.
- **Frequency map—inferred, not measured:** button presses and palette use are likely frequent; popovers recur during work; toast frequency is event-dependent; queue dragging is episodic but continuous while active.
- **Evidence level:** supplied static excerpts only. No full-file inspection, commit identity, runtime behavior, computed styles, performance measurements, or accessibility validation.

## 2. Vetted priorities

Priorities indicate implementation attention, not demonstrated runtime severity. No P0 is established.

| ID / priority | Static evidence | Finding and smallest safe correction | Unknown / required acceptance |
|---|---|---|---|
| F1 / P1 | Palette: `animate-[palette_420ms_ease-in_both]`; `open` appears only as `data-open` | High-frequency entry uses a long, slow-starting local animation. Bind motion explicitly to open/close state and use the fast token without delaying input. | Keyframes, external selectors, mounting, and focus ownership unknown; verify immediate typing, Escape, and rapid reversal. |
| F2 / P1 investigation | Queue writes raw `event.clientY`; release calls `animateTo(nearestSlot(currentY), { duration: 400 })` | Coordinate continuity, latest release position, and interruption cannot be established. Audit ownership before reducing settle duration. | Capture, grab offset, CSS consumer, velocity support, and cancellation unknown; demonstrate 1:1 tracking and jump-free re-grab. |
| F3 / P2 | Popover: `transform-origin: center; transition: all 360ms ease-in` | Broad property ownership and off-token slow-start timing. Restrict properties and use fast/responsive tokens; derive origin from placement if anchored. | Actual changed properties and placement unknown; inspect computed transitions and every supported placement. |
| F4 / P2 | Toast animates `top: -24px → 0` over `500ms ease-in forwards` | Layout-property animation is a risk, not proof of dropped frames. Preserve the final position using transform/opacity and panel/responsive tokens. | Positioning mode, transform ownership, stacking, and measured cost unknown; verify stable layout and repeated arrivals. |
| F5 / P2 | Only the button excerpt includes Reduced Motion handling | Coverage for the other surfaces is not demonstrated. Add explicit local branches where absent, preserving feedback and lifecycle completion. | Global overrides may already exist; verify effective styles and JS preference handling, not just source matches. |

**Vetted out:** center origin is not inherently wrong for a centered surface; `transition: all` does not prove layout work; transforms do not guarantee compositing; raw pointer coordinates do not prove a jump without the consuming CSS. No library migration or momentum-based reorder change is justified.

## 3. Implementation plans

All plans are proposed, not executed. Before each, inspect the complete cited files and applicable authority; use established test scripts rather than guessing package-manager commands.

### Plan A — State-owned palette and popover motion
**Covers:** F1, F3, relevant F5. **Evidence:** static excerpts; baseline commit unavailable.

**Exact paths/current excerpts**
- `src/styles/motion.css`: `--duration-fast: 160ms;`, `--duration-panel: 240ms;`, `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1);`
- Same file: `.popover { transform-origin: center; transition: all 360ms ease-in; }`
- `src/components/CommandPalette.tsx`:
  ```tsx
  <div
    data-open={open}
    className="animate-[palette_420ms_ease-in_both]"
  >
    <SearchResults />
  </div>
  ```

**Target and conventions:** explicit state-driven, interruptible feedback; 160ms normal transitions using `--ease-responsive`. Input and focus become available immediately, not after animation. Keep existing semantic tokens and visible focus.

**Ordered steps**
1. Locate `palette` keyframes, all `data-open` selectors, palette presence/focus ownership, and popover placement metadata. Record which properties change and who owns transforms.
2. Replace the palette’s unconditional animation class with a stable component selector; define its state styles in `src/styles/motion.css`. Use opacity-only entry/exit to minimize repeated keyboard-use motion.
3. Use CSS transitions between current presentation and target state; avoid remounting solely to replay entry. Retain the existing presence owner; if none supports exit, close immediately rather than introducing an animation-dependent unmount system.
4. Scope popover transitions to opacity and, only where existing states require it, transform. Use fast/responsive tokens; leave layout, dimensions, and positioning unanimated.
5. For anchored popovers, obtain origin from the existing placement mechanism; retain center for genuinely centered surfaces. If placement information is unavailable, use opacity-only motion rather than inventing a trigger relationship.
6. Keep closed content out of hit testing and keyboard navigation through the existing visibility/presence contract. On close, preserve existing focus restoration without waiting for visual exit.

**Reduced Motion:** remove popover scale/translation interpolation; palette and popover use opacity-only feedback at 80ms, following the local short-feedback precedent. Final positioning remains intact. Do not disable state updates or focus cues.

**Hard boundaries:** edit only these two files unless an additional state owner is explicitly approved. No dependency changes, token redefinition, new animation framework, search behavior changes, or edits to `src/components/Button.css`.

**Mechanical checks:** targeted type/lint/tests; assert state transitions and hidden-state interactivity; verify removal of the arbitrary 420ms animation and popover `transition: all`; check both preference branches and cleanup without relying exclusively on transition events.

**Runtime/feel checks:** repeated open/close/reopen, immediate typing, Enter selection, Escape, focus return, visible focus, placement flips, and Reduced Motion. Accept only if transitions never gate input and reversals do not visibly jump.

**Source-drift stop:** stop if token values/meaning, cited class or selector, `open` contract, placement API, or presence/focus ownership differs materially from these assumptions. Reconcile scope before editing.

### Plan B — Toast entry without layout-property interpolation
**Covers:** F4 and relevant F5. **Evidence:** static excerpt; baseline commit unavailable.

**Exact path/current excerpt — `src/components/toast.css`**
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}
.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target and conventions:** preserve the toast’s final geometry and immediate message/action availability; normal entry uses `translateY(-24px) → translateY(0)` plus opacity over `--duration-panel` with `--ease-responsive`.

**Ordered steps**
1. Inspect positioning, stack layout, existing transforms, entrance ownership, dismissal, and announcement timing. Determine whether the current `top` values actually affect positioning.
2. Move the final positioned value into the static style only if necessary to preserve current geometry; do not add positioning or indiscriminately set `top: 0`.
3. Replace keyframe `top` interpolation with translation and opacity, retaining the existing 24px travel. Confirm no competing transform owner; stop for a composition decision if there is one.
4. Replace 500ms/ease-in with panel/responsive tokens. Put final opacity/transform in the base state so correctness does not depend on `forwards`.
5. Add a separate opacity-only Reduced Motion entry. Keep arrival, dismissal, and stack mutation logically independent of animation completion.

**Reduced Motion:** no entrance translation; use an 80ms fade, with static final position and unchanged message/action feedback.

**Hard boundaries:** edit only `src/components/toast.css`; no queue policy, auto-dismiss duration, announcement semantics, DOM restructuring, dependency changes, or changes to button behavior. Expand scope explicitly if lifecycle code requires repair.

**Mechanical checks:** CSS lint/build through existing scripts; confirm keyframes no longer animate `top`; verify token resolution, final-state styles, Reduced Motion override precedence, and absence of transform collisions.

**Runtime/feel checks:** single and burst arrivals, long messages, actionable toasts, dismissal during entry, stack reflow, and preference changes. Check announcement timing and focus visibility; measure layout/frame behavior before claiming a performance improvement.

**Source-drift stop:** stop if the keyframe is shared unexpectedly, positioning differs from the inspected contract, another transform/animation owns the toast, or lifecycle logic depends on the current name/duration/fill mode.

### Plan C — Queue continuity first, release tuning second
**Covers:** F2 and relevant F5. **Evidence:** static excerpt; implementation is gated on animation API inspection.

**Exact path/current excerpt — `src/components/SortableQueue.tsx`**
```tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}

function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

**Target and conventions:** direct 1:1 manipulation, preserved grab offset, immediate interruption, and restrained settling. Preserve `nearestSlot(currentY)` target semantics; do not replace nearest-position reorder with momentum targeting.

**Ordered steps**
1. Trace `--drag-y`, `currentY`, pointer-down/cancel handlers, scroll coordinates, ordering commits, and `animateTo` implementation. Establish one presentation-position owner and document CSS-pixel coordinate space.
2. Ensure pointer capture and grab-offset preservation; convert viewport coordinates consistently if the consumer expects local translation. Store the latest position synchronously so release cannot use stale render state.
3. On re-grab, read the current displayed position before cancelling the settle. Continue from there; handle pointer cancellation, capture loss, and unmount without leaving a stuck dragging state.
4. Sample a short position/time history using monotonic timestamps; compute release velocity in CSS px/s. Preserve nearest-current-position selection and valid slot bounds.
5. Inspect API support for current position, cancellation, and initial velocity. Where supported, pass bounded measured velocity in its documented units and use a non-bouncing settle. If unsupported, stop for an explicit API adaptation decision—do not invent options or silently substitute a library.
6. For a duration-based API that satisfies continuity, start with the existing panel token’s 240ms through the established JS token bridge; do not duplicate a magic number. Validate before replacing the current 400ms behavior.

**Projection checkpoint:** a candidate endpoint is `clamp(position + velocity × horizonSeconds, validBounds)`, with a bounded, explicitly approved horizon. It is **not** a production target selector here; momentum-based slot selection requires separate authorization. Velocity handoff does not require changing slot semantics.

**Reduced Motion:** retain essential direct tracking; remove autonomous release travel and overshoot by committing immediately to the nearest slot. Preserve static insertion/selection feedback and existing reorder announcements. Preference changes during settling cancel motion and commit coherently.

**Hard boundaries:** start in `src/components/SortableQueue.tsx`; no reorder algorithm, persistence, keyboard command, threshold, or dependency changes. Approve any CSS-consumer or animation-helper edits separately. No spring migration or momentum targeting by default.

**Mechanical checks:** targeted types/lint/tests; cover coordinate conversion, latest-position release, slot bounds, cancellation, rapid re-grab, cleanup, preference changes, and unchanged keyboard reorder results.

**Runtime/feel checks:** grab at different offsets, drag beyond bounds, scroll during drag, release between slots, reverse quickly, re-grab mid-settle, and cancel. Check existing keyboard reorder/focus behavior; report pointer feel and frame pacing only after observation.

**Source-drift stop:** stop if `--drag-y` units/consumer, `currentY` ownership, `nearestSlot` semantics, or `animateTo` signature differs from the inspected baseline; missing presentation/cancellation/velocity capabilities also block the proposed continuity implementation.

## 4. Execution order and unverified states

1. **Plan A first:** highest likely keyboard-use leverage and shared timing consistency.
2. **Plan C investigation next:** resolve coordinate and animation ownership before cosmetic duration edits.
3. **Plan B:** bounded CSS correction; then finish Plan C once its API gate is resolved.

**Explicitly unverified:** effective global overrides; actual open/closed and mount behavior; focus restoration and hidden-state accessibility; toast positioning/announcements; drag capture, cancellation, velocity, and keyboard parity; Reduced Motion at startup and during interaction; smoothness, frame pacing, and measured performance. No files were changed, no plans were written to disk, and no browser/device validation was performed.
