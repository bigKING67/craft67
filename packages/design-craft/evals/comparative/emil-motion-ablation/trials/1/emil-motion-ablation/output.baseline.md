## Verdict — revise before shipping

**[Static evidence]** This does not reliably implement direct manipulation: movement is not gated by an active drag, the sheet tracks the pointer’s absolute coordinate rather than its displacement, and release introduces delayed, accelerating motion.

**[Context judgment]** For a calm operations app used repeatedly throughout the day, prioritize a sheet that stays under the hand, settles promptly, and can be interrupted. The current scaling and lag add visual activity without clarifying collapsed, half, or full state.

## Prioritized findings

### P0 — Fix gesture ownership and position continuity
- **[Code]** `pointermove` updates `top` even without a preceding accepted `pointerdown`. Hover movement can reposition the sheet.
- **[Code]** `startY` is recorded but unused. Assigning `event.clientY` directly to `top` loses the initial grab offset and may mix viewport coordinates with containing-block coordinates. The sheet can jump on first movement.
- **[Code]** No active pointer ID, pointer capture, cancellation, or lost-capture handling is shown. Pointer exit, touch scrolling, or a second pointer can disrupt the gesture.
- **[Code]** The `animating` guard only blocks initialization. Move and release handlers remain live, so it does not actually lock out competing interactions.

### P1 — Use one position model and one motion owner
- **[Code]** Inline `top`, a CSS transition, and a filled Web Animation all attempt to control position. `fill: "forwards"` retains the animation’s effect; completion does not commit the target to the inline position or remove that effect. Subsequent dragging can conflict with the retained animation.
- **[Code]** `transition: all 300ms` applies to changing `top`, causing the visual position to chase pointer updates instead of following them directly.
- **[Code]** Animation cleanup only handles fulfillment. If cancellation is introduced, the rejected `finished` promise also needs cleanup.
- **[Risk, not measured]** Animating `top` can incur layout work. A translation is a better default for movement, but smoothness still requires runtime measurement.

### P1 — Make release feel like settling, not starting
- **[Code]** A fixed `480ms` `ease-in` starts slowly and accelerates toward the stop. It is a poor match for a release that should decelerate into place.
- **[Code]** Snap selection receives position only; no release velocity or direction is supplied. A deliberate flick and a slow release at the same position cannot be distinguished by this call.
- **[Unknown]** The implementation of `nearestSnapPoint` is absent, so snap bounds, thresholds, and state mapping cannot be assessed.

### P1 — Preserve feedback under Reduced Motion
- **[Code]** No reduced-motion branch is shown.
- **[Recommendation]** Remove animated travel between snap states in reduced-motion mode. Update the state immediately and retain explicit state feedback through labels, selection styling, and accessible semantics—not motion alone.

### P2 — Remove whole-sheet press scaling
- **[Code]** `.sheet:active` scales the entire sheet to `0.96`, including its contents, and can trigger from interactions within it.
- **[Context judgment]** That contraction is unnecessary for a positional gesture and can make controls feel unstable. Keep press feedback local to the drag handle or state controls.

## Concrete direct-manipulation moves

1. **Define state explicitly:** track the committed snap state, current visual offset, active pointer ID, drag origin, and any running settlement.
2. **Use a dedicated handle:** capture the accepted pointer; process only that pointer. Define `touch-action` on the handle so sheet dragging does not unnecessarily disable content scrolling.
3. **Preserve the grab offset:** calculate `startOffset + (clientY − startY)` in a consistent coordinate system. Clamp to valid collapsed/full bounds.
4. **Follow directly:** write a translation with no transition during dragging. Do not scale the sheet. Keep moving position on a wrapper if other transforms are needed.
5. **Allow interruption:** on a new drag, sample the currently displayed position, cancel settlement, and continue from that position without a jump.
6. **Settle intentionally:** use position plus a bounded velocity/direction bias to choose among the three states. Start with a short, non-bouncy ease-out—roughly **180–280ms as a tuning hypothesis**, not a validated specification.
7. **Finalize cleanly:** commit the exact target position and semantic state, remove the animation effect, and handle cancellation/lost capture through an explicit cleanup path.
8. **Offer non-drag controls:** provide keyboard-operable state selection with visible current-state feedback. Under Reduced Motion, those controls and release snapping should change state without large animated travel. Keep pointer tracking literal while the user is actively dragging; avoid autonomous continuation.

## Verified / unverified boundary

- **Verified by static inspection only:** the handlers, timing values, CSS effects, unused drag origin, and missing safeguards described above.
- **Unverified:** rendered appearance, actual layout cost, touch/scroll behavior, focus behavior, assistive-technology output, and subjective motion quality. Surrounding markup, positioning CSS, and snap logic were not provided.
- **No browser or device validation was performed; no files were edited.**

## Smallest runtime validation plan

1. **One desktop browser, mouse + keyboard:** confirm hover does nothing; drag from different grab offsets without jumps; reach all three states; interrupt settlement; release outside the handle. Verify state controls and visible focus.
2. **One representative touch device:** test slow drags, directional flicks, cancellation, and content scrolling. Confirm only the active pointer owns the drag and controls do not shift on press.
3. **Reduced Motion enabled:** exercise drag release and every state control. Confirm no animated snap travel and clear state feedback.
4. **One short performance trace:** inspect a drag and settlement for layout churn and dropped frames. Accept only if tracking is immediate, interruption is continuous, and visual and semantic states agree.
