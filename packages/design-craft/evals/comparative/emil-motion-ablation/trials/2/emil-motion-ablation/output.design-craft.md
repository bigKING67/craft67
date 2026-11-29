## Verdict
**[Static evidence] Not ready for a repeatedly used, calm operations app.** The snippet lacks a coherent drag lifecycle and interruptible settling. **[Design judgment]** Whole-sheet shrinking and a fixed 480 ms accelerating settle are poor defaults for precise, frequent interaction.

Evidence below refers only to the supplied snippet—not the surrounding application.

## Prioritized findings and direct-manipulation moves

### 1. P1 — The sheet is not attached correctly to the pointer
- **Evidence:** `startY` is unused; every `pointermove` writes viewport `clientY` directly to `top`, including moves without an active drag. Viewport and positioned-element coordinates may differ.
- **Move:** Track one active pointer. On press, record pointer Y and the sheet’s current displayed translation in compatible CSS-pixel coordinates. Drag using `initialSheetY + (pointerY - initialPointerY)`, preserving the grab offset. Capture the pointer; handle `pointercancel` and lost capture with explicit cleanup.
- **Acceptance / unknown:** Runtime must demonstrate no hover movement, no initial jump, and continued tracking outside the sheet.

### 2. P1 — Animation ownership and interruption are broken
- **Evidence:** `animating` blocks only `pointerdown`; move/up remain active. The animation handle is discarded, `fill: "forwards"` retains animated styling, and no final base position is committed. There is no cancellation/rejection cleanup.
- **Move:** Use explicit idle/dragging/settling states and one position owner. Re-grabbing must sample the current **displayed position and velocity**, cancel the old settle, and start tracking there—not at the previous target. Commit the final position, remove the finished effect, and prevent stale completion callbacks from resetting newer gestures.
- **Acceptance / unknown:** Re-grab and reverse direction mid-settle without jumps, stale effects, or locked input.

### 3. P1 — Reduced Motion and non-drag access are not represented
- **Evidence:** Neither snippet contains a reduced-motion branch or an alternative state-selection interaction. Surrounding controls and semantics are unknown.
- **Move:** Offer keyboard-operable collapsed/half/full controls with visible selected-state feedback. Under Reduced Motion, update geometry immediately rather than animating large travel; preserve orientation with a persistent state label and, optionally, a brief non-spatial highlight. Remove scaling and elastic overshoot. If direct dragging remains, keep it pointer-bound with no autonomous coast.
- **Acceptance / unknown:** All three states remain understandable and reachable with keyboard and Reduced Motion, including when the preference changes during a settle.

### 4. P2 — Release motion ignores momentum and ends abruptly
- **Evidence:** Selection uses only `nearestSnapPoint(sheet.offsetTop)`; no velocity is measured. A fixed 480 ms `ease-in` starts slowly and accelerates into the endpoint.
- **Move:** Sample recent pointer positions with monotonic timestamps; calculate release velocity in **CSS px/s**. Feed bounded velocity and current displayed position into a critically damped, non-bouncy settle; approximately 300 ms response is a tuning starting point, not a validated requirement.
- **Target semantics:** Preserve nearest-current-position selection unless momentum targeting is approved. A testable alternative is `projectedY = clamp(currentY + velocity * horizonSeconds, fullY, collapsedY)`, then select the nearest valid snap. Projection chooses a target; it does **not** replace velocity handoff.
- **Acceptance / unknown:** Compare slow release, fast flick, and reversal near snap boundaries; confirm predictable selection and a controlled stop.

### 5. P2 — CSS competes with direct manipulation
- **Evidence:** `transition: all 300ms` includes inline `top` changes. `top` is a layout-affecting property; `:active` scales the whole sheet to 96%.
- **Move:** Remove blanket transitions. Use a single `translateY` owner with no tween during dragging; coalesce updates to animation frames and keep layout reads out of the hot path. Replace whole-sheet scaling with restrained handle feedback. If any scale remains, isolate it on a separate layer from translation.
- **Acceptance / unknown:** Check pointer-to-sheet lag and record frame/layout behavior. This is a performance risk identified statically—not measured jank.

### 6. P2 — Gesture intent and bounds are unspecified
- **Evidence:** No drag threshold, bounds, content-scroll arbitration, or primary-pointer filtering appears.
- **Move:** Prefer a dedicated handle, an approximately 8–12 CSS-pixel intent threshold, and scoped touch-action behavior that preserves content scrolling. Ignore secondary pointers; constrain movement to valid extents, with optional gentle resistance outside bounds in standard motion only.
- **Acceptance / unknown:** Taps remain taps, content scrolls normally, and dragging beyond either extreme cannot strand the sheet.

## Verification boundary
**Verified by inspection:** The handlers, properties, timings, and missing branches described above.  
**Unverified:** Actual geometry, snap-point implementation, visual feel, frame rate, touch scrolling, accessibility elsewhere in the app, and browser/device behavior. No files were edited; no browser or device validation was performed.

## Smallest runtime validation plan
1. **One instrumented browser session:** Exercise all three states, hover, off-center grabs, out-of-bounds drags, cancellation, and mid-settle re-grabs. Log pointer ID, displayed Y, velocity, selected target, and lifecycle state. Covers findings 1, 2, 4, 6.
2. **One touch-device pass:** Repeat slow drag, flick, reversal, and content-scroll-versus-handle interaction. Record a short video and performance trace for findings 4–6; report device and refresh rate.
3. **Keyboard + Reduced Motion pass:** Reach every state without dragging, verify feedback/focus, and toggle Reduced Motion mid-settle. Covers finding 3.

Treat these as proposed checks—not validation results.
