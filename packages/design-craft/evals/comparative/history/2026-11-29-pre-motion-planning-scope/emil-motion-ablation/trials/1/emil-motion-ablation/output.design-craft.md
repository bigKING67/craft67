## Verdict — revise before shipping
**[Static evidence]** This is not yet reliable direct manipulation: movement lacks gesture ownership and grab-offset preservation, settling cannot be deliberately interrupted, and no Reduced Motion path is shown.  
**[Design judgment]** A repeatedly used, calm operations app needs immediate tracking and restrained settling—not whole-sheet shrinkage and a slow accelerating arrival.

### Prioritized findings and concrete moves

**1 · P1 — The sheet does not track an owned drag.**
- **Evidence:** `startY` is recorded but unused. Every `pointermove` writes viewport `clientY` into CSS `top`, without a dragging flag or pointer-ID check. These coordinate spaces are not necessarily equivalent.
- **Risk / unknown:** Hover can move the sheet; grabbing below its edge can cause a jump. Exact displacement depends on positioning and surrounding CSS.
- **Move:** Track `idle → pending → dragging → settling`; accept one primary pointer, preserve the rendered starting position and grab offset, and use `startPosition + (clientY - startY)`. Capture the pointer; handle `pointercancel` and lost capture. Use a small intent threshold, then track 1:1. Isolate a drag handle and define touch/scroll arbitration without disabling content scrolling.
- **Acceptance:** No hover movement, initial jump, second-pointer takeover, or stuck drag after cancellation or leaving bounds.

**2 · P1 — Animation ownership and interruption are broken.**
- **Evidence:** `animating` guards only `pointerdown`; moves and releases still run. The animation handle is discarded. `fill: "forwards"` retains animated `top` without synchronizing the underlying position. Rejected `finished` promises have no cleanup.
- **Risk / unknown:** Re-grabs can produce competing writes or overlapping animations; retained animation effects can obscure later inline updates.
- **Move:** Keep one motion owner. On re-grab, sample current rendered position and velocity, cancel the settle, and continue from that presentation—not the old target. On completion, persist position and semantic snap state, then remove the animation effect. Make cancellation cleanup safe against stale completion callbacks.
- **Acceptance:** Re-grab and reverse midway through settling with no jump, lockout, or late snap-back.

**3 · P1 — Reduced Motion and non-drag access are not represented.**
- **Evidence:** The shown path always requests 480 ms of travel; CSS adds a transition and scale effect. No preference branch or alternative state controls appear.
- **Risk / unknown:** Full-app accessibility cannot be determined from this excerpt.
- **Move:** Honor `prefers-reduced-motion` in both JavaScript and CSS. Preserve finger-controlled tracking, but remove autonomous large-distance settling, bounce, and sheet scaling: commit the selected state immediately, with a static state indicator or brief non-spatial feedback. Provide labeled, keyboard-operable controls for collapsed, half, and full states; keep focus in visible content.
- **Acceptance:** All three states remain understandable and reachable with keyboard and Reduced Motion, without animated large travel.

**4 · P2 — Drag and settle use conflicting motion treatments.**
- **Evidence:** `transition: all 300ms` applies to drag-written `top`; `:active` scales the entire sheet to `0.96`. Release uses a fixed 480 ms `ease-in`, which accelerates toward the endpoint rather than easing into rest.
- **Risk / unknown:** Trailing tracking, content shrinkage, abrupt arrival, and layout cost are plausible; smoothness and actual frame cost are unmeasured.
- **Move:** Disable positional transitions during tracking; use a single `translateY` owner, with geometry measured outside the move loop. Remove whole-sheet scale; use a restrained handle color or border cue. Settle with an interruptible, critically damped spring, starting around a 0.3 s response as a tuning hypothesis—not a fixed completion deadline.
- **Acceptance:** The sheet stays attached to the pointer and arrives without bounce or a visible stop; profile rather than assume transform usage guarantees smoothness.

**5 · P2 — Release intent and boundaries need explicit rules.**
- **Evidence:** Target selection uses only `nearestSnapPoint(sheet.offsetTop)`; no velocity samples or bounds appear. The helper’s behavior is unknown.
- **Risk / unknown:** Fast and slow releases may feel identical; snap validity, resize handling, and endpoint behavior cannot be established.
- **Move:** Measure recent release velocity in **CSS px/s** using monotonic timestamps; pass bounded velocity into the settle in the animation API’s units. Preserve nearest-current-position targeting unless momentum targeting is approved. As a separate experiment, compute `projectedY = clamp(currentY + velocity * horizonSeconds, fullY, collapsedY)` and choose the nearest valid snap to that endpoint. Bound travel, use only restrained edge resistance, and recompute snap geometry when the viewport changes.
- **Acceptance:** Slow releases, flicks in both directions, and endpoint drags resolve predictably to valid states; resizing preserves the semantic state.

### Verified / unverified boundary
- **Verified by inspection only:** The code paths and omissions identified above, within the supplied excerpt.
- **Unverified:** Rendered appearance, gesture feel, touch scrolling, performance, helper behavior, surrounding accessibility, and browser/device compatibility.
- No files edited; no browser or device validation performed.

### Smallest runtime validation plan — proposed, not executed
1. **One instrumented browser pass:** Exercise all three states, hover, off-center grabs, bounds exit, cancellation, rapid re-grab/reversal, slow release, and flicks. Record pointer position, rendered position, velocity, target, and motion state.
2. **One real touch-device pass:** Repeat key gestures while checking sheet-content scrolling and a second touch. Capture a short recording and one drag/settle performance trace; note browser and refresh rate.
3. **Reduced Motion + keyboard pass:** Reach every state, interrupt a transition, and resize once. Confirm immediate state placement, persistent feedback, visible focus, and no hidden focused content.

Use the acceptance checks above as the pass criteria; screenshots alone cannot establish direct-manipulation quality.
