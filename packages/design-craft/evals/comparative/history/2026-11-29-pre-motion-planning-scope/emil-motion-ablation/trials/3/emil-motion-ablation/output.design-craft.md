## Verdict — revise before shipping

**[Static evidence]** This is not yet a reliable direct-manipulation sheet: movement is not owned by an active drag, settling cannot be properly interrupted, and no Reduced Motion path is shown.  
**[Design judgment]** For a calm, frequently used operations app, prioritize immediate tracking, restrained settling, and explicit state feedback—not whole-sheet shrink effects.

### Prioritized findings and concrete moves

**1 · P1 — Drag ownership and coordinates are incomplete**
- **Evidence:** `pointermove` writes on every event, including mouse hover; `startY` is unused. `clientY` is viewport-relative, while `top` depends on positioning context. No pointer ID, capture, cancellation, or bounds are shown.
- **Risk / unverified:** Initial jumps, unintended movement, lost releases outside the sheet, and conflicts with content scrolling.
- **Move:** Track one primary pointer and an explicit idle/dragging/settling state. Preserve the grab offset with `y = initialSheetY + (clientY - initialPointerY)` in a consistent coordinate space. Capture the pointer; handle `pointercancel` and lost capture. Prefer a dedicated handle with deliberate `touch-action`, preserving content scrolling. Start with an approximately 8–12 CSS-pixel intent threshold; apply restrained resistance beyond full/collapsed bounds.
- **Acceptance:** Hover does nothing; dragging from different grab positions preserves the offset; leaving bounds, cancellation, and a second finger never strand the sheet.

**2 · P1 — Animation ownership and interruption are unsafe**
- **Evidence:** `animating` blocks only `pointerdown`; move/up handlers still run. No animation handle is retained. `fill: "forwards"` retains an animated value without committing it to the underlying style; completion only clears a boolean.
- **Risk / unverified:** Competing animations, stale completion callbacks, masked drag writes, and discontinuities when re-grabbing.
- **Move:** Give position one owner. On re-grab, sample current displayed position and velocity, cancel the settle, and begin tracking there—not at the previous target. On completion, commit the final position and semantic state, then remove the animation effect. Handle cancellation and ignore stale completion callbacks.
- **Acceptance:** Grab, reverse, and release repeatedly during settling with no position jump, input lock, or stale state update.

**3 · P1 — Reduced Motion and non-drag state access are missing from the excerpt**
- **Evidence:** Neither the JS animation nor CSS includes a preference branch; no alternative controls or state semantics are shown.
- **Risk / unverified:** Large automatic travel remains enabled; keyboard access and state comprehension cannot be established.
- **Move:** Check `prefers-reduced-motion` in both motion paths, including preference changes. Under reduction, commit snap changes without interpolated travel, bounce, or shrink; retain a brief color/opacity cue and explicit collapsed/half/full feedback. Keep any pointer-following movement directly user-controlled, without inertial continuation. Provide labeled keyboard-operable state controls and preserve appropriate focus and hidden-content behavior.
- **Acceptance:** All three states remain reachable and understandable without dragging; Reduced Motion introduces no large animated settle or programmatic travel.

**4 · P2 — Release motion discards gesture velocity**
- **Evidence:** Every release uses a fixed `480ms` `ease-in` animation. No velocity samples are collected; selection uses nearest current position.
- **Risk / unverified:** Slow initial response and abrupt stopping are plausible; actual feel is untested. Nearest-position targeting itself is not necessarily wrong.
- **Move:** Measure recent movement using monotonic timestamps, in **CSS px/s**. Feed bounded release velocity into an interruptible, critically damped settle; approximately **0.25–0.3s response** is a tuning starting point, not a guaranteed duration. Preserve nearest-position targeting unless momentum targeting is approved.
- **Optional experiment:** Compute `projectedY = clamp(y + velocity * 0.15, fullY, collapsedY)`—a bounded **150ms projection**—then choose the nearest valid snap only if that behavior is intended. Projection selects a target; velocity handoff separately governs the settle.
- **Acceptance:** Compare slow releases and fast flicks in both directions; confirm predictable snap selection, restrained stopping, and no accidental state skipping.

**5 · P2 — Layout motion and decorative scaling undermine directness**
- **Evidence:** Both drag and settle write `top`; CSS applies `transition: all 300ms` and scales the entire active sheet to `0.96`.
- **Risk / unverified:** Layout work and transition-retargeting lag are plausible. Whole-sheet scaling can shift the visual grab point and shrink operational content; neither performance nor appearance is measured.
- **Move:** Use a dedicated translation layer with `translateY`, updated at most once per animation frame. Disable transitions during tracking; remove `transition: all`. Replace whole-sheet scaling with immediate handle color/border feedback. If any local scale remains, isolate it from translation ownership.
- **Acceptance:** The sheet tracks 1:1 after intent recognition, text does not shrink on press, and a performance trace shows no repeated sheet-position layout work.

### Verified / unverified boundaries

- **Verified by inspection only:** The handler structure, property choices, configured durations/easing, and missing safeguards in the supplied excerpt.
- **Not established:** Surrounding positioning CSS, `nearestSnapPoint` behavior, full accessibility implementation, touch scrolling, actual smoothness, frame cost, or visual feel.
- No files were edited. No browser or device validation was performed.

### Smallest runtime validation plan

1. **Desktop browser:** Exercise all three states; hover, offset grabs, outside releases, cancellation, rapid reversal, and mid-settle re-grab. Record a short video plus pointer/position/state samples for findings 1–2.
2. **Representative touch device:** Repeat slow drags and flicks; test handle-versus-content scrolling, boundaries, and a second touch for findings 1 and 4.
3. **Keyboard + Reduced Motion:** Reach every state without dragging, check focus and state feedback, and toggle the preference during settling for finding 3.
4. **One performance recording under representative app load:** Inspect tracking and settling for finding 5. Record refresh rate; use its frame interval as a provisional budget—16.7ms at 60Hz or 8.3ms at 120Hz—and investigate missed frames rather than inferring smoothness from transform use alone.
