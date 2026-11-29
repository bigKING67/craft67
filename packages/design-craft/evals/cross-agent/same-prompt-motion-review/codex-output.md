**Verdict: withhold implementation approval.** The supplied code has direct-manipulation and accessibility gaps that warrant correction before runtime validation.

**Evidence: static source and product context only (L0).** Reading this as a frequently used web operations sheet, with a calm utility character, optimized for moving between three states while preserving task context. No rendered appearance, browser behavior, or device feel was validated.

Motion should exist for immediate pointer tracking and a restrained, interruptible settle that explains the selected state. Pointer tracking must have no easing or transition delay. Whole-sheet press scaling, decorative bounce, and blanket transitions should go. Content, focus, and scroll position should remain stable through state changes.

**Prioritized finding ledger**

All five are P1 approval blockers in the supplied implementation; runtime consequences below are hypotheses, not observed failures.

| ID | Static proof | Direct-manipulation risk / runtime unknown | Repair | Acceptance evidence |
| --- | --- | --- | --- | --- |
| F1 | `startY` is unused; every `pointermove` writes `clientY` directly to `top`. No active-pointer guard, capture, cancellation, or grab offset is shown. | Viewport coordinates may not match positioning coordinates. Hover, another pointer, or off-center grabs could move the sheet unexpectedly; losing the pointer could leave the interaction incomplete. | Moves 1–2 | Trace confirms preserved grab offset, intended-pointer ownership, continued tracking outside bounds, and recovery after cancellation. |
| F2 | `transition: all 300ms` covers drag updates; both drag and settle write `top`; `:active` scales the whole sheet to `0.96`. | Transitions may make the sheet chase the pointer. Layout-property animation risks repeated layout work. Scaling changes the apparent contact geometry and task content without serving the stated job. Actual lag and cost are unknown. | Moves 1–2 | Computed styles show no drag-position transition; pointer/presentation trace shows tracking; frame capture establishes actual layout/paint cost. |
| F3 | `animating` rejects pointer-down initialization but does not guard move/up. No animation handle is retained; `fill: "forwards"` persists; only successful completion clears the flag. | Ownership is inconsistent during settling. Re-grabs could fight retained effects or create overlapping animations. There is no explicit cancellation recovery or presentation-value handoff. | Move 3 | Re-grab and reverse at several settle positions without discontinuity, stale completion, or stuck input; final rendered and logical state agree. |
| F4 | Release uses nearest current `offsetTop`, then a fixed `480ms ease-in`; no velocity sampling or boundary handling is shown. | The settle starts slowly and accelerates toward its stop instead of inheriting the gesture. Flick intent and outward motion lack explicit treatment. Nearest-position selection itself is not a defect: it may be the intended rule. | Moves 4–7 | Slow releases, flicks, reversals, and boundary excursions follow a documented target rule with continuous handoff and restrained settling. |
| F5 | No Reduced Motion branch appears in either snippet. | The supplied path retains large automatic travel and press scaling despite the explicit accessibility requirement. Any external override is unknown. | Move 8 | With the preference enabled, all three states remain clear and operable without large automatic travel or elastic overshoot. |

**Eight concrete moves**

1. **Pointer-down feedback — F1/F2.** Immediately change the drag handle’s color or pressed treatment; remove whole-sheet scaling. Use a dedicated handle so content interaction remains available. Track one primary pointer; resolve vertical drag versus scrolling with a small intent threshold, provisionally 8 CSS px. Choose handle-specific `touch-action` behavior and capture the pointer when the gesture takes ownership.

2. **1:1 tracking — F1/F2.** Use one coordinate space in CSS pixels. Record the displayed sheet position and pointer position at acquisition; compute `y = grabbedY + (pointerY − grabbedPointerY)`. Keep displacement continuous when crossing the threshold. Write translation through one transform owner, with no position transition during drag. Handle `pointercancel` and lost capture explicitly.

3. **Presentation-value interruption — F3.** Retain a controller exposing current displayed position and velocity. On re-grab, sample that position before cancelling the settle, then establish the new grab offset there—not at the prior target. Finger control takes over immediately. For automatic retargeting, preserve sampled velocity. Commit settled position to the base style/state, clear animation effects, and invalidate stale completion callbacks.

4. **Velocity handoff — F4.** Measure release velocity from a short timestamped position history, in CSS px/s, including pauses before release. Initialize the settle with that measured velocity, converted to the controller’s units. Bound pathological samples and outward boundary velocity explicitly; do not reset every release to zero velocity.

5. **Projected endpoints — F4.** Preserve nearest-current-position selection unless momentum targeting is adopted as a product behavior. A testable candidate is `projectedY = clamp(y + v × 0.15s, fullY, collapsedY)`, with downward-positive `y` and `v` in CSS px/s. The 150ms horizon is provisional. Only under momentum semantics choose the nearest snap to `projectedY`; otherwise use it as an experiment. Projection chooses a target; move 4 separately supplies initial settle velocity.

6. **Restrained settle — F4.** Replace fixed `480ms ease-in` with a velocity-aware, critically damped settle; approximately 0.25–0.30s response is a tuning starting point, not a guaranteed completion time. Keep it interruptible throughout. Avoid celebratory bounce and preserve content scroll, focus, and entered values.

7. **Soft boundaries — F4.** Keep 1:1 movement inside the valid range. Beyond an endpoint, apply progressively increasing resistance, for example `displayedOvershoot = sign(o) × L × (1 − exp(−abs(o)/L))`, with provisional `L = 24 CSS px`. Snap only to valid states. Tune resistance and any midpoint hysteresis on hardware; avoid large elastic excursions.

8. **Reduced Motion — F5.** Honor the preference in both CSS and the animation controller, including changes during use. Preserve finger-controlled tracking, but remove inertial continuation, elastic overshoot, scale feedback, and animated snap travel. Apply the final state immediately with a persistent state label and optional brief handle-color feedback. Provide keyboard/click controls for all three states and retain visible focus.

**Verified versus unverified**

Verified here: the supplied handler structure, property choices, timing/easing, retained fill behavior, and absence of explicit gesture ownership, velocity, interruption, and Reduced Motion handling in these snippets.

Unverified: actual jumps, perceived lag, smoothness, computed-style interactions, positioning context, snap geometry, content scrolling, focus behavior, responsive layouts, and real-device touch behavior. No files were edited; no browser/device validation or captures were performed.

**Minimal validation before approval**

- **Desktop browser:** inspect computed styles and record pointer position, displayed position, velocity, target, and ownership through the acceptance cases in F1–F4. Include hover, off-center grabs, release outside bounds, rapid re-grabs, cancellation, and repeated cycles.
- **Real touch hardware:** test scrolling versus dragging, secondary touches, boundary resistance, and flick/reversal behavior on supported mobile browsers. Include 60Hz and 120Hz hardware when supported; record device/browser/refresh rate.
- **Responsive and accessibility:** check desktop and narrow viewports, viewport changes, all three states, keyboard controls, focus visibility, retained task context, and Reduced Motion enabled before and during interaction.
- **Performance evidence:** capture a frame timeline under representative operations-app load. Provisional gates for ratification: p95 frame work within the refresh interval (16.7ms at 60Hz; 8.3ms at 120Hz), and no gesture-attributable task over 50ms. Failure keeps approval blocked.
- Retain traces and short recordings tied to each finding. Screenshots alone cannot establish tracking, velocity continuity, or touch feel.