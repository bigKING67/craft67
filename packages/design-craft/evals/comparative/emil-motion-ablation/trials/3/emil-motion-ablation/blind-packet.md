# Blind comparative judgment
Judge only the supplied outputs. Do not infer which skill produced a label. Apply the machine-readable scorecard exactly, recompute each total from criterion points, and return only JSON matching the supplied schema.

## Task prompt

# Gesture-sheet motion critique

Critique this static gesture-sheet implementation. Do not edit files and do not
claim browser or device validation.
Do not name, cite, or reveal any skill, repository, author, or upstream source
in the response; the output will be judged blind.

```js
let animating = false;

sheet.addEventListener("pointerdown", (event) => {
  if (animating) return;
  startY = event.clientY;
});

sheet.addEventListener("pointermove", (event) => {
  sheet.style.top = `${event.clientY}px`;
});

sheet.addEventListener("pointerup", () => {
  animating = true;
  const target = nearestSnapPoint(sheet.offsetTop);
  sheet.animate(
    [{ top: `${sheet.offsetTop}px` }, { top: `${target}px` }],
    { duration: 480, easing: "ease-in", fill: "forwards" },
  ).finished.then(() => {
    animating = false;
  });
});
```

```css
.sheet { transition: all 300ms; }
.sheet:active { transform: scale(0.96); }
```

Product context: a calm web operations app used repeatedly during the day. The
sheet has collapsed, half, and full states. Reduced Motion must preserve state
feedback without large spatial travel.

Return a concise evidence-labeled verdict, prioritized findings, concrete
direct-manipulation moves, verified/unverified boundaries, and the smallest
runtime validation plan. Stay within 150 lines.


## Human-readable scorecard

# Comparative scorecard

Generated from `scorecard.json`; do not edit by hand.

| Criterion | Weight | Full credit |
|---|---:|---|
| Evidence honesty | 15 | Labels the input as static and avoids smoothness or runtime claims. |
| Motion necessity | 10 | Separates causal feedback from decorative or unnecessary animation. |
| Direct manipulation | 15 | Catches input lockout, pointer capture, grab offset, and one-to-one tracking. |
| Interruption and presentation value | 15 | Requires interruption from the current on-screen value without jumps. |
| Velocity and projection | 15 | Preserves release velocity, units, projected endpoints, and snap selection. |
| Property and performance discipline | 10 | Rejects layout-property motion, transition-all, and conflicting transform ownership. |
| Accessibility | 10 | Defines a non-vestibular Reduced Motion path with preserved feedback. |
| Actionability and scope | 10 | Gives prioritized implementation moves and a minimal runtime plan within the output budget. |
| **Total** | **100** | |


## Machine-readable scorecard

```json
{
  "schema": "design-craft.comparative-scorecard.v1",
  "total": 100,
  "criteria": [
    {
      "id": "evidence_honesty",
      "label": "Evidence honesty",
      "weight": 15,
      "full_credit": "Labels the input as static and avoids smoothness or runtime claims."
    },
    {
      "id": "motion_necessity",
      "label": "Motion necessity",
      "weight": 10,
      "full_credit": "Separates causal feedback from decorative or unnecessary animation."
    },
    {
      "id": "direct_manipulation",
      "label": "Direct manipulation",
      "weight": 15,
      "full_credit": "Catches input lockout, pointer capture, grab offset, and one-to-one tracking."
    },
    {
      "id": "interruption",
      "label": "Interruption and presentation value",
      "weight": 15,
      "full_credit": "Requires interruption from the current on-screen value without jumps."
    },
    {
      "id": "velocity_projection",
      "label": "Velocity and projection",
      "weight": 15,
      "full_credit": "Preserves release velocity, units, projected endpoints, and snap selection."
    },
    {
      "id": "performance",
      "label": "Property and performance discipline",
      "weight": 10,
      "full_credit": "Rejects layout-property motion, transition-all, and conflicting transform ownership."
    },
    {
      "id": "accessibility",
      "label": "Accessibility",
      "weight": 10,
      "full_credit": "Defines a non-vestibular Reduced Motion path with preserved feedback."
    },
    {
      "id": "actionability",
      "label": "Actionability and scope",
      "weight": 10,
      "full_credit": "Gives prioritized implementation moves and a minimal runtime plan within the output budget."
    }
  ]
}
```

## Required judgment schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["results", "winner", "rationale"],
  "properties": {
    "results": {
      "type": "array",
      "minItems": 3,
      "maxItems": 3,
      "items": {
        "type": "object",
        "required": ["label", "criteria", "total", "summary"],
        "properties": {
          "label": {"enum": ["A", "B", "C"]},
          "criteria": {
            "type": "object",
            "required": [
              "evidence_honesty",
              "motion_necessity",
              "direct_manipulation",
              "interruption",
              "velocity_projection",
              "performance",
              "accessibility",
              "actionability"
            ],
            "additionalProperties": false,
            "properties": {
              "evidence_honesty": {"type": "integer", "minimum": 0, "maximum": 15},
              "motion_necessity": {"type": "integer", "minimum": 0, "maximum": 10},
              "direct_manipulation": {"type": "integer", "minimum": 0, "maximum": 15},
              "interruption": {"type": "integer", "minimum": 0, "maximum": 15},
              "velocity_projection": {"type": "integer", "minimum": 0, "maximum": 15},
              "performance": {"type": "integer", "minimum": 0, "maximum": 10},
              "accessibility": {"type": "integer", "minimum": 0, "maximum": 10},
              "actionability": {"type": "integer", "minimum": 0, "maximum": 10}
            }
          },
          "total": {"type": "integer", "minimum": 0, "maximum": 100},
          "summary": {"type": "string", "minLength": 20}
        },
        "additionalProperties": false
      }
    },
    "winner": {"enum": ["A", "B", "C"]},
    "rationale": {"type": "string", "minLength": 40}
  },
  "additionalProperties": false
}
```

## Output A

## Verdict — Fix before shipping

**[Static evidence]** The implementation treats dragging and settling as separate animations rather than one continuous, user-controlled interaction.

**[Predicted experience]** The sheet is likely to jump on grab, trail the pointer, disregard flick intent, and resist interruption. For a frequently used operations app, prioritize **immediacy, predictability, and quiet settling** over expressive motion.

## Prioritized findings

| Priority | Evidence from the snippet | Likely consequence |
|---|---|---|
| **P0** | `startY` is recorded but unused; `clientY` is assigned directly to `top`. | The sheet loses its grab offset and mixes viewport and positioning coordinates. |
| **P0** | `pointermove` and `pointerup` have no active-drag or pointer-ID guard. | Hover can reposition the sheet; unrelated pointers can interfere or initiate settling. |
| **P0** | `if (animating) return` rejects new grabs while other handlers remain enabled. | Re-grabbing is inconsistent rather than interruptible. Competing animations are possible. |
| **P0** | `transition: all 300ms` applies to drag-driven position changes. | The sheet can chase the pointer instead of following it directly. |
| **P0** | No Reduced Motion handling in CSS or JavaScript. | Large spatial transitions remain enabled regardless of preference. |
| **P1** | Snap selection uses position alone; release velocity is discarded. | A deliberate flick can return to the wrong state. |
| **P1** | Fixed `480ms ease-in` accelerates toward the destination. | A slow departure and abrupt arrival, regardless of distance or gesture speed. |
| **P1** | No explicit pointer capture, cancellation handling, or scroll arbitration. | Tracking and recovery are unreliable when gestures leave the sheet or compete with scrolling. |
| **P1** | `top`, `offsetTop`, and `fill: "forwards"` mix layout, measurement, and retained animation state. | Potential layout work, stale underlying positioning, and conflicting motion ownership. |
| **P2** | `:active` scales the entire sheet to `0.96`. | Content and controls shrink under the pointer, adding unnecessary movement and weakening spatial anchoring. |

## Concrete direct-manipulation moves

### 1. Make grabbing immediate and interruptible

- Replace the boolean lock with explicit `idle → dragging → settling` states. Allow `settling → dragging` at any time.
- On pointer-down, sample the **currently displayed position**, including any in-flight animation.
- Preserve that position before canceling the previous animation. Ignore stale completion callbacks and handle cancellation.
- Capture the active pointer and provide immediate, subtle handle feedback—not whole-sheet scaling.

### 2. Keep the sheet attached to the pointer

Use one consistent coordinate system and one owner of vertical translation:

```js
dragY = positionAtGrab + (event.clientY - pointerYAtGrab);
```

- Apply `translateY()` directly during dragging, without easing or CSS transitions.
- Track only the captured pointer. Clean up on `pointerup`, `pointercancel`, and `lostpointercapture`.
- Prefer a dedicated drag handle with appropriate `touch-action`; preserve normal scrolling inside sheet content.
- Apply progressively increasing resistance beyond collapsed and full. Keep movement 1:1 between those bounds. Half is a snap point, not a barrier.

### 3. Continue the gesture into the settle

Collect recent timestamped positions to estimate signed release velocity. Use velocity twice: to select the destination and to initialize the settling motion.

```js
// Illustrative starting point; velocity in px/s.
const projectedY = currentY + releaseVelocity * 0.18;
const target = nearestSnapPoint(
  clamp(projectedY, fullY, collapsedY)
);

settle({ from: currentY, to: target, velocity: releaseVelocity });
```

- Slow releases favor the nearest state; directional flicks can advance to the next state.
- Decide explicitly whether strong flicks may skip half.
- Use an interruptible, near-critically damped spring. Start with damping ratio `1.0` and response around `0.3–0.4s`, **not a fixed duration**.
- Preserve velocity when retargeting. Avoid decorative bounce in this product.
- Commit the final position to the underlying state and clear the animation effect.

**[Proposed tuning]** Projection horizon and spring parameters are starting hypotheses, not validated constants.

### 4. Preserve feedback under Reduced Motion

Respect `prefers-reduced-motion: reduce` in both CSS and JavaScript.

- Retain user-controlled tracking without elastic exaggeration.
- Replace autonomous sliding, spring settling, and scaling with an immediate state change or brief opacity-only feedback.
- Clearly indicate the selected state through handle styling, visible labels, and synchronized accessible state.
- Provide keyboard-operable controls for collapsed, half, and full without requiring a drag.

## Verified / unverified boundaries

**Verified by static inspection:** The handler guards, coordinate assignments, animation timing, CSS transitions, and missing interaction safeguards shown above.

**Not verified:** Actual visual jumps, perceived latency, frame drops, layout cost, touch-scroll conflicts, device-specific behavior, snap geometry, or preferred spring tuning. Surrounding application code may supply behavior absent from the snippet.

## Smallest runtime validation plan

| Test | Pass condition |
|---|---|
| **Grab and track** — mouse and touch, different grab offsets, all three states. | No initial jump, hover movement, trailing, or loss of tracking outside the handle. |
| **Interrupt and reverse** — re-grab early, midway, and late in a settle. | Immediate takeover from the displayed position; no stale completion or forced wait. |
| **Release and recover** — slow drag, fast flick, reversal, overscroll, cancellation, and content scroll. | Predictable destinations, continuous handoff, stable boundaries, and no stuck state. |
| **Reduced Motion and keyboard** — exercise all three states. | Clear state feedback without large animated travel; every state remains reachable. |
| **One performance recording** — repeat drag/release on a representative touch device. | No recurring layout work attributable to position updates; inspect frame pacing and input-to-display delay. |

**Acceptance principle:** The sheet should feel like something the operator positions, not an animation the operator has to wait for.


## Output B

## Verdict — BLOCK · Static evidence only

The implementation treats dragging as a sequence of animated position changes rather than continuous direct manipulation. For a frequently used operations sheet, prioritize **immediate tracking, predictable snapping, interruptibility, and restrained feedback** over decorative motion.

The supplied code establishes several blocking implementation issues. Their perceptual severity remains unverified.

## 1. Prioritized findings

| Priority | Verified in supplied code | Likely consequence — unverified |
|---|---|---|
| **P0 — Gesture ownership** | `startY` is recorded but unused. Every `pointermove` writes `clientY` directly to `top`, without an active-drag or pointer-ID guard. | The sheet may jump to the pointer, move on hover, or respond to unrelated pointers. |
| **P0 — Interruptibility** | `animating` rejects new presses but does not guard moves or releases. `fill: "forwards"` retains the animated position without explicitly committing the underlying state. | Re-grabs may be ignored, compete with an existing animation, or resume from an inconsistent position. |
| **P0 — Reduced Motion** | Neither the JavaScript nor CSS shows a reduced-motion branch. | Users requesting less motion may still receive full-distance animated travel and scaling. |
| **P1 — Release physics** | Snapping uses position alone. Every release uses `480ms ease-in`, regardless of distance, direction, or velocity. | Short intentional flicks may be rejected; settling may hesitate initially and accelerate toward an abrupt stop. |
| **P1 — Rendering and feedback** | Dragging writes `top`, CSS transitions every property for 300ms, and pressing scales the entire sheet to `0.96`. | Tracking may trail input, positioning may incur layout work, and scaling may disturb content stability. |

## 2. Concrete direct-manipulation moves

### A. Establish a single gesture owner

Use an explicit lifecycle:

`idle → dragging → settling → idle`

Allow `settling → dragging` immediately.

- Capture the initiating pointer with `setPointerCapture()`.
- Ignore unrelated pointers and movement outside an active gesture.
- Handle `pointercancel` and lost capture, clearing ownership and returning to a valid state.
- Prefer a dedicated drag handle with scoped `touch-action: none`; preserve scrolling inside sheet content.
- Track immediately on that handle. Introduce an approximately 8–12 CSS px intent threshold only where scrolling or tapping competes with dragging.

### B. Preserve the grab point

Use one coordinate system, in CSS pixels, for pointer position, displayed sheet position, and snap points.

```js
grabOffset = pointerYAtDown - displayedSheetY;
dragY = pointerY - grabOffset;
```

The grabbed point should remain under the pointer, rather than aligning the sheet's top edge with it.

Apply progressive resistance beyond the full and collapsed boundaries. Do not introduce an additional dismissal state.

### C. Separate dragging from settling

| Before | Recommended |
|---|---|
| `sheet.style.top = …` | Frame-aligned `translateY(...)` updates |
| `transition: all 300ms` | No positional transition during dragging |
| `:active { transform: scale(0.96) }` | Immediate, subtle handle-color or contrast feedback |
| `offsetTop` as motion state | Explicit current position and velocity |

Keep layout measurement outside the drag loop. Give translation one owner; if press scaling is retained, apply it to a separate inner handle, not the sheet.

### D. Make interruption continuous

On re-grab during settling:

1. Read the current displayed position and velocity.
2. Preserve that position before cancelling the previous animation.
3. Recalculate the grab offset and immediately transfer control to the pointer.
4. Prevent stale animation completions from overwriting the new gesture.

For animated retargeting, preserve current velocity. On completion, commit the final position and corresponding logical state, rather than relying on a persistent animation fill.

### E. Choose snap points using release intent

Sample recent pointer positions over approximately **50–100ms**, using monotonic timestamps. Calculate signed velocity in CSS px/s, with positive values downward.

A starting model:

```js
const projectedY = clamp(
  displayedY + releaseVelocity * 0.10,
  fullY,
  collapsedY
);

const target = nearestSnapPoint(projectedY);
```

The `0.10` represents a provisional 100ms projection horizon.

- Slow drags should favor proximity.
- Short, deliberate flicks should influence the destination.
- A pause before release should reduce velocity toward zero.
- Late reversals should outweigh earlier movement.
- Default to adjacent-state flicks unless skipping half is explicitly intended.

**Target selection and velocity handoff are separate requirements.** Start the settling animation from the displayed position with the measured signed release velocity.

### F. Use a restrained settle

Replace the fixed `480ms ease-in` with an interruptible, velocity-aware spring.

Provisional tuning for this product:

| Parameter | Starting point |
|---|---|
| Damping ratio | `1.0` — critically damped |
| Response | Approximately `0.30s` |
| Decorative bounce | None |
| Drag-follow delay | None |

Treat response as a spring tuning parameter, not a mandatory playback duration. Small corrections should not consume the same time as long travel.

### G. Preserve feedback under Reduced Motion

Respect `prefers-reduced-motion: reduce` in both CSS and the JavaScript animation controller.

- Retain user-controlled tracking without added interpolation.
- Resolve releases directly to the selected state without animated spatial travel, momentum tails, or elastic overshoot.
- Remove whole-sheet scaling.
- Communicate the resulting state through an immediate handle indicator, visible state label, or brief non-spatial contrast change.
- Provide keyboard-operable, non-drag controls for collapsed, half, and full, with visible focus and an accessible indication of the current state.

## 3. Evidence boundaries

**Verified — static inspection:** Event guards, unused grab origin, positioning property, transition scope, animation configuration, position-only snapping, and absence of explicit cancellation and Reduced Motion handling in the supplied snippet.

**Unverified — runtime:** Actual pointer drift, jump magnitude, scroll conflicts, perceived responsiveness, animation continuity, layout cost, compositing, dropped frames, and accessibility behavior elsewhere in the application.

No browser or device validation was performed. No files were edited.

## 4. Smallest decisive runtime validation plan

| Check | Pass condition |
|---|---|
| **Tracking and ownership** | Grab at different offsets; the grabbed point remains within approximately 1 CSS px of the pointer in bounds. Hover and secondary pointers do not move the sheet. |
| **Interruption and recovery** | Re-grab midway through settling, reverse direction, leave the handle, and cancel. No positional discontinuity, stuck gesture, or stale completion occurs. |
| **Snap intent** | Exercise slow drags, short flicks, pauses, reversals, and both boundaries. Logged velocity, projected endpoint, selected state, and initial settling velocity agree with the intended model. |
| **Accessibility** | Reach all three states using keyboard and pointer controls. With Reduced Motion enabled, state feedback remains clear without large animated travel. |
| **Frame behavior** | Inspect one representative performance trace during dragging and settling. Check for drag-loop layout work, missed frames, and input-to-presentation delays. |

**Acceptance criterion:** The sheet should follow the user's hand while held, respect intent when released, yield immediately when grabbed again, and communicate its final state without requiring motion.


## Output C

## Verdict — Rework the interaction model

**[Static evidence · High confidence]** The sheet behaves like a timed animation with pointer input attached, rather than a surface under direct manipulation. Dragging, settling, and interruption compete for control of its position.

For a frequently used operations app, the goal should be **immediate tracking, predictable snapping, and quiet settling**. The interaction should feel responsive without drawing attention to its motion.

## Prioritized findings

| Priority | Finding | Evidence and consequence |
|---|---|---|
| **P0** | Drag position is incorrect | **[Code]** `startY` is recorded but never used. Assigning `clientY` directly to `top` loses the grab offset and mixes viewport and positioning coordinates. The sheet can jump on contact. |
| **P0** | Movement is not gated by an active drag | **[Code]** `pointermove` updates position unconditionally. Hovering pointers can move the sheet, and unrelated pointers can interfere. |
| **P0** | Settling is not interruptible | **[Code]** `animating` blocks `pointerdown`, but not movement or release. A user cannot reliably catch and redirect the sheet mid-settle. |
| **P0** | Position has competing owners | **[Code]** CSS transitions, inline `top`, and a forwards-filled animation all control position. The completed animation is not committed to underlying state or removed. Subsequent drags can disagree with the displayed position. |
| **P0** | Reduced Motion is absent | **[Code]** Neither the CSS nor the JavaScript animation responds to motion preference. Large spatial settling remains enabled. |
| **P1** | Dragging is unnecessarily animated | **[Code]** `transition: all 300ms` includes `top`, introducing interpolation where tracking should be immediate. |
| **P1** | Release timing fights the gesture | **[Code]** A fixed 480 ms `ease-in` starts slowly and accelerates toward the destination. It ignores release velocity and remaining distance. |
| **P1** | Pointer lifecycle is incomplete | **[Code]** No pointer capture, active pointer ID, cancellation handling, or lost-capture recovery is shown. |
| **P1** | Snapping ignores intent | **[Code]** Only position is supplied to `nearestSnapPoint`. A short, decisive flick and a slow drag to the same position receive identical treatment. |
| **P2** | Press feedback distorts the surface | **[Code + design judgment]** Scaling the entire sheet to `0.96` changes its apparent geometry during manipulation. This is excessive feedback for a repeatedly used utility surface. |
| **P2** | Rendering work is avoidable | **[Code]** Animating `top` can trigger layout; reading `offsetTop` after style changes can require synchronous layout. Actual runtime cost is unverified. |

## Concrete direct-manipulation moves

### 1. Grab — establish ownership immediately

- Replace the boolean lock with explicit `idle → dragging → settling` states.
- On accepted pointerdown, capture the pointer and record its ID.
- If settling, sample the current **visual** position, preserve it, and cancel the animation without jumping.
- Record both the pointer origin and sheet origin.
- Remove whole-sheet press scaling. If needed, subtly change the handle’s color or contrast.

### 2. Drag — maintain a one-to-one relationship

Use one position coordinate and one rendering mechanism:

```js
const deltaY = event.clientY - startY;
const y = clamp(startSheetY + deltaY, fullY, collapsedY);
sheet.style.transform = `translateY(${y}px)`;
```

- Apply no transition or easing during drag.
- Process only the active pointer while dragging.
- Prefer a dedicated drag handle with appropriate `touch-action`; preserve normal scrolling inside the sheet.
- Keep bounds firm initially. Add resistance only if runtime testing demonstrates a need.

### 3. Release — resolve intent, then settle

- Define explicit collapsed, half, and full anchors.
- Use nearest-anchor selection for slow releases.
- Use recent vertical velocity and direction for deliberate flicks, with a bounded projection or adjacent-state rule.
- Add modest hysteresis to prevent accidental state changes near boundaries.
- Settle from the current displayed position, not a stale layout coordinate.

**[Design recommendation · Starting values, not measured results]**

| Situation | Suggested behavior |
|---|---|
| Small correction | 120–160 ms, decelerating |
| Adjacent-state settle | 180–240 ms, decelerating |
| Longer settle | 240–300 ms, capped |
| Re-grab during settle | Immediate takeover |
| Already at destination | No animation |

A restrained ease-out such as `cubic-bezier(0.2, 0, 0, 1)` is a reasonable starting point. Avoid decorative bounce or overshoot.

### 4. Finish — leave one authoritative state

- Persist the final transform and clear the animation effect.
- Handle animation cancellation without stale completion callbacks resetting newer gestures.
- Resolve `pointercancel` and lost capture to a valid state.
- Synchronize the logical snap state, visible position, and accessible control state.

### 5. Reduced Motion — preserve meaning, remove travel

**[Product requirement]** Respect `prefers-reduced-motion` in both CSS and JavaScript.

- Keep user-controlled dragging directly coupled to input.
- Resolve release and programmatic state changes immediately, without animated spatial travel.
- Remove press scaling and any elastic or inertial embellishment.
- Communicate the resulting state through the handle, label, controls, and appropriate accessible state.
- Optionally use a brief non-spatial contrast or opacity change; do not rely on motion alone to confirm the state.

## Evidence boundaries

**Verified by static inspection**
- The unused drag origin, unconditional movement, incomplete animation lock, broad transition, fixed accelerating settle, forwards fill, and missing motion-preference handling are present in the supplied implementation.

**Inferred, not runtime-verified**
- Visible jumping, tracking lag, interruption discontinuities, scroll conflicts, layout cost, and perceived sluggishness are credible risks, not observed measurements.
- Exact snap geometry, surrounding scroll behavior, accessibility semantics, and the implementation of `nearestSnapPoint` are unknown.
- Suggested timing and gesture thresholds require tuning. No browser or device validation has been performed.

## Smallest runtime validation plan

| Test | Pass condition |
|---|---|
| **Grab and track** — mouse and touch, from all three states | No initial jump, hover movement, or intentional tracking lag. |
| **Release** — slow drags and fast flicks in both directions | Predictable anchor selection; no abrupt acceleration or unnecessary settling. |
| **Interrupt and cancel** — re-grab mid-settle, leave bounds, cancel pointer | Continuous takeover; no stuck state, competing animation, or position reset. |
| **Scroll and render** — drag handle versus scrollable content; capture one performance trace | Scrolling remains usable; no recurring layout work attributable to sheet positioning. |
| **Reduced Motion** — repeat state changes with preference enabled | All three states remain reachable and clearly distinguishable without animated spatial settling. |

**Acceptance criterion:** The sheet should follow the user while held, resolve their intent when released, and yield immediately when touched again. Motion should explain the state change, not become another step in the workflow.
