## Verdict
**[Static evidence] Needs interaction corrections before motion polish.** The snippet does not reliably bind movement to an active drag, preserve the grab offset, or support interruption. **[Design judgment]** A delayed, accelerating settle and whole-sheet shrink are poor defaults for a calm tool used repeatedly.

### Prioritized findings and concrete moves

**1 · P1 — Drag ownership and coordinates are incorrect**
- **Evidence:** `startY` is recorded but unused; every `pointermove` writes viewport `clientY` directly to `top`. There is no active-pointer check, capture, or cancellation handling.
- **Risk / unknown:** Hover can reposition the sheet; grabbing away from its top can cause a jump. Exact displacement depends on positioning and containing-block geometry.
- **Move:** Track one primary pointer and an explicit idle/dragging/settling state. Capture the pointer; handle `pointercancel` and lost capture. Use one coordinate space: `y = initialSheetY + (clientY - initialPointerY)`. Apply a small intent threshold without a threshold-crossing jump; distinguish handle dragging from content scrolling.
- **Acceptance:** Hover does nothing; different grab locations preserve their offset; leaving the handle, cancellation, and extra pointers do not strand or move the sheet unexpectedly.

**2 · P1 — Settling blocks re-grabs without actually blocking movement**
- **Evidence:** `animating` guards only `pointerdown`; moves and releases remain active. `fill: "forwards"` retains animation ownership, with no committed final position or animation cleanup. Rejected `.finished` promises are not handled.
- **Risk / unknown:** Concurrent animations and competing position writes can produce discontinuities; their exact appearance requires runtime inspection.
- **Move:** Keep one animation owner. On re-grab, sample the current displayed position and velocity, cancel the old settle, and continue from that position—not the previous target. Commit the final position and collapsed/half/full state, then clear the animation. Make cleanup cancellation-safe.
- **Acceptance:** Re-grabbing early, midway, and near completion produces no jump or dead interval; rapid releases leave exactly one authoritative state.

**3 · P1 — Reduced Motion and non-drag operation are absent from the snippet**
- **Evidence:** No preference branch, alternate state controls, or semantic state feedback is shown.
- **Risk / unknown:** Whole-product accessibility cannot be inferred from this excerpt.
- **Move:** Under Reduced Motion, remove automatic large-travel settling, bounce, and sheet scaling. Apply the destination immediately, retaining clear state feedback through labels, selected controls, or a brief non-spatial change. Keep any direct dragging unsmoothed and user-controlled. Provide keyboard-operable controls for all three states, with stable focus and appropriate state semantics.
- **Acceptance:** With the preference enabled, every state remains reachable and identifiable without an animated spatial transition; dragging is never the sole means of operation.

**4 · P2 — Release motion ignores momentum and accelerates into arrival**
- **Evidence:** Target selection uses current position alone; all releases use `480ms` and `ease-in`, with no velocity sampling.
- **Risk / unknown:** Sluggish pickup and abrupt arrival are likely design consequences, not observed results. The intended snap-selection contract is unspecified.
- **Move:** Measure recent pointer samples with monotonic timestamps; express release velocity in **CSS px/s**. Start a critically damped, non-bouncy settle from the displayed position with bounded release velocity, converted to the animation API’s units. Treat roughly **0.3s response** as a tuning hypothesis, not a fixed-duration requirement.
- **Target semantics:** Preserve nearest-current-position selection unless momentum targeting is approved. As a separate experiment, compute `projectedY = clamp(y + velocity * horizonSeconds, fullY, collapsedY)`; if authorized, select the nearest valid snap to that bounded endpoint. Projection does not replace velocity handoff.
- **Acceptance:** Slow drags and fast flicks follow the agreed target rule; release does not visibly restart from rest or snap abruptly at arrival.

**5 · P2 — CSS adds lag, competing motion, and unnecessary emphasis**
- **Evidence:** `transition: all 300ms` applies broadly; position updates use `top`; `:active` scales the entire sheet to `0.96`.
- **Risk / unknown:** Transitions can make tracking trail input; `top` can incur layout work. Actual frame cost is unmeasured. Scaling a working surface can disturb perceived anchoring and text stability.
- **Move:** Remove transitions during dragging and replace `all` with explicitly scoped properties elsewhere. Drive translation with one transform owner, batching updates to the display clock and keeping layout reads out of the move loop. Replace sheet shrink with immediate handle color/border feedback. Bound travel to the three-state range; consider restrained edge resistance only in normal-motion mode.
- **Acceptance:** Drag tracking remains attached to the pointer, content does not shrink, bounds behave predictably, and a trace shows no recurring layout work attributable to drag-position updates.

## Verified / unverified boundaries
- **Verified by inspection only:** The code patterns and missing branches described above, limited to the supplied excerpt.
- **Unverified:** Actual gesture feel, rendered geometry, frame pacing, scroll arbitration, snap-point implementation, surrounding accessibility, and browser/device behavior.
- No files edited; no browser or device validation performed.

## Smallest runtime validation plan
1. **One instrumented browser pass:** Exercise all three states with slow drags and fast releases in both directions. Check hover, varied grab offsets, bounds, pointer exit/cancel, and repeated mid-settle re-grabs.
2. **One touch-device pass:** Check handle versus content scrolling, extra touches, capture/cancellation, and viewport changes. Record browser, device, and refresh rate.
3. **One accessibility pass:** Repeat state changes with Reduced Motion enabled, then keyboard-only; inspect focus and exposed state feedback.
4. Capture a short interaction recording plus one drag/settle performance trace. Log pointer position, displayed sheet position, release velocity, selected target, and final state. Use the acceptance checks above; screenshots alone cannot establish motion quality.
