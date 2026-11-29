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

**[Static evidence] Not ready for repeated-use gesture interaction.** The sheet does not reliably track a drag, settling can conflict with live input, and Reduced Motion is unaddressed. For a calm operations app, prioritize predictable attachment to the pointer and a restrained, interruptible settle—not extra animation.

## Prioritized findings

### P0 — Fix gesture ownership and position tracking

- **[Code] No active-drag guard:** every `pointermove` updates position, even without a preceding accepted press. `animating` gates only `pointerdown`; moves and releases still run.
- **[Code] Position jumps:** `startY` is recorded but unused. Assigning `clientY` directly to `top` places the sheet’s top at the pointer rather than preserving the grab offset. It also mixes viewport coordinates with a potentially different CSS positioning context.
- **[Code] Incomplete pointer lifecycle:** no pointer-ID tracking, capture, cancellation, or lost-capture cleanup. Release outside the sheet can leave the interaction incomplete; another pointer can interfere.
- **[Unverified] Scroll arbitration:** no policy is shown for dragging versus scrolling sheet content. A whole-sheet gesture listener can also conflict with controls inside it.

### P1 — Make settling coherent and interruptible

- **[Code] Multiple motion owners:** inline `top`, `transition: all`, and a fill-forwards animation all influence presentation. The transition can make drag updates lag behind input; broad transitions may animate unrelated changes.
- **[Code] Visual and stored positions can diverge:** the settled target is not committed to the underlying style or explicit state. A retained animation effect can override subsequent inline changes.
- **[Code] Animation lifecycle is fragile:** the animation handle is not retained, overlapping releases are not prevented, and rejection is not handled. There is no clean way to interrupt a settle and continue dragging.
- **[Motion judgment] `480ms ease-in` is poorly matched to settling:** it starts slowly and accelerates toward a stop. For frequent use, a shorter decelerating settle or well-damped spring would feel more responsive and composed.

### P1 — Preserve meaning and access

- **[Code] No Reduced Motion treatment is shown.** The CSS transition, scale feedback, and JavaScript animation each need an explicit policy.
- **[Code] Only positional snapping is visible.** The implementation does not show semantic collapsed/half/full state updates or non-drag controls.
- **[Unverified] Snap quality:** `nearestSnapPoint()` is not provided. Its bounds, thresholds, resize handling, and tie behavior cannot be assessed.

### P2 — Remove competing press decoration

- **[CSS] `:active` scales the entire sheet to `0.96`.** This shrinks content during manipulation rather than reinforcing the grabbed surface.
- **[Motion judgment] Prefer localized handle feedback:** a subtle color, border, or focus change communicates engagement without moving or shrinking operational content.

## Concrete direct-manipulation moves

1. **Use one explicit lifecycle:** idle → dragging → settling → idle. Track one primary pointer and ignore unrelated moves/releases.
2. **Preserve the grab offset:** on press, capture the current presented sheet position and pointer Y. During drag, use `initialPosition + (currentY − startY)` in a consistent coordinate system.
3. **Give the gesture a clear owner:** use a dedicated handle, pointer capture, and cleanup for `pointercancel` and `lostpointercapture`. Define `touch-action` on the handle without disabling content scrolling indiscriminately.
4. **Track immediately:** disable transitions during dragging. Use a dedicated translation layer rather than changing `top` on every move; clamp to the allowed range. Avoid rubber-band embellishment unless testing establishes a need.
5. **Allow re-grab:** cancel an active settle after sampling its presented position, then continue from that position without a jump.
6. **Choose the destination deliberately:** use bounded distance thresholds, optionally assisted by recent release velocity. Keep all three states reachable without requiring a flick.
7. **Settle with one mechanism:** start with roughly **180–280ms**, distance-aware, decelerating motion; treat this as a tuning proposal, not a validated value. Commit the final position and semantic state, clear the animation effect, and clean up on both completion and cancellation.
8. **Offer non-drag state controls:** keyboard-operable expand/collapse or state-selection controls with visible focus and an accessible current-state indication.
9. **Reduced Motion:** keep intentional pointer tracking immediate, but remove large post-release travel and whole-sheet scaling. Commit the target directly and preserve feedback through a persistent state label and handle treatment; any short opacity/color cue should be optional.

## Evidence boundary

- **Verified by reading the supplied snippet only:** event guards, coordinate assignment, animation options, retained fill, CSS transition/scale, and absence of the safeguards described above *in this snippet*.
- **Unverified:** surrounding layout, external gesture handling, snap implementation, actual input latency, rendering cost, accessibility integration, and perceived motion quality.
- **No files edited; no browser or device validation performed.**

## Smallest runtime validation plan

1. **One desktop browser:** test hover without pressing, grab at different offsets, slow drag to each state, release outside, cancellation, and re-grab mid-settle. Pass: no unsolicited movement, jumps, stuck states, or stale animation effects.
2. **One touch device:** test handle dragging versus content scrolling, a second touch, and interrupted input. Pass: one gesture owner, normal content scrolling, reliable cleanup.
3. **Keyboard + Reduced Motion:** reach all three states without dragging; repeat with reduced motion enabled. Pass: accurate visible/accessibility state feedback and no large animated settling travel.
4. **One short performance trace:** inspect a drag and settle for layout churn, dropped frames, and overlapping animation effects. Tune timing only after lifecycle correctness passes.


## Output B

## Verdict
**[Static evidence] Not ready for a repeatedly used, calm operations app.** The snippet lacks a coherent drag lifecycle and interruptible settling. **[Design judgment]** Whole-sheet shrinking and a fixed 480 ms accelerating settle are poor defaults for precise, frequent interaction.

Evidence below refers only to the supplied snippet—not the surrounding application.

## Prioritized findings and direct-manipulation moves

### 1. P1 — The sheet is not attached correctly to the pointer
- **Evidence:** `startY` is unused; every `pointermove` writes viewport `clientY` directly to `top`, including moves without an active drag. Viewport and positioned-element coordinates may differ.
- **Move:** Track one active pointer. On press, record pointer Y and the sheet’s current displayed translation in compatible CSS-pixel coordinates. Drag using `initialSheetY + (pointerY - initialPointerY)`, preserving the grab offset. Capture the pointer; handle `pointercancel` and lost capture with explicit cleanup.
- **Acceptance / unknown:** Runtime must demonstrate no hover movement, no initial jump, and continued tracking outside the sheet.

### 2. P1 — Animation ownership and interruption are broken
- **Evidence:** `animating` blocks only `pointerdown`; move/up remain active. The animation handle is discarded, `fill: "forwards"` retains animated styling, and no final base position is committed. There is no cancellation/rejection cleanup.
- **Move:** Use explicit idle/dragging/settling states and one position owner. Re-grabbing must sample the current **displayed position and velocity**, cancel the old settle, and start tracking there—not at the previous target. Commit the final position, remove the finished effect, and prevent stale completion callbacks from resetting newer gestures.
- **Acceptance / unknown:** Re-grab and reverse direction mid-settle without jumps, stale effects, or locked input.

### 3. P1 — Reduced Motion and non-drag access are not represented
- **Evidence:** Neither snippet contains a reduced-motion branch or an alternative state-selection interaction. Surrounding controls and semantics are unknown.
- **Move:** Offer keyboard-operable collapsed/half/full controls with visible selected-state feedback. Under Reduced Motion, update geometry immediately rather than animating large travel; preserve orientation with a persistent state label and, optionally, a brief non-spatial highlight. Remove scaling and elastic overshoot. If direct dragging remains, keep it pointer-bound with no autonomous coast.
- **Acceptance / unknown:** All three states remain understandable and reachable with keyboard and Reduced Motion, including when the preference changes during a settle.

### 4. P2 — Release motion ignores momentum and ends abruptly
- **Evidence:** Selection uses only `nearestSnapPoint(sheet.offsetTop)`; no velocity is measured. A fixed 480 ms `ease-in` starts slowly and accelerates into the endpoint.
- **Move:** Sample recent pointer positions with monotonic timestamps; calculate release velocity in **CSS px/s**. Feed bounded velocity and current displayed position into a critically damped, non-bouncy settle; approximately 300 ms response is a tuning starting point, not a validated requirement.
- **Target semantics:** Preserve nearest-current-position selection unless momentum targeting is approved. A testable alternative is `projectedY = clamp(currentY + velocity * horizonSeconds, fullY, collapsedY)`, then select the nearest valid snap. Projection chooses a target; it does **not** replace velocity handoff.
- **Acceptance / unknown:** Compare slow release, fast flick, and reversal near snap boundaries; confirm predictable selection and a controlled stop.

### 5. P2 — CSS competes with direct manipulation
- **Evidence:** `transition: all 300ms` includes inline `top` changes. `top` is a layout-affecting property; `:active` scales the whole sheet to 96%.
- **Move:** Remove blanket transitions. Use a single `translateY` owner with no tween during dragging; coalesce updates to animation frames and keep layout reads out of the hot path. Replace whole-sheet scaling with restrained handle feedback. If any scale remains, isolate it on a separate layer from translation.
- **Acceptance / unknown:** Check pointer-to-sheet lag and record frame/layout behavior. This is a performance risk identified statically—not measured jank.

### 6. P2 — Gesture intent and bounds are unspecified
- **Evidence:** No drag threshold, bounds, content-scroll arbitration, or primary-pointer filtering appears.
- **Move:** Prefer a dedicated handle, an approximately 8–12 CSS-pixel intent threshold, and scoped touch-action behavior that preserves content scrolling. Ignore secondary pointers; constrain movement to valid extents, with optional gentle resistance outside bounds in standard motion only.
- **Acceptance / unknown:** Taps remain taps, content scrolls normally, and dragging beyond either extreme cannot strand the sheet.

## Verification boundary
**Verified by inspection:** The handlers, properties, timings, and missing branches described above.  
**Unverified:** Actual geometry, snap-point implementation, visual feel, frame rate, touch scrolling, accessibility elsewhere in the app, and browser/device behavior. No files were edited; no browser or device validation was performed.

## Smallest runtime validation plan
1. **One instrumented browser session:** Exercise all three states, hover, off-center grabs, out-of-bounds drags, cancellation, and mid-settle re-grabs. Log pointer ID, displayed Y, velocity, selected target, and lifecycle state. Covers findings 1, 2, 4, 6.
2. **One touch-device pass:** Repeat slow drag, flick, reversal, and content-scroll-versus-handle interaction. Record a short video and performance trace for findings 4–6; report device and refresh rate.
3. **Keyboard + Reduced Motion pass:** Reach every state without dragging, verify feedback/focus, and toggle Reduced Motion mid-settle. Covers finding 3.

Treat these as proposed checks—not validation results.


## Output C

## Verdict

**[Static evidence] Not ready for reliable direct manipulation.** The sheet has no coherent drag lifecycle, cannot be cleanly interrupted, and uses competing animation mechanisms. **[Design judgment]** For a calm, frequently used operations app, prioritize immediate tracking, predictable snap choices, and quiet settling—not whole-sheet scaling or prolonged travel.

Labels below distinguish **observed code**, **likely consequences**, and **proposed changes**.

## Prioritized findings

### P0 — Gesture ownership and position are incorrect
- **[Observed]** `startY` is recorded but unused. Every `pointermove` assigns viewport-relative `clientY` directly to CSS `top`, without preserving the grab offset or checking for an active drag.
- **[Likely]** The sheet jumps toward the pointer; mouse hover can move it. Coordinate mismatch depends on the containing block.
- **[Observed]** No active pointer ID, primary-button filtering, pointer capture, cancellation handling, or scroll arbitration is shown.
- **[Likely]** Leaving the sheet, browser touch scrolling, or a second pointer can disrupt the interaction.

### P0 — The animation lock does not actually lock interaction
- **[Observed]** `animating` blocks only `pointerdown`; movement and release remain enabled. The animation handle is discarded.
- **[Likely]** Input during settling can modify underlying styles or create overlapping animations without establishing a valid new drag.
- **[Observed]** `fill: "forwards"` retains the animation’s effect, but no final position is committed to the underlying style and no cleanup occurs.
- **[Likely]** The retained effect can mask later drag writes. Cancellation would reject `.finished`; the fulfillment-only handler does not recover from that.

### P1 — Motion ownership undermines direct tracking
- **[Observed]** CSS transitions all properties for 300 ms while JavaScript writes and animates `top`. Pressing also scales the entire sheet to `0.96`.
- **[Likely]** Position updates trail input where CSS transitions apply; scaling moves the apparent grab point and shrinks content unnecessarily. Exact CSS/animation interaction needs runtime inspection.
- **[Observed]** `top` is layout-affecting. **[Unverified]** Actual layout cost and dropped frames have not been measured.

### P1 — Release ignores intent
- **[Observed]** The snap helper receives position only; no release velocity is measured or passed. Settling uses a fixed 480 ms `ease-in`.
- **[Likely]** A flick and a slow release at the same position choose the same target. Ease-in starts slowly rather than continuing the drag’s momentum, then reaches the target without a gentle deceleration.
- **[Unknown]** Snap thresholds, bounds, and tie-breaking are hidden inside `nearestSnapPoint`.

### P1 — Reduced Motion and non-drag access are absent from the snippet
- **[Observed]** No preference branch or alternative state controls are shown.
- **[Boundary]** This does not establish that the surrounding application lacks them.

## Concrete direct-manipulation moves

1. **Give one controller ownership of position.** Use a stable layout anchor and a `translateY` value; remove positional CSS transitions and whole-sheet active scaling. Use immediate handle color/border feedback instead.
2. **Track an explicit lifecycle:** idle → dragging → settling. Accept one primary pointer on a dedicated handle; preserve  
   `y = yAtGrab + (pointerY − pointerYAtGrab)`  
   in a consistent coordinate space. Capture the pointer and clean up on release, cancellation, or lost capture.
3. **Keep content scrolling separate.** Apply an appropriate `touch-action` policy to the handle, not indiscriminately to scrollable sheet content. Ignore ordinary content taps as drag starts.
4. **Allow re-grabbing at any instant.** Sample the current rendered position before cancelling the settle; transfer it into controller state and begin tracking there. Retarget automated motion from its current position and velocity, not its old target.
5. **Track recent timestamped movement.** Estimate release velocity from a short sample window, treating a pause before release as near-zero velocity.
6. **Choose a predictable destination.** Project `currentY + velocity × projectionHorizon`, bound the projection, then select collapsed, half, or full. Tune hysteresis and whether strong flicks may skip half; do not let tiny noisy movements change state.
7. **Settle quietly.** Use a velocity-aware, near-critically damped spring with no decorative bounce. Start with roughly a 0.3–0.4 s response as a tuning hypothesis, not a guaranteed duration. Use bounded resistance beyond the endpoints.
8. **Commit once and clean up.** Store the final numeric position and semantic state; remove the completed animation effect. Guard stale completion callbacks so an older settle cannot overwrite a newer drag.
9. **Provide explicit state controls.** Make collapsed/half/full reachable by keyboard and click, with visible selected-state feedback and appropriate accessible names/state.
10. **Honor Reduced Motion in JavaScript as well as CSS.** Keep user-controlled tracking immediate, but replace automatic long-distance settling with an immediate state change or brief opacity transition. Remove scaling and overshoot; preserve state labels and handle feedback. Never reset the positioning transform indiscriminately.

## Verified / unverified boundary

**Verified by static inspection:** the shown handlers, missing guards, unused start coordinate, timing/easing, retained fill, and CSS rules.

**Not verified:** rendered appearance, actual latency, frame rate, browser-specific behavior, scroll conflicts, snap helper behavior, surrounding accessibility, or device feel. No files were edited; no browser or device validation was performed.

## Smallest runtime validation plan

Use one desktop browser with a mouse and one touch device:

1. **Tracking:** grab at two handle offsets; hover without pressing; drag outside bounds and release. Pass: no jump, no hover motion, no lost release.
2. **Interruption:** re-grab and reverse halfway through settling; repeat rapidly. Pass: immediate takeover, no position discontinuity or stale completion.
3. **Intent:** release slowly and flick in both directions near each snap boundary; pause before release. Pass: predictable targets and no accidental skipping.
4. **Robustness:** cancel a pointer, introduce a second touch, and scroll sheet content. Pass: no stuck state or unintended sheet movement.
5. **Accessibility:** enable Reduced Motion and use keyboard state controls. Pass: all three states remain clear and reachable without animated large travel.
6. **One performance trace:** record drag → flick → re-grab. Inspect input-to-render delay and per-frame layout work; tune only after observing the result.
