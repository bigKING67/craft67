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

## Verdict

**[Static evidence] Not ready for dependable direct manipulation.** The snippet lacks gesture ownership, preserves neither the grab offset nor release momentum, and lets multiple motion mechanisms compete.

**[Design judgment]** For a calm, frequently used operations app, prioritize immediate tracking, predictable three-state settling, and interruption—not whole-sheet scaling or a long fixed animation.

Labels below: **[Observed]** means visible in the supplied code; **[Risk]** means a consequence requiring runtime confirmation; **[Proposed]** means a recommended change.

## Prioritized findings

### P0 — Gesture correctness and control

- **[Observed] No active-drag or pointer-ID guard.** Every `pointermove` writes position, including mouse hover; every received `pointerup` starts snapping. `animating` blocks only `pointerdown`, not the remaining handlers.
- **[Observed] Grab position is discarded.** `startY` is recorded but unused. Assigning `clientY` directly to `top` mixes viewport coordinates with positioning-container coordinates.
  **[Risk]** The sheet can jump toward the pointer rather than preserve the point grabbed.
- **[Observed] No explicit pointer capture, cancellation, or lost-capture handling.**
  **[Risk]** Leaving the sheet or handing a touch gesture to scrolling can strand interaction state.
- **[Observed] Settling cannot be deliberately interrupted.** The animation handle is not retained; new presses are rejected during settling, while moves and releases remain enabled.
  **[Risk]** Competing animations and inconsistent ownership, rather than a clean re-grab.

### P1 — Motion continuity and predictable state

- **[Observed] Three mechanisms affect the sheet:** CSS transitions, a `top` animation, and active-state scaling.
  **[Risk]** `transition: all 300ms` makes drag-position changes chase the pointer; scaling moves the apparent grab point and shrinks operational content. Exact interaction depends on surrounding styles.
- **[Observed] Snap selection receives position only.** No velocity history or release-velocity handoff is present.
  **[Risk]** A deliberate flick can resolve like a slow release at the same location.
- **[Observed] Every release uses 480ms `ease-in`.**
  **[Design judgment]** Slow startup followed by acceleration into a stop is poorly matched to settling. A fixed duration also makes tiny corrections consume disproportionate time.
- **[Observed] `fill: "forwards"` retains the animation effect without committing the target to underlying position.** No animation cleanup or rejection handling is shown.
  **[Risk]** Retained effects can mask later inline writes; overlapping completions can clear `animating` prematurely.
- **[Observed] Movement uses `top`; release reads `offsetTop`.**
  **[Risk]** Layout work and coordinate ambiguity. Actual frame cost is unmeasured.

### P1 — Reduced Motion and alternative operation

- **[Observed] No reduced-motion branch appears in either snippet.** CSS alone would not disable the JavaScript animation.
- **[Observed] No non-drag controls or explicit collapsed/half/full state feedback are shown.** Their absence elsewhere cannot be established.
- **[Proposed]** Make all three states reachable without dragging; keep a persistent visible state indication and appropriate accessible control state.

## Concrete direct-manipulation moves

1. **Use one motion owner and explicit `idle → dragging → settling` states.** Retain the animation handle and track one accepted pointer. Ignore unrelated pointers and non-primary mouse buttons.
2. **On grab, take over the current rendered position before cancelling the settle.** Preserve it as the drag origin, record pointer origin, then capture the pointer. Do not wait for settling to finish.
3. **Track by displacement:** `y = renderedYAtGrab + (pointerY - pointerYAtGrab)`, in one consistent coordinate system. Render with a translation; remove positional transitions during dragging.
4. **Remove whole-sheet press scaling.** Give the handle an immediate, restrained color or contrast change instead.
5. **Define scroll ownership.** Prefer a dedicated drag handle with an appropriate `touch-action` policy; preserve native scrolling inside content. Handle `pointercancel` and `lostpointercapture` with an explicit safe-settle policy.
6. **Keep a short timestamped position history.** Estimate release velocity, discarding stale samples after a pause. Choose among collapsed, half, and full using bounded momentum projection and modest hysteresis; slow releases should remain position-led.
7. **Settle from current position and velocity.** Start with a critically damped, non-bouncy spring. Treat tuning as provisional; prioritize quick small corrections and allow immediate re-grabbing.
8. **Bound travel.** Use restrained progressive resistance beyond the outer snaps, with no inaccessible final positions. Recompute snap geometry when the viewport changes.
9. **Commit and clean up.** Store the resolved named state and final translation, remove the finished effect, and make completion/cancellation handlers ignore obsolete animations.
10. **Reduced Motion:** preserve direct tracking while the user actively drags, but remove autonomous long travel, momentum continuation, overshoot, and scaling. On release or state-button activation, apply the final geometry immediately; confirm with a static state label/control update, optionally a brief opacity change. Support preference changes in JavaScript as well as CSS.

## Verified / unverified boundaries

- **Verified by static inspection:** the handlers, properties, timing, and missing mechanisms described above.
- **Unverified:** actual jumps, perceived latency, frame rate, touch-scroll arbitration, surrounding positioning styles, snap-point implementation, accessibility elsewhere, and browser-specific animation interactions.
- No files were edited. No browser or device validation was performed.

## Smallest runtime validation plan

1. **Desktop pointer:** hover without pressing; drag from two different grab offsets; leave bounds and release. Pass: no hover movement, no initial jump, no lost drag.
2. **Interruption:** re-grab and reverse halfway through settling, then repeat rapidly. Pass: continuous position, immediate control, no stale completion or retained-effect interference.
3. **One touch device:** test slow drags, flicks, pause-before-release, content scrolling, cancellation, and a second finger. Pass: predictable three-state selection and clear gesture ownership.
4. **Reduced Motion + keyboard:** exercise every state through controls and dragging. Pass: no large autonomous travel, visible state feedback, stable focus, and complete non-drag access.
5. **One short performance trace:** drag and interrupt a settle. Check frame pacing and layout work; tune only after correctness passes.


## Output B

## Verdict

**[Static evidence] Not ready for a repeatedly used operations UI.** The snippet lacks reliable gesture ownership and interruptible settling. Its blanket transitions, whole-sheet shrink, and accelerating release are a poor fit for calm, direct control.

**[Boundary]** This is a code-only critique. No files edited; no browser or device validation performed. “Not shown” below refers only to the supplied snippet.

## Prioritized findings and concrete moves

### 1. P1 — The sheet is not attached reliably to the pointer
- **Evidence:** `startY` is stored but unused. Every `pointermove` writes viewport `clientY` directly to CSS `top`, without an active-drag or pointer-ID check. This loses the grab offset and may mix coordinate spaces; even hovering can write position.
- **Move:** Track one primary pointer and explicit idle/dragging/settling states. Record pointer origin and current sheet position in consistent CSS-pixel coordinates; use `position = originPosition + pointerDelta`. Capture the pointer. Prefer a dedicated handle, with a small intent threshold where taps must remain taps.
- **Acceptance / unknown:** Verify no hover movement, no initial jump, preserved grab offset, and tracking outside the sheet. Actual positioning context is unknown.

### 2. P1 — Settling cannot be safely interrupted
- **Evidence:** `animating` blocks only `pointerdown`; moves and releases still run. No animation handle is retained. `fill: "forwards"` retains an animated value without synchronizing the underlying position. Repeated releases can create competing animations, and rejected `.finished` promises have no cleanup.
- **Move:** Give position one owner. On re-grab, sample the current displayed position and velocity, cancel the old settle, and continue from there—not its old target. Commit the final position and semantic snap state, then remove the animation effect. Guard completion against stale animations; handle cancellation and lost pointer capture.
- **Acceptance / unknown:** Re-grab early and late in settling, reverse direction, and cancel a drag: no jump, competing animation, stuck state, or stale completion. These outcomes remain untested.

### 3. P1 — Reduced Motion and non-drag operation are absent
- **Evidence:** Neither a reduced-motion branch nor explicit collapsed/half/full controls appear.
- **Move:** Honor `prefers-reduced-motion` in both CSS and JavaScript. Preserve user-controlled tracking, but remove large **automatic** settling travel and overshoot: commit the selected snap immediately, with a static state indicator or brief non-spatial feedback. Provide keyboard-operable controls for all three states, visible focus, and appropriate state semantics; keep hidden content out of focus.
- **Acceptance / unknown:** All states remain identifiable and reachable without dragging and with Reduced Motion enabled. Existing markup, focus policy, and modality are unknown.

### 4. P2 — Multiple motion systems undermine directness
- **Evidence:** `transition: all 300ms` applies to drag-driven `top` changes. WAAPI also animates `top`. `:active` shrinks the entire sheet to `0.96`, including operational content.
- **Move:** Remove transitions from the drag position. Drive `translateY` through one animation owner, scheduling visual writes with the display clock; cache geometry outside pointer moves. Replace whole-sheet scaling with restrained handle color or border feedback. If any scale remains, isolate it on another layer so transform ownership stays explicit.
- **Acceptance / unknown:** Confirm 1:1 tracking and stable text/content; profile rather than assume improvement. Layout/paint cost and perceived lag cannot be established from source alone.

### 5. P2 — Release motion ignores momentum and finishes abruptly
- **Evidence:** Every release uses a fixed `480ms` `ease-in`, regardless of distance or release speed. This accelerates toward the endpoint rather than easing into rest. Target selection uses position alone.
- **Move:** Sample recent positions with monotonic timestamps to estimate release velocity in **CSS px/s**. Settle from the displayed position with bounded velocity handed into a critically damped, non-bouncy spring; roughly **0.3s response** is a tuning starting point, not a fixed-duration requirement.
- **Target policy:** Preserve nearest-position snapping unless momentum targeting is approved. A bounded experiment is `projected = clamp(position + velocity × 0.15s, fullY, collapsedY)`, then choose the nearest valid snap to that projection. Target selection and velocity handoff are separate decisions.
- **Acceptance / unknown:** Compare slow releases and fast flicks in both directions: predictable targets and a quiet landing. Desired flick semantics and actual feel are unverified.

### 6. P2 — Boundaries and scroll arbitration are unspecified
- **Evidence:** Moves are unconstrained; no `pointercancel`, scroll arbitration, or geometry-refresh logic is shown.
- **Move:** Define full/collapsed limits and deterministic cancellation. Start with clamped bounds; consider restrained resistance only if testing warrants it. Scope `touch-action` to the handle rather than disabling content scrolling globally. Recalculate snap geometry after relevant viewport/content changes while preserving the semantic state.
- **Acceptance / unknown:** At each extreme, test dragging, inner scrolling, cancellation, and resize. No runaway sheet, stolen content scroll, or inaccessible state. Surrounding behavior is unknown.

## Smallest runtime validation plan — proposed, not performed

1. **One instrumented browser session:** Exercise collapsed ↔ half ↔ full with slow drags and fast flicks; log pointer ownership, displayed position, release velocity, chosen target, and settled state.
2. **One interruption/cancellation pass:** Hover without pressing, grab at different offsets, leave bounds, re-grab mid-settle, reverse direction, cancel, and resize. Capture a short recording for continuity review.
3. **One real touch-device pass:** Check handle dragging versus content scrolling and boundary behavior; record browser, device, and refresh rate.
4. **Accessibility and performance pass:** Repeat state changes using keyboard and Reduced Motion. Capture a drag/settle trace for layout/paint work and missed frames.

**Verified:** the code paths, properties, and omissions described above.  
**Unverified:** rendered feel, smoothness, device behavior, accessible markup, and any safeguards outside this snippet.


## Output C

## Verdict — **Revise before shipping**
**[Static evidence]** This is not yet reliable direct manipulation: pointer movement sets an absolute position without tracking an active drag, settling blocks intended re-grabs, and CSS adds lag and scale changes. For a repeatedly used, calm operations interface, prioritize predictable attachment to the pointer and quiet, interruptible settling over decorative motion.

## Prioritized findings

### P0 — Gesture ownership and position are incorrect
- **[Code]** `startY` is recorded but never used. Setting `top = event.clientY` aligns the sheet’s top with the pointer rather than preserving the grab offset. It also mixes viewport coordinates with `top`’s positioning coordinate system.
- **[Code]** `pointermove` has no dragging or pointer-ID guard, so mouse hover and unrelated pointers can reposition the sheet.
- **[Code]** No pointer capture or cancellation handling is shown. Leaving the sheet can lose release events; `pointercancel` can leave interaction state unresolved.
- **[Code]** Every received `pointerup` initiates a snap, even without a valid drag.

### P1 — Settling and input can fight
- **[Code]** `animating` guards only `pointerdown`, not moves or releases. It neither safely locks input nor allows a controlled interruption; multiple settle animations can start.
- **[Code]** `fill: "forwards"` retains the animated presentation without committing the target to the underlying inline position. Subsequent style writes can be masked by that retained animation.
- **[Code]** No animation handle or cancellation/rejection cleanup is shown.
- **[Assessment]** A fixed 480 ms `ease-in` settle starts slowly and reaches the endpoint without a soft deceleration. It is a poor default for frequent, calm interactions.

### P1 — CSS undermines pointer attachment
- **[Code]** `transition: all 300ms` includes `top`; repeated updates can continually retarget transitions rather than track the pointer directly.
- **[Code]** `:active` scales the entire sheet to `0.96`, changing content geometry during a spatial manipulation.
- **[Risk]** Animating `top` can incur layout work. The actual frame cost depends on the surrounding page and is not established here.

### P1 — State and Reduced Motion behavior are missing
- **[Code]** No reduced-motion branch or explicit collapsed/half/full state update is shown.
- **[Unknown]** `nearestSnapPoint` is not provided. Its bounds, tie behavior, and handling of release velocity cannot be assessed.
- **[Assessment]** Distance-only snapping may be sufficient for slow releases, but intentional flicks need a defined policy rather than accidental behavior.

## Concrete direct-manipulation moves

1. **Use one gesture owner.** On an eligible primary-pointer press, record `pointerId`, starting pointer Y, and the currently rendered sheet position. Capture the pointer; ignore other pointers.
2. **Preserve the grab offset.** Calculate `position = startingPosition + (currentY − startingY)` in a consistent coordinate space. Clamp to the full/collapsed bounds; avoid rubber-band overshoot unless justified.
3. **Track directly while dragging.** Disable transitions during manipulation. Keep stable layout geometry and move a dedicated wrapper with `translateY`; remove whole-sheet press scaling.
4. **Separate dragging from scrolling.** Prefer a dedicated handle. Give that handle an appropriate `touch-action` policy while preserving native scrolling and controls inside the sheet.
5. **Make settling interruptible.** Keep one animation reference. On re-grab, sample its visible position, cancel it, and continue from there without a jump. On completion, commit the final position and clear the animation effect. Handle cancellation cleanup explicitly.
6. **Define snap intent.** Use nearest state for slow releases, with a modest, capped velocity contribution for deliberate flicks. Keep the result within collapsed/half/full; decide explicitly whether a flick may skip a state.
7. **Settle quietly.** Start with a short, distance-aware ease-out—roughly 180–280 ms as a tuning hypothesis, not a validated requirement. Avoid bounce and unnecessary delay.
8. **Preserve state feedback.** Maintain a discrete target state separately from transient drag position. Provide labeled, keyboard-operable state controls and appropriate exposed state; do not announce every drag frame.
9. **Respect Reduced Motion.** Keep user-controlled tracking attached to input, but remove large automatic snap travel: commit directly to the selected state. Preserve feedback through an updated label, selected control, and stable handle treatment, not scale or bounce.
10. **Handle termination deliberately.** On release, cancellation, or lost capture, clear gesture ownership and follow a defined recovery policy. Recompute snap positions when viewport or content geometry changes.

## Verified / unverified boundary
- **[Verified by inspection only]** The event guards, absolute `top` writes, animation options, and CSS behaviors described above are present in the supplied snippet.
- **[Unverified]** Actual appearance, browser/device behavior, frame timing, scroll interaction, snap calculation, focus handling, and any surrounding accessibility or reduced-motion implementation. No files were changed; no browser or device validation was performed.

## Smallest runtime validation plan
1. **Pointer integrity:** Hover without pressing; drag from multiple grab offsets; leave the bounds and release; cancel; introduce a second pointer. Expect no hover movement, jumps, or stuck gesture.
2. **Snap and interruption:** Slow-release near each state, flick both directions, and re-grab mid-settle. Expect predictable targets and continuous position with only one active settle.
3. **Touch and keyboard:** On one touch device, verify handle dragging versus content scrolling. Verify every state is reachable by keyboard without losing focus.
4. **Reduced Motion and rendering:** Enable reduced motion and repeat state changes: no large automatic travel, clear state feedback. Record one normal drag/settle performance trace to check frame pacing and layout cost.
