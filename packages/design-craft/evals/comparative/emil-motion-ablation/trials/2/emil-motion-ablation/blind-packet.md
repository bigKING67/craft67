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

## Verdict — Rework before shipping

**[Static evidence · High confidence]** The implementation treats a direct-manipulation gesture as a sequence of timed animations. It does not preserve the grab point, account for release momentum, or reliably support interruption.

**[Design judgment]** For a frequently used operations app, the sheet should feel attached to the pointer, predictable on release, and immediately available for correction. Favor restrained, critically damped settling over decorative motion.

## Prioritized findings

| Priority | Static evidence | Risk and recommended change |
|---|---|---|
| **P0 — Tracking** | `startY` is recorded but unused; `top` receives `clientY` directly. | The sheet can jump to the pointer instead of preserving the grabbed point. Track displacement from the displayed starting position in a consistent coordinate space. |
| **P0 — Gesture ownership** | `pointermove` and `pointerup` are unconditional. No active pointer ID, capture, or cancellation handling. | Hover movements can reposition the sheet; releases outside it can be lost. Establish explicit gesture ownership and cleanup. |
| **P0 — Interruption** | `animating` blocks pointer-down while other handlers remain active. `fill: "forwards"` retains the animated position. | Re-grabbing can produce competing position writes or discontinuities. Interrupt from the current displayed position, not the previous target. |
| **P1 — Release physics** | `nearestSnapPoint(sheet.offsetTop)` ignores velocity; every release uses `480ms ease-in`. | Short intentional flicks can resolve to the wrong state. The settle starts slowly and accelerates toward its destination rather than decelerating into rest. |
| **P1 — Rendering** | Animated `top`, layout-dependent `offsetTop`, and `transition: all 300ms`. | Layout work and competing interpolation can introduce tracking lag. Use a single transform owner and remove transitions during dragging. |
| **P1 — Accessibility** | No Reduced Motion branch or non-drag interaction is shown. | Large automatic movement remains possible. Provide equivalent state selection and feedback without requiring dragging or animated travel. |
| **P2 — Press feedback** | `:active` scales the entire sheet to `0.96`. | Shrinking operational content undermines spatial stability. Give the handle immediate, subtle feedback instead. |

## Concrete direct-manipulation moves

### 1. Establish a single position owner

Use `idle → dragging → settling`, with `settling → dragging` permitted immediately.

- On pointer-down, sample the current displayed position and velocity before stopping the existing settle.
- Capture the active pointer; ignore unrelated pointers and non-drag movement.
- Preserve the grab offset in CSS pixels:

```js
grabOffset = pointerY - displayedY;
nextY = pointerY - grabOffset;
```

- Track 1:1 immediately on a dedicated handle. Where taps or nested scrolling compete, use an approximately 8–12 CSS px intent threshold instead.
- Handle `pointercancel` and lost capture, clear ownership, and resolve to a valid state.
- Coordinate `touch-action` with the handle and scrollable content rather than disabling scrolling across the sheet.

### 2. Make release sensitive to intent

Measure signed vertical velocity using recent timestamped pointer samples, approximately 50–100 ms, in CSS px/s. Include release time so pausing before release reduces momentum. Respect late direction reversals.

Use one integrated release model:

```js
// Illustrative starting model; positive Y points downward.
const projectedY = clamp(
  displayedY + velocityY * 0.10,
  fullY,
  collapsedY,
);

const target = nearestEligibleSnap(projectedY);

settleSpring({
  from: displayedY,
  to: target,
  velocity: velocityY,
});
```

- Choose among collapsed, half, and full using the projected endpoint.
- Prefer adjacent-state flicks unless skipping half is an intentional product behavior.
- Let slow releases primarily follow position.
- Apply progressive resistance beyond the outer boundaries, not across the normal drag range.
- **Carry measured velocity into the settle**, not just into target selection. Convert units if the animation API requires it.

### 3. Make settling quiet and interruptible

**[Proposed tuning · Not measured]**

| Parameter | Starting recommendation |
|---|---|
| Drag interpolation | None; direct pointer tracking |
| Settle | Critically damped spring |
| Damping ratio | `1.0` |
| Response | Approximately `0.3s`, not a fixed duration |
| Overshoot | None by default |
| Re-grab | Immediate, from displayed position |

Use a spring implementation that exposes current position and velocity. Retarget without resetting momentum unnecessarily; once dragging begins, the pointer owns movement.

Render with `translateY()` on a dedicated positioning layer, synchronized to the display clock. Cache snap geometry outside the gesture hot path. Remove `transition: all` and avoid competing CSS and JavaScript animation owners.

Replace whole-sheet scaling with a handle color or contrast change on press.

### 4. Preserve feedback under Reduced Motion

- Keep user-controlled dragging directly responsive.
- Remove automatic large-distance settling, elastic resistance effects, bounce, and scaling.
- Commit the selected detent immediately on release; optionally use a brief, localized opacity or color change.
- Provide keyboard-operable controls for all three states, with a visible and accessible indication of the current state.
- Preserve focus and prevent concealed content from remaining interactable.

## Evidence boundary

**Verified statically:** The supplied handlers, position writes, timing, easing, animation fill behavior, and CSS declarations; the absence of gesture ownership, velocity sampling, and Reduced Motion handling in the excerpt.

**Unverified:** Actual tracking accuracy, perceived latency, snap geometry, scroll arbitration, frame performance, interruption continuity, accessibility behavior, and surrounding application safeguards. These are predicted risks, not observed runtime failures.

## Smallest runtime validation plan

| Check | Observable pass condition |
|---|---|
| Drag from different grab points; leave sheet bounds | Grabbed point remains within 1 CSS px of the pointer in normal range; capture persists; hover does not move the sheet. |
| Re-grab halfway through settling | No visible jump, dead period, or stale animation reclaiming position. |
| Slow drag, short flick, pause, reverse | Logged release velocity, projected endpoint, and selected detent agree with intent; all three states remain reachable. |
| Pull beyond limits, cancel, then scroll content | Resistance is bounded; cancellation leaves a valid state; content scrolling remains usable. |
| Keyboard and Reduced Motion | All three states are selectable and clearly indicated without large automatic travel or lost focus. |
| Record one drag-and-settle performance trace | No recurring gesture-induced layout reflow or dropped frames attributable to the interaction. |

**Validation status: Static critique only. No browser or device validation performed. No files changed.**


## Output B

## Verdict — Rework before shipping

**[Static evidence]** The sheet is implemented as a sequence of position changes followed by a timed animation, rather than a continuously controllable gesture.

**[Expected impact]** Users may experience a jump on grab, lag during dragging, an unnatural release, and difficulty reversing a decision. For a frequently used operations app, prioritize predictability and immediate control over expressive motion.

## Prioritized findings

| Priority | Evidence from the snippet | Expected consequence |
|---|---|---|
| **P0** | `startY` is recorded but never used. `clientY` is assigned directly to `top`. | The sheet can jump to the pointer instead of preserving the grab offset. Viewport and positioning coordinates may also differ. |
| **P0** | `pointermove` and `pointerup` have no active-drag or pointer-ID guard. | Hovering or unrelated pointers can reposition or settle the sheet without a valid drag. |
| **P0** | `transition: all 300ms` applies to eligible position changes during dragging. | The sheet can chase the pointer rather than remain attached to it. |
| **P0** | `animating` rejects new presses but leaves move and release handlers active. | Mid-settle interaction is neither cleanly blocked nor correctly interruptible. Competing animations are possible. |
| **P0** | No reduced-motion handling is shown in CSS or JavaScript. | The implementation does not meet the stated reduced-motion requirement. |
| **P1** | Release selects the nearest point using position alone. | A deliberate flick and a slow placement at the same position receive identical treatment. |
| **P1** | Every release uses `480ms ease-in`. | Motion starts slowly, accelerates toward the destination, then stops abruptly. Small corrections take as long as large moves. |
| **P1** | No explicit pointer capture, cancellation handling, or scroll arbitration. | Gestures can become inconsistent when leaving the sheet, encountering native scrolling, or losing input. |
| **P1** | `top`, `offsetTop`, and a forwards-filled animation control position. | Layout work is possible, and the rendered position can diverge from the underlying inline position. |
| **P2** | `:active` scales the entire sheet to `0.96`. | A large working surface visibly contracts on press, disturbing spatial stability without communicating drag progress. |

## Direct-manipulation moves

### 1. Make dragging immediate and anchored

- Use explicit interaction states: `idle → dragging → settling`, with `settling → dragging` always permitted.
- On pointer-down, capture the active pointer and record the sheet’s **current visible position**, not its intended destination.
- Preserve where the user grabbed it:

```js
y = sheetYAtGrab + (event.clientY - pointerYAtGrab);
```

- Render through `translateY`, with no transition or spring during normal dragging.
- Restrict drag initiation to a handle where appropriate. Give the handle immediate color or opacity feedback instead of shrinking the sheet.
- Ignore unrelated pointers; clean up on `pointerup`, `pointercancel`, and lost capture. Preserve native scrolling inside sheet content.

### 2. Make release reflect intent

Track recent timestamped positions to estimate signed release velocity. Use velocity for **both destination selection and motion continuity**.

```js
// Illustrative starting model; velocity in px/s.
const projectedY = y + velocityY * 0.2;
const target = nearestSnapPoint(clamp(projectedY, minY, maxY));

settle({ from: y, to: target, velocity: velocityY });
```

- Slow placement should favor the nearby snap point.
- A deliberate flick should favor the next state in its direction.
- Decide explicitly whether fast flicks may skip the half state. For this product, start with adjacent-state flicks to reduce accidental skips.
- Apply progressively increasing resistance beyond collapsed and full, rather than allowing unrestricted travel.

### 3. Make settling quiet and interruptible

Replace the fixed ease-in with a velocity-aware, critically damped spring. Start with a response around **0.3–0.4 seconds**, without decorative bounce; treat this as a tuning hypothesis, not a measured optimum.

On re-grab:

1. Sample the current rendered translation.
2. Stop the existing animation without reverting to its underlying position.
3. Establish that sampled position as the new drag origin.
4. Resume direct tracking immediately.

Keep one owner of position. Commit the final translation and logical snap state together, and prevent canceled or superseded animations from completing stale state updates.

### 4. Preserve feedback under Reduced Motion

Respect `prefers-reduced-motion: reduce` in **both CSS and JavaScript**.

| Interaction | Default | Reduced Motion |
|---|---|---|
| Press | Handle highlight | Same immediate highlight |
| Drag | Direct tracking with edge resistance | Direct, bounded tracking without elasticity |
| Release | Velocity-aware settle | Immediate snap; no animated spatial traversal |
| State change | Spatial movement and state indicator | Persistent state indicator, optionally a short opacity change |

Provide explicit collapsed, half, and full controls as non-drag alternatives. Ensure the selected state is visually clear and programmatically available. Reduced Motion should remove unnecessary travel, not remove confirmation.

## Evidence boundaries

**Verified from the supplied code:** event-handler structure, unused grab origin, position writes, animation timing and fill mode, broad CSS transition, whole-sheet scaling, and absence of the listed safeguards in the snippet.

**Inferred, not measured:** visible lag, jump magnitude, interruption artifacts, layout cost, perceived responsiveness, and scroll conflicts.

**Unverified:** surrounding layout, actual snap coordinates, other application-level safeguards, browser behavior, device performance, and user preference for specific spring parameters. No runtime or device validation was performed.

## Smallest runtime validation plan

| Test | Pass condition |
|---|---|
| Grab at different offsets; drag slowly with mouse and touch. | No initial jump, no hover movement, and continuous 1:1 tracking within bounds. |
| Release at the same position slowly, then flick in both directions. | Predictable destination selection across all three states; no abrupt velocity reset. |
| Re-grab and reverse halfway through settling; repeat rapidly. | No lockout, teleport, competing animation, or stale final state. |
| Drag beyond bounds, leave the handle, cancel input, and scroll inner content. | Controlled boundaries, reliable cleanup, and no unintended sheet movement. |
| Enable Reduced Motion and exercise every state transition. | No large animated travel or bounce; state feedback remains unmistakable. |
| Record one representative drag and reversal in a performance trace. | Check for repeated layout, long frames, and visible pointer-to-sheet separation. |

**Acceptance principle:** The sheet should feel attached while held, intentional when released, and immediately available when the user changes their mind.


## Output C

## Verdict — Rework before shipping

**[Static review · High confidence]** The sheet behaves like a timed animation attached to a pointer, not a surface under direct manipulation. It can jump on pickup, lag behind the finger, resist interruption, and accelerate into its destination. These behaviors are especially costly in a frequently used operations app.

The right motion character is **immediate under the finger, restrained on release, and interruptible throughout.**

## Prioritized findings

| Priority | Evidence | Finding and consequence |
|---|---|---|
| **P0** | Code | `startY` is recorded but never used. Assigning `clientY` directly to `top` loses the grab offset and mixes viewport and positioning coordinates. The sheet can jump on pickup. |
| **P0** | Code | `pointermove` is unconditional. Hovering or moving an unrelated pointer can reposition the sheet without an active drag. |
| **P0** | Code | `animating` guards only `pointerdown`. Movement and release remain active during settlement. There is no coherent interruption or ownership model. |
| **P0** | Code | No pointer capture, pointer identity, or cancellation handling. Leaving the sheet or losing the gesture can leave interaction state inconsistent. |
| **P0** | Code | No Reduced Motion path is present. Every release requests a 480 ms spatial animation, regardless of user preference. |
| **P1** | CSS + JS | `transition: all 300ms` can interpolate drag updates. CSS transitions and the scripted animation also compete over `top`. The sheet may trail input or settle from an unexpected position. |
| **P1** | Code | `fill: "forwards"` retains the animated effect without committing the destination to underlying styles. Subsequent drag writes can be masked by the retained animation. |
| **P1** | Code | Fixed `480ms ease-in` starts slowly and accelerates toward an abrupt stop. It makes even a tiny correction feel unnecessarily deliberate. |
| **P1** | Code | Nearest-position snapping ignores release velocity and direction. A deliberate flick can return to its starting state. |
| **P1** | Code | Updating `top` is layout-affecting; reading `offsetTop` can require layout resolution. Actual frame cost is unmeasured. |
| **P2** | CSS | Scaling the entire sheet to `0.96` on press moves and shrinks its contents. This weakens spatial stability and resembles button feedback rather than a draggable surface. |

## Concrete direct-manipulation moves

### 1. Pickup — preserve continuity

- Use an explicit `idle → dragging → settling` interaction model.
- On pickup, sample the **currently displayed position**, cancel any settlement, and continue from that position without jumping.
- Record the active pointer ID, initial pointer coordinate, and initial sheet translation.
- Capture the pointer. Define gesture ownership on the drag handle, with an appropriate `touch-action` policy that preserves content scrolling.

### 2. Drag — follow the pointer exactly

Use one coordinate system and one motion owner:

```js
deltaY = event.clientY - startY;
nextY = clamp(startSheetY + deltaY, fullY, collapsedY);
```

- Apply `translateY()` rather than changing `top`.
- Disable interpolation during dragging: **zero duration, zero easing**.
- Ignore movement from inactive pointers.
- Remove whole-sheet press scaling. If pickup feedback is needed, change the handle’s contrast instead.
- Handle `pointercancel` and lost capture explicitly, returning to a valid state.

### 3. Release — settle with intent

- Resolve among **collapsed, half, and full** using position plus recent release velocity.
- For slow releases, favor the nearest snap point. For deliberate flicks, favor the next snap point in the intended direction.
- Use a short, distance-aware deceleration rather than a fixed acceleration.
- Commit the final translation and logical state, then remove the animation effect.
- Make settlement immediately interruptible. Cancelled animations must not leave stale completion handlers or locked interaction state.

**[Proposed tuning · Not measured]**

| Interaction | Starting point |
|---|---|
| Direct drag | 1:1 tracking, no transition |
| Small correction | 120–160 ms |
| Typical adjacent-state settle | 180–240 ms |
| Longer settle | Up to approximately 300 ms |
| Easing | `cubic-bezier(0.2, 0, 0, 1)` |
| Overshoot | None by default |

These are tuning hypotheses, not universal timing rules. Favor predictable stopping over decorative springiness.

### 4. Reduced Motion — preserve meaning, remove travel

**[Required behavior]**

- Respect `prefers-reduced-motion: reduce` in both CSS and scripted animation logic.
- Preserve user-controlled dragging where appropriate, but remove automated spatial settlement.
- Commit the selected snap state immediately on release.
- Communicate the resulting state through persistent handle styling, state labels, content visibility, and accessible control state.
- Offer explicit controls for selecting all three states without dragging.
- If additional feedback is useful, use a brief, subtle non-spatial color or opacity change.

Reduced Motion should remove unnecessary movement, **not confirmation or functionality**.

## Evidence boundaries

**Verified by static inspection**
- Unused pickup coordinate and unconditional movement handling.
- Missing gesture ownership, cancellation, and interruption logic in the supplied implementation.
- Layout-position animation, broad CSS transition, retained animation fill, fixed timing, and press scaling.
- No explicit Reduced Motion handling in the supplied code.

**Unverified without runtime observation**
- Actual pickup displacement, tracking latency, dropped frames, and layout cost.
- Browser-specific interaction between transitions and scripted animation.
- Touch scrolling conflicts, pointer capture behavior, and perceived release quality.
- Snap-point geometry and any accessibility behavior implemented elsewhere.

## Smallest runtime validation plan

| Test | Pass condition |
|---|---|
| **Pickup and drag** — mouse and touch, grab at different heights | No initial jump, no hover movement, stable 1:1 tracking. |
| **Release** — slow drags and fast flicks across all three states | Predictable destination, clean deceleration, no residual drift. |
| **Interrupt and cancel** — re-grab mid-settle, leave bounds, cancel gesture | Continuous pickup, no stuck state, no stale animation override. |
| **Scroll and performance** — drag the handle, scroll sheet content, record one interaction trace | Correct gesture ownership; no sustained layout-driven frame degradation. |
| **Reduced Motion** — enable preference and exercise every state | No automatic large spatial travel; state remains visible, operable, and understandable. |

**Validation status:** Static critique only. No browser, device, or performance validation claimed.
