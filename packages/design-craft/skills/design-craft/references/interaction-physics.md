# Interaction physics

Use this for drag, swipe, sheet, drawer, carousel, scrubber, reordering,
momentum, rubber-band, interruptible transition, or direct-manipulation work.
For ordinary hover/color transitions, `motion-quality.md` is sufficient.

## Contents

- [Direct response](#direct-response)
- [Presentation-value interruption](#presentation-value-interruption)
- [Spring language](#spring-language)
- [Velocity handoff and projection](#velocity-handoff-and-projection)
- [Soft boundaries and hysteresis](#soft-boundaries-and-hysteresis)
- [Performance and accessibility](#performance-and-accessibility)
- [Verification packet](#verification-packet)

## Direct response

- Show press feedback on pointer/touch down, not only on click/up.
- Preserve the initial grab offset from pointer-down (`grabOffset = pointerAtDown -
  presentationAtDown`) so the touched point never jumps or drifts under the
  finger (`position = pointer - grabOffset`); on dedicated drag handles track 1:1
  immediately, and apply an `8-12px`/pt/dp threshold only where taps or nested
  scrolling must be disambiguated.
- Use pointer capture or the native gesture equivalent so tracking continues
  outside the original bounds.
- Track a short time/position history so release velocity is measured rather
  than guessed from one event.
- State the coordinate space and units. For web examples, keep samples in CSS
  pixels with monotonic timestamps and report release velocity in CSS px/s;
  use points/s or dp/s only when the platform API uses those units.
- If drag translation and press feedback both write `transform`, give them
  separate wrapper layers or one explicit composed-transform owner. Do not let
  `translateY(...)` silently replace `scale(...)`, or vice versa.

## Presentation-value interruption

Gesture-driven motion must be interruptible:

- never lock input until a transition completes
- retarget from the current on-screen presentation value, not the previous
  logical target
- carry current velocity into the new target instead of restarting at zero
- decompose independent axes when their velocities differ

CSS transitions are acceptable for simple state changes that do not need to be
grabbed. A draggable sheet, scrubber, or thrown object needs a spring/animation
primitive that can read current position and velocity.

## Spring language

Reason in designer-facing parameters:

- **damping ratio**: `1.0` is critically damped with no overshoot; lower values
  add bounce.
- **response**: approximate time scale of the spring, not a fixed duration.

Starting points:

| Interaction | Damping | Response |
| --- | --- | --- |
| Reposition or settle | `1.0` | `0.4s` |
| Rotation or momentum response | `0.8` | `0.4s` |
| Drawer or sheet | `0.8` | `0.3s` |

Default to no bounce. Add subtle overshoot only when the user's gesture carried
momentum or the product's motion language explicitly calls for it.

## Velocity handoff and projection

The release animation starts at the finger's measured velocity. If an API uses
relative velocity:

```text
relativeVelocity = gestureVelocity / (target - current)
```

Match snap-target selection to the surface mechanics:

- **Multi-detent sheets, drawers, and pagers** (`collapsed / half / full`):
  position-only `nearestSnapPoint(current)` rejects short intentional flicks.
  Recommend one integrated release model:
  1. sample signed release velocity over a short recent window (~50-100ms) in
     CSS px/s, pt/s, or dp/s so a pre-release pause decays velocity toward zero;
  2. compute a bounded projected endpoint from the current presentation value;
  3. choose the nearest valid snap detent to that projected endpoint (clamping
     to adjacent detents unless fast multi-step flicking is intended, honoring
     late direction reversals, and gating dismiss/destructive detents behind a
     clear distance + velocity threshold);
  4. initialize the settle spring from the current presentation value and signed
     release velocity so settling never restarts from zero speed.
- **Discrete slot reordering (`nearestSlot`), scrubbers, or codebase-wide
  migration plans**: do not silently replace a project-owned slot or threshold
  rule with fling projection across unrelated items; keep the existing slot
  rule in the plan, hand off bounded velocity into the settle, and treat
  projected slot skipping only as a separately authorized product change.

```text
projection(v, d) = (v / 1000) * d / (1 - d)
projectedEndpoint = clamp(current + projection(releaseVelocity, 0.99), minSnap, maxSnap)
target = nearestSnapPoint(projectedEndpoint)
```

Use `d` near `0.99` for snappy sheet/drawer detents or `0.998` for scroll-like
momentum.

Naming a projected endpoint alone never satisfies velocity handoff. Measure the
release velocity with explicit units, choose the target under product-owned
semantics, then feed the measured velocity into the settle using the animation
API's required units.

## Soft boundaries and hysteresis

- Require roughly `8-12px`/pt/dp of movement before committing a drag
  direction so taps remain taps.
- Use progressive resistance beyond a boundary instead of a hard stop.
- Allow cancel-by-dragging-away and re-entry for press interactions.
- Resolve plausible gestures in parallel until intent is clear, then cancel
  losers without adding an arbitrary delay.

One useful rubber-band function is:

```text
(overshoot * dimension * constant) /
(dimension + constant * abs(overshoot))
```

Start `constant` near `0.55` and tune with real interaction evidence.

## Actions revealed by a swipe

Keep a concealed action out of keyboard focus and pointer hit testing until the
row reveals it. An element at `opacity: 0` can still receive input. Use
`inert` for the hidden action region when supported, or the component's
hidden/disabled state with equivalent behavior. Provide a non-gesture way to
reveal the action. If the row closes with focus inside it, return focus to its
visible trigger. In the browser, check the closed, revealed, and reclosed
states and exercise the action through the actual focus and pointer targets.

## Performance and accessibility

- Drive frame updates with the platform display clock and compositor-friendly
  properties or native transforms.
- Keep synchronous work, layout measurement, and allocation out of the gesture
  hot path.
- Test on 60 Hz and 120 Hz hardware when interaction feel is release-critical.
- Reduced Motion removes large travel, parallax, elastic overshoot, and looping
  motion while preserving causal feedback through short cross-fades, color,
  scale, or static state change.
- Reduced Transparency and increased contrast need independent material
  alternatives; they are not implied by Reduced Motion.

## Verification packet

Keep runtime validation plans proportional to the request—prefer the smallest
decisive check set, with an observable pass/fail condition for every check:

- 1:1 tracking and grab-offset preservation (touched point stays within <=1px of pointer)
- interruption without a visual jump (re-grab mid-settle starts at displayed position)
- release velocity, projected endpoint, and snap selection across slow drags, short flicks, pauses, and reversals
- boundary resistance, cancellation, and keyboard/non-drag + Reduced Motion parity
- frame-timeline check (no drag-loop layout reflow or dropped frames)

Record video/trace hashes or multi-refresh-rate (60/120 Hz) hardware matrices
only when running a live capture or release-certification audit, not as bloat in
a minimal static review plan. Static source checks cannot prove gesture feel; if
no runtime ran, report behavior as unverified rather than "correct."
