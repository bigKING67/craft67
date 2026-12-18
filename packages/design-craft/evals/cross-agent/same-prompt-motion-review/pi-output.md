# Motion review — three-state gesture sheet

**Verdict: Block implementation approval.** The interaction needs a direct-manipulation model, not a better easing curve. The current implementation has structural problems with gesture ownership, continuity, release physics, and accessibility.

## 1. Evidence level and design read

**Evidence level: Static source review only.** The supplied JavaScript, CSS, and product brief establish implementation choices and design intent. They do not establish observed interaction quality.

**Reading this as:** a frequently used web operations surface for people managing ongoing tasks, with a calm utility aesthetic, optimized for repositioning a sheet without losing context.

The sheet should behave like a controllable extension of the workspace, not a modal performing an entrance animation.

## 2. Should this motion exist?

Yes, but only where motion communicates causality or preserves spatial continuity.

| Interaction phase | Decision | Rationale |
|---|---|---|
| Pointer down | Immediate, localized feedback | Confirm ownership without disturbing content. |
| Active drag | Direct tracking, no interpolation | The pointer controls position, not an animation clock. |
| Release | Brief, interruptible physical settling | Explain which state the sheet resolves to. |
| Boundary contact | Progressive resistance | Communicate the available range. |
| Whole-sheet press scale | Remove | Shrinking the workspace is unrelated to dragging. |
| Reduced Motion | Direct input and immediate state resolution | Preserve agency without autonomous spatial travel. |

Do not animate unrelated properties, content scale, or surrounding workspace elements merely because the sheet changes state.

## 3. Prioritized blocking findings

| Priority | Finding | Evidence and interaction consequence |
|---|---|---|
| **P0** | Gesture ownership is incomplete | `pointermove` writes position without checking an active drag or pointer identity. `startY` is unused, grab offset is missing, and capture/cancellation handling is absent. Hover movement, unintended repositioning, and loss of tracking are risks. |
| **P0** | Settling is not safely interruptible | `animating` rejects new pointer-down initialization while move/up handlers remain active. The forwards-filled animation and inline position can compete for ownership. Re-grabbing risks discontinuity or conflicting updates. |
| **P0** | Release ignores user momentum | `nearestSnapPoint(sheet.offsetTop)` uses position alone. The fixed `480ms ease-in` animation does not inherit release velocity. A short intentional flick can resolve like a slow drag, while the settle starts without the gesture's momentum. |
| **P1** | Presentation conflicts with direct manipulation | `transition: all 300ms`, repeated `top` writes, animated `top`, and whole-sheet `scale(0.96)` introduce competing motion mechanisms. These create tracking-lag, geometry-shift, and layout-work risks. |
| **P1** | Reduced Motion is unspecified | Neither the supplied CSS nor JavaScript provides a reduced-motion branch. Meaningful spatial movement has no demonstrated accessible alternative. |

The missing boundary model compounds the first and third findings: the drag has no explicit resistance or bounded release policy.

## 4. Eight concrete design moves

### 1. Give the handle immediate press feedback

On pointer down, change the handle's contrast, fill, or active treatment immediately. Keep sheet dimensions and content stable.

Remove `scale(0.96)` from the sheet. If any handle animation remains, isolate it from the layer responsible for translation.

### 2. Establish explicit gesture ownership

Use an `idle → dragging → settling` lifecycle, allowing `settling → dragging` at any time.

- Capture the active pointer and ignore additional pointers.
- Handle `pointerup`, `pointercancel`, and lost capture with deterministic cleanup.
- Track immediately on a dedicated handle.
- Introduce approximately 8–12 CSS px of intent threshold only where taps or nested scrolling compete with dragging.
- Scope `touch-action` to the handle so sheet dragging does not unnecessarily disable content scrolling.

### 3. Preserve 1:1 tracking and the grab offset

Use a consistent viewport-relative coordinate system in CSS pixels:

```text
grabOffset = pointerYAtDown - presentationYAtDown
dragY      = currentPointerY - grabOffset
```

Within the valid range, every pixel of pointer displacement should produce one pixel of sheet displacement.

Use a single translation owner, preferably `translateY()` relative to a stable base. Remove `transition: all`; do not ease or spring active dragging. Keep layout measurements out of the move loop and coordinate rendering with the display clock.

### 4. Interrupt from the current presentation value

On re-grab, sample the sheet's **currently displayed position and velocity**, not its previous logical target.

Stop the existing settle without reverting its presentation, transfer the displayed position into the drag model, and calculate a fresh grab offset. Preserve velocity for continuous animation retargeting; once grabbed, the pointer takes control.

No input lock, stale completion callback, or competing forwards-filled animation should own the sheet.

### 5. Measure and hand off release velocity

Maintain a short history of positions and monotonic timestamps over approximately **50–100 ms**.

Calculate signed vertical velocity in CSS px/s, with positive values downward. Account for pauses before release and late direction reversals.

Initialize the settle at the current presentation position with that measured velocity. Start with a critically damped spring (`ζ = 1.0`) and approximately `0.3s` response as a tuning hypothesis, not a fixed duration or validated value.

Avoid decorative bounce.

### 6. Select the snap state from a projected endpoint

For this three-detent sheet, distinguish a deliberate flick from a slow release at the same position.

A starting projection model:

```text
d         = 0.99
travel    = (velocityPxPerSecond / 1000) * d / (1 - d)
projected = clamp(currentY + travel, fullY, collapsedY)
target    = nearestSnapPoint(projected)
```

Default to adjacent-state flicks unless skipping `half` is an explicit product decision. Respect deliberate long drags and recent direction changes.

**Projection chooses the destination; velocity handoff controls how the sheet reaches it.** Both are necessary.

### 7. Introduce soft boundaries

Keep tracking linear between `full` and `collapsed`. Beyond those limits, progressively reduce the displayed displacement.

A starting resistance function:

```text
resisted = (overshoot * dimension * 0.55)
         / (dimension + 0.55 * abs(overshoot))
```

Apply it relative to the exceeded boundary, using signed overshoot and the available sheet travel as the dimension.

Return to a valid detent on release without theatrical rebound. Tune resistance against real touch interaction.

### 8. Provide a Reduced Motion and non-drag path

Honor `prefers-reduced-motion: reduce` in both CSS and the JavaScript settling mechanism.

- Retain user-controlled tracking and immediate handle feedback.
- Remove autonomous travel, elastic overshoot, scaling, and animated rebound.
- Resolve immediately to the selected detent with a static state indicator or restrained color feedback.
- Provide keyboard-accessible, non-drag controls for all three states, exposing the current state programmatically and preserving task focus.

## 5. Verified versus unverified

| Verified from supplied source | Unverified runtime behavior |
|---|---|
| Unconditional move-handler position writes | Whether hover or touch actually causes unintended movement |
| Missing grab-offset calculation and explicit pointer capture | Actual pointer-to-sheet tracking error |
| Input initialization guard during settling | Visible discontinuity on interruption |
| Position-only snap selection and fixed `480ms ease-in` | Perceived delay, momentum loss, or snap satisfaction |
| Layout-property animation and broad CSS transition | Computed-style interaction, forced layout, dropped frames |
| No Reduced Motion branch in the snippet | Actual system-preference behavior or app-wide accessibility coverage |

These findings justify blocking the proposed implementation without claiming that any particular visual defect was observed.

## 6. Minimal validation plan before approval

| Check | Method | Acceptance condition |
|---|---|---|
| Tracking and ownership | Browser pointer trace; grab at different offsets, move outside the handle, cancel, and introduce a second pointer. | In-range grab-point error ≤1 CSS px; no idle movement or stuck gesture. |
| Interruption | Re-grab early, midway, and late during settling; immediately reverse direction. | Starts from the displayed position without a jump, lockout, or stale animation takeover. |
| Release physics | Log position, signed velocity, projection, and selected target for slow drags, short flicks, pauses, and reversals. | Target selection matches intent and the settle inherits release velocity. |
| Boundaries and touch | Test both limits, nested scrolling, and cancellation on a real touch device at representative viewport sizes. | Progressive resistance, reliable recovery, reachable detents, and no unintended scroll capture. |
| Accessibility and context | Run with Reduced Motion enabled and operate all states using keyboard/non-drag controls. | No large autonomous travel; state feedback, focus, and relevant task context remain available. |
| Rendering | Capture a browser performance timeline during repeated dragging and settling under representative application load. | No drag-loop layout reflow or attributable dropped frames; inspect computed animation ownership. |

**Approval gate:** Resolve the five structural blockers, then demonstrate the acceptance conditions in a browser and on representative touch hardware.

**Review status:** Static critique complete. Browser, responsive, performance, Reduced Motion, and real-device validation remain unperformed. No files changed.
