## Verdict — revise before shipping

**[Static evidence]** This implementation does not maintain a reliable grab → drag → release interaction. It can jump on contact, move without an active drag, and fight its own animations.  
**[Design judgment]** For a calm, frequently used operations app, prioritize predictable, interruptible movement over decorative scale effects or prolonged settling.

## Prioritized findings

### P0 — Gesture ownership and position are incorrect
- **[Static evidence]** `startY` is recorded but never used. Assigning `clientY` directly to `top` aligns the sheet’s top edge with the pointer instead of preserving the grab offset. It also mixes viewport coordinates with the sheet’s positioning coordinate system.
- **[Static evidence]** `pointermove` has no dragging or pointer-ID guard. A hovering mouse can reposition the sheet.
- **[Static evidence]** There is no pointer capture, `pointercancel`, or lost-capture cleanup. Releasing outside the sheet may leave the gesture unresolved.
- **[Static evidence]** `animating` blocks only `pointerdown`; moves and releases still execute. It neither freezes interaction consistently nor supports intentional interruption.

### P0 — Settling has competing sources of truth
- **[Static evidence]** Pointer moves write inline `top`, CSS transitions it, and a Web Animation also animates `top`.
- **[Static evidence]** `fill: "forwards"` retains the animated result without committing the target to the underlying position. Later inline writes can remain masked by that animation.
- **[Static evidence]** No animation handle is retained for cancellation. Repeated releases can create overlapping animations; one completion can clear `animating` while another still runs.
- **[Static evidence]** Only successful completion is handled. Adding cancellation would also require handling the rejected `finished` promise and resetting gesture state.

### P1 — Motion weakens direct manipulation
- **[Static evidence]** `transition: all 300ms` includes drag-position changes. Rather than tracking the pointer directly, the sheet is continually asked to interpolate toward it.
- **[Static evidence]** `.sheet:active` scales the entire sheet to `0.96`, including its content, during contact.
- **[Design judgment]** Remove whole-sheet scaling: it suggests a pressed button rather than a surface being moved. Use a restrained handle or border change for contact feedback.
- **[Design judgment]** A fixed `480ms ease-in` starts slowly and accelerates into the destination. That is a poor default for a release that should carry momentum briefly, then arrive gently.

### P1 — Snap intent and accessible state are incomplete
- **[Static evidence]** The visible call supplies only position to `nearestSnapPoint`; its implementation is unknown. No velocity sampling, bounds, or collapsed/half/full state commit is shown.
- **[Design judgment]** Position alone can misread a short, deliberate flick. Use release position plus bounded velocity projection; avoid letting noisy velocity skip states unexpectedly.
- **[Static evidence]** No Reduced Motion branch, keyboard alternative, or semantic state feedback is shown.

## Concrete direct-manipulation moves

1. **One owner, one position.** Track active pointer ID, initial pointer Y, initial rendered sheet offset, current offset, velocity samples, and semantic snap state. Keep movement in one coordinate system.
2. **Preserve the grab.** On a valid primary-pointer press, capture the pointer. Compute movement as `initialOffset + (currentY − initialY)`, clamped between full and collapsed bounds.
3. **Make dragging immediate.** Disable positional transitions while dragging. Render with a single `translateY` path rather than continuously changing layout `top`; coalesce writes per animation frame if needed.
4. **Allow interruption.** On a new grab during settling, read the current visual offset, cancel the settle animation, and continue from that exact position—no jump and no ignored input.
5. **Own scrolling deliberately.** Prefer a dedicated drag handle with appropriate `touch-action`. Keep sheet content scrollable; define any content-to-sheet handoff explicitly.
6. **Resolve every exit.** On release, select a snap using position and bounded velocity. On cancellation or lost capture, clear ownership and return to a valid state without treating it as a flick.
7. **Settle quietly.** Try a short, distance-aware decelerating settle, roughly **180–280ms as a tuning starting point**, with no bounce. Commit the final offset and semantic state, then remove the animation effect.
8. **Preserve feedback with Reduced Motion.** Keep user-driven tracking direct, but eliminate large automatic settling travel: commit the chosen state immediately, with an optional brief non-spatial handle/border cue. Remove scaling. Provide labeled controls and appropriate state semantics so dragging is not required.

## Verified / unverified boundaries

- **Verified by snippet inspection:** the event guards, coordinate assignment, animation options, and CSS behavior described above.
- **Unverified:** surrounding layout, snap implementation, existing accessibility controls, scroll handling elsewhere, runtime smoothness, and browser/device behavior.
- No files were edited; no browser or device validation was performed.

## Smallest runtime validation plan

1. **Pointer lifecycle:** hover without pressing; grab at two different heights; release outside; cancel; introduce a second pointer. Confirm no unsolicited movement, grab jump, or stuck gesture.
2. **State and interruption:** exercise all three snaps with slow drags and quick flicks; re-grab mid-settle. Confirm continuous position, one active animation, and agreement between visual and semantic state.
3. **Touch and scrolling:** on one touch device, drag the handle and scroll the content. Confirm intentional ownership without accidental page scrolling or blocked content scrolling.
4. **Reduced Motion and keyboard:** toggle the preference and use non-drag controls. Confirm all three states remain reachable and identifiable without large automatic travel.
5. **One performance trace:** inspect a drag plus settle for per-frame layout work and missed frames. Tune duration only after correctness is established.
