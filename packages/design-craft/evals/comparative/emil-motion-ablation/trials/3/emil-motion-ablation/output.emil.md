## Verdict — Fix before shipping

**[Static evidence]** The implementation treats dragging and settling as separate animations rather than one continuous, user-controlled interaction.

**[Predicted experience]** The sheet is likely to jump on grab, trail the pointer, disregard flick intent, and resist interruption. For a frequently used operations app, prioritize **immediacy, predictability, and quiet settling** over expressive motion.

## Prioritized findings

| Priority | Evidence from the snippet | Likely consequence |
|---|---|---|
| **P0** | `startY` is recorded but unused; `clientY` is assigned directly to `top`. | The sheet loses its grab offset and mixes viewport and positioning coordinates. |
| **P0** | `pointermove` and `pointerup` have no active-drag or pointer-ID guard. | Hover can reposition the sheet; unrelated pointers can interfere or initiate settling. |
| **P0** | `if (animating) return` rejects new grabs while other handlers remain enabled. | Re-grabbing is inconsistent rather than interruptible. Competing animations are possible. |
| **P0** | `transition: all 300ms` applies to drag-driven position changes. | The sheet can chase the pointer instead of following it directly. |
| **P0** | No Reduced Motion handling in CSS or JavaScript. | Large spatial transitions remain enabled regardless of preference. |
| **P1** | Snap selection uses position alone; release velocity is discarded. | A deliberate flick can return to the wrong state. |
| **P1** | Fixed `480ms ease-in` accelerates toward the destination. | A slow departure and abrupt arrival, regardless of distance or gesture speed. |
| **P1** | No explicit pointer capture, cancellation handling, or scroll arbitration. | Tracking and recovery are unreliable when gestures leave the sheet or compete with scrolling. |
| **P1** | `top`, `offsetTop`, and `fill: "forwards"` mix layout, measurement, and retained animation state. | Potential layout work, stale underlying positioning, and conflicting motion ownership. |
| **P2** | `:active` scales the entire sheet to `0.96`. | Content and controls shrink under the pointer, adding unnecessary movement and weakening spatial anchoring. |

## Concrete direct-manipulation moves

### 1. Make grabbing immediate and interruptible

- Replace the boolean lock with explicit `idle → dragging → settling` states. Allow `settling → dragging` at any time.
- On pointer-down, sample the **currently displayed position**, including any in-flight animation.
- Preserve that position before canceling the previous animation. Ignore stale completion callbacks and handle cancellation.
- Capture the active pointer and provide immediate, subtle handle feedback—not whole-sheet scaling.

### 2. Keep the sheet attached to the pointer

Use one consistent coordinate system and one owner of vertical translation:

```js
dragY = positionAtGrab + (event.clientY - pointerYAtGrab);
```

- Apply `translateY()` directly during dragging, without easing or CSS transitions.
- Track only the captured pointer. Clean up on `pointerup`, `pointercancel`, and `lostpointercapture`.
- Prefer a dedicated drag handle with appropriate `touch-action`; preserve normal scrolling inside sheet content.
- Apply progressively increasing resistance beyond collapsed and full. Keep movement 1:1 between those bounds. Half is a snap point, not a barrier.

### 3. Continue the gesture into the settle

Collect recent timestamped positions to estimate signed release velocity. Use velocity twice: to select the destination and to initialize the settling motion.

```js
// Illustrative starting point; velocity in px/s.
const projectedY = currentY + releaseVelocity * 0.18;
const target = nearestSnapPoint(
  clamp(projectedY, fullY, collapsedY)
);

settle({ from: currentY, to: target, velocity: releaseVelocity });
```

- Slow releases favor the nearest state; directional flicks can advance to the next state.
- Decide explicitly whether strong flicks may skip half.
- Use an interruptible, near-critically damped spring. Start with damping ratio `1.0` and response around `0.3–0.4s`, **not a fixed duration**.
- Preserve velocity when retargeting. Avoid decorative bounce in this product.
- Commit the final position to the underlying state and clear the animation effect.

**[Proposed tuning]** Projection horizon and spring parameters are starting hypotheses, not validated constants.

### 4. Preserve feedback under Reduced Motion

Respect `prefers-reduced-motion: reduce` in both CSS and JavaScript.

- Retain user-controlled tracking without elastic exaggeration.
- Replace autonomous sliding, spring settling, and scaling with an immediate state change or brief opacity-only feedback.
- Clearly indicate the selected state through handle styling, visible labels, and synchronized accessible state.
- Provide keyboard-operable controls for collapsed, half, and full without requiring a drag.

## Verified / unverified boundaries

**Verified by static inspection:** The handler guards, coordinate assignments, animation timing, CSS transitions, and missing interaction safeguards shown above.

**Not verified:** Actual visual jumps, perceived latency, frame drops, layout cost, touch-scroll conflicts, device-specific behavior, snap geometry, or preferred spring tuning. Surrounding application code may supply behavior absent from the snippet.

## Smallest runtime validation plan

| Test | Pass condition |
|---|---|
| **Grab and track** — mouse and touch, different grab offsets, all three states. | No initial jump, hover movement, trailing, or loss of tracking outside the handle. |
| **Interrupt and reverse** — re-grab early, midway, and late in a settle. | Immediate takeover from the displayed position; no stale completion or forced wait. |
| **Release and recover** — slow drag, fast flick, reversal, overscroll, cancellation, and content scroll. | Predictable destinations, continuous handoff, stable boundaries, and no stuck state. |
| **Reduced Motion and keyboard** — exercise all three states. | Clear state feedback without large animated travel; every state remains reachable. |
| **One performance recording** — repeat drag/release on a representative touch device. | No recurring layout work attributable to position updates; inspect frame pacing and input-to-display delay. |

**Acceptance principle:** The sheet should feel like something the operator positions, not an animation the operator has to wait for.
