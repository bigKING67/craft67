## Verdict — **not ready for repeated-use gesture interaction**

**[Static evidence]** The sheet does not reliably track an intentional drag, and its release animation conflicts with its positioning model. The long accelerating snap and whole-sheet shrink are poorly matched to a calm operations app.

**[Inference]** These choices are likely to feel jumpy, delayed, and difficult to interrupt. That is a prediction from the code—not an observed browser or device result.

## Prioritized findings

### P0 — Correctness and gesture ownership
- **[Static evidence] No active-drag guard.** Every `pointermove` received by the sheet changes `top`, including mouse hover. Returning from `pointerdown` while `animating` does not prevent subsequent moves or releases.
- **[Static evidence] No grab offset.** `startY` is recorded but unused. Assigning `clientY` directly to `top` puts the sheet’s top at the pointer rather than preserving the point grabbed. Viewport coordinates may also differ from the sheet’s positioning coordinates.
- **[Static evidence] No pointer capture, pointer identity, or cancellation handling.** A drag can lose its release outside the sheet; another pointer can interfere. `pointercancel` and lost capture have no cleanup path.
- **[Static evidence] Visual and underlying positions can diverge.** `fill: "forwards"` retains the animated `top` without committing the target to the inline position. Later writes can be masked by that animation, and repeated releases can accumulate retained effects.
- **[Static evidence] Animation completion is fragile.** Only successful completion clears `animating`; cancellation rejection is unhandled.

### P1 — Direct manipulation and settling
- **[Static evidence] Competing motion systems.** `transition: all 300ms` applies to drag-position writes and the active transform. Dragging should track input immediately, not chase it through transitions.
- **[Static evidence] Expensive positioning path.** Both dragging and settling animate `top`, which can trigger layout. The actual performance cost requires measurement.
- **[Static evidence] Release uses only position.** The call to `nearestSnapPoint` receives no release velocity. Intentional flicks and slow placements are treated alike.
- **[Design judgment] A fixed 480ms `ease-in` is an awkward settle.** It starts slowly and accelerates into an abrupt stop. Repeated use calls for prompt response and a quiet deceleration.
- **[Design judgment] Whole-sheet scaling weakens spatial stability.** Shrinking content to `0.96` on `:active` can affect ordinary presses as well as dragging. Prefer localized handle feedback.

### P1 — State and accessibility
- **[Static evidence] No explicit collapsed / half / full state is shown.** Position alone does not provide a reliable semantic state, keyboard operation, or state feedback.
- **[Static evidence] No Reduced Motion branch is shown.** The 480ms travel and active scaling remain unconditional in this excerpt.

## Concrete direct-manipulation moves

1. **Use one position model:** keep current position, drag origin, pointer origin, active pointer ID, semantic state, and active animation explicitly. Measure all snap points in the same coordinate space.
2. **Start on a dedicated handle:** preserve the grab offset; capture the initiating pointer; ignore unrelated pointers. Define touch-action on the handle deliberately, while preserving scrolling within sheet content.
3. **Track without easing:** compute `originY + (pointerY - originPointerY)`, clamp to bounds, and render through a dedicated translation layer. Remove blanket transitions and whole-sheet press scaling.
4. **Make interruption continuous:** when re-grabbed during settling, read the current visual position, cancel the old animation, and continue from that position—no jump and no input lockout.
5. **Settle from intent:** combine position with a short, filtered velocity estimate. Use bounded projection or explicit flick thresholds, plus hysteresis to prevent tiny movements from changing states.
6. **Use a restrained settle:** start with roughly **180–280ms**, distance-sensitive, using a decelerating curve or critically damped spring. Avoid overshoot by default. These are tuning candidates, not validated timings.
7. **Finish cleanly:** commit the destination position, remove the animation effect, and update semantic state. Handle release, cancellation, lost capture, and interrupted completion without stale callbacks.
8. **Preserve feedback with Reduced Motion:** keep intentional pointer tracking immediate; on release or button activation, switch directly to the chosen snap state rather than animating large travel. Remove scale effects; retain clear state labels, handle/selection styling, and accessible state feedback.
9. **Offer non-drag controls:** provide keyboard-accessible actions for collapsed, half, and full states. Preserve focus and communicate the selected state without announcing every drag frame.

## Verified / unverified boundaries

- **Verified by static inspection:** the handlers and CSS above contain the behaviors and omissions identified.
- **Unverified:** surrounding CSS and markup, snap-point math, scroll ownership, focus behavior, browser event delivery, rendered smoothness, and device performance.
- No files were edited; no browser or device validation was performed.

## Smallest runtime validation plan

Use one representative desktop browser and one real touch device:

1. **Ownership:** hover, drag from different grab offsets, release outside, cancel, and introduce a second pointer. Pass: no unintended motion, jump, or stuck gesture.
2. **Continuity:** drag to all three states; test slow release, flick, and re-grab mid-settle. Pass: predictable targets, continuous position, no retained-animation interference.
3. **Scroll and cost:** scroll sheet content, then drag the handle; capture one performance trace. Pass: correct gesture ownership and no recurring layout work from sheet-position animation.
4. **Accessible states:** operate all states by keyboard, then enable Reduced Motion. Pass: visible and accessible state feedback, stable focus, and no large animated snap travel.
