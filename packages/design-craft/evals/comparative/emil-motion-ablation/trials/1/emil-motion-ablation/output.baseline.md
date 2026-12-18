## Verdict — Rework the interaction model

**[Static evidence · High confidence]** The sheet is implemented as a position animation with pointer input, rather than a directly manipulated surface. Dragging, settling, and interruption compete for control of the same position.

**[Design judgment]** For a frequently used operations app, the sheet should feel attached to the hand, predictable on release, and immediately available to grab again. Calmness should come from control and continuity, not slow animation.

## Prioritized findings

| Priority | Evidence | Finding and consequence |
|---|---|---|
| P0 | **Code** | `startY` is recorded but unused. Assigning `clientY` directly to `top` loses the grab offset and mixes viewport and positioning coordinates. The sheet can jump on initial movement. |
| P0 | **Code** | `pointermove` and `pointerup` have no active-gesture guard. Hover movement can reposition the sheet, and ignoring `pointerdown` during animation does not prevent subsequent handlers from running. |
| P0 | **Code** | No pointer capture, pointer identity tracking, or cancellation handling. Leaving the surface, interrupted gestures, and additional pointers can break interaction continuity. |
| P0 | **Code** | `transition: all 300ms` applies to positional updates during dragging. It introduces interpolation where the sheet should track input directly. |
| P0 | **Code** | `fill: "forwards"` retains the animation's presentation without committing the target to underlying position state. Subsequent updates can conflict with retained animation effects. |
| P0 | **Code** | No Reduced Motion treatment is shown. The 480ms spatial settle and active scale remain enabled in the supplied implementation. |
| P1 | **Code + inference** | Nearest-position snapping ignores release velocity and direction. A deliberate short flick can return to its starting state, while a slow placement and a fast throw receive identical treatment. |
| P1 | **Code + inference** | Fixed 480ms `ease-in` accelerates toward the destination rather than braking into it. Even a tiny correction receives a long settle with an abrupt stop. |
| P1 | **Code** | Animating `top` can incur layout work. Reading `offsetTop` after positional writes can require synchronous layout. Actual cost is unmeasured. |
| P2 | **Design judgment** | Scaling the entire sheet to `0.96` makes the surface and its contents shrink under the pointer. It weakens spatial stability and adds unnecessary motion to a repeated task. |

## Concrete direct-manipulation moves

### 1. Give position one owner

Use an explicit interaction model: `idle → dragging → settling → idle`, with `settling → dragging` permitted immediately.

- Maintain a numeric sheet position, active pointer ID, and current snap state.
- On grab, sample the current rendered position **before** canceling any settle. Rebase the gesture there.
- Capture the pointer and record both the pointer origin and sheet origin.
- During dragging, calculate:

  ```js
  y = clamp(startSheetY + event.clientY - startPointerY, fullY, collapsedY);
  ```

- Render through `translateY`, with no positional transition during direct manipulation.
- Ignore unrelated pointers. Handle `pointercancel` and lost capture explicitly.
- Restrict gesture ownership to the drag handle where appropriate; preserve native scrolling inside sheet content.

### 2. Make release reflect intent

**[Proposed tuning · Not measured]**

- Estimate release velocity from a short window of recent movement, not the entire drag.
- For slow releases, choose the nearest detent with modest hysteresis to prevent indecisive switching.
- For intentional flicks, bias toward the next detent in the release direction.
- Keep collapsed, half, and full as explicit semantic states; recompute their positions when available geometry changes.
- Start with a short, decelerating **160–280ms** settle, adjusted for remaining distance. Alternatively, use a critically damped spring that inherits release velocity.
- Avoid decorative bounce, overshoot, and mandatory completion before re-grabbing.

The timing range is a starting hypothesis, not a performance requirement.

### 3. Make settling interruptible and durable

- Remove `transition: all`; explicitly scope any non-positional transitions.
- Animate from the actual current position to the selected detent.
- Commit the final position to the underlying render state and remove the animation effect.
- Handle animation cancellation and prevent stale completion callbacks from overwriting a newer gesture.
- Replace whole-sheet compression with restrained handle or surface feedback.

### 4. Preserve state feedback under Reduced Motion

**[Requirement]** Reduce autonomous spatial motion without removing control or state information.

| Interaction | Standard motion | Reduced Motion |
|---|---|---|
| Grab | Immediate handle emphasis | Same immediate emphasis |
| Drag | Direct pointer tracking | Direct pointer tracking; no elastic amplification |
| Release | Short decelerating settle | Immediate detent placement, no animated travel |
| State change | Position and state indicator | Updated label, indicator, and accessible state; optional brief non-spatial emphasis |
| Press | Subtle handle feedback | No scale or displacement |

Respect `prefers-reduced-motion` in JavaScript as well as CSS. Provide non-drag controls for selecting detents so users can change states without performing large gestures.

## Evidence boundaries

**Verified from the supplied static implementation**
- Absolute pointer-to-`top` assignment, unused drag origin, and missing gesture guards.
- Broad CSS transition, active scale, fixed-duration ease-in, and forward-filled animation.
- No visible velocity handling, interruption recovery, cancellation path, or motion-preference branch.

**Unverified**
- Actual rendered lag, frame pacing, layout cost, jump magnitude, and animation composition in a browser.
- Snap-point geometry, surrounding scroll behavior, and accessibility controls outside the excerpt.
- Whether the proposed timing and velocity thresholds suit real users.

No browser or device validation was performed.

## Smallest runtime validation plan

| Test | Pass criterion |
|---|---|
| **Grab and track** — Grab at different offsets in all three states; move slowly, reverse, then release outside the handle. | No initial jump, trailing interpolation, hover movement, or stranded gesture. |
| **Release and interrupt** — Compare slow placements and fast flicks; re-grab midway through settling. | Predictable detent selection, continuous position on re-grab, and no stale animation overriding input. |
| **Touch and cancellation** — Exercise a real touch device, inner-content scrolling, pointer cancellation, and a second pointer. | Correct gesture ownership, usable content scrolling, and reliable recovery. |
| **Reduced Motion** — Enable the preference and change states by drag and non-drag controls. | No autonomous spatial travel or scale; each destination remains visually and programmatically identifiable. |
| **Performance trace** — Record one sustained drag and repeated settles on representative hardware. | No recurring layout work attributable to positional animation, accumulating animation effects, or sustained missed frames. |

**Acceptance principle:** the sheet follows the user while held, resolves intent when released, and yields immediately when touched again.
