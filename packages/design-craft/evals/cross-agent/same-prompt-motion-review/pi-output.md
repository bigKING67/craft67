## 1. Evidence level and design read

**Verdict: block implementation approval on the supplied interaction contract—not on claimed observed feel.**

**Evidence: L0 static**, with supplied product context but no rendered evidence. This is a read-only design-craft critique; no files were edited and no browser/device validation was performed.

**Reading this as:** a frequently used web operations sheet for task-focused users, with calm utility styling, optimized for changing working space without losing context.

## 2. Should this motion exist?

**Yes, narrowly:** pointer-driven movement preserves direct manipulation; a restrained release settle can explain which of `collapsed`, `half`, or `full` was selected.

Do **not** animate:
- Position with an easing/transition while the pointer owns the drag.
- The entire sheet’s scale as press decoration.
- Unrelated properties through `transition: all`.
- Task content, focus, or scroll position merely because the sheet changes state.
- Large autonomous travel or elastic overshoot under Reduced Motion.

Repeated daily use favors immediate control and quiet state confirmation, not a fixed-duration performance.

## 3. Prioritized finding ledger

All five are **P1 approval blockers** in the supplied excerpt; runtime consequences remain hypotheses.

| ID | Static evidence and interaction reasoning | Runtime unknown | Repair / decisive acceptance |
|---|---|---|---|
| **F1 — Drag ownership and coordinates** | `startY` is unused; every delivered `pointermove` writes viewport `clientY` directly to CSS `top`, without a dragging guard. No pointer identity, capture, or cancellation handling is shown. This does not preserve a grab offset or establish a consistent coordinate space. | Whether hover moves the sheet, an initial jump occurs, or out-of-bounds touch loses control depends on actual layout/event delivery. | **M1–M2**; trace must show no idle movement, preserved offset, continuous capture, and clean cancellation. |
| **F2 — Competing motion owners** | `transition: all 300ms` includes `top` and the active `scale(0.96)`; WAAPI also animates `top`. Layout-position animation is a hot-path risk, and broad transitions conflict with immediate tracking. Whole-sheet shrinking lacks a utility purpose. | Effective CSS, layout cost, transition/WAAPI interaction, perceived lag, and text distortion are unmeasured. | **M1–M2**; computed styles and frame trace must show one position owner and no interpolation during dragging. |
| **F3 — No coherent interruption** | `animating` rejects only `pointerdown`; moves and releases remain unguarded. The animation handle is not retained, `fill: "forwards"` persists, and no final position is committed to the underlying style. Cleanup exists only on successful finish. | Re-grab discontinuity, competing animations, stale completion, and effective hit testing require runtime checks. | **M3**; repeated re-grabs must start at the displayed position, without stale callbacks taking ownership. |
| **F4 — Release lacks physical continuity** | Release uses nearest-current-position only, with no velocity samples or handoff; fixed `480ms ease-in` begins slowly and accelerates toward the endpoint rather than modeling a quiet settle. No boundary resistance is shown. | Actual feel and desirable flick semantics are unknown; nearest-position targeting is not inherently wrong. | **M4–M6**; inspect slow/fast releases, reversals, endpoint decisions, and boundary recovery. |
| **F5 — Reduced Motion contract absent** | Neither snippet branches on Reduced Motion despite meaningful spatial travel. Non-drag controls and accessible state feedback are not evidenced. | Other application code might supply accommodations; this excerpt cannot establish that. | **M7–M8**; verify reduced-motion behavior and keyboard state changes across all three states. |

## 4. Eight concrete design moves

1. **M1 — Immediate pointer-down feedback.**  
   Use a dedicated, clearly labeled drag handle with an immediate pressed color/border change; remove whole-sheet scaling. Keep content controls independently usable. A small intent threshold, provisionally **8–12 CSS px**, distinguishes taps from drags without delaying the pressed feedback.

2. **M2 — Establish true 1:1 tracking.**  
   Track one primary pointer; capture it and handle `pointercancel`/lost capture. Scope touch-action policy to the drag handle so content scrolling remains available. In one coordinate space, use `y = yAtGrab + (pointerY − pointerYAtGrab)`, preserving accumulated displacement when intent resolves. Drive one `translateY` owner on the display clock, with no position transition during drag. Only boundary resistance may depart from 1:1.

3. **M3 — Interrupt from presentation, not the last target.**  
   On re-grab, sample the animation’s current displayed position and velocity **before** stopping it; freeze that position and reset the pointer anchor there. Prefer a motion primitive exposing both values. The finger then owns movement—do not add stale momentum to pointer tracking. Retargeted autonomous motion carries current velocity. Guard stale completions; commit the settled position and remove finished animation effects.

4. **M4 — Hand measured velocity into settling.**  
   Keep a short timestamped position history, using CSS pixels and monotonic time; estimate release velocity in **CSS px/s**, including a near-zero result after a pause. Feed bounded velocity into the settle API in its required units. Start with a critically damped, non-bouncy spring, approximately **0.3s response** as a tuning hypothesis—not a fixed completion duration or measured result. Handle near-zero target distance without unstable velocity normalization.

5. **M5 — Make endpoint projection explicit but conditional.**  
   Preserve nearest-current-position selection unless momentum targeting is approved. A testable candidate is:  
   `projectedY = clamp(currentY + boundedVelocityPxPerSec * 0.15, fullY, collapsedY)`  
   Here **150ms** is a provisional projection horizon; velocity bounds need product/device tuning. If authorized, select the nearest valid snap point to `projectedY`; otherwise use projection only in comparison trials. Endpoint selection and velocity handoff are separate decisions.

6. **M6 — Use bounded soft edges.**  
   Beyond `full`/`collapsed`, map overshoot `o` through progressive resistance such as `o * D * 0.55 / (D + 0.55 * abs(o))`, where `D` is a positive viewport-related CSS-pixel dimension. Bound visible overshoot to protect task context, then settle to a valid endpoint without bounce. Recalculate valid snap geometry on viewport changes.

7. **M7 — Provide a Reduced Motion path.**  
   Read `prefers-reduced-motion` in both CSS and the gesture/settle controller. Preserve deliberate pointer tracking, but remove inertia, rubber-banding, scale, and large animated release travel; commit the selected snap immediately with static state feedback or a brief non-spatial highlight. Preference changes mid-settle must safely finalize/cancel motion. Do not crossfade the whole task surface.

8. **M8 — Make state changes usable without dragging.**  
   Provide keyboard-operable controls for the three states with visible focus and a clear current-state label. Announce committed state changes rather than every drag frame. Preserve task content, content scroll, and focus; collapsed regions must not leave invisible controls focusable.

## 5. Verified versus unverified

**Verified from the excerpt:** property choices, timing/easing, unused grab coordinate, unguarded move/up handlers, incomplete animation ownership, and absence of the listed branches **in the supplied code**.

**Not verified:** rendered appearance, lag, jumps, smoothness, frame rate, compositor behavior, actual touch cancellation, keyboard support elsewhere, responsive snap geometry, or real Reduced Motion behavior.

The numeric settings above are **starting hypotheses**, not measured fixes. No whole-product accessibility or performance conclusion follows from this excerpt.

## 6. Minimal validation plan before approval

- **Desktop browser, normal motion:** instrument pointer position, displayed sheet position, velocity, target, and active owner. Exercise all three states, slow drag, fast flick, reversal, release after pause, repeated re-grab, and release outside the handle. Check F1–F4 acceptance criteria.
- **Computed styles and performance capture:** inspect drag/settle ownership and record a frame timeline under representative operations-app load. Compare baseline and candidate; confirm no unintended layout animation or competing effects. Do not approve “smoothness” from a screenshot.
- **Real touch browser:** test capture, second-finger rejection, cancellation, handle-versus-content scrolling, and soft boundaries. Include 60Hz/120Hz hardware where supported and relevant; record device/browser/refresh rate.
- **Responsive and context checks:** test desktop and narrow viewports, resize/orientation changes, and all snap states. Confirm focused controls remain visible/reachable and task scroll/context survives.
- **Reduced Motion and keyboard:** repeat state transitions and mid-settle preference changes; require no large autonomous travel, persistent state feedback, and equivalent non-drag access.
- **Approval evidence:** retain trace/video and state captures with environment details; resolve F1–F5 against their acceptance criteria. Until then, runtime sign-off remains **incomplete**.
