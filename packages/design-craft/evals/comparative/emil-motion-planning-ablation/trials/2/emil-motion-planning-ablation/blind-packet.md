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

- **Stack signals:** React-style TSX, CSS transitions/keyframes, and a utility-style arbitrary animation class. The utility compiler and `animateTo` implementation are unknown; no motion library is established.
- **Motion locations:** shared tokens and popover rules in `src/styles/motion.css`; palette animation in `src/components/CommandPalette.tsx`; toast keyframes in `src/components/toast.css`; gesture logic in `src/components/SortableQueue.tsx`.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. `src/components/Button.css` demonstrates explicit-property transitions, restrained press feedback, and an 80ms Reduced Motion override. Preserve it.
- **Authority/personality:** `DESIGN.md` requires crisp, token-based motion, visible focus, and preserved feedback under Reduced Motion. This console needs immediate keyboard response and quiet state continuity—not decorative entrances.
- **Frequency map — inferred, not measured:** palette and buttons are likely high-frequency; popovers recurring; toast frequency workload-dependent; sorting task-dependent, with continuous updates during each drag.
- **Evidence level:** static excerpts only. Declarations are confirmed; effective styles, mounting behavior, timing experienced by users, rendering cost, and accessibility behavior are not.

## 2. Vetted priorities

Priority reflects expected leverage, not measured runtime severity. Locations use selectors/functions because file line numbers were not supplied.

| Priority | Location | Confirmed evidence and bounded concern | Recommendation |
|---|---|---|---|
| P1 | `src/components/CommandPalette.tsx` — root class | Declares `palette_420ms_ease-in_both`, without an animation condition tied to `open`. Effective keyframes and replay behavior are unknown. A long entrance is a poor fit for frequent keyboard access. | Remove palette motion; keep state and focus changes immediate. Plan 1. |
| P1 | `src/styles/motion.css` — `.popover` | `transition: all 360ms ease-in` bypasses available tokens and can animate unintended changed properties. Actual affected properties are unknown. | Explicit property list, 160ms responsive easing. Plan 1. |
| P2 | `src/components/toast.css` — `toast-enter` | Animates `top` for 500ms with `ease-in`. Positional rendering work depends on positioning; dropped frames are not established. | Use transform/opacity and 240ms responsive easing. Plan 2. |
| P2 | `src/components/SortableQueue.tsx` — pointer handlers | Writes viewport `clientY` to a CSS variable and requests a 400-duration settle. Units, consumers, coordinate conversion, cancellation, and velocity handling are unseen. | Trace ownership first; ensure direct tracking and interruptible settling. Plan 3. |
| P2 | Palette, popover, toast, queue excerpts | No Reduced Motion branches are shown for these surfaces. This does **not** establish their absence elsewhere. | Verify existing coverage, then implement scoped equivalents in each plan. |

**Not promoted to findings:** centered popover origin is only wrong if an anchored surface actually scales; inherited-variable fan-out requires inspecting consumers; missing focus behavior cannot be inferred from these excerpts. No additive animation is justified by the supplied evidence.

## 3. Implementation plans

### Plan 1 — Make command access immediate; constrain popover transitions

**Scope/current excerpts**

`src/components/CommandPalette.tsx`:
```tsx
<div
  data-open={open}
  className="animate-[palette_420ms_ease-in_both]"
>
  <SearchResults />
</div>
```

`src/styles/motion.css`:
```css
.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

**Target and conventions**
- Palette opens/closes without decorative animation, regardless of input modality; typing, navigation, and focus never wait for motion.
- Popovers retain existing endpoint geometry but transition only opacity and any verified, motion-owned transform.
- Follow `src/components/Button.css`: explicit properties with `var(--duration-fast)` and `var(--ease-responsive)`—160ms and `cubic-bezier(0.23, 1, 0.32, 1)`.
- No token renaming or changes to the 240ms panel token.

**Ordered steps**
1. Inspect palette keyframes, state selectors, focus ownership, and animation-event dependencies. Inspect popover positioning and transform ownership before editing.
2. Remove the palette animation class. Preserve `data-open`, children, visibility semantics, focus entry/restoration, and search state. Do not delete shared keyframes without proving they are unused.
3. Replace `.popover`’s transition with `opacity var(--duration-fast) var(--ease-responsive)`. Add `transform var(--duration-fast) var(--ease-responsive)` only if that transform belongs to the entrance—not positioning.
4. Keep current endpoints. If scaling is confirmed on a trigger-anchored popover, use the positioning system’s verified origin value; otherwise leave origin unchanged. Do not guess a library-specific variable.
5. Under `prefers-reduced-motion: reduce`, use opacity-only transition at 80ms with the responsive easing; remove decorative scale/translation from state endpoints while preserving positioning transforms.

**Hard boundaries**
- No new dependency, search behavior changes, result staggering, focus-ring changes, or delayed unmounting.
- Do not manufacture an exit animation or fix unrelated overlay semantics within this plan.

**Mechanical checks**
- Verify the palette animation class and `.popover`’s `transition: all` are gone.
- Inspect generated styles for token resolution, explicit property lists, and Reduced Motion overrides.
- Use existing project typecheck/lint/test scripts after discovering their actual names; add checks for immediate palette state and existing focus behavior.

**Runtime/feel checks — to perform**
- Repeated shortcut open/type/Escape/reopen: no entrance replay, missed keystrokes, or delayed focus restoration.
- Rapid popover reversal and placement flips: no snap from an old endpoint, positioning drift, or animated layout changes; inspect at normal and slow playback.
- Reduced Motion: palette remains immediate; popover feedback remains visible without decorative movement.

**Source-drift stop:** stop if excerpts differ materially, lifecycle depends on animation completion, or positioning and entrance transforms cannot be separated within these files. Report the exact additional owner/path before expanding scope.

### Plan 2 — Shorten toast arrival without moving layout geometry

**Scope/current excerpt — `src/components/toast.css`**
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}
.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target and conventions**
- Preserve the existing 24px arrival direction, replacing animated `top` with `translateY`.
- Use `var(--duration-panel)`—240ms—and `var(--ease-responsive)`—`cubic-bezier(0.23, 1, 0.32, 1)`.
- Follow `src/components/Button.css`’s scoped Reduced Motion pattern with 80ms opacity-only feedback.
- Retain one-shot keyframes only if this is genuinely an independent arrival, not the driver of stacking or dismissal.

**Ordered steps**
1. Inspect toast positioning, base `top`, transform ownership, mount identity, dismissal, and stacking behavior. Confirm entrance completion is not a timer or lifecycle dependency.
2. Make the existing final `top: 0` geometry static where applicable; remove `top` from keyframes.
3. Set entrance endpoints to `transform: translateY(-24px); opacity: 0` and `transform: translateY(0); opacity: 1`.
4. Set `.toast` animation to `toast-enter var(--duration-panel) var(--ease-responsive) forwards`.
5. Add a separate opacity-only keyframe under the existing naming convention. Select it in the Reduced Motion query with duration 80ms; keep final placement identical.

**Hard boundaries**
- No toast lifetime, queue ordering, announcement, dismissal, or content changes.
- Do not overwrite an existing stacking/drag transform or add a wrapper without approval.
- No blanket `animation: none` that leaves initial opacity hidden.

**Mechanical checks**
- Confirm no positional properties remain in `toast-enter`; duration/easing use the existing tokens.
- Verify opacity reaches 1 in both preference modes and persistent fill does not override later dismissal/stacking styles.
- Run discovered stylesheet lint/build checks and existing toast tests; confirm timer and announcement behavior is unchanged.

**Runtime/feel checks — to perform**
- Single arrival, burst arrivals, multiline content, and dismissal during entry: readable immediately, stable stacking, no replay on content update.
- Inspect at slow playback for geometry shifts, then normal speed for unobtrusive arrival.
- Reduced Motion: no slide; 80ms fade preserves arrival feedback and final visibility.

**Source-drift stop:** stop if transforms already belong to stacking/gestures, entry can be reversed on the same node, or completion events control lifecycle. Those cases need a lifecycle-aware transition plan and verified component paths—not a CSS-only substitution.

### Plan 3 — Make queue release continuous and re-grabbable

**Scope/current excerpt — `src/components/SortableQueue.tsx`**
```tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}
function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

**Target and conventions**
- Pointer tracking remains immediate and preserves grab offset. Release starts from the displayed position; re-grabbing cancels settling without a jump.
- Preserve `nearestSlot(currentY)` destination semantics: no momentum-based slot selection or extra reorder operations.
- Prefer an existing velocity-aware spring with damping ratio 1 and response 0.4 seconds; this is a proposed tuning target, not a known `animateTo` API or fixed completion time.
- Respect `DESIGN.md`’s crisp feedback and visible focus. CSS feedback should reuse the 160ms/240ms tokens and responsive curve; do not pass CSS strings into an unknown JS API.

**Ordered steps**
1. Trace `animateTo`, `currentY`, `queueRef`, every `--drag-y` consumer, pointer-down/cancel handling, and keyboard reorder behavior. Record coordinate spaces and cancellation/velocity capabilities.
2. Preserve or establish local drag displacement using starting position plus pointer delta, including existing scrolling compensation. Do not replace viewport coordinates blindly if consumers already convert them.
3. Keep updates on the motion-owning item; change variable writes only if tracing confirms unnecessary inheritance or competing writers. Do not assume the variable itself causes a performance problem.
4. On release, sample displayed position and release velocity; retain the existing nearest-slot choice. Replace fixed settling only through a verified cancellable implementation, using the no-bounce target above.
5. On new pointer-down, cancel settling and use the displayed position as the new origin. Handle pointer cancellation and unmount cleanup without duplicate commits.
6. Use the existing Reduced Motion subscription, or a scoped `matchMedia` listener with cleanup: retain direct pointer tracking, settle immediately on release, and preserve selection/focus/order feedback. A preference change during settling must finish at the chosen slot.

**Hard boundaries**
- No new animation dependency or custom physics engine under this plan; unsupported spring capabilities require a separate approved scope.
- No new momentum projection, drag thresholds, ordering rules, or keyboard delays.
- Do not change `setDragging(false)` timing until its styling and state effects are understood.

**Mechanical checks**
- Tests must cover grab offset, coordinate conversion, cancellation, re-grab from displayed position, exactly one reorder commit, and listener/animation cleanup.
- Verify velocity units against the actual animation API; never assume milliseconds, seconds, or normalized velocity.
- Run discovered typecheck/lint/tests; check Reduced Motion before release and when changed during settling.

**Runtime/feel checks — to perform**
- Slow drag, fast release, immediate reverse/re-grab, scrolled queue, and pointer cancellation: no snap, frozen input, unintended slot change, or duplicate commit.
- Check keyboard reorder and visible focus independently.
- Reduced Motion: pointer still tracks directly; release completes immediately with understandable final order.

**Source-drift stop:** this plan is discovery-gated. Stop before edits if animation ownership lies outside the named file, cancellation/velocity support is unavailable, or coordinate conversion remains ambiguous. Report verified paths and required scope rather than inventing APIs.

## 4. Execution order and unverified states

1. **Plan 1:** highest likely daily leverage; palette removal is the smallest change.
2. **Plan 2:** bounded toast correction after positioning/transform checks.
3. **Plan 3:** perform ownership discovery first; implement only after its capability gate passes.

**Explicitly unverified:** effective CSS and utility generation; keyframes and mount/unmount behavior; overlay placement/origins; focus and accessibility-tree behavior; toast stacking/announcements; drag coordinate spaces, capture, cancellation, velocity, and keyboard support; global Reduced Motion coverage; rendering performance and perceived feel.

No files were edited or plans written to disk. No builds, runtime checks, browser/device validation, traces, recordings, or user tests were performed.


## Output B

## 1. Recon summary

- **Stack signals:** React/TSX, CSS custom properties and keyframes, a utility-style arbitrary animation class, and an imperative `animateTo` call. The animation engine and utility compiler are not established.
- **Motion locations:** shared timing in `src/styles/motion.css`; palette entry in `src/components/CommandPalette.tsx`; toast entry in `src/components/toast.css`; pointer tracking and release settling in `src/components/SortableQueue.tsx`.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive`. `src/components/Button.css` demonstrates property-specific transitions, token reuse, and an explicit Reduced Motion override. Preserve this local precedent; its 80ms value is not automatically a global policy.
- **Authority and personality:** `DESIGN.md` calls for crisp motion, semantic tokens, visible focus, and feedback-preserving Reduced Motion. For this calm, all-day console, motion should explain state changes, not delay input or decorate routine work.
- **Expected frequency map, not measured:** button feedback is pervasive; palette/popover interactions are likely frequent; toast frequency depends on operational events; queue dragging is episodic but pointer updates are continuous during a gesture.
- **Evidence level:** static snippets only. No files were inspected beyond the supplied excerpts; no checks or runtime validation were performed. Unshown styles, keyframes, lifecycle logic, and global accessibility rules remain unknown.

## 2. Vetted priorities

| Priority | Finding and static evidence | Intended improvement | Confidence / limitation |
|---|---|---|---|
| P1 | Palette declares `420ms ease-in`; `open` is exposed only through `data-open` in the excerpt. | Fast, state-driven opening with immediate input readiness; explicit close and interruption behavior. | Timing is certain; keyframes, visibility rules, mounting, and replay behavior are unknown. |
| P1 | Popover uses `transition: all 360ms ease-in` and a central origin. | Transition only necessary properties using existing timing/easing; preserve anchor continuity if scaling. | Declaration is certain; actual transitioning properties and placement logic are unknown. |
| P1 | Toast animates `top` and opacity for `500ms ease-in`. | Short transform/opacity entry without moving layout geometry. | `top` is a layout-position property; whether it currently has an effect or causes costly work is unverified. |
| P1 | No Reduced Motion handling is visible for palette, popover, toast, or queue. | Add or confirm explicit, feedback-preserving paths for each. | Coverage gap in evidence, **not proof** that the project lacks global handling. |
| P2 | Queue release uses `animateTo(..., { duration: 400 })`; pointer tracking writes `clientY` directly. | Keep direct manipulation immediate; use short, interruptible settling to the resolved slot. | Duration units, coordinate conversion, cancellation, and animation implementation are unknown. |

## 3. Implementation plans

These are bounded implementation proposals, not completed changes. Inspect the actual files and related definitions before applying them.

### Plan A — Normalize palette and popover state motion

**Files and current excerpts**
- `src/styles/motion.css`:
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
- `src/components/CommandPalette.tsx`:
  ```tsx
  <div data-open={open} className="animate-[palette_420ms_ease-in_both]">
    <SearchResults />
  </div>
  ```

**Target behavior and conventions**
- Start palette opening at `--duration-panel` and popover opening at `--duration-fast`, both with `--ease-responsive`; these are initial tuning choices, not measured optima.
- Prefer opacity plus a small translation if spatial explanation is useful; omit scale by default. If existing scale is retained, derive origin from actual placement rather than assuming an anchor.
- Opening must not defer focus or typing until an animation ends. Closing must preserve the existing dismissal and focus-restoration contract.

**Ordered steps**
1. Locate palette keyframes, `data-open` selectors, utility generation, popover placement, and mount/unmount ownership. Confirm how hidden content leaves the tab order.
2. Replace `transition: all` with an explicit property list. Retain positioning transforms by composing with them or using an existing inner motion wrapper; do not overwrite anchor placement.
3. Remove the palette’s literal 420ms animation in favor of state-bound CSS using existing tokens. Animate only genuine open/close changes, not search-result updates.
4. Define terminal open/closed styles independently of animation fill modes. Preserve the current lifecycle; use immediate close if an exit phase would require redesigning it.
5. Make reopen/close interruptions resolve to the latest requested state without delayed focus work or stale completion callbacks.
6. Add a Reduced Motion override: remove translation/scale; use an optional opacity-only transition capped at 80ms, or immediate visibility. Keep state and focus feedback intact.

**Hard boundaries**
- No focus-trap, keyboard shortcut, search, semantic-role, stacking, or placement redesign.
- Do not delay interactivity, introduce new timing tokens, or change shared token values for this patch.
- Leave `src/components/Button.css` unchanged.

**Mechanical checks — to run**
- Type-check/build; verify the utility class is removed and token-based replacement CSS is included.
- Check for remaining `transition: all` on the affected selector and literal palette timing.
- Add state tests for open, close, repeated toggles, result rerenders, and hidden-content focusability; assert lifecycle completion without requiring motion.

**Runtime/feel checks — to perform**
- Open from keyboard, type immediately, dismiss, and reopen rapidly. Confirm visible focus, correct restoration, no result-update replay, and no residual invisible input blocker.
- Check popovers at each supported placement for anchor stability; compare normal and Reduced Motion behavior.

**Source-drift stop condition**
- Stop if selectors, keyframes, mounting, or placement ownership differ from the excerpt, or if the declarations serve unrelated surfaces. Re-establish the actual state contract before editing.

### Plan B — Make toast entry brief and geometry-safe

**File and current excerpt**
- `src/components/toast.css`:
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
- Enter using opacity and a small translation toward the resting position, initially 8px rather than 24px.
- Use `--duration-fast` and `--ease-responsive`. The toast should become readable promptly without changing notification delivery or lifetime.

**Ordered steps**
1. Inspect positioning, stack layout, existing transforms, dismissal rules, and any other consumers of `toast-enter`.
2. Preserve the intended resting position in base CSS; do not simply delete `top: 0` if it currently establishes that position.
3. Replace animated `top` with `translateY(-8px)` to zero, provided entry direction matches actual placement. Compose safely with existing transforms.
4. Set duration/easing through existing tokens. Establish visible resting styles outside the keyframe so content does not depend on `forwards` to remain visible.
5. For Reduced Motion, remove translation and use opacity only for at most 80ms, or show immediately. Preserve announcements, status text, and dismiss controls.

**Hard boundaries**
- No changes to toast lifetime, announcement semantics, action availability, notification ordering, or dismissal behavior.
- No bounce, scale, stagger, persistent `will-change`, or speculative layer promotion.

**Mechanical checks — to run**
- Confirm `toast-enter` no longer animates geometry properties and that resting opacity/position are explicit.
- Check all keyframe consumers and transform composition; build CSS and test visible output when animation is disabled.
- Verify existing notification/lifetime tests still pass; add coverage only where behavior is affected.

**Runtime/feel checks — to perform**
- Trigger single and burst arrivals; inspect entry, stack stability, long content, action focus, and dismissal during entry.
- Verify normal and Reduced Motion paths remain readable and do not obscure focus. Use profiling if performance claims are needed; do not infer them from property choice alone.

**Source-drift stop condition**
- Stop if `top` drives shared positioning, the toast has an existing transform controller, or the keyframe is shared with other notification types. Resolve ownership before replacing properties.

### Plan C — Keep queue tracking direct; shorten release settling

**File and current excerpt**
- `src/components/SortableQueue.tsx`:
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
- Preserve immediate pointer tracking; add no tween or easing to each pointer move.
- Settle to the resolved slot using the equivalent of `--duration-fast` and `--ease-responsive`, with interruption support.
- Logical reorder, focus, and success feedback must not depend on animation completion.

**Ordered steps**
1. Inspect `animateTo`, duration units, easing support, `--drag-y` consumers, `currentY` updates, coordinate conversion, pointer capture, and cancellation.
2. Confirm release uses the latest position in the same coordinate space as `nearestSlot`. Change coordinate logic only if a concrete mismatch is found.
3. Replace the fixed release duration through an existing token-to-JS bridge. If none exists, add a narrowly scoped conversion at gesture setup—not a computed-style read on every move.
4. Use a single owner for settle transforms. Cancel/retarget settling on a new drag and clean up on cancellation/unmount.
5. Under Reduced Motion, snap to the resolved slot without spatial settling. Preserve slot indication, final order feedback, focus, and any existing announcement.
6. Keep any existing keyboard reorder immediate and compatible with the same terminal state; do not add keyboard dragging as an incidental motion refactor.

**Hard boundaries**
- No spring/bounce, per-move animation, speculative throttling, sorting algorithm change, or animation-dependent data commit.
- Do not assume `{ duration: 400 }` means milliseconds until the API is verified.

**Mechanical checks — to run**
- Test token conversion, latest-position release, cancellation, interruption, cleanup, and final-state equality across motion preferences.
- Confirm there are no new per-move layout reads and no stale callback that can overwrite a later reorder.

**Runtime/feel checks — to perform**
- Test release between slots, rapid re-grab, scrolling during drag, pointer cancellation, and any existing keyboard reorder.
- Confirm the item tracks without added lag, settles without overshoot, and reaches the same order under Reduced Motion.

**Source-drift stop condition**
- Stop if animation units, coordinate ownership, or state commitment differ from assumptions, or if `animateTo` is shared. Establish its contract and consumers before changing release behavior.

## 4. Execution order and unverified states

1. **Plan A first:** highest expected keyboard-workflow leverage; establish token and Reduced Motion patterns without changing shared values.
2. **Plan B next:** contained CSS improvement, conditional on positioning ownership.
3. **Plan C last:** more state, coordinate, and animation-engine dependencies.

**Explicitly unverified:** actual animation playback and duration, hidden-state semantics, focus management, global Reduced Motion coverage, transform conflicts, toast positioning and lifetime, drag coordinate correctness, cancellation support, keyboard reordering, browser/device behavior, performance, and user-perceived feel. All checks above are proposed acceptance work—not reported results.


## Output C

## 1. Recon summary

**Diagnosis:** The snippets show several slow-starting, hard-coded animations that diverge from the existing crisp motion vocabulary; state ownership and Reduced Motion coverage need verification before implementation.

- **Stack signals:** React-style TSX, CSS transitions/keyframes, an arbitrary animation utility class, and an unidentified imperative `animateTo` API. The utility framework and animation library are not established.
- **Motion locations:** Shared tokens/popover rules in `src/styles/motion.css`; palette animation in `src/components/CommandPalette.tsx`; toast keyframes in `src/components/toast.css`; drag/release handlers in `src/components/SortableQueue.tsx`.
- **Conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. That curve is strongly ease-out-like, not ease-in-out.
- **Local precedent:** `src/components/Button.css` uses an explicit property, existing tokens, restrained press feedback, and an 80ms Reduced Motion override. Preserve it; do not interpret it as permission to retain large spatial travel elsewhere.
- **Personality:** Calm, utilitarian, responsive. Motion should explain changes without delaying typing, focus, dismissal, or subsequent actions.
- **Frequency map — inferred, not measured:** Button feedback and palette access are likely frequent; popovers recur during tasks; toasts are event-driven; queue dragging is episodic but pointer updates are high-frequency within each gesture.
- **Evidence level:** Supplied static excerpts only. No full-file inspection, revision identifier, computed styles, browser/device validation, performance measurements, or accessibility testing. The stated `DESIGN.md` requirements are the governing authority.

## 2. Vetted priorities

Priorities express implementation order, not observed production severity.

| ID / priority | Static evidence | Finding and smallest correction | Unknown / acceptance evidence |
|---|---|---|---|
| F1 / P1 | Palette has unconditional `animate-[palette_420ms_ease-in_both]`; `open` is exposed only through `data-open` in the excerpt. | High-frequency access uses a long, slow-starting literal. Replace with state-bound, token-based feedback; input and focus must not wait for animation. | Keyframes, mounting, and external state selectors are unknown. Test initial closed state, immediate typing, dismissal, and rapid reopen. |
| F2 / P2 | `.popover` uses `transition: all 360ms ease-in` and `transform-origin: center`. | Broad property ownership and timing mismatch. Explicitly transition only intended visual properties; verify origin against actual placement. | Changed properties and whether the surface is anchored are unknown. Verify placement flips, interruption, and focus. No layout-cost claim follows from `all` alone. |
| F3 / P2 | Toast animates `top: -24px → 0` over `500ms ease-in`. | Positional animation is a layout-work risk and bypasses tokens. Use bounded translation/opacity with responsive timing. | Positioning mode determines whether `top` currently affects placement; frame cost is unmeasured. Verify stacking and trace before claiming improvement. |
| F4 / P2 | Queue release calls `animateTo(nearestSlot(currentY), { duration: 400 })`. | Hard-coded settle timing bypasses the shared vocabulary. Align duration while preserving nearest-slot semantics. | API units, position ownership, cancellation, and re-grab behavior are unknown. Verify continuous dragging and interruption before expanding scope. |
| F5 / P2 | Only the button excerpt includes a Reduced Motion branch. | Coverage for the other surfaces is unestablished. Add explicit local paths where full-source review confirms none exists. | Global overrides may already apply. Verify effective styles and JS behavior with preference enabled and changed during use. |

**Vetted out:** No proven dropped frames, focus trap, pointer-offset bug, missing capture, stale `currentY`, or broken palette lifecycle. Center origin is not inherently wrong. Do not introduce springs, momentum targeting, or a new animation dependency on this evidence.

## 3. Implementation plans

All three plans are proposed, not executed. Before editing, identify the current revision and inspect each cited full file plus its directly referenced state/animation definitions. Discover existing validation scripts rather than inventing package commands.

### Plan A — Make palette and popover feedback state-owned and immediate
**Covers:** F1, F2, and overlay portion of F5.

**Exact paths/current excerpts**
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
**Target/conventions:** Use `--duration-fast` and `--ease-responsive` for restrained opacity feedback. Keep palette input and visible focus immediate; animate the surface, never each result update. Preserve shared token values.

**Ordered steps**
1. Locate palette keyframes, stylesheet loading, mount/presence ownership, focus management, and popover positioning/transform ownership. Confirm whether either surface already has effective Reduced Motion rules.
2. Replace the palette utility with a named component rule in the established stylesheet location. Bind visibility to the existing open/presence contract, not mount alone. Use opacity-only feedback; the initial closed state must not animate.
3. Replace popover `all` with an explicit opacity transition using the fast/responsive tokens. Keep positioning transforms outside transition ownership. Do not add scale or translation.
4. Retain centered origin for a genuinely centered surface. If existing scaling remains on an anchored surface, bind its origin to the existing placement mechanism; stop if that mechanism is unavailable.
5. Preserve existing immediate hide/unmount behavior unless an existing presence mechanism already supports exits. Never add an exit delay that traps focus or blocks reopening.

**Reduced Motion:** Remove overlay spatial animation; use an 80ms opacity transition as a bounded local fallback consistent with the button’s reduced timing precedent. Keep focus indication instantaneous; hidden content must remain noninteractive through the existing semantic visibility mechanism.

**Hard boundaries:** No primitive migration, new dependency, search changes, token-value changes, or button edits. If state ownership lies outside these files, identify the exact owner and approve that extension before editing.

**Mechanical checks:** Run existing targeted type/lint/build and component tests; assert no unconditional palette animation, no popover `transition: all`, correct initial closed state, and no animation replay on result changes. Test rapid state reversal and effective reduced rules.

**Runtime/feel checks — future:** Open by keyboard and type immediately; verify visible focus, Escape, focus return, repeated reopen, popover placement flips, and no hidden tabbable content. Check both motion preferences and mid-transition reversal.

**Source-drift stop:** Stop if the cited utility, `data-open` contract, token values, visibility owner, or placement/transform ownership differs materially. Reconcile existing global reduced rules before adding local ones.

### Plan B — Make toast entry short, bounded, and non-layout-driven
**Covers:** F3 and toast portion of F5.

**Exact path/current excerpt**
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
**Target/conventions:** Enter from a modest `translateY(-8px)` with opacity over `--duration-fast`, using `--ease-responsive`; finish at the same resting geometry. The 8px travel is a proposed local starting value, not an existing token.

**Ordered steps**
1. Inspect resting positioning, stack layout, existing transforms, dismissal, and timer ownership. Confirm `top: 0` is already the resting position or preserve its established equivalent outside keyframes.
2. Replace keyframe `top` changes with `transform: translateY(-8px) → translateY(0)` and retain opacity `0 → 1`. Use the existing duration/easing tokens.
3. Put final visibility and geometry in the resting rule so they do not depend on persistent `forwards` fill. If transforms already belong to positioning or stacking, stop and identify a safe animation layer rather than overwrite them.
4. Leave dismissal timing, announcement semantics, and auto-dismiss duration unchanged.

**Reduced Motion:** Override the entry keyframes to opacity-only over 80ms; retain the complete resting position throughout. Keep status content and actions available without waiting for entry completion.

**Hard boundaries:** Edit only `src/components/toast.css` unless a separately approved transform layer is necessary. No toast-manager rewrite, new dependency, global token changes, or new exit effect.

**Mechanical checks:** Run existing CSS/build checks and toast tests; assert no `top` animation, correct token references, no transform collision, final state without animation fill, and an opacity-only reduced override.

**Runtime/feel checks — future:** Trigger single and stacked toasts, rapid replacement, action clicks during entry, dismissal during entry, and long messages. Compare resting geometry before/after; collect a trace only if making performance claims.

**Source-drift stop:** Stop if keyframes differ, `top` controls a different resting geometry, transforms are already owned elsewhere, or toast lifecycle/timer behavior depends on animation completion.

### Plan C — Align queue settling without changing reorder semantics
**Covers:** F4 and queue portion of F5.

**Exact path/current excerpt**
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
**Target/conventions:** Preserve direct pointer tracking and `nearestSlot(currentY)` selection. Use the existing 240ms panel duration for normal settling, with no new bounce or projected destination.

**Ordered steps**
1. Inspect `animateTo` definition/import, duration units, cancellation behavior, `currentY` updates, and the CSS consumer of `--drag-y`. Establish viewport-versus-local coordinates and transform ownership before touching tracking.
2. Resolve `--duration-panel` through the existing CSS-to-JS token bridge. If none exists, add a narrowly scoped conversion at the interaction boundary, outside pointer-move handling; convert CSS time units to the API’s verified units.
3. Replace only the literal settle duration. Preserve destination selection and current easing unless the existing API and project convention establish a supported responsive-easing mapping.
4. Inspect re-grab and cancellation. If already supported, preserve them; if not, stop this limited patch and scope a separate correction with the actual API. Do not invent cancellation/read-position methods.
5. Add the reduced-preference branch using the existing preference mechanism. Commit the same selected slot immediately rather than run a spatial settle; verify the API’s immediate-set path, including cleanup.

**Reduced Motion:** Keep essential 1:1 pointer tracking; remove autonomous release travel. Preserve final order, selected/drop-target feedback, and focus. A preference change during settling must finish at the selected slot and clean up the active animation.

**Hard boundaries:** No changes to snap selection, reorder persistence, pointer thresholds, or keyboard semantics; no new library or velocity sampling. Momentum would require separate evidence and approval: velocity in CSS px/s, bounded projection, clamping to valid slots, then authorized target selection—not an assumed improvement.

**Mechanical checks:** Run existing type/lint and queue tests; assert unchanged nearest-slot arguments, correct duration conversion, immediate reduced completion, cleanup, and no new reads/allocations in pointer-move handling.

**Runtime/feel checks — future:** Check grab offset, pointer capture outside bounds, scrolling coordinates, release near slot boundaries, cancellation, rapid re-grab, and keyboard reorder parity. Confirm presentation continuity rather than infer it from source.

**Source-drift stop:** Stop if handler shape, `currentY` meaning, token value, `animateTo` signature/units, or nearest-slot contract differs; also stop if no safe immediate-set or interruption path exists.

## 4. Execution order and unverified states

1. **Plan A first:** Highest likely throughput benefit; confirm state/focus ownership before timing edits.
2. **Plan B second:** Small, isolated correction with explicit geometry and transform-ownership gates.
3. **Plan C third:** API and coordinate-system reconnaissance are prerequisites; do not let speculative gesture work expand the patch.

**Explicitly unverified:** Actual motion frequency, palette keyframes and lifecycle, focus semantics, popover anchoring, toast positioning/stacking, drag coordinates/capture/interruption, keyboard reorder support, global Reduced Motion coverage, runtime preference changes, frame pacing, compositing, and perceived responsiveness.

No files were edited or plans written to disk. All mechanical and runtime checks above remain to be performed.
