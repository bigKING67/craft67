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

## Verdict — Block · Static evidence

The sheet needs a direct-manipulation model, not a better easing curve. For a frequently used operations app, the priority is precise tracking, predictable snapping, immediate interruption, and quiet state feedback.

The supplied code establishes several correctness and accessibility issues. Actual motion quality remains unverified.

## Prioritized findings

| Priority | Finding | Evidence and consequence |
|---|---|---|
| **P0** | Broken drag ownership | **Code:** `startY` is recorded but unused. Every pointer move writes `clientY` directly to `top`, even without an active drag. **Risk:** unintended movement, jumps at pickup, and coordinate-space errors. |
| **P0** | No reliable interruption | **Code:** `animating` rejects pointer-down but leaves move and release handlers active. There is no animation cancellation, pointer capture, pointer identity check, or cancellation cleanup. **Risk:** competing animations, stale completion callbacks, and lost gestures. |
| **P0** | Missing Reduced Motion behavior | **Code:** neither CSS nor JavaScript contains a reduced-motion branch. **Consequence:** the implementation does not provide the required alternative to large spatial travel. |
| **P1** | Release ignores intent | **Code:** snapping uses position alone, followed by a fixed `480ms ease-in` animation. **Risk:** short intentional flicks may be rejected, while the slow initial acceleration may make repeated operations feel unnecessarily delayed. |
| **P1** | Competing motion mechanisms | **Code:** animated `top`, `transition: all 300ms`, persistent `fill: forwards`, and whole-sheet scaling coexist. **Risk:** delayed tracking, layout work, conflicting position ownership, and distracting content movement. |

## Concrete direct-manipulation moves

### 1. Establish a single gesture owner

Use explicit `idle → dragging → settling` states. Track one active `pointerId`, capture it on pickup, and ignore unrelated pointers. Handle `pointercancel` and `lostpointercapture` with deterministic cleanup.

A new grab must interrupt settling immediately, not wait for completion.

### 2. Preserve the grab offset

Use one coordinate space in CSS pixels. If `y` represents sheet translation:

```js
grabOffset = event.clientY - displayedY;
dragY = event.clientY - grabOffset;
```

Read the **currently displayed position**, not the previous snap target. Track 1:1 immediately on a dedicated handle. Introduce an approximately 8–12px intent threshold only where dragging competes with tapping or scrolling.

### 3. Separate tracking from animation

- Drive sheet translation through `transform: translateY(...)`.
- Apply no transition or easing during direct tracking.
- Cache snap geometry outside the gesture hot path; coalesce visual writes with `requestAnimationFrame`.
- Remove `transition: all` and whole-sheet `scale(0.96)`. Use subtle handle-color feedback on press instead.

This reduces structural performance risk without assuming a measured improvement.

### 4. Make boundaries predictable

Apply progressive resistance beyond the full and collapsed positions, while preserving exact tracking between them. Keep half-expanded as a genuine, reachable resting state.

Avoid elastic decoration during ordinary movement.

### 5. Snap using position **and** velocity

Measure signed vertical velocity over the most recent 50–100ms using monotonic timestamps, in CSS px/s. Account for pauses before release and late direction reversals.

A starting model:

```js
// Positive Y points downward.
const projectedY = clamp(
  displayedY + velocityY * 0.10,
  fullY,
  collapsedY
);

const target = nearestSnapPoint(projectedY);
```

The 100ms projection horizon is a tuning hypothesis, not a validated constant. Default to adjacent-state flicks unless skipping half-expanded is an intentional product behavior.

### 6. Preserve continuity through settling and re-grabbing

Replace fixed-duration `ease-in` with an interruptible, velocity-aware spring.

| Parameter | Starting recommendation |
|---|---|
| Initial position | Current displayed translation |
| Initial velocity | Measured signed release velocity |
| Damping ratio | `1.0` — critically damped |
| Response | Approximately `0.3s`, not a fixed completion deadline |
| Bounce | None by default |

On interruption, sample the live position and velocity before cancelling the old motion. Rebase the grab at that position; preserve velocity when retargeting rather than restarting from rest.

Commit the final position to the underlying state. Do not rely on persistent animation fill or allow obsolete completion callbacks to overwrite newer interactions.

### 7. Provide Reduced Motion and non-drag parity

Honor `prefers-reduced-motion: reduce` in both CSS and JavaScript.

- Preserve user-controlled tracking without inertia or elastic overshoot.
- Commit the selected state immediately on release, without animated travel.
- Confirm the new state through a persistent handle indicator, state label, or brief opacity change.
- Provide keyboard-operable controls for collapsed, half, and full states, with visible focus and accessible state feedback.

Reduced Motion should remove unnecessary movement, not information or functionality.

## Evidence boundary

**Verified from the snippet:** event-handler structure, unused grab origin, unconditional movement, animation configuration, positional snapping input, broad CSS transition, and absence of the shown accessibility and cancellation branches.

**Unverified:** actual pickup displacement, perceived latency, snap accuracy, nested scrolling behavior, frame pacing, layout cost, touch behavior, and the suitability of the proposed tuning values. The snap-point implementation and surrounding layout are also unknown.

## Smallest runtime validation plan

| Check | Pass condition |
|---|---|
| Drag from several grab positions and beyond sheet bounds | Grabbed point stays within 1 CSS px of the pointer inside valid bounds; tracking continues outside the handle; resistance occurs only beyond limits. |
| Slow drag, short flick, pause, and reversal | Recorded velocity, projected endpoint, and selected state agree with the intended three-state rules. |
| Re-grab mid-settle; cancel a gesture | No visible discontinuity, stale animation completion, stuck gesture, or unintended movement afterward. |
| Reduced Motion and keyboard operation | All three states remain reachable and distinguishable without animated spatial travel. |
| Record one representative drag-and-settle performance trace | No repeated drag-loop layout reflow or attributable dropped frames under representative app load. |

**Validation status:** static review only. No browser or device testing performed; no files changed.


## Output B

## Verdict — Rework the interaction before tuning the animation

**[Static evidence]** The implementation treats dragging and snapping as separate operations. It does not preserve grab position, release velocity, or reliable control during settling.

**[Predicted experience]** The sheet is likely to feel detached from the pointer, reluctant to reverse, and unnecessarily theatrical for a frequently used operations app.

**Design target:** Immediate tracking, predictable destinations, quiet settling, and continuous user control.

## Prioritized findings

| Priority | Evidence in the snippet | Consequence and recommended change |
|---|---|---|
| **P0 — Tracking** | `startY` is recorded but never used. `clientY` is assigned directly to `top`. | The sheet can jump toward the pointer on first movement. Preserve the grab offset and calculate displacement from the initial sheet position. |
| **P0 — Gesture ownership** | `pointermove` and `pointerup` are unconditional. No active pointer ID, capture, or cancellation handling. | Even an unpressed mouse movement can reposition the sheet. Track one active pointer, capture it, and handle cancellation and lost capture. |
| **P0 — Interruptibility** | `if (animating) return` blocks initialization, but not subsequent movement or release. | Re-grabbing can produce conflicting updates rather than a clean reversal. Interrupt the settle at its current displayed position and immediately transfer control. |
| **P0 — Competing motion** | `transition: all 300ms`, direct `top` writes, and a forwards-filled animation all affect positioning. | Tracking can lag, and retained animation effects can override subsequent writes. Give position one owner and remove transitions from the drag path. |
| **P0 — Reduced Motion** | Neither the CSS nor JavaScript handles motion preferences. | The large animated displacement remains. Provide an explicit reduced-motion interaction path. |
| **P1 — Destination selection** | `nearestSnapPoint(sheet.offsetTop)` uses position alone. | A deliberate flick and a slow release at the same position receive the same destination. Project momentum before choosing a snap point. |
| **P1 — Settling** | Fixed `480ms` with `ease-in`, regardless of distance or velocity. | Motion starts slowly, accelerates toward the stop, and discards gesture momentum. Use a velocity-aware, strongly damped settle. |
| **P1 — Rendering** | Repeated `top` mutations and `offsetTop` reads. | Layout work is a risk on the interaction path. Use a stable layout anchor and translate the sheet vertically. |
| **P2 — Press feedback** | `.sheet:active` scales the entire surface to `0.96`. | Shrinking the content changes its apparent relationship to the pointer. Highlight the handle instead. |

## Concrete direct-manipulation moves

### 1. Grab immediately

- Replace the animation lock with `idle → dragging → settling`, allowing `settling → dragging` at any time.
- On pointer-down, sample the current displayed translation **before** cancelling any active animation.
- Preserve that position, capture the pointer, and record its ID and initial coordinate.
- Give the handle immediate, subtle contrast feedback. Keep the sheet itself at full scale.

### 2. Follow the pointer

Use a single coordinate system, with positive Y pointing downward:

```js
nextY = startSheetY + (event.clientY - startPointerY);
```

- Track 1:1 within the full-to-collapsed range, without easing.
- Render through `translateY()` with display-synchronized updates.
- Apply progressively increasing resistance beyond the outer bounds.
- Restrict gesture-specific `touch-action` to the handle where possible. Preserve normal scrolling and interaction inside the sheet.
- Ignore unrelated pointers; clean up reliably on `pointercancel` and `lostpointercapture`.

### 3. Release with intent

Estimate signed velocity from recent timestamped pointer samples, accounting for a pause before release.

```js
projectedY = clamp(currentY + velocityY * 0.18, fullY, collapsedY);
targetY = nearestSnapPoint(projectedY);
```

**[Proposed starting value]** `0.18` is a projection horizon in seconds, assuming velocity in pixels per second—not a validated constant.

- A slow release should favor the nearest state.
- A purposeful flick should favor its direction of travel.
- Decide explicitly whether strong flicks may skip the half state.
- Feed the measured release velocity into the settling animation, not just destination selection.

### 4. Settle quietly

**[Proposed tuning]**

| Parameter | Starting point |
|---|---|
| Damping ratio | `1.0` — critically damped |
| Spring response | Approximately `0.30–0.35s` |
| Decorative bounce | None |
| Whole-sheet scale | None |
| Interruption | Available throughout |

Response is a tuning parameter, not a fixed completion duration. Avoid making short corrections consume the same time as full-height movements.

Maintain one authoritative position. Commit the final position and remove completed animation effects. Handle cancellation without allowing stale completion callbacks to overwrite newer gestures.

### 5. Preserve feedback under Reduced Motion

When `prefers-reduced-motion: reduce` is active:

- Replace animated settling with an immediate state change.
- Remove elastic overshoot, scaling, and large automatic travel.
- Preserve deliberate pointer-controlled movement where appropriate; offer direct state-selection controls that require no dragging.
- Confirm collapsed, half, or full state through a persistent indicator, handle treatment, or brief opacity change.
- Apply the preference to JavaScript-driven motion as well as CSS.

The user should still understand **which state was selected**, without needing to watch the sheet travel there.

## Evidence boundaries

**Verified from the supplied code:** Unused drag origin, unconditional movement, incomplete animation guard, position-only snapping, fixed accelerating easing, broad CSS transition, retained animation fill, whole-sheet scaling, and absence of explicit reduced-motion handling.

**Unverified:** Actual visual lag, frame drops, layout cost, perceived spring quality, scroll conflicts, snap-point geometry, and behavior in any particular browser or device. The recommendations above are implementation and tuning proposals, not measured results.

## Smallest runtime validation plan

| Test | Pass criterion |
|---|---|
| Grab at different heights; move slowly; release outside the sheet. | No initial jump, trailing motion, hover-driven movement, or stuck gesture. |
| Re-grab halfway through settling and reverse direction. | Immediate takeover from the displayed position, with no jump or stale snap. |
| Release slowly and flick from the same position in both directions. | Predictable destinations across all three states; momentum influences intentional flicks. |
| Scroll sheet content, cancel a gesture, and introduce a second pointer. | Content remains usable; only the owning pointer moves the sheet; cancellation recovers cleanly. |
| Enable Reduced Motion and select all three states. | Clear state confirmation without large animated travel, bounce, or scaling. |
| Record one drag–release–regrab performance trace. | Check for avoidable layout work, missed frames, competing animations, and discontinuities at handoff. |

Run the interaction checks with touch and mouse. Prioritize tracking and interruption before spending time adjusting spring parameters.


## Output C

## Verdict — Rework the interaction model

**[Static evidence · High confidence]** The sheet is implemented as a position animation with pointer input, rather than a directly manipulated surface. Dragging, settling, and interruption compete for control of the same position.

**[Design judgment]** For a frequently used operations app, the sheet should feel attached to the hand, predictable on release, and immediately available to grab again. Calmness should come from control and continuity, not slow animation.

## Prioritized findings

| Priority | Evidence | Finding and consequence |
|---|---|---|
| P0 | **Code** | `startY` is recorded but unused. Assigning `clientY` directly to `top` loses the grab offset and mixes viewport and positioning coordinates. The sheet can jump on initial movement. |
| P0 | **Code** | `pointermove` and `pointerup` have no active-gesture guard. Hover movement can reposition the sheet, and ignoring `pointerdown` during animation does not prevent subsequent handlers from running. |
| P0 | **Code** | No pointer capture, pointer identity tracking, or cancellation handling. Leaving the surface, interrupted gestures, and additional pointers can break interaction continuity. |
| P0 | **Code** | `transition: all 300ms` applies to positional updates during dragging. It introduces interpolation where the sheet should track input directly. |
| P0 | **Code** | `fill: "forwards"` retains the animation's presentation without committing the target to underlying position state. Subsequent updates can conflict with retained animation effects. |
| P0 | **Code** | No Reduced Motion treatment is shown. The 480ms spatial settle and active scale remain enabled in the supplied implementation. |
| P1 | **Code + inference** | Nearest-position snapping ignores release velocity and direction. A deliberate short flick can return to its starting state, while a slow placement and a fast throw receive identical treatment. |
| P1 | **Code + inference** | Fixed 480ms `ease-in` accelerates toward the destination rather than braking into it. Even a tiny correction receives a long settle with an abrupt stop. |
| P1 | **Code** | Animating `top` can incur layout work. Reading `offsetTop` after positional writes can require synchronous layout. Actual cost is unmeasured. |
| P2 | **Design judgment** | Scaling the entire sheet to `0.96` makes the surface and its contents shrink under the pointer. It weakens spatial stability and adds unnecessary motion to a repeated task. |

## Concrete direct-manipulation moves

### 1. Give position one owner

Use an explicit interaction model: `idle → dragging → settling → idle`, with `settling → dragging` permitted immediately.

- Maintain a numeric sheet position, active pointer ID, and current snap state.
- On grab, sample the current rendered position **before** canceling any settle. Rebase the gesture there.
- Capture the pointer and record both the pointer origin and sheet origin.
- During dragging, calculate:

  ```js
  y = clamp(startSheetY + event.clientY - startPointerY, fullY, collapsedY);
  ```

- Render through `translateY`, with no positional transition during direct manipulation.
- Ignore unrelated pointers. Handle `pointercancel` and lost capture explicitly.
- Restrict gesture ownership to the drag handle where appropriate; preserve native scrolling inside sheet content.

### 2. Make release reflect intent

**[Proposed tuning · Not measured]**

- Estimate release velocity from a short window of recent movement, not the entire drag.
- For slow releases, choose the nearest detent with modest hysteresis to prevent indecisive switching.
- For intentional flicks, bias toward the next detent in the release direction.
- Keep collapsed, half, and full as explicit semantic states; recompute their positions when available geometry changes.
- Start with a short, decelerating **160–280ms** settle, adjusted for remaining distance. Alternatively, use a critically damped spring that inherits release velocity.
- Avoid decorative bounce, overshoot, and mandatory completion before re-grabbing.

The timing range is a starting hypothesis, not a performance requirement.

### 3. Make settling interruptible and durable

- Remove `transition: all`; explicitly scope any non-positional transitions.
- Animate from the actual current position to the selected detent.
- Commit the final position to the underlying render state and remove the animation effect.
- Handle animation cancellation and prevent stale completion callbacks from overwriting a newer gesture.
- Replace whole-sheet compression with restrained handle or surface feedback.

### 4. Preserve state feedback under Reduced Motion

**[Requirement]** Reduce autonomous spatial motion without removing control or state information.

| Interaction | Standard motion | Reduced Motion |
|---|---|---|
| Grab | Immediate handle emphasis | Same immediate emphasis |
| Drag | Direct pointer tracking | Direct pointer tracking; no elastic amplification |
| Release | Short decelerating settle | Immediate detent placement, no animated travel |
| State change | Position and state indicator | Updated label, indicator, and accessible state; optional brief non-spatial emphasis |
| Press | Subtle handle feedback | No scale or displacement |

Respect `prefers-reduced-motion` in JavaScript as well as CSS. Provide non-drag controls for selecting detents so users can change states without performing large gestures.

## Evidence boundaries

**Verified from the supplied static implementation**
- Absolute pointer-to-`top` assignment, unused drag origin, and missing gesture guards.
- Broad CSS transition, active scale, fixed-duration ease-in, and forward-filled animation.
- No visible velocity handling, interruption recovery, cancellation path, or motion-preference branch.

**Unverified**
- Actual rendered lag, frame pacing, layout cost, jump magnitude, and animation composition in a browser.
- Snap-point geometry, surrounding scroll behavior, and accessibility controls outside the excerpt.
- Whether the proposed timing and velocity thresholds suit real users.

No browser or device validation was performed.

## Smallest runtime validation plan

| Test | Pass criterion |
|---|---|
| **Grab and track** — Grab at different offsets in all three states; move slowly, reverse, then release outside the handle. | No initial jump, trailing interpolation, hover movement, or stranded gesture. |
| **Release and interrupt** — Compare slow placements and fast flicks; re-grab midway through settling. | Predictable detent selection, continuous position on re-grab, and no stale animation overriding input. |
| **Touch and cancellation** — Exercise a real touch device, inner-content scrolling, pointer cancellation, and a second pointer. | Correct gesture ownership, usable content scrolling, and reliable recovery. |
| **Reduced Motion** — Enable the preference and change states by drag and non-drag controls. | No autonomous spatial travel or scale; each destination remains visually and programmatically identifiable. |
| **Performance trace** — Record one sustained drag and repeated settles on representative hardware. | No recurring layout work attributable to positional animation, accumulating animation effects, or sustained missed frames. |

**Acceptance principle:** the sheet follows the user while held, resolves intent when released, and yields immediately when touched again.
