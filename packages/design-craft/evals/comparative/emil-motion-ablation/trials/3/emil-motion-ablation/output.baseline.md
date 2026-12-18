## Verdict — Rework the interaction model

**[Static evidence · High confidence]** The sheet behaves like a timed animation with pointer input attached, rather than a surface under direct manipulation. Dragging, settling, and interruption compete for control of its position.

For a frequently used operations app, the goal should be **immediate tracking, predictable snapping, and quiet settling**. The interaction should feel responsive without drawing attention to its motion.

## Prioritized findings

| Priority | Finding | Evidence and consequence |
|---|---|---|
| **P0** | Drag position is incorrect | **[Code]** `startY` is recorded but never used. Assigning `clientY` directly to `top` loses the grab offset and mixes viewport and positioning coordinates. The sheet can jump on contact. |
| **P0** | Movement is not gated by an active drag | **[Code]** `pointermove` updates position unconditionally. Hovering pointers can move the sheet, and unrelated pointers can interfere. |
| **P0** | Settling is not interruptible | **[Code]** `animating` blocks `pointerdown`, but not movement or release. A user cannot reliably catch and redirect the sheet mid-settle. |
| **P0** | Position has competing owners | **[Code]** CSS transitions, inline `top`, and a forwards-filled animation all control position. The completed animation is not committed to underlying state or removed. Subsequent drags can disagree with the displayed position. |
| **P0** | Reduced Motion is absent | **[Code]** Neither the CSS nor the JavaScript animation responds to motion preference. Large spatial settling remains enabled. |
| **P1** | Dragging is unnecessarily animated | **[Code]** `transition: all 300ms` includes `top`, introducing interpolation where tracking should be immediate. |
| **P1** | Release timing fights the gesture | **[Code]** A fixed 480 ms `ease-in` starts slowly and accelerates toward the destination. It ignores release velocity and remaining distance. |
| **P1** | Pointer lifecycle is incomplete | **[Code]** No pointer capture, active pointer ID, cancellation handling, or lost-capture recovery is shown. |
| **P1** | Snapping ignores intent | **[Code]** Only position is supplied to `nearestSnapPoint`. A short, decisive flick and a slow drag to the same position receive identical treatment. |
| **P2** | Press feedback distorts the surface | **[Code + design judgment]** Scaling the entire sheet to `0.96` changes its apparent geometry during manipulation. This is excessive feedback for a repeatedly used utility surface. |
| **P2** | Rendering work is avoidable | **[Code]** Animating `top` can trigger layout; reading `offsetTop` after style changes can require synchronous layout. Actual runtime cost is unverified. |

## Concrete direct-manipulation moves

### 1. Grab — establish ownership immediately

- Replace the boolean lock with explicit `idle → dragging → settling` states.
- On accepted pointerdown, capture the pointer and record its ID.
- If settling, sample the current **visual** position, preserve it, and cancel the animation without jumping.
- Record both the pointer origin and sheet origin.
- Remove whole-sheet press scaling. If needed, subtly change the handle’s color or contrast.

### 2. Drag — maintain a one-to-one relationship

Use one position coordinate and one rendering mechanism:

```js
const deltaY = event.clientY - startY;
const y = clamp(startSheetY + deltaY, fullY, collapsedY);
sheet.style.transform = `translateY(${y}px)`;
```

- Apply no transition or easing during drag.
- Process only the active pointer while dragging.
- Prefer a dedicated drag handle with appropriate `touch-action`; preserve normal scrolling inside the sheet.
- Keep bounds firm initially. Add resistance only if runtime testing demonstrates a need.

### 3. Release — resolve intent, then settle

- Define explicit collapsed, half, and full anchors.
- Use nearest-anchor selection for slow releases.
- Use recent vertical velocity and direction for deliberate flicks, with a bounded projection or adjacent-state rule.
- Add modest hysteresis to prevent accidental state changes near boundaries.
- Settle from the current displayed position, not a stale layout coordinate.

**[Design recommendation · Starting values, not measured results]**

| Situation | Suggested behavior |
|---|---|
| Small correction | 120–160 ms, decelerating |
| Adjacent-state settle | 180–240 ms, decelerating |
| Longer settle | 240–300 ms, capped |
| Re-grab during settle | Immediate takeover |
| Already at destination | No animation |

A restrained ease-out such as `cubic-bezier(0.2, 0, 0, 1)` is a reasonable starting point. Avoid decorative bounce or overshoot.

### 4. Finish — leave one authoritative state

- Persist the final transform and clear the animation effect.
- Handle animation cancellation without stale completion callbacks resetting newer gestures.
- Resolve `pointercancel` and lost capture to a valid state.
- Synchronize the logical snap state, visible position, and accessible control state.

### 5. Reduced Motion — preserve meaning, remove travel

**[Product requirement]** Respect `prefers-reduced-motion` in both CSS and JavaScript.

- Keep user-controlled dragging directly coupled to input.
- Resolve release and programmatic state changes immediately, without animated spatial travel.
- Remove press scaling and any elastic or inertial embellishment.
- Communicate the resulting state through the handle, label, controls, and appropriate accessible state.
- Optionally use a brief non-spatial contrast or opacity change; do not rely on motion alone to confirm the state.

## Evidence boundaries

**Verified by static inspection**
- The unused drag origin, unconditional movement, incomplete animation lock, broad transition, fixed accelerating settle, forwards fill, and missing motion-preference handling are present in the supplied implementation.

**Inferred, not runtime-verified**
- Visible jumping, tracking lag, interruption discontinuities, scroll conflicts, layout cost, and perceived sluggishness are credible risks, not observed measurements.
- Exact snap geometry, surrounding scroll behavior, accessibility semantics, and the implementation of `nearestSnapPoint` are unknown.
- Suggested timing and gesture thresholds require tuning. No browser or device validation has been performed.

## Smallest runtime validation plan

| Test | Pass condition |
|---|---|
| **Grab and track** — mouse and touch, from all three states | No initial jump, hover movement, or intentional tracking lag. |
| **Release** — slow drags and fast flicks in both directions | Predictable anchor selection; no abrupt acceleration or unnecessary settling. |
| **Interrupt and cancel** — re-grab mid-settle, leave bounds, cancel pointer | Continuous takeover; no stuck state, competing animation, or position reset. |
| **Scroll and render** — drag handle versus scrollable content; capture one performance trace | Scrolling remains usable; no recurring layout work attributable to sheet positioning. |
| **Reduced Motion** — repeat state changes with preference enabled | All three states remain reachable and clearly distinguishable without animated spatial settling. |

**Acceptance criterion:** The sheet should follow the user while held, resolve their intent when released, and yield immediately when touched again. Motion should explain the state change, not become another step in the workflow.
