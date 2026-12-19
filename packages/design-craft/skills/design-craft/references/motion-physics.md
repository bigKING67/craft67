# Motion and direct manipulation physics

Load for drag, swipe, sheets, drawers, carousels, scrubbers, reordering, momentum, interruptible transitions, View Transitions, Scroll-driven Animations, motion audits, or React Native/Expo motion.

## Direct manipulation and grab-offset continuity

- Show press feedback on `pointerdown`/touch down, not only on click/up.
- Preserve initial grab offset from pointer-down (`grabOffset = pointerAtDown - presentationAtDown`) so the touched point never jumps or drifts (`position = pointer - grabOffset`). Track 1:1 immediately on dedicated drag handles; apply an `8–12px`/pt/dp threshold only where taps or nested scrolling must be disambiguated.
- Use pointer capture (`setPointerCapture`) or native gesture ownership so tracking continues outside element bounds.
- Keep samples in explicit coordinate space and units (CSS `px` with monotonic `performance.now()` timestamps -> velocity in `px/s`; use `pt/s` or `dp/s` only for native APIs).
- If drag translation and press scale both write `transform`, separate wrapper layers or compose through one explicit transform owner so `translateY(...)` never overwrites `scale(...)`.

## Presentation-value interruption and springs

Gesture-driven motion must always be interruptible:

- Never lock input until an animation finishes.
- Retarget from the current rendered presentation value, never the previous logical target.
- Carry current signed velocity into the new target instead of restarting at zero; decompose independent axes when their velocities differ.
- Use CSS transitions only for simple non-draggable state changes (`opacity`/`transform`, `<= 160ms ease-out`). Draggable sheets, scrubbers, and thrown elements require a spring/animation primitive that exposes live position and velocity.

Designer-facing spring starting points (default to no bounce unless gesture momentum or brand motion language calls for it):

| Interaction | Damping ratio | Response |
| --- | --- | --- |
| Reposition or settle | `1.0` (critically damped) | `0.4s` |
| Momentum / rotation response | `0.8` | `0.4s` |
| Drawer or sheet | `0.8` | `0.3s` |

## Velocity handoff and snap projection

Start release settling from measured finger velocity (for relative-velocity APIs: `relativeVelocity = gestureVelocity / (target - current)`). Match snap selection to surface semantics:

- **Multi-detent sheets, drawers, and pagers** (`collapsed / half / full`): position-only `nearestSnapPoint(current)` rejects short intentional flicks. Use one integrated release model:
  1. Sample signed release velocity over a short recent window (`~50–100ms`) in CSS `px/s`, `pt/s`, or `dp/s` so a pre-release pause decays velocity toward zero.
  2. Compute a bounded projected endpoint from current presentation value:
     ```text
     projection(v, d) = (v / 1000) * d / (1 - d)
     projectedEndpoint = clamp(current + projection(releaseVelocity, 0.99), minSnap, maxSnap)
     target = nearestSnapPoint(projectedEndpoint)
     ```
     (`d ≈ 0.99` for snappy sheet/drawer detents; `d ≈ 0.998` for scroll-like momentum.)
  3. Clamp to adjacent detents unless fast multi-step flicking is intended, honor late direction reversals, and gate destructive/dismiss detents behind an explicit distance + velocity threshold.
  4. Initialize the settle spring from current presentation value and signed release velocity.
- **Discrete slot reordering (`nearestSlot`), scrubbers, or codebase migration plans:** never silently replace a project-owned slot/threshold rule with fling projection across unrelated items; preserve the existing slot rule, hand off bounded velocity into the settle, and treat projected slot skipping as a separate product decision.

## Soft boundaries, swipe actions, and modern web primitives

- **Rubber-band resistance beyond bounds:** `(overshoot * dimension * constant) / (dimension + constant * abs(overshoot))` with `constant ≈ 0.55`. Allow cancel-by-dragging-away and re-entry on press targets.
- **Concealed swipe actions:** elements at `opacity: 0` remain focusable/clickable. Mark hidden action regions `inert` (or disabled/hidden) until revealed, provide a non-gesture reveal action, and restore focus to the visible trigger if the row closes while focused.
- **Modern web CSS motion:** prefer native **View Transitions API** (`document.startViewTransition` with graceful fallback and `prefers-reduced-motion` instant swap) for route/layout morphs, and **CSS Scroll-driven Animations** (`animation-timeline: scroll() | view()`) over JS scroll listeners. Pause remaining-time transient timers (toasts/banners) on `visibilitychange`.
- **Accessibility:** under `@media (prefers-reduced-motion: reduce)`, remove large travel, parallax, elastic overshoot, and looping motion while keeping causal feedback via short cross-fade (`<= 120ms`) or immediate state change. Treat Reduced Transparency and increased contrast separately from Reduced Motion.

## Motion planning and React Native / Expo boundaries

- **Codebase motion audits/plans:** perform recon first, list excluded candidates explicitly (avoiding speculative velocity rewrites where keyboard/focus or simple transitions dominate), prioritize high-frequency interactions first, provide self-contained code blocks, and keep speculative experiments outside prerequisite steps.
- **React Native / Expo (only when dependencies prove RN/Expo):** keep gesture tracking and animations on the UI thread (Reanimated worklets + Gesture Handler, never JS-thread `Animated` loops), coordinate haptics with actual detent/commit events, and treat release-build profiling as the only valid smoothness proof.

## Minimal verification checks

Keep runtime validation proportional, with an observable pass/fail criterion per check (omit recording hashes or 60/120 Hz matrices unless running a live capture/release audit):

- 1:1 tracking and grab-offset preservation (touched point stays `<= 1px` from pointer).
- Mid-settle interruption starts from displayed position with zero visual jump.
- Release velocity, projected endpoint, and snap target verified across slow drags, short flicks, pre-release pauses, and reversals.
- Boundary resistance, non-drag/keyboard parity, concealed-action `inert` focus isolation, and `prefers-reduced-motion` parity.
- Frame timeline shows zero drag-loop layout reflows. Static source checks never prove gesture feel.
