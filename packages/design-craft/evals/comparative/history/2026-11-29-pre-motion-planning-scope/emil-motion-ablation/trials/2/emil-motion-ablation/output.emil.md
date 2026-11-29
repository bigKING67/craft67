## Verdict

**[Static evidence] This is not reliable direct manipulation yet.** Gesture ownership is missing, pointer position is mistaken for sheet position, and multiple motion systems compete. **[Design judgment]** For a repeatedly used operations app, prioritize immediate control and predictable settling—not scaling, bounce, or a long entrance-like animation.

Labels: **[Observed]** visible in the snippet; **[Risk]** consequence requiring runtime confirmation; **[Proposal]** recommended change.

## Prioritized findings

### P0 — Correctness and user control

- **[Observed] No active-drag or pointer-ID guard.** Every `pointermove` writes `top`, including mouse hover. Every received `pointerup` starts a snap, even without an accepted drag.
- **[Observed] Grab offset is lost.** `startY` is recorded but unused. Assigning `clientY` directly to `top` places the sheet edge at the pointer rather than preserving where it was grabbed. `clientY` and CSS `top` may also use different coordinate spaces.
- **[Observed] No pointer capture or cancellation handling.** There is no `pointercancel` or `lostpointercapture` cleanup. **[Risk]** Leaving the sheet or browser gesture takeover can lose the release and strand interaction state.
- **[Observed] Interruptibility is broken, not merely disabled.** `animating` rejects only `pointerdown`; move/up handlers still act. A settling sheet cannot be cleanly grabbed, while new writes and animations can still be issued.
- **[Observed] Animation ownership is incomplete.** The animation handle is discarded; `fill: "forwards"` retains its effect without committing a canonical final position. **[Risk]** Retained effects can mask subsequent inline updates, and overlapping completions can clear the shared flag at the wrong time. Cancellation would also reject `.finished` without cleanup.

### P1 — Motion quality and accessibility

- **[Observed] Three mechanisms affect the same interaction:** inline `top`, a `top` animation, and `transition: all`. The transition can smooth drag updates rather than track them immediately. **[Risk]** Their combined presentation needs inspection; exact lag cannot be established statically.
- **[Observed] Release ignores velocity.** Nearest-position snapping treats a deliberate flick like a slow release. A fixed `480ms ease-in` starts slowly and accelerates into the destination rather than decelerating to rest.
- **[Observed] The whole sheet shrinks on press.** `scale(0.96)` changes the surface’s geometry while it is being grabbed. **[Design judgment]** This weakens spatial stability and adds unnecessary repeated motion.
- **[Observed] No Reduced Motion branch is shown.** CSS alone would not disable the JavaScript animation.
- **[Observed] Bounds, scroll arbitration, and non-drag state controls are not shown.** Their absence from the complete product is unverified.
- **[Risk] Animating `top` can incur layout work.** No frame-rate or performance failure is proven by the snippet.

## Concrete direct-manipulation moves

1. **[Proposal] Use one position owner and explicit phases:** idle, dragging, settling. Track one accepted primary pointer; ignore unrelated events. Keep collapsed/half/full as semantic states separate from the current rendered position.
2. **[Proposal] On grab, take over the current presentation.** Sample the live position before cancelling the settle, transfer it into the position owner, then record pointer origin and sheet origin. No jump to the previous target, and no input lockout.
3. **[Proposal] Track by delta:** `y = sheetAtGrab + (pointerY - pointerAtGrab)`, in a consistent coordinate space. Use translation for movement; remove positional CSS transitions during tracking. Render the latest input at display cadence without introducing smoothing.
4. **[Proposal] Capture the accepted pointer and clean up all exit paths.** Handle release, cancellation, and capture loss idempotently. Cancellation should safely settle without interpreting it as a flick.
5. **[Proposal] Separate dragging from content interaction.** Prefer a dedicated handle with an intentional `touch-action` policy; preserve scrolling and controls inside the sheet. If dragging from content is required, define scroll-boundary handoff and a small intent threshold.
6. **[Proposal] Measure recent, timestamped movement.** Estimate release velocity, decay stale samples after a pause, and project a bounded endpoint—e.g. `y + velocity * projectionTime`. Snap among the three valid states with direction-aware thresholds/hysteresis. Tune projection; do not let tiny noisy movements skip states.
7. **[Proposal] Settle from current position and release velocity.** Use a retargetable, strongly damped spring with no decorative bounce as the starting point. Keep overshoot bounded; allow immediate re-grab and reversal. A spring is not inherently interruptible unless its controller is.
8. **[Proposal] Keep boundaries legible.** Use restrained resistance outside the valid range, then return to a valid snap. Replace whole-sheet scaling with immediate handle color/border feedback.
9. **[Proposal] Provide explicit collapsed/half/full controls with keyboard access and a persistent state indicator.** Keep focus stable and communicate committed state, not every drag frame.
10. **[Proposal] Reduced Motion: preserve outcome, remove autonomous travel.** Keep deliberate pointer tracking direct, but commit the release destination immediately, without spring, overshoot, or scale. Use a static state label/selected control, optionally a brief non-spatial opacity change. Programmatic and keyboard changes should also avoid large animated travel. Handle preference changes during a settle; do not simply remove the transform that positions the sheet.

## Verified / unverified boundary

**Verified only by inspection:** the event guards, assignments, animation options, and CSS shown above. No files were edited.

**Unverified:** actual positioning context, snap-point logic, full accessibility behavior, scroll behavior, animation-composition results, perceived timing, and performance. No browser or device validation was performed.

## Smallest runtime validation plan

Run one instrumented desktop browser session and one touch-device session; repeat the core checks with Reduced Motion enabled.

- **Ownership:** hover must not move the sheet; drag from different grab points, leave its bounds, release, cancel, and introduce a second pointer. No jumps or stuck state.
- **Handoff:** slow-release and flick toward each state; pause before release; re-grab and reverse mid-settle. No target jump, lockout, stale velocity, or duplicate completion.
- **Integration:** scroll sheet content, operate embedded controls, and select all states by keyboard. No accidental dragging or lost focus.
- **Reduced Motion:** test all three destinations and toggle the preference mid-settle. State remains clear; no large autonomous travel.
- **One short performance trace:** inspect drag and settle for layout work, delayed input presentation, and dropped frames. Check continuity at normal speed and frame-by-frame before tuning timing.
