## Verdict — Rework the interaction before tuning the animation

**[Static evidence]** The implementation treats dragging and snapping as separate operations. It does not preserve grab position, release velocity, or reliable control during settling.

**[Predicted experience]** The sheet is likely to feel detached from the pointer, reluctant to reverse, and unnecessarily theatrical for a frequently used operations app.

**Design target:** Immediate tracking, predictable destinations, quiet settling, and continuous user control.

## Prioritized findings

| Priority | Evidence in the snippet | Consequence and recommended change |
|---|---|---|
| **P0 — Tracking** | `startY` is recorded but never used. `clientY` is assigned directly to `top`. | The sheet can jump toward the pointer on first movement. Preserve the grab offset and calculate displacement from the initial sheet position. |
| **P0 — Gesture ownership** | `pointermove` and `pointerup` are unconditional. No active pointer ID, capture, or cancellation handling. | Even an unpressed mouse movement can reposition the sheet. Track one active pointer, capture it, and handle cancellation and lost capture. |
| **P0 — Interruptibility** | `if (animating) return` blocks initialization, but not subsequent movement or release. | Re-grabbing can produce conflicting updates rather than a clean reversal. Interrupt the settle at its current displayed position and immediately transfer control. |
| **P0 — Competing motion** | `transition: all 300ms`, direct `top` writes, and a forwards-filled animation all affect positioning. | Tracking can lag, and retained animation effects can override subsequent writes. Give position one owner and remove transitions from the drag path. |
| **P0 — Reduced Motion** | Neither the CSS nor JavaScript handles motion preferences. | The large animated displacement remains. Provide an explicit reduced-motion interaction path. |
| **P1 — Destination selection** | `nearestSnapPoint(sheet.offsetTop)` uses position alone. | A deliberate flick and a slow release at the same position receive the same destination. Project momentum before choosing a snap point. |
| **P1 — Settling** | Fixed `480ms` with `ease-in`, regardless of distance or velocity. | Motion starts slowly, accelerates toward the stop, and discards gesture momentum. Use a velocity-aware, strongly damped settle. |
| **P1 — Rendering** | Repeated `top` mutations and `offsetTop` reads. | Layout work is a risk on the interaction path. Use a stable layout anchor and translate the sheet vertically. |
| **P2 — Press feedback** | `.sheet:active` scales the entire surface to `0.96`. | Shrinking the content changes its apparent relationship to the pointer. Highlight the handle instead. |

## Concrete direct-manipulation moves

### 1. Grab immediately

- Replace the animation lock with `idle → dragging → settling`, allowing `settling → dragging` at any time.
- On pointer-down, sample the current displayed translation **before** cancelling any active animation.
- Preserve that position, capture the pointer, and record its ID and initial coordinate.
- Give the handle immediate, subtle contrast feedback. Keep the sheet itself at full scale.

### 2. Follow the pointer

Use a single coordinate system, with positive Y pointing downward:

```js
nextY = startSheetY + (event.clientY - startPointerY);
```

- Track 1:1 within the full-to-collapsed range, without easing.
- Render through `translateY()` with display-synchronized updates.
- Apply progressively increasing resistance beyond the outer bounds.
- Restrict gesture-specific `touch-action` to the handle where possible. Preserve normal scrolling and interaction inside the sheet.
- Ignore unrelated pointers; clean up reliably on `pointercancel` and `lostpointercapture`.

### 3. Release with intent

Estimate signed velocity from recent timestamped pointer samples, accounting for a pause before release.

```js
projectedY = clamp(currentY + velocityY * 0.18, fullY, collapsedY);
targetY = nearestSnapPoint(projectedY);
```

**[Proposed starting value]** `0.18` is a projection horizon in seconds, assuming velocity in pixels per second—not a validated constant.

- A slow release should favor the nearest state.
- A purposeful flick should favor its direction of travel.
- Decide explicitly whether strong flicks may skip the half state.
- Feed the measured release velocity into the settling animation, not just destination selection.

### 4. Settle quietly

**[Proposed tuning]**

| Parameter | Starting point |
|---|---|
| Damping ratio | `1.0` — critically damped |
| Spring response | Approximately `0.30–0.35s` |
| Decorative bounce | None |
| Whole-sheet scale | None |
| Interruption | Available throughout |

Response is a tuning parameter, not a fixed completion duration. Avoid making short corrections consume the same time as full-height movements.

Maintain one authoritative position. Commit the final position and remove completed animation effects. Handle cancellation without allowing stale completion callbacks to overwrite newer gestures.

### 5. Preserve feedback under Reduced Motion

When `prefers-reduced-motion: reduce` is active:

- Replace animated settling with an immediate state change.
- Remove elastic overshoot, scaling, and large automatic travel.
- Preserve deliberate pointer-controlled movement where appropriate; offer direct state-selection controls that require no dragging.
- Confirm collapsed, half, or full state through a persistent indicator, handle treatment, or brief opacity change.
- Apply the preference to JavaScript-driven motion as well as CSS.

The user should still understand **which state was selected**, without needing to watch the sheet travel there.

## Evidence boundaries

**Verified from the supplied code:** Unused drag origin, unconditional movement, incomplete animation guard, position-only snapping, fixed accelerating easing, broad CSS transition, retained animation fill, whole-sheet scaling, and absence of explicit reduced-motion handling.

**Unverified:** Actual visual lag, frame drops, layout cost, perceived spring quality, scroll conflicts, snap-point geometry, and behavior in any particular browser or device. The recommendations above are implementation and tuning proposals, not measured results.

## Smallest runtime validation plan

| Test | Pass criterion |
|---|---|
| Grab at different heights; move slowly; release outside the sheet. | No initial jump, trailing motion, hover-driven movement, or stuck gesture. |
| Re-grab halfway through settling and reverse direction. | Immediate takeover from the displayed position, with no jump or stale snap. |
| Release slowly and flick from the same position in both directions. | Predictable destinations across all three states; momentum influences intentional flicks. |
| Scroll sheet content, cancel a gesture, and introduce a second pointer. | Content remains usable; only the owning pointer moves the sheet; cancellation recovers cleanly. |
| Enable Reduced Motion and select all three states. | Clear state confirmation without large animated travel, bounce, or scaling. |
| Record one drag–release–regrab performance trace. | Check for avoidable layout work, missed frames, competing animations, and discontinuities at handoff. |

Run the interaction checks with touch and mouse. Prioritize tracking and interruption before spending time adjusting spring parameters.
