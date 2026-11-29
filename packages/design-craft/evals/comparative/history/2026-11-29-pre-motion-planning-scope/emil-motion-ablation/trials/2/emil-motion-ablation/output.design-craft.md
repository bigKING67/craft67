## Verdict — revise before shipping

**[Static evidence]** This is an animated position setter, not yet a controlled gesture sheet. Input ownership, interruption, animation cleanup, and Reduced Motion need correction.  
**[Product judgment]** For a repeatedly used, calm operations app, prioritize immediate tracking and a restrained settle—not whole-sheet press scaling or a fixed 480ms flourish.

### Prioritized findings and concrete moves

**1. P1 — Drag ownership and coordinates are incomplete**
- **Evidence:** `pointermove` writes unconditionally—even without a press. `startY` is unused; viewport `clientY` is assigned directly to layout-relative `top`. No active pointer, capture, cancellation, or bounds are shown.
- **Risk, unverified:** Hover movement, grab-position jumps, lost releases, and conflicts with scrolling or child controls.
- **Move:** Use a dedicated handle and `idle / dragging / settling` states. Track one primary `pointerId`; preserve the grab offset with `startSheetY + (clientY - startPointerY)` in a consistent CSS-pixel coordinate space. Capture that pointer and handle `pointercancel` and lost capture. Start with an approximately 8px intent threshold; preserve taps and content scrolling. Scope `touch-action` to the handle rather than disabling scrolling across the sheet. Apply restrained resistance beyond full/collapsed bounds.
- **Acceptance:** Hover does nothing; off-center grabs preserve position; leaving the handle, cancelling, and adding a second pointer never strand the gesture.

**2. P1 — Settling cannot be safely interrupted**
- **Evidence:** `animating` rejects only `pointerdown`; moves and releases remain active. Animation handles are discarded. `fill: "forwards"` retains an animation effect without committing the final position to the underlying model. Completion has no cancellation handling.
- **Risk, unverified:** Competing animations, masked style writes, stale completion callbacks, or jumps on re-grab.
- **Move:** Keep one position/velocity owner and one animation handle. On re-grab, sample the current displayed position and velocity **before** cancelling; continue from there, never the previous target. Commit the settled position and semantic state, then remove the animation effect. Guard completion by animation identity and handle cancellation explicitly.
- **Acceptance:** Re-grabbing or reversing midway produces no position discontinuity; repeated releases leave one authoritative state and no retained competing effects.

**3. P1 — No Reduced Motion path is shown**
- **Evidence:** The supplied code always runs spatial settling and the CSS always permits press scaling.
- **Risk, unverified:** The implementation may violate the explicit requirement to preserve feedback without large travel.
- **Move:** Respond to `prefers-reduced-motion`, including changes while open. Remove animated snap travel, overshoot, and scaling; commit the selected state immediately with a persistent collapsed/half/full indicator and, optionally, a brief color or opacity cue. Provide keyboard-accessible controls for all three states, so dragging is not required. Keep any user-controlled tracking directly attached to input, without added inertia.
- **Acceptance:** All states remain identifiable and reachable with Reduced Motion and keyboard-only input; no large automated travel occurs.

**4. P1 — Motion properties and press feedback work against direct manipulation**
- **Evidence:** Both dragging and settling write `top`; `.sheet` transitions **all** properties for 300ms. `:active` scales the entire sheet to `0.96`.
- **Risk, unverified:** Transitioned drag updates can trail input; layout animation can add rendering work. Scaling may destabilize the apparent grab point and shrink operational content.
- **Move:** Use `translateY` for position, with **no transition during dragging**; coalesce writes to the display frame and keep layout reads out of the move loop. Remove whole-sheet scaling; give immediate handle color feedback instead. Limit any remaining transitions to named properties. Use one transform owner, or separate wrapper layers if multiple transforms are necessary.
- **Acceptance:** A pointer trace shows direct tracking; a performance trace establishes rendering cost rather than assuming transforms guarantee smoothness.

**5. P2 — Release behavior ignores velocity and uses a slow-start curve**
- **Evidence:** The settle is fixed at `480ms` with `ease-in`; target selection receives only current `offsetTop`. No velocity history is shown.
- **Risk, unverified:** Release may feel disconnected from the gesture, with a delayed start and abrupt arrival.
- **Move:** Measure recent movement with monotonic timestamps, reporting velocity in **CSS px/s**. Feed bounded release velocity into an interruptible, critically damped settle; start tuning around a **0.25–0.30s response**, not a mandatory duration. Avoid decorative bounce.
- **Target semantics:** Preserve nearest-current-position snapping unless momentum targeting is approved. A separate experiment can compute `projectedY = clamp(currentY + velocity * 0.15, fullY, collapsedY)` and select the nearest valid snap from that endpoint. Projection chooses a destination; it does **not** replace velocity handoff into the settle.
- **Acceptance:** Slow releases around both snap boundaries and fast flicks behave consistently with the agreed targeting rule; every state remains deliberately reachable.

### Evidence boundary

**Verified by static inspection:** The handlers, property choices, timing, easing, and missing safeguards described above in the supplied snippet.  
**Unverified:** Actual visual feel, frame performance, touch scrolling, surrounding accessibility behavior, snap-point geometry, and any protections elsewhere in the app. No files were edited; no browser or device validation was performed.

### Smallest runtime validation plan — proposed, not executed

1. **One representative browser, mouse and keyboard:** Exercise all three states; hover, off-center grab, slow release near each boundary, flick, rapid reversal, and mid-settle re-grab. Check findings 1, 2, and 5 with timestamped pointer/position/velocity logs and a short recording.
2. **One real touch device:** Repeat dragging while testing content scroll, leaving the handle, second-touch input, and cancellation. Confirm finding 1 without inferring touch behavior from mouse tests.
3. **Reduced Motion on, then toggled while settling:** Reach every state through both handle and keyboard controls; inspect state feedback and focus visibility against finding 3.
4. **One performance capture under representative app load:** Inspect drag/settle frames, layout work, and tracking delay for finding 4. Record browser, device, and refresh rate; tune only after observing the result.
