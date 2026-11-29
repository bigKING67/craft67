## Verdict
**[Static evidence] This is not yet reliable direct manipulation.** Input ownership, coordinate mapping, and animation ownership are broken or missing. For a repeatedly used operations app, prioritize predictable tracking and immediate reversibility—not decorative bounce or whole-sheet scaling.

**Labels:** **Observed** = present in the snippet; **Risk** = inferred consequence requiring runtime confirmation; **Proposed** = implementation direction.

## Prioritized findings

### P0 — Establish a real drag lifecycle
- **[Observed]** `pointermove` writes position without checking whether a drag started. `startY` is stored but unused; no active pointer ID is tracked.
- **[Risk]** Mouse hover can move the sheet, additional pointers can interfere, and unrelated releases can trigger snapping.
- **[Observed]** `clientY` is a viewport coordinate, while `top` is interpreted in the element’s positioning context. The grabbed offset is discarded.
- **[Risk]** The sheet can jump toward the pointer on the first move; the exact error depends on omitted layout.
- **[Observed]** No pointer capture, cancellation, or lost-capture handling is shown.
- **[Proposed]** Track one eligible pointer; capture it; handle release, `pointercancel`, and `lostpointercapture` through an idempotent cleanup path. Define cancellation separately from a deliberate flick.

### P0 — Give one controller ownership of movement
- **[Observed]** CSS transitions, inline `top`, and a forwards-filled Web Animation all affect positioning. The animation handle is not retained.
- **[Risk]** `transition: all 300ms` can make dragging trail input. A retained animation can mask subsequent inline position writes; repeated releases can create competing effects.
- **[Observed]** `animating` blocks only `pointerdown`, not moves or releases. This is neither a safe lock nor genuine interruptibility.
- **[Proposed]** Use explicit idle → dragging → settling states, but permit settling → dragging at any moment. On grab, sample the current rendered position, transfer it into controller state, then cancel the old animation without a jump.
- **[Proposed]** Commit the final position and clear the animation effect. Handle cancellation/rejected `finished` promises; prevent stale completion callbacks from resetting a newer interaction.

### P1 — Make release follow intent
- **[Observed]** Snapping receives position only; no release velocity is measured. Every settle uses `480ms ease-in`.
- **[Risk]** A flick and a slow drag ending at the same position behave identically. Ease-in starts slowly and accelerates toward an abrupt stop—the wrong character for a quiet settle.
- **[Proposed]** Choose among collapsed, half, and full using bounded momentum projection, with nearest-position snapping for near-zero velocity. Add hysteresis around snap boundaries to avoid indecision.
- **[Proposed]** Settle from the current position with release velocity using a retargetable, highly damped spring. Start without decorative overshoot; tune response rather than imposing the same duration on every distance.

### P1 — Preserve state feedback under Reduced Motion
- **[Observed]** Neither the JavaScript animation nor the CSS has a reduced-motion branch.
- **[Proposed]** Under `prefers-reduced-motion`, remove inertial travel, elastic rebound, and scale feedback. Commit snap changes immediately, with a persistent selected-state indicator and optional brief opacity/color confirmation.
- **[Proposed]** Keep deliberate pointer tracking directly controlled, without trailing motion. Offer explicit collapsed/half/full controls so changing state never requires a large drag. A CSS override alone will not disable the JavaScript animation.

### P2 — Remove motion that competes with the task
- **[Observed]** `:active` scales the entire sheet to `0.96`; movement animates `top`.
- **[Risk]** Scaling shifts content beneath the grab point and makes ordinary presses feel like panel deformation. `top` animation can incur layout work; actual cost is unmeasured.
- **[Proposed]** Remove whole-sheet press scaling. Use restrained handle feedback. Keep layout positioning stable and move with `translateY`; do not transition the drag transform. Scope any other transitions to named properties.

## Concrete direct-manipulation moves
1. **Grab:** On an eligible primary-pointer press, interrupt settling at the rendered position; record `pointerStartY` and `sheetStartY`. Prefer a dedicated handle so controls and text remain usable.
2. **Track:** Compute `y = sheetStartY + (pointerY − pointerStartY)` in one consistent coordinate space. Apply immediately, at most once per animation frame—no easing during drag.
3. **Disambiguate:** Define handle `touch-action` before the gesture starts; preserve content scrolling elsewhere. If content also initiates dragging, specify scroll-edge handoff and a small intent threshold.
4. **Constrain:** Track within valid bounds; use only modest progressive resistance outside them in standard-motion mode. Never permit an invalid final snap.
5. **Release:** Estimate velocity from recent timestamped samples, accounting for a pause before release. Project a bounded endpoint, select a valid snap, and hand velocity to the settle.
6. **Re-grab:** Preserve positional continuity immediately; allow reversal without waiting. Keep velocity continuity for automatic retargeting, but do not let inertia fight the user’s pointer.
7. **Confirm:** Maintain an explicit logical snap state, visible state feedback, and keyboard-operable state controls. Do not rely on animation completion as the only state signal.

## Verified / unverified boundaries
- **Verified by inspection only:** the handler guards, property writes, animation options, and missing handling described above.
- **Unverified:** positioning CSS, snap-point definitions, scroll containers, surrounding accessibility behavior, actual jumps, timing quality, frame cost, and cross-browser behavior.
- No files edited. No browser or device validation performed.

## Smallest runtime validation plan
1. **One mouse browser:** Hover without pressing; grab at different offsets; drag outside the sheet; release; re-grab and reverse mid-settle. Pass: no unsolicited movement, jump, lockout, or stale animation.
2. **One real touch device:** Test content scrolling versus handle dragging, a second finger, and cancellation. Pass: one owner, preserved scrolling, clean recovery.
3. **Three-state release matrix:** Slow drag, flick, and pause-then-release in both directions, including near bounds. Pass: predictable targets, no drift or excessive overshoot.
4. **Reduced Motion + keyboard:** Reach all states without large animated travel; verify persistent feedback and retained usable focus.
5. **One performance recording:** Inspect a drag and interrupted settle for layout work and frame stalls. Tune only after correctness passes.
