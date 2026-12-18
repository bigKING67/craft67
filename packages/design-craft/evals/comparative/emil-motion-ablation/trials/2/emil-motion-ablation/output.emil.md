## Verdict — Rework before shipping

**[Static evidence]** The sheet is implemented as a sequence of position changes followed by a timed animation, rather than a continuously controllable gesture.

**[Expected impact]** Users may experience a jump on grab, lag during dragging, an unnatural release, and difficulty reversing a decision. For a frequently used operations app, prioritize predictability and immediate control over expressive motion.

## Prioritized findings

| Priority | Evidence from the snippet | Expected consequence |
|---|---|---|
| **P0** | `startY` is recorded but never used. `clientY` is assigned directly to `top`. | The sheet can jump to the pointer instead of preserving the grab offset. Viewport and positioning coordinates may also differ. |
| **P0** | `pointermove` and `pointerup` have no active-drag or pointer-ID guard. | Hovering or unrelated pointers can reposition or settle the sheet without a valid drag. |
| **P0** | `transition: all 300ms` applies to eligible position changes during dragging. | The sheet can chase the pointer rather than remain attached to it. |
| **P0** | `animating` rejects new presses but leaves move and release handlers active. | Mid-settle interaction is neither cleanly blocked nor correctly interruptible. Competing animations are possible. |
| **P0** | No reduced-motion handling is shown in CSS or JavaScript. | The implementation does not meet the stated reduced-motion requirement. |
| **P1** | Release selects the nearest point using position alone. | A deliberate flick and a slow placement at the same position receive identical treatment. |
| **P1** | Every release uses `480ms ease-in`. | Motion starts slowly, accelerates toward the destination, then stops abruptly. Small corrections take as long as large moves. |
| **P1** | No explicit pointer capture, cancellation handling, or scroll arbitration. | Gestures can become inconsistent when leaving the sheet, encountering native scrolling, or losing input. |
| **P1** | `top`, `offsetTop`, and a forwards-filled animation control position. | Layout work is possible, and the rendered position can diverge from the underlying inline position. |
| **P2** | `:active` scales the entire sheet to `0.96`. | A large working surface visibly contracts on press, disturbing spatial stability without communicating drag progress. |

## Direct-manipulation moves

### 1. Make dragging immediate and anchored

- Use explicit interaction states: `idle → dragging → settling`, with `settling → dragging` always permitted.
- On pointer-down, capture the active pointer and record the sheet’s **current visible position**, not its intended destination.
- Preserve where the user grabbed it:

```js
y = sheetYAtGrab + (event.clientY - pointerYAtGrab);
```

- Render through `translateY`, with no transition or spring during normal dragging.
- Restrict drag initiation to a handle where appropriate. Give the handle immediate color or opacity feedback instead of shrinking the sheet.
- Ignore unrelated pointers; clean up on `pointerup`, `pointercancel`, and lost capture. Preserve native scrolling inside sheet content.

### 2. Make release reflect intent

Track recent timestamped positions to estimate signed release velocity. Use velocity for **both destination selection and motion continuity**.

```js
// Illustrative starting model; velocity in px/s.
const projectedY = y + velocityY * 0.2;
const target = nearestSnapPoint(clamp(projectedY, minY, maxY));

settle({ from: y, to: target, velocity: velocityY });
```

- Slow placement should favor the nearby snap point.
- A deliberate flick should favor the next state in its direction.
- Decide explicitly whether fast flicks may skip the half state. For this product, start with adjacent-state flicks to reduce accidental skips.
- Apply progressively increasing resistance beyond collapsed and full, rather than allowing unrestricted travel.

### 3. Make settling quiet and interruptible

Replace the fixed ease-in with a velocity-aware, critically damped spring. Start with a response around **0.3–0.4 seconds**, without decorative bounce; treat this as a tuning hypothesis, not a measured optimum.

On re-grab:

1. Sample the current rendered translation.
2. Stop the existing animation without reverting to its underlying position.
3. Establish that sampled position as the new drag origin.
4. Resume direct tracking immediately.

Keep one owner of position. Commit the final translation and logical snap state together, and prevent canceled or superseded animations from completing stale state updates.

### 4. Preserve feedback under Reduced Motion

Respect `prefers-reduced-motion: reduce` in **both CSS and JavaScript**.

| Interaction | Default | Reduced Motion |
|---|---|---|
| Press | Handle highlight | Same immediate highlight |
| Drag | Direct tracking with edge resistance | Direct, bounded tracking without elasticity |
| Release | Velocity-aware settle | Immediate snap; no animated spatial traversal |
| State change | Spatial movement and state indicator | Persistent state indicator, optionally a short opacity change |

Provide explicit collapsed, half, and full controls as non-drag alternatives. Ensure the selected state is visually clear and programmatically available. Reduced Motion should remove unnecessary travel, not remove confirmation.

## Evidence boundaries

**Verified from the supplied code:** event-handler structure, unused grab origin, position writes, animation timing and fill mode, broad CSS transition, whole-sheet scaling, and absence of the listed safeguards in the snippet.

**Inferred, not measured:** visible lag, jump magnitude, interruption artifacts, layout cost, perceived responsiveness, and scroll conflicts.

**Unverified:** surrounding layout, actual snap coordinates, other application-level safeguards, browser behavior, device performance, and user preference for specific spring parameters. No runtime or device validation was performed.

## Smallest runtime validation plan

| Test | Pass condition |
|---|---|
| Grab at different offsets; drag slowly with mouse and touch. | No initial jump, no hover movement, and continuous 1:1 tracking within bounds. |
| Release at the same position slowly, then flick in both directions. | Predictable destination selection across all three states; no abrupt velocity reset. |
| Re-grab and reverse halfway through settling; repeat rapidly. | No lockout, teleport, competing animation, or stale final state. |
| Drag beyond bounds, leave the handle, cancel input, and scroll inner content. | Controlled boundaries, reliable cleanup, and no unintended sheet movement. |
| Enable Reduced Motion and exercise every state transition. | No large animated travel or bounce; state feedback remains unmistakable. |
| Record one representative drag and reversal in a performance trace. | Check for repeated layout, long frames, and visible pointer-to-sheet separation. |

**Acceptance principle:** The sheet should feel attached while held, intentional when released, and immediately available when the user changes their mind.
