## Verdict — BLOCK · Static evidence only

The implementation treats dragging as a sequence of animated position changes rather than continuous direct manipulation. For a frequently used operations sheet, prioritize **immediate tracking, predictable snapping, interruptibility, and restrained feedback** over decorative motion.

The supplied code establishes several blocking implementation issues. Their perceptual severity remains unverified.

## 1. Prioritized findings

| Priority | Verified in supplied code | Likely consequence — unverified |
|---|---|---|
| **P0 — Gesture ownership** | `startY` is recorded but unused. Every `pointermove` writes `clientY` directly to `top`, without an active-drag or pointer-ID guard. | The sheet may jump to the pointer, move on hover, or respond to unrelated pointers. |
| **P0 — Interruptibility** | `animating` rejects new presses but does not guard moves or releases. `fill: "forwards"` retains the animated position without explicitly committing the underlying state. | Re-grabs may be ignored, compete with an existing animation, or resume from an inconsistent position. |
| **P0 — Reduced Motion** | Neither the JavaScript nor CSS shows a reduced-motion branch. | Users requesting less motion may still receive full-distance animated travel and scaling. |
| **P1 — Release physics** | Snapping uses position alone. Every release uses `480ms ease-in`, regardless of distance, direction, or velocity. | Short intentional flicks may be rejected; settling may hesitate initially and accelerate toward an abrupt stop. |
| **P1 — Rendering and feedback** | Dragging writes `top`, CSS transitions every property for 300ms, and pressing scales the entire sheet to `0.96`. | Tracking may trail input, positioning may incur layout work, and scaling may disturb content stability. |

## 2. Concrete direct-manipulation moves

### A. Establish a single gesture owner

Use an explicit lifecycle:

`idle → dragging → settling → idle`

Allow `settling → dragging` immediately.

- Capture the initiating pointer with `setPointerCapture()`.
- Ignore unrelated pointers and movement outside an active gesture.
- Handle `pointercancel` and lost capture, clearing ownership and returning to a valid state.
- Prefer a dedicated drag handle with scoped `touch-action: none`; preserve scrolling inside sheet content.
- Track immediately on that handle. Introduce an approximately 8–12 CSS px intent threshold only where scrolling or tapping competes with dragging.

### B. Preserve the grab point

Use one coordinate system, in CSS pixels, for pointer position, displayed sheet position, and snap points.

```js
grabOffset = pointerYAtDown - displayedSheetY;
dragY = pointerY - grabOffset;
```

The grabbed point should remain under the pointer, rather than aligning the sheet's top edge with it.

Apply progressive resistance beyond the full and collapsed boundaries. Do not introduce an additional dismissal state.

### C. Separate dragging from settling

| Before | Recommended |
|---|---|
| `sheet.style.top = …` | Frame-aligned `translateY(...)` updates |
| `transition: all 300ms` | No positional transition during dragging |
| `:active { transform: scale(0.96) }` | Immediate, subtle handle-color or contrast feedback |
| `offsetTop` as motion state | Explicit current position and velocity |

Keep layout measurement outside the drag loop. Give translation one owner; if press scaling is retained, apply it to a separate inner handle, not the sheet.

### D. Make interruption continuous

On re-grab during settling:

1. Read the current displayed position and velocity.
2. Preserve that position before cancelling the previous animation.
3. Recalculate the grab offset and immediately transfer control to the pointer.
4. Prevent stale animation completions from overwriting the new gesture.

For animated retargeting, preserve current velocity. On completion, commit the final position and corresponding logical state, rather than relying on a persistent animation fill.

### E. Choose snap points using release intent

Sample recent pointer positions over approximately **50–100ms**, using monotonic timestamps. Calculate signed velocity in CSS px/s, with positive values downward.

A starting model:

```js
const projectedY = clamp(
  displayedY + releaseVelocity * 0.10,
  fullY,
  collapsedY
);

const target = nearestSnapPoint(projectedY);
```

The `0.10` represents a provisional 100ms projection horizon.

- Slow drags should favor proximity.
- Short, deliberate flicks should influence the destination.
- A pause before release should reduce velocity toward zero.
- Late reversals should outweigh earlier movement.
- Default to adjacent-state flicks unless skipping half is explicitly intended.

**Target selection and velocity handoff are separate requirements.** Start the settling animation from the displayed position with the measured signed release velocity.

### F. Use a restrained settle

Replace the fixed `480ms ease-in` with an interruptible, velocity-aware spring.

Provisional tuning for this product:

| Parameter | Starting point |
|---|---|
| Damping ratio | `1.0` — critically damped |
| Response | Approximately `0.30s` |
| Decorative bounce | None |
| Drag-follow delay | None |

Treat response as a spring tuning parameter, not a mandatory playback duration. Small corrections should not consume the same time as long travel.

### G. Preserve feedback under Reduced Motion

Respect `prefers-reduced-motion: reduce` in both CSS and the JavaScript animation controller.

- Retain user-controlled tracking without added interpolation.
- Resolve releases directly to the selected state without animated spatial travel, momentum tails, or elastic overshoot.
- Remove whole-sheet scaling.
- Communicate the resulting state through an immediate handle indicator, visible state label, or brief non-spatial contrast change.
- Provide keyboard-operable, non-drag controls for collapsed, half, and full, with visible focus and an accessible indication of the current state.

## 3. Evidence boundaries

**Verified — static inspection:** Event guards, unused grab origin, positioning property, transition scope, animation configuration, position-only snapping, and absence of explicit cancellation and Reduced Motion handling in the supplied snippet.

**Unverified — runtime:** Actual pointer drift, jump magnitude, scroll conflicts, perceived responsiveness, animation continuity, layout cost, compositing, dropped frames, and accessibility behavior elsewhere in the application.

No browser or device validation was performed. No files were edited.

## 4. Smallest decisive runtime validation plan

| Check | Pass condition |
|---|---|
| **Tracking and ownership** | Grab at different offsets; the grabbed point remains within approximately 1 CSS px of the pointer in bounds. Hover and secondary pointers do not move the sheet. |
| **Interruption and recovery** | Re-grab midway through settling, reverse direction, leave the handle, and cancel. No positional discontinuity, stuck gesture, or stale completion occurs. |
| **Snap intent** | Exercise slow drags, short flicks, pauses, reversals, and both boundaries. Logged velocity, projected endpoint, selected state, and initial settling velocity agree with the intended model. |
| **Accessibility** | Reach all three states using keyboard and pointer controls. With Reduced Motion enabled, state feedback remains clear without large animated travel. |
| **Frame behavior** | Inspect one representative performance trace during dragging and settling. Check for drag-loop layout work, missed frames, and input-to-presentation delays. |

**Acceptance criterion:** The sheet should follow the user's hand while held, respect intent when released, yield immediately when grabbed again, and communicate its final state without requiring motion.
