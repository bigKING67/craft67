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

## Verdict — revise before shipping

**[Static evidence]** This implementation does not maintain a reliable grab → drag → release interaction. It can jump on contact, move without an active drag, and fight its own animations.  
**[Design judgment]** For a calm, frequently used operations app, prioritize predictable, interruptible movement over decorative scale effects or prolonged settling.

## Prioritized findings

### P0 — Gesture ownership and position are incorrect
- **[Static evidence]** `startY` is recorded but never used. Assigning `clientY` directly to `top` aligns the sheet’s top edge with the pointer instead of preserving the grab offset. It also mixes viewport coordinates with the sheet’s positioning coordinate system.
- **[Static evidence]** `pointermove` has no dragging or pointer-ID guard. A hovering mouse can reposition the sheet.
- **[Static evidence]** There is no pointer capture, `pointercancel`, or lost-capture cleanup. Releasing outside the sheet may leave the gesture unresolved.
- **[Static evidence]** `animating` blocks only `pointerdown`; moves and releases still execute. It neither freezes interaction consistently nor supports intentional interruption.

### P0 — Settling has competing sources of truth
- **[Static evidence]** Pointer moves write inline `top`, CSS transitions it, and a Web Animation also animates `top`.
- **[Static evidence]** `fill: "forwards"` retains the animated result without committing the target to the underlying position. Later inline writes can remain masked by that animation.
- **[Static evidence]** No animation handle is retained for cancellation. Repeated releases can create overlapping animations; one completion can clear `animating` while another still runs.
- **[Static evidence]** Only successful completion is handled. Adding cancellation would also require handling the rejected `finished` promise and resetting gesture state.

### P1 — Motion weakens direct manipulation
- **[Static evidence]** `transition: all 300ms` includes drag-position changes. Rather than tracking the pointer directly, the sheet is continually asked to interpolate toward it.
- **[Static evidence]** `.sheet:active` scales the entire sheet to `0.96`, including its content, during contact.
- **[Design judgment]** Remove whole-sheet scaling: it suggests a pressed button rather than a surface being moved. Use a restrained handle or border change for contact feedback.
- **[Design judgment]** A fixed `480ms ease-in` starts slowly and accelerates into the destination. That is a poor default for a release that should carry momentum briefly, then arrive gently.

### P1 — Snap intent and accessible state are incomplete
- **[Static evidence]** The visible call supplies only position to `nearestSnapPoint`; its implementation is unknown. No velocity sampling, bounds, or collapsed/half/full state commit is shown.
- **[Design judgment]** Position alone can misread a short, deliberate flick. Use release position plus bounded velocity projection; avoid letting noisy velocity skip states unexpectedly.
- **[Static evidence]** No Reduced Motion branch, keyboard alternative, or semantic state feedback is shown.

## Concrete direct-manipulation moves

1. **One owner, one position.** Track active pointer ID, initial pointer Y, initial rendered sheet offset, current offset, velocity samples, and semantic snap state. Keep movement in one coordinate system.
2. **Preserve the grab.** On a valid primary-pointer press, capture the pointer. Compute movement as `initialOffset + (currentY − initialY)`, clamped between full and collapsed bounds.
3. **Make dragging immediate.** Disable positional transitions while dragging. Render with a single `translateY` path rather than continuously changing layout `top`; coalesce writes per animation frame if needed.
4. **Allow interruption.** On a new grab during settling, read the current visual offset, cancel the settle animation, and continue from that exact position—no jump and no ignored input.
5. **Own scrolling deliberately.** Prefer a dedicated drag handle with appropriate `touch-action`. Keep sheet content scrollable; define any content-to-sheet handoff explicitly.
6. **Resolve every exit.** On release, select a snap using position and bounded velocity. On cancellation or lost capture, clear ownership and return to a valid state without treating it as a flick.
7. **Settle quietly.** Try a short, distance-aware decelerating settle, roughly **180–280ms as a tuning starting point**, with no bounce. Commit the final offset and semantic state, then remove the animation effect.
8. **Preserve feedback with Reduced Motion.** Keep user-driven tracking direct, but eliminate large automatic settling travel: commit the chosen state immediately, with an optional brief non-spatial handle/border cue. Remove scaling. Provide labeled controls and appropriate state semantics so dragging is not required.

## Verified / unverified boundaries

- **Verified by snippet inspection:** the event guards, coordinate assignment, animation options, and CSS behavior described above.
- **Unverified:** surrounding layout, snap implementation, existing accessibility controls, scroll handling elsewhere, runtime smoothness, and browser/device behavior.
- No files were edited; no browser or device validation was performed.

## Smallest runtime validation plan

1. **Pointer lifecycle:** hover without pressing; grab at two different heights; release outside; cancel; introduce a second pointer. Confirm no unsolicited movement, grab jump, or stuck gesture.
2. **State and interruption:** exercise all three snaps with slow drags and quick flicks; re-grab mid-settle. Confirm continuous position, one active animation, and agreement between visual and semantic state.
3. **Touch and scrolling:** on one touch device, drag the handle and scroll the content. Confirm intentional ownership without accidental page scrolling or blocked content scrolling.
4. **Reduced Motion and keyboard:** toggle the preference and use non-drag controls. Confirm all three states remain reachable and identifiable without large automatic travel.
5. **One performance trace:** inspect a drag plus settle for per-frame layout work and missed frames. Tune duration only after correctness is established.


## Output B

## Verdict — revise before shipping
**[Static evidence]** This is not yet reliable direct manipulation: movement lacks gesture ownership and grab-offset preservation, settling cannot be deliberately interrupted, and no Reduced Motion path is shown.  
**[Design judgment]** A repeatedly used, calm operations app needs immediate tracking and restrained settling—not whole-sheet shrinkage and a slow accelerating arrival.

### Prioritized findings and concrete moves

**1 · P1 — The sheet does not track an owned drag.**
- **Evidence:** `startY` is recorded but unused. Every `pointermove` writes viewport `clientY` into CSS `top`, without a dragging flag or pointer-ID check. These coordinate spaces are not necessarily equivalent.
- **Risk / unknown:** Hover can move the sheet; grabbing below its edge can cause a jump. Exact displacement depends on positioning and surrounding CSS.
- **Move:** Track `idle → pending → dragging → settling`; accept one primary pointer, preserve the rendered starting position and grab offset, and use `startPosition + (clientY - startY)`. Capture the pointer; handle `pointercancel` and lost capture. Use a small intent threshold, then track 1:1. Isolate a drag handle and define touch/scroll arbitration without disabling content scrolling.
- **Acceptance:** No hover movement, initial jump, second-pointer takeover, or stuck drag after cancellation or leaving bounds.

**2 · P1 — Animation ownership and interruption are broken.**
- **Evidence:** `animating` guards only `pointerdown`; moves and releases still run. The animation handle is discarded. `fill: "forwards"` retains animated `top` without synchronizing the underlying position. Rejected `finished` promises have no cleanup.
- **Risk / unknown:** Re-grabs can produce competing writes or overlapping animations; retained animation effects can obscure later inline updates.
- **Move:** Keep one motion owner. On re-grab, sample current rendered position and velocity, cancel the settle, and continue from that presentation—not the old target. On completion, persist position and semantic snap state, then remove the animation effect. Make cancellation cleanup safe against stale completion callbacks.
- **Acceptance:** Re-grab and reverse midway through settling with no jump, lockout, or late snap-back.

**3 · P1 — Reduced Motion and non-drag access are not represented.**
- **Evidence:** The shown path always requests 480 ms of travel; CSS adds a transition and scale effect. No preference branch or alternative state controls appear.
- **Risk / unknown:** Full-app accessibility cannot be determined from this excerpt.
- **Move:** Honor `prefers-reduced-motion` in both JavaScript and CSS. Preserve finger-controlled tracking, but remove autonomous large-distance settling, bounce, and sheet scaling: commit the selected state immediately, with a static state indicator or brief non-spatial feedback. Provide labeled, keyboard-operable controls for collapsed, half, and full states; keep focus in visible content.
- **Acceptance:** All three states remain understandable and reachable with keyboard and Reduced Motion, without animated large travel.

**4 · P2 — Drag and settle use conflicting motion treatments.**
- **Evidence:** `transition: all 300ms` applies to drag-written `top`; `:active` scales the entire sheet to `0.96`. Release uses a fixed 480 ms `ease-in`, which accelerates toward the endpoint rather than easing into rest.
- **Risk / unknown:** Trailing tracking, content shrinkage, abrupt arrival, and layout cost are plausible; smoothness and actual frame cost are unmeasured.
- **Move:** Disable positional transitions during tracking; use a single `translateY` owner, with geometry measured outside the move loop. Remove whole-sheet scale; use a restrained handle color or border cue. Settle with an interruptible, critically damped spring, starting around a 0.3 s response as a tuning hypothesis—not a fixed completion deadline.
- **Acceptance:** The sheet stays attached to the pointer and arrives without bounce or a visible stop; profile rather than assume transform usage guarantees smoothness.

**5 · P2 — Release intent and boundaries need explicit rules.**
- **Evidence:** Target selection uses only `nearestSnapPoint(sheet.offsetTop)`; no velocity samples or bounds appear. The helper’s behavior is unknown.
- **Risk / unknown:** Fast and slow releases may feel identical; snap validity, resize handling, and endpoint behavior cannot be established.
- **Move:** Measure recent release velocity in **CSS px/s** using monotonic timestamps; pass bounded velocity into the settle in the animation API’s units. Preserve nearest-current-position targeting unless momentum targeting is approved. As a separate experiment, compute `projectedY = clamp(currentY + velocity * horizonSeconds, fullY, collapsedY)` and choose the nearest valid snap to that endpoint. Bound travel, use only restrained edge resistance, and recompute snap geometry when the viewport changes.
- **Acceptance:** Slow releases, flicks in both directions, and endpoint drags resolve predictably to valid states; resizing preserves the semantic state.

### Verified / unverified boundary
- **Verified by inspection only:** The code paths and omissions identified above, within the supplied excerpt.
- **Unverified:** Rendered appearance, gesture feel, touch scrolling, performance, helper behavior, surrounding accessibility, and browser/device compatibility.
- No files edited; no browser or device validation performed.

### Smallest runtime validation plan — proposed, not executed
1. **One instrumented browser pass:** Exercise all three states, hover, off-center grabs, bounds exit, cancellation, rapid re-grab/reversal, slow release, and flicks. Record pointer position, rendered position, velocity, target, and motion state.
2. **One real touch-device pass:** Repeat key gestures while checking sheet-content scrolling and a second touch. Capture a short recording and one drag/settle performance trace; note browser and refresh rate.
3. **Reduced Motion + keyboard pass:** Reach every state, interrupt a transition, and resize once. Confirm immediate state placement, persistent feedback, visible focus, and no hidden focused content.

Use the acceptance checks above as the pass criteria; screenshots alone cannot establish direct-manipulation quality.


## Output C

## Verdict

**[Static evidence] Not ready for dependable direct manipulation.** The snippet mixes pointer-driven positioning, CSS transitions, and a fixed release animation without a coherent gesture lifecycle. For a repeatedly used operations app, prioritize predictable tracking and immediate control—not decorative motion.

Labels below distinguish **observed code**, **inferred consequences**, and **proposed changes**.

## Prioritized findings

| Priority | Evidence | Finding |
|---|---|---|
| **P0** | **Observed** | `pointermove` has no dragging or pointer-ID guard. Hover can write position; unrelated pointers can interfere. `pointerup` can initiate settling without a valid drag. |
| **P0** | **Observed → inferred** | `startY` is never used. Assigning `clientY` directly to `top` loses the grab offset and mixes viewport coordinates with positioning-container coordinates. Where `top` applies, the first move can jump. |
| **P0** | **Observed → inferred** | `animating` blocks only `pointerdown`, not moves or releases. This neither cleanly locks interaction nor supports interruption; overlapping releases can start competing animations and race the flag. |
| **P0** | **Observed** | No pointer capture, `pointercancel`, or lost-capture handling is shown. A gesture can lose its release outside the sheet or be interrupted by native touch behavior without cleanup. |
| **P0** | **Observed** | No Reduced Motion path is shown. Both the large positional animation and press-scale treatment remain enabled. |
| **P1** | **Observed → inferred** | `transition: all 300ms` makes ordinary `top` updates ease toward each pointer sample rather than track directly. CSS transitions and WAAPI also share ownership of `top`, complicating the handoff. |
| **P1** | **Observed → inferred** | Release uses position alone, then a fixed **480ms `ease-in`**. It ignores flick intent and release velocity, starts slowly, and reaches the endpoint without a gentle deceleration. This risks feeling delayed, then abruptly stopped. |
| **P1** | **Observed → inferred** | The animation handle is discarded. `fill: "forwards"` retains animated styling without committing a durable position; that effect can mask later inline updates. Cancellation/rejection and stale completion callbacks are unmanaged. |
| **P2** | **Observed → inferred** | Animating `top` can require layout work. This is a performance risk, **not evidence of measured dropped frames**. |
| **P2** | **Observed → inferred** | Scaling the whole sheet to `0.96` shrinks content and changes its apparent relationship to the pointer. It adds unrelated motion to a positional gesture and can trigger when pressing sheet content. |

## Concrete direct-manipulation moves

**[Proposed] Establish one position owner and explicit phases:** idle → dragging → settling, with settling always interruptible.

1. **Acquire the gesture deliberately.**
   - Use a handle or clearly defined drag region; preserve ordinary content scrolling and controls.
   - Accept the primary pointer/button, track its ID, and capture it.
   - Define `touch-action` on that region before the gesture—for example, `none` on a dedicated handle, not indiscriminately on scrollable content.
   - Handle release, cancellation, and lost capture through one cleanup path.

2. **Preserve the point of contact.**
   - On down, sample the current displayed position, stop any settle without jumping, and record `pointerStartY` plus `sheetStartY`.
   - During drag: `y = sheetStartY + (clientY - pointerStartY)`.
   - Render through a translation with **no positional CSS transition during dragging**. Keep layout anchoring separate from this translation.
   - Constrain travel to the full/collapsed bounds; optionally add small, progressive edge resistance.

3. **Make release follow intent.**
   - Estimate velocity from recent timestamped samples, discounting stale motion after a pause.
   - Choose among collapsed, half, and full using a bounded projected endpoint, direction, and modest hysteresis—not distance alone.
   - Settle from the displayed position with release velocity using a well-damped spring. Start with no decorative bounce for this product.
   - Treat response tuning as a runtime task; replacing 480ms with another magic duration is not the core fix.

4. **Support immediate re-grabbing.**
   - Retain the animation/controller.
   - On interruption, preserve the displayed position; on automatic retargeting, preserve velocity too.
   - Commit the final position to the authoritative state, remove finished effects, and ignore obsolete completion callbacks.

5. **Keep feedback quiet and accessible.**
   - Replace whole-sheet press scaling with an immediate handle/outline/color change.
   - Offer explicit controls for **Collapsed / Half / Full**, usable without dragging.
   - Keep the selected state visibly identifiable and expose appropriate control semantics; avoid announcing every drag frame.

6. **Provide a real Reduced Motion mode.**
   - Remove scale, bounce, momentum travel, and animated large-distance settling in both CSS **and JavaScript**.
   - Apply the destination immediately, with a static selected-state cue or brief local opacity/color feedback.
   - If direct dragging remains available, keep it under the pointer without smoothing; provide state controls so large spatial dragging is never required.

## Verified / unverified boundaries

- **Verified by inspection:** the event guards, coordinate assignment, animation settings, and missing handling **in this snippet**.
- **Not verified:** actual layout, snap-point implementation, scroll/modal behavior, focus handling elsewhere, perceived latency, frame performance, or browser/device behavior.
- No files were edited; no browser or device validation was performed.

## Smallest runtime validation plan

**[Proposed—not executed]** Use one desktop browser with a mouse and one touch device:

1. **Tracking:** hover without pressing, grab at different offsets, drag beyond bounds, and release outside. Expect no hover movement, initial jump, lost gesture, or stuck state.
2. **Intent and interruption:** slow-drag and flick in both directions through all three states; pause before release; re-grab halfway through settling. Expect predictable targets and no discontinuity or input lockout.
3. **Touch arbitration:** scroll sheet content, drag its handle, introduce a second contact, and trigger cancellation. Expect correct ownership and reliable cleanup.
4. **Reduced Motion + keyboard:** select all three states without dragging. Expect no large animated travel, clear state feedback, and usable focus.
5. **One short performance trace:** record drag → release → re-grab. Check positional jumps, competing animations, and layout/frame cost before making any smoothness claim.
