## Verdict

**[Static evidence] Not ready for reliable direct manipulation.** The sheet has no coherent drag lifecycle, cannot be cleanly interrupted, and uses competing animation mechanisms. **[Design judgment]** For a calm, frequently used operations app, prioritize immediate tracking, predictable snap choices, and quiet settling—not whole-sheet scaling or prolonged travel.

Labels below distinguish **observed code**, **likely consequences**, and **proposed changes**.

## Prioritized findings

### P0 — Gesture ownership and position are incorrect
- **[Observed]** `startY` is recorded but unused. Every `pointermove` assigns viewport-relative `clientY` directly to CSS `top`, without preserving the grab offset or checking for an active drag.
- **[Likely]** The sheet jumps toward the pointer; mouse hover can move it. Coordinate mismatch depends on the containing block.
- **[Observed]** No active pointer ID, primary-button filtering, pointer capture, cancellation handling, or scroll arbitration is shown.
- **[Likely]** Leaving the sheet, browser touch scrolling, or a second pointer can disrupt the interaction.

### P0 — The animation lock does not actually lock interaction
- **[Observed]** `animating` blocks only `pointerdown`; movement and release remain enabled. The animation handle is discarded.
- **[Likely]** Input during settling can modify underlying styles or create overlapping animations without establishing a valid new drag.
- **[Observed]** `fill: "forwards"` retains the animation’s effect, but no final position is committed to the underlying style and no cleanup occurs.
- **[Likely]** The retained effect can mask later drag writes. Cancellation would reject `.finished`; the fulfillment-only handler does not recover from that.

### P1 — Motion ownership undermines direct tracking
- **[Observed]** CSS transitions all properties for 300 ms while JavaScript writes and animates `top`. Pressing also scales the entire sheet to `0.96`.
- **[Likely]** Position updates trail input where CSS transitions apply; scaling moves the apparent grab point and shrinks content unnecessarily. Exact CSS/animation interaction needs runtime inspection.
- **[Observed]** `top` is layout-affecting. **[Unverified]** Actual layout cost and dropped frames have not been measured.

### P1 — Release ignores intent
- **[Observed]** The snap helper receives position only; no release velocity is measured or passed. Settling uses a fixed 480 ms `ease-in`.
- **[Likely]** A flick and a slow release at the same position choose the same target. Ease-in starts slowly rather than continuing the drag’s momentum, then reaches the target without a gentle deceleration.
- **[Unknown]** Snap thresholds, bounds, and tie-breaking are hidden inside `nearestSnapPoint`.

### P1 — Reduced Motion and non-drag access are absent from the snippet
- **[Observed]** No preference branch or alternative state controls are shown.
- **[Boundary]** This does not establish that the surrounding application lacks them.

## Concrete direct-manipulation moves

1. **Give one controller ownership of position.** Use a stable layout anchor and a `translateY` value; remove positional CSS transitions and whole-sheet active scaling. Use immediate handle color/border feedback instead.
2. **Track an explicit lifecycle:** idle → dragging → settling. Accept one primary pointer on a dedicated handle; preserve  
   `y = yAtGrab + (pointerY − pointerYAtGrab)`  
   in a consistent coordinate space. Capture the pointer and clean up on release, cancellation, or lost capture.
3. **Keep content scrolling separate.** Apply an appropriate `touch-action` policy to the handle, not indiscriminately to scrollable sheet content. Ignore ordinary content taps as drag starts.
4. **Allow re-grabbing at any instant.** Sample the current rendered position before cancelling the settle; transfer it into controller state and begin tracking there. Retarget automated motion from its current position and velocity, not its old target.
5. **Track recent timestamped movement.** Estimate release velocity from a short sample window, treating a pause before release as near-zero velocity.
6. **Choose a predictable destination.** Project `currentY + velocity × projectionHorizon`, bound the projection, then select collapsed, half, or full. Tune hysteresis and whether strong flicks may skip half; do not let tiny noisy movements change state.
7. **Settle quietly.** Use a velocity-aware, near-critically damped spring with no decorative bounce. Start with roughly a 0.3–0.4 s response as a tuning hypothesis, not a guaranteed duration. Use bounded resistance beyond the endpoints.
8. **Commit once and clean up.** Store the final numeric position and semantic state; remove the completed animation effect. Guard stale completion callbacks so an older settle cannot overwrite a newer drag.
9. **Provide explicit state controls.** Make collapsed/half/full reachable by keyboard and click, with visible selected-state feedback and appropriate accessible names/state.
10. **Honor Reduced Motion in JavaScript as well as CSS.** Keep user-controlled tracking immediate, but replace automatic long-distance settling with an immediate state change or brief opacity transition. Remove scaling and overshoot; preserve state labels and handle feedback. Never reset the positioning transform indiscriminately.

## Verified / unverified boundary

**Verified by static inspection:** the shown handlers, missing guards, unused start coordinate, timing/easing, retained fill, and CSS rules.

**Not verified:** rendered appearance, actual latency, frame rate, browser-specific behavior, scroll conflicts, snap helper behavior, surrounding accessibility, or device feel. No files were edited; no browser or device validation was performed.

## Smallest runtime validation plan

Use one desktop browser with a mouse and one touch device:

1. **Tracking:** grab at two handle offsets; hover without pressing; drag outside bounds and release. Pass: no jump, no hover motion, no lost release.
2. **Interruption:** re-grab and reverse halfway through settling; repeat rapidly. Pass: immediate takeover, no position discontinuity or stale completion.
3. **Intent:** release slowly and flick in both directions near each snap boundary; pause before release. Pass: predictable targets and no accidental skipping.
4. **Robustness:** cancel a pointer, introduce a second touch, and scroll sheet content. Pass: no stuck state or unintended sheet movement.
5. **Accessibility:** enable Reduced Motion and use keyboard state controls. Pass: all three states remain clear and reachable without animated large travel.
6. **One performance trace:** record drag → flick → re-grab. Inspect input-to-render delay and per-frame layout work; tune only after observing the result.
