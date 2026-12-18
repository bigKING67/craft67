## Verdict — Rework before shipping

**[Static review · High confidence]** The sheet behaves like a timed animation attached to a pointer, not a surface under direct manipulation. It can jump on pickup, lag behind the finger, resist interruption, and accelerate into its destination. These behaviors are especially costly in a frequently used operations app.

The right motion character is **immediate under the finger, restrained on release, and interruptible throughout.**

## Prioritized findings

| Priority | Evidence | Finding and consequence |
|---|---|---|
| **P0** | Code | `startY` is recorded but never used. Assigning `clientY` directly to `top` loses the grab offset and mixes viewport and positioning coordinates. The sheet can jump on pickup. |
| **P0** | Code | `pointermove` is unconditional. Hovering or moving an unrelated pointer can reposition the sheet without an active drag. |
| **P0** | Code | `animating` guards only `pointerdown`. Movement and release remain active during settlement. There is no coherent interruption or ownership model. |
| **P0** | Code | No pointer capture, pointer identity, or cancellation handling. Leaving the sheet or losing the gesture can leave interaction state inconsistent. |
| **P0** | Code | No Reduced Motion path is present. Every release requests a 480 ms spatial animation, regardless of user preference. |
| **P1** | CSS + JS | `transition: all 300ms` can interpolate drag updates. CSS transitions and the scripted animation also compete over `top`. The sheet may trail input or settle from an unexpected position. |
| **P1** | Code | `fill: "forwards"` retains the animated effect without committing the destination to underlying styles. Subsequent drag writes can be masked by the retained animation. |
| **P1** | Code | Fixed `480ms ease-in` starts slowly and accelerates toward an abrupt stop. It makes even a tiny correction feel unnecessarily deliberate. |
| **P1** | Code | Nearest-position snapping ignores release velocity and direction. A deliberate flick can return to its starting state. |
| **P1** | Code | Updating `top` is layout-affecting; reading `offsetTop` can require layout resolution. Actual frame cost is unmeasured. |
| **P2** | CSS | Scaling the entire sheet to `0.96` on press moves and shrinks its contents. This weakens spatial stability and resembles button feedback rather than a draggable surface. |

## Concrete direct-manipulation moves

### 1. Pickup — preserve continuity

- Use an explicit `idle → dragging → settling` interaction model.
- On pickup, sample the **currently displayed position**, cancel any settlement, and continue from that position without jumping.
- Record the active pointer ID, initial pointer coordinate, and initial sheet translation.
- Capture the pointer. Define gesture ownership on the drag handle, with an appropriate `touch-action` policy that preserves content scrolling.

### 2. Drag — follow the pointer exactly

Use one coordinate system and one motion owner:

```js
deltaY = event.clientY - startY;
nextY = clamp(startSheetY + deltaY, fullY, collapsedY);
```

- Apply `translateY()` rather than changing `top`.
- Disable interpolation during dragging: **zero duration, zero easing**.
- Ignore movement from inactive pointers.
- Remove whole-sheet press scaling. If pickup feedback is needed, change the handle’s contrast instead.
- Handle `pointercancel` and lost capture explicitly, returning to a valid state.

### 3. Release — settle with intent

- Resolve among **collapsed, half, and full** using position plus recent release velocity.
- For slow releases, favor the nearest snap point. For deliberate flicks, favor the next snap point in the intended direction.
- Use a short, distance-aware deceleration rather than a fixed acceleration.
- Commit the final translation and logical state, then remove the animation effect.
- Make settlement immediately interruptible. Cancelled animations must not leave stale completion handlers or locked interaction state.

**[Proposed tuning · Not measured]**

| Interaction | Starting point |
|---|---|
| Direct drag | 1:1 tracking, no transition |
| Small correction | 120–160 ms |
| Typical adjacent-state settle | 180–240 ms |
| Longer settle | Up to approximately 300 ms |
| Easing | `cubic-bezier(0.2, 0, 0, 1)` |
| Overshoot | None by default |

These are tuning hypotheses, not universal timing rules. Favor predictable stopping over decorative springiness.

### 4. Reduced Motion — preserve meaning, remove travel

**[Required behavior]**

- Respect `prefers-reduced-motion: reduce` in both CSS and scripted animation logic.
- Preserve user-controlled dragging where appropriate, but remove automated spatial settlement.
- Commit the selected snap state immediately on release.
- Communicate the resulting state through persistent handle styling, state labels, content visibility, and accessible control state.
- Offer explicit controls for selecting all three states without dragging.
- If additional feedback is useful, use a brief, subtle non-spatial color or opacity change.

Reduced Motion should remove unnecessary movement, **not confirmation or functionality**.

## Evidence boundaries

**Verified by static inspection**
- Unused pickup coordinate and unconditional movement handling.
- Missing gesture ownership, cancellation, and interruption logic in the supplied implementation.
- Layout-position animation, broad CSS transition, retained animation fill, fixed timing, and press scaling.
- No explicit Reduced Motion handling in the supplied code.

**Unverified without runtime observation**
- Actual pickup displacement, tracking latency, dropped frames, and layout cost.
- Browser-specific interaction between transitions and scripted animation.
- Touch scrolling conflicts, pointer capture behavior, and perceived release quality.
- Snap-point geometry and any accessibility behavior implemented elsewhere.

## Smallest runtime validation plan

| Test | Pass condition |
|---|---|
| **Pickup and drag** — mouse and touch, grab at different heights | No initial jump, no hover movement, stable 1:1 tracking. |
| **Release** — slow drags and fast flicks across all three states | Predictable destination, clean deceleration, no residual drift. |
| **Interrupt and cancel** — re-grab mid-settle, leave bounds, cancel gesture | Continuous pickup, no stuck state, no stale animation override. |
| **Scroll and performance** — drag the handle, scroll sheet content, record one interaction trace | Correct gesture ownership; no sustained layout-driven frame degradation. |
| **Reduced Motion** — enable preference and exercise every state | No automatic large spatial travel; state remains visible, operable, and understandable. |

**Validation status:** Static critique only. No browser, device, or performance validation claimed.
