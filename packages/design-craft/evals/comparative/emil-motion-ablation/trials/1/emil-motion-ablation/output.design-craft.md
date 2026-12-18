## Verdict — Block · Static evidence

The sheet needs a direct-manipulation model, not a better easing curve. For a frequently used operations app, the priority is precise tracking, predictable snapping, immediate interruption, and quiet state feedback.

The supplied code establishes several correctness and accessibility issues. Actual motion quality remains unverified.

## Prioritized findings

| Priority | Finding | Evidence and consequence |
|---|---|---|
| **P0** | Broken drag ownership | **Code:** `startY` is recorded but unused. Every pointer move writes `clientY` directly to `top`, even without an active drag. **Risk:** unintended movement, jumps at pickup, and coordinate-space errors. |
| **P0** | No reliable interruption | **Code:** `animating` rejects pointer-down but leaves move and release handlers active. There is no animation cancellation, pointer capture, pointer identity check, or cancellation cleanup. **Risk:** competing animations, stale completion callbacks, and lost gestures. |
| **P0** | Missing Reduced Motion behavior | **Code:** neither CSS nor JavaScript contains a reduced-motion branch. **Consequence:** the implementation does not provide the required alternative to large spatial travel. |
| **P1** | Release ignores intent | **Code:** snapping uses position alone, followed by a fixed `480ms ease-in` animation. **Risk:** short intentional flicks may be rejected, while the slow initial acceleration may make repeated operations feel unnecessarily delayed. |
| **P1** | Competing motion mechanisms | **Code:** animated `top`, `transition: all 300ms`, persistent `fill: forwards`, and whole-sheet scaling coexist. **Risk:** delayed tracking, layout work, conflicting position ownership, and distracting content movement. |

## Concrete direct-manipulation moves

### 1. Establish a single gesture owner

Use explicit `idle → dragging → settling` states. Track one active `pointerId`, capture it on pickup, and ignore unrelated pointers. Handle `pointercancel` and `lostpointercapture` with deterministic cleanup.

A new grab must interrupt settling immediately, not wait for completion.

### 2. Preserve the grab offset

Use one coordinate space in CSS pixels. If `y` represents sheet translation:

```js
grabOffset = event.clientY - displayedY;
dragY = event.clientY - grabOffset;
```

Read the **currently displayed position**, not the previous snap target. Track 1:1 immediately on a dedicated handle. Introduce an approximately 8–12px intent threshold only where dragging competes with tapping or scrolling.

### 3. Separate tracking from animation

- Drive sheet translation through `transform: translateY(...)`.
- Apply no transition or easing during direct tracking.
- Cache snap geometry outside the gesture hot path; coalesce visual writes with `requestAnimationFrame`.
- Remove `transition: all` and whole-sheet `scale(0.96)`. Use subtle handle-color feedback on press instead.

This reduces structural performance risk without assuming a measured improvement.

### 4. Make boundaries predictable

Apply progressive resistance beyond the full and collapsed positions, while preserving exact tracking between them. Keep half-expanded as a genuine, reachable resting state.

Avoid elastic decoration during ordinary movement.

### 5. Snap using position **and** velocity

Measure signed vertical velocity over the most recent 50–100ms using monotonic timestamps, in CSS px/s. Account for pauses before release and late direction reversals.

A starting model:

```js
// Positive Y points downward.
const projectedY = clamp(
  displayedY + velocityY * 0.10,
  fullY,
  collapsedY
);

const target = nearestSnapPoint(projectedY);
```

The 100ms projection horizon is a tuning hypothesis, not a validated constant. Default to adjacent-state flicks unless skipping half-expanded is an intentional product behavior.

### 6. Preserve continuity through settling and re-grabbing

Replace fixed-duration `ease-in` with an interruptible, velocity-aware spring.

| Parameter | Starting recommendation |
|---|---|
| Initial position | Current displayed translation |
| Initial velocity | Measured signed release velocity |
| Damping ratio | `1.0` — critically damped |
| Response | Approximately `0.3s`, not a fixed completion deadline |
| Bounce | None by default |

On interruption, sample the live position and velocity before cancelling the old motion. Rebase the grab at that position; preserve velocity when retargeting rather than restarting from rest.

Commit the final position to the underlying state. Do not rely on persistent animation fill or allow obsolete completion callbacks to overwrite newer interactions.

### 7. Provide Reduced Motion and non-drag parity

Honor `prefers-reduced-motion: reduce` in both CSS and JavaScript.

- Preserve user-controlled tracking without inertia or elastic overshoot.
- Commit the selected state immediately on release, without animated travel.
- Confirm the new state through a persistent handle indicator, state label, or brief opacity change.
- Provide keyboard-operable controls for collapsed, half, and full states, with visible focus and accessible state feedback.

Reduced Motion should remove unnecessary movement, not information or functionality.

## Evidence boundary

**Verified from the snippet:** event-handler structure, unused grab origin, unconditional movement, animation configuration, positional snapping input, broad CSS transition, and absence of the shown accessibility and cancellation branches.

**Unverified:** actual pickup displacement, perceived latency, snap accuracy, nested scrolling behavior, frame pacing, layout cost, touch behavior, and the suitability of the proposed tuning values. The snap-point implementation and surrounding layout are also unknown.

## Smallest runtime validation plan

| Check | Pass condition |
|---|---|
| Drag from several grab positions and beyond sheet bounds | Grabbed point stays within 1 CSS px of the pointer inside valid bounds; tracking continues outside the handle; resistance occurs only beyond limits. |
| Slow drag, short flick, pause, and reversal | Recorded velocity, projected endpoint, and selected state agree with the intended three-state rules. |
| Re-grab mid-settle; cancel a gesture | No visible discontinuity, stale animation completion, stuck gesture, or unintended movement afterward. |
| Reduced Motion and keyboard operation | All three states remain reachable and distinguishable without animated spatial travel. |
| Record one representative drag-and-settle performance trace | No repeated drag-loop layout reflow or attributable dropped frames under representative app load. |

**Validation status:** static review only. No browser or device testing performed; no files changed.
