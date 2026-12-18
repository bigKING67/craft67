## Verdict — Rework before shipping

**[Static evidence · High confidence]** The implementation treats a direct-manipulation gesture as a sequence of timed animations. It does not preserve the grab point, account for release momentum, or reliably support interruption.

**[Design judgment]** For a frequently used operations app, the sheet should feel attached to the pointer, predictable on release, and immediately available for correction. Favor restrained, critically damped settling over decorative motion.

## Prioritized findings

| Priority | Static evidence | Risk and recommended change |
|---|---|---|
| **P0 — Tracking** | `startY` is recorded but unused; `top` receives `clientY` directly. | The sheet can jump to the pointer instead of preserving the grabbed point. Track displacement from the displayed starting position in a consistent coordinate space. |
| **P0 — Gesture ownership** | `pointermove` and `pointerup` are unconditional. No active pointer ID, capture, or cancellation handling. | Hover movements can reposition the sheet; releases outside it can be lost. Establish explicit gesture ownership and cleanup. |
| **P0 — Interruption** | `animating` blocks pointer-down while other handlers remain active. `fill: "forwards"` retains the animated position. | Re-grabbing can produce competing position writes or discontinuities. Interrupt from the current displayed position, not the previous target. |
| **P1 — Release physics** | `nearestSnapPoint(sheet.offsetTop)` ignores velocity; every release uses `480ms ease-in`. | Short intentional flicks can resolve to the wrong state. The settle starts slowly and accelerates toward its destination rather than decelerating into rest. |
| **P1 — Rendering** | Animated `top`, layout-dependent `offsetTop`, and `transition: all 300ms`. | Layout work and competing interpolation can introduce tracking lag. Use a single transform owner and remove transitions during dragging. |
| **P1 — Accessibility** | No Reduced Motion branch or non-drag interaction is shown. | Large automatic movement remains possible. Provide equivalent state selection and feedback without requiring dragging or animated travel. |
| **P2 — Press feedback** | `:active` scales the entire sheet to `0.96`. | Shrinking operational content undermines spatial stability. Give the handle immediate, subtle feedback instead. |

## Concrete direct-manipulation moves

### 1. Establish a single position owner

Use `idle → dragging → settling`, with `settling → dragging` permitted immediately.

- On pointer-down, sample the current displayed position and velocity before stopping the existing settle.
- Capture the active pointer; ignore unrelated pointers and non-drag movement.
- Preserve the grab offset in CSS pixels:

```js
grabOffset = pointerY - displayedY;
nextY = pointerY - grabOffset;
```

- Track 1:1 immediately on a dedicated handle. Where taps or nested scrolling compete, use an approximately 8–12 CSS px intent threshold instead.
- Handle `pointercancel` and lost capture, clear ownership, and resolve to a valid state.
- Coordinate `touch-action` with the handle and scrollable content rather than disabling scrolling across the sheet.

### 2. Make release sensitive to intent

Measure signed vertical velocity using recent timestamped pointer samples, approximately 50–100 ms, in CSS px/s. Include release time so pausing before release reduces momentum. Respect late direction reversals.

Use one integrated release model:

```js
// Illustrative starting model; positive Y points downward.
const projectedY = clamp(
  displayedY + velocityY * 0.10,
  fullY,
  collapsedY,
);

const target = nearestEligibleSnap(projectedY);

settleSpring({
  from: displayedY,
  to: target,
  velocity: velocityY,
});
```

- Choose among collapsed, half, and full using the projected endpoint.
- Prefer adjacent-state flicks unless skipping half is an intentional product behavior.
- Let slow releases primarily follow position.
- Apply progressive resistance beyond the outer boundaries, not across the normal drag range.
- **Carry measured velocity into the settle**, not just into target selection. Convert units if the animation API requires it.

### 3. Make settling quiet and interruptible

**[Proposed tuning · Not measured]**

| Parameter | Starting recommendation |
|---|---|
| Drag interpolation | None; direct pointer tracking |
| Settle | Critically damped spring |
| Damping ratio | `1.0` |
| Response | Approximately `0.3s`, not a fixed duration |
| Overshoot | None by default |
| Re-grab | Immediate, from displayed position |

Use a spring implementation that exposes current position and velocity. Retarget without resetting momentum unnecessarily; once dragging begins, the pointer owns movement.

Render with `translateY()` on a dedicated positioning layer, synchronized to the display clock. Cache snap geometry outside the gesture hot path. Remove `transition: all` and avoid competing CSS and JavaScript animation owners.

Replace whole-sheet scaling with a handle color or contrast change on press.

### 4. Preserve feedback under Reduced Motion

- Keep user-controlled dragging directly responsive.
- Remove automatic large-distance settling, elastic resistance effects, bounce, and scaling.
- Commit the selected detent immediately on release; optionally use a brief, localized opacity or color change.
- Provide keyboard-operable controls for all three states, with a visible and accessible indication of the current state.
- Preserve focus and prevent concealed content from remaining interactable.

## Evidence boundary

**Verified statically:** The supplied handlers, position writes, timing, easing, animation fill behavior, and CSS declarations; the absence of gesture ownership, velocity sampling, and Reduced Motion handling in the excerpt.

**Unverified:** Actual tracking accuracy, perceived latency, snap geometry, scroll arbitration, frame performance, interruption continuity, accessibility behavior, and surrounding application safeguards. These are predicted risks, not observed runtime failures.

## Smallest runtime validation plan

| Check | Observable pass condition |
|---|---|
| Drag from different grab points; leave sheet bounds | Grabbed point remains within 1 CSS px of the pointer in normal range; capture persists; hover does not move the sheet. |
| Re-grab halfway through settling | No visible jump, dead period, or stale animation reclaiming position. |
| Slow drag, short flick, pause, reverse | Logged release velocity, projected endpoint, and selected detent agree with intent; all three states remain reachable. |
| Pull beyond limits, cancel, then scroll content | Resistance is bounded; cancellation leaves a valid state; content scrolling remains usable. |
| Keyboard and Reduced Motion | All three states are selectable and clearly indicated without large automatic travel or lost focus. |
| Record one drag-and-settle performance trace | No recurring gesture-induced layout reflow or dropped frames attributable to the interaction. |

**Validation status: Static critique only. No browser or device validation performed. No files changed.**
