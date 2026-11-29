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

**[Static evidence] This is not reliable direct manipulation yet.** Gesture ownership is missing, pointer position is mistaken for sheet position, and multiple motion systems compete. **[Design judgment]** For a repeatedly used operations app, prioritize immediate control and predictable settling—not scaling, bounce, or a long entrance-like animation.

Labels: **[Observed]** visible in the snippet; **[Risk]** consequence requiring runtime confirmation; **[Proposal]** recommended change.

## Prioritized findings

### P0 — Correctness and user control

- **[Observed] No active-drag or pointer-ID guard.** Every `pointermove` writes `top`, including mouse hover. Every received `pointerup` starts a snap, even without an accepted drag.
- **[Observed] Grab offset is lost.** `startY` is recorded but unused. Assigning `clientY` directly to `top` places the sheet edge at the pointer rather than preserving where it was grabbed. `clientY` and CSS `top` may also use different coordinate spaces.
- **[Observed] No pointer capture or cancellation handling.** There is no `pointercancel` or `lostpointercapture` cleanup. **[Risk]** Leaving the sheet or browser gesture takeover can lose the release and strand interaction state.
- **[Observed] Interruptibility is broken, not merely disabled.** `animating` rejects only `pointerdown`; move/up handlers still act. A settling sheet cannot be cleanly grabbed, while new writes and animations can still be issued.
- **[Observed] Animation ownership is incomplete.** The animation handle is discarded; `fill: "forwards"` retains its effect without committing a canonical final position. **[Risk]** Retained effects can mask subsequent inline updates, and overlapping completions can clear the shared flag at the wrong time. Cancellation would also reject `.finished` without cleanup.

### P1 — Motion quality and accessibility

- **[Observed] Three mechanisms affect the same interaction:** inline `top`, a `top` animation, and `transition: all`. The transition can smooth drag updates rather than track them immediately. **[Risk]** Their combined presentation needs inspection; exact lag cannot be established statically.
- **[Observed] Release ignores velocity.** Nearest-position snapping treats a deliberate flick like a slow release. A fixed `480ms ease-in` starts slowly and accelerates into the destination rather than decelerating to rest.
- **[Observed] The whole sheet shrinks on press.** `scale(0.96)` changes the surface’s geometry while it is being grabbed. **[Design judgment]** This weakens spatial stability and adds unnecessary repeated motion.
- **[Observed] No Reduced Motion branch is shown.** CSS alone would not disable the JavaScript animation.
- **[Observed] Bounds, scroll arbitration, and non-drag state controls are not shown.** Their absence from the complete product is unverified.
- **[Risk] Animating `top` can incur layout work.** No frame-rate or performance failure is proven by the snippet.

## Concrete direct-manipulation moves

1. **[Proposal] Use one position owner and explicit phases:** idle, dragging, settling. Track one accepted primary pointer; ignore unrelated events. Keep collapsed/half/full as semantic states separate from the current rendered position.
2. **[Proposal] On grab, take over the current presentation.** Sample the live position before cancelling the settle, transfer it into the position owner, then record pointer origin and sheet origin. No jump to the previous target, and no input lockout.
3. **[Proposal] Track by delta:** `y = sheetAtGrab + (pointerY - pointerAtGrab)`, in a consistent coordinate space. Use translation for movement; remove positional CSS transitions during tracking. Render the latest input at display cadence without introducing smoothing.
4. **[Proposal] Capture the accepted pointer and clean up all exit paths.** Handle release, cancellation, and capture loss idempotently. Cancellation should safely settle without interpreting it as a flick.
5. **[Proposal] Separate dragging from content interaction.** Prefer a dedicated handle with an intentional `touch-action` policy; preserve scrolling and controls inside the sheet. If dragging from content is required, define scroll-boundary handoff and a small intent threshold.
6. **[Proposal] Measure recent, timestamped movement.** Estimate release velocity, decay stale samples after a pause, and project a bounded endpoint—e.g. `y + velocity * projectionTime`. Snap among the three valid states with direction-aware thresholds/hysteresis. Tune projection; do not let tiny noisy movements skip states.
7. **[Proposal] Settle from current position and release velocity.** Use a retargetable, strongly damped spring with no decorative bounce as the starting point. Keep overshoot bounded; allow immediate re-grab and reversal. A spring is not inherently interruptible unless its controller is.
8. **[Proposal] Keep boundaries legible.** Use restrained resistance outside the valid range, then return to a valid snap. Replace whole-sheet scaling with immediate handle color/border feedback.
9. **[Proposal] Provide explicit collapsed/half/full controls with keyboard access and a persistent state indicator.** Keep focus stable and communicate committed state, not every drag frame.
10. **[Proposal] Reduced Motion: preserve outcome, remove autonomous travel.** Keep deliberate pointer tracking direct, but commit the release destination immediately, without spring, overshoot, or scale. Use a static state label/selected control, optionally a brief non-spatial opacity change. Programmatic and keyboard changes should also avoid large animated travel. Handle preference changes during a settle; do not simply remove the transform that positions the sheet.

## Verified / unverified boundary

**Verified only by inspection:** the event guards, assignments, animation options, and CSS shown above. No files were edited.

**Unverified:** actual positioning context, snap-point logic, full accessibility behavior, scroll behavior, animation-composition results, perceived timing, and performance. No browser or device validation was performed.

## Smallest runtime validation plan

Run one instrumented desktop browser session and one touch-device session; repeat the core checks with Reduced Motion enabled.

- **Ownership:** hover must not move the sheet; drag from different grab points, leave its bounds, release, cancel, and introduce a second pointer. No jumps or stuck state.
- **Handoff:** slow-release and flick toward each state; pause before release; re-grab and reverse mid-settle. No target jump, lockout, stale velocity, or duplicate completion.
- **Integration:** scroll sheet content, operate embedded controls, and select all states by keyboard. No accidental dragging or lost focus.
- **Reduced Motion:** test all three destinations and toggle the preference mid-settle. State remains clear; no large autonomous travel.
- **One short performance trace:** inspect drag and settle for layout work, delayed input presentation, and dropped frames. Check continuity at normal speed and frame-by-frame before tuning timing.


## Output B

## Verdict — revise before shipping

**[Static evidence]** This is an animated position setter, not yet a controlled gesture sheet. Input ownership, interruption, animation cleanup, and Reduced Motion need correction.  
**[Product judgment]** For a repeatedly used, calm operations app, prioritize immediate tracking and a restrained settle—not whole-sheet press scaling or a fixed 480ms flourish.

### Prioritized findings and concrete moves

**1. P1 — Drag ownership and coordinates are incomplete**
- **Evidence:** `pointermove` writes unconditionally—even without a press. `startY` is unused; viewport `clientY` is assigned directly to layout-relative `top`. No active pointer, capture, cancellation, or bounds are shown.
- **Risk, unverified:** Hover movement, grab-position jumps, lost releases, and conflicts with scrolling or child controls.
- **Move:** Use a dedicated handle and `idle / dragging / settling` states. Track one primary `pointerId`; preserve the grab offset with `startSheetY + (clientY - startPointerY)` in a consistent CSS-pixel coordinate space. Capture that pointer and handle `pointercancel` and lost capture. Start with an approximately 8px intent threshold; preserve taps and content scrolling. Scope `touch-action` to the handle rather than disabling scrolling across the sheet. Apply restrained resistance beyond full/collapsed bounds.
- **Acceptance:** Hover does nothing; off-center grabs preserve position; leaving the handle, cancelling, and adding a second pointer never strand the gesture.

**2. P1 — Settling cannot be safely interrupted**
- **Evidence:** `animating` rejects only `pointerdown`; moves and releases remain active. Animation handles are discarded. `fill: "forwards"` retains an animation effect without committing the final position to the underlying model. Completion has no cancellation handling.
- **Risk, unverified:** Competing animations, masked style writes, stale completion callbacks, or jumps on re-grab.
- **Move:** Keep one position/velocity owner and one animation handle. On re-grab, sample the current displayed position and velocity **before** cancelling; continue from there, never the previous target. Commit the settled position and semantic state, then remove the animation effect. Guard completion by animation identity and handle cancellation explicitly.
- **Acceptance:** Re-grabbing or reversing midway produces no position discontinuity; repeated releases leave one authoritative state and no retained competing effects.

**3. P1 — No Reduced Motion path is shown**
- **Evidence:** The supplied code always runs spatial settling and the CSS always permits press scaling.
- **Risk, unverified:** The implementation may violate the explicit requirement to preserve feedback without large travel.
- **Move:** Respond to `prefers-reduced-motion`, including changes while open. Remove animated snap travel, overshoot, and scaling; commit the selected state immediately with a persistent collapsed/half/full indicator and, optionally, a brief color or opacity cue. Provide keyboard-accessible controls for all three states, so dragging is not required. Keep any user-controlled tracking directly attached to input, without added inertia.
- **Acceptance:** All states remain identifiable and reachable with Reduced Motion and keyboard-only input; no large automated travel occurs.

**4. P1 — Motion properties and press feedback work against direct manipulation**
- **Evidence:** Both dragging and settling write `top`; `.sheet` transitions **all** properties for 300ms. `:active` scales the entire sheet to `0.96`.
- **Risk, unverified:** Transitioned drag updates can trail input; layout animation can add rendering work. Scaling may destabilize the apparent grab point and shrink operational content.
- **Move:** Use `translateY` for position, with **no transition during dragging**; coalesce writes to the display frame and keep layout reads out of the move loop. Remove whole-sheet scaling; give immediate handle color feedback instead. Limit any remaining transitions to named properties. Use one transform owner, or separate wrapper layers if multiple transforms are necessary.
- **Acceptance:** A pointer trace shows direct tracking; a performance trace establishes rendering cost rather than assuming transforms guarantee smoothness.

**5. P2 — Release behavior ignores velocity and uses a slow-start curve**
- **Evidence:** The settle is fixed at `480ms` with `ease-in`; target selection receives only current `offsetTop`. No velocity history is shown.
- **Risk, unverified:** Release may feel disconnected from the gesture, with a delayed start and abrupt arrival.
- **Move:** Measure recent movement with monotonic timestamps, reporting velocity in **CSS px/s**. Feed bounded release velocity into an interruptible, critically damped settle; start tuning around a **0.25–0.30s response**, not a mandatory duration. Avoid decorative bounce.
- **Target semantics:** Preserve nearest-current-position snapping unless momentum targeting is approved. A separate experiment can compute `projectedY = clamp(currentY + velocity * 0.15, fullY, collapsedY)` and select the nearest valid snap from that endpoint. Projection chooses a destination; it does **not** replace velocity handoff into the settle.
- **Acceptance:** Slow releases around both snap boundaries and fast flicks behave consistently with the agreed targeting rule; every state remains deliberately reachable.

### Evidence boundary

**Verified by static inspection:** The handlers, property choices, timing, easing, and missing safeguards described above in the supplied snippet.  
**Unverified:** Actual visual feel, frame performance, touch scrolling, surrounding accessibility behavior, snap-point geometry, and any protections elsewhere in the app. No files were edited; no browser or device validation was performed.

### Smallest runtime validation plan — proposed, not executed

1. **One representative browser, mouse and keyboard:** Exercise all three states; hover, off-center grab, slow release near each boundary, flick, rapid reversal, and mid-settle re-grab. Check findings 1, 2, and 5 with timestamped pointer/position/velocity logs and a short recording.
2. **One real touch device:** Repeat dragging while testing content scroll, leaving the handle, second-touch input, and cancellation. Confirm finding 1 without inferring touch behavior from mouse tests.
3. **Reduced Motion on, then toggled while settling:** Reach every state through both handle and keyboard controls; inspect state feedback and focus visibility against finding 3.
4. **One performance capture under representative app load:** Inspect drag/settle frames, layout work, and tracking delay for finding 4. Record browser, device, and refresh rate; tune only after observing the result.


## Output C

## Verdict — **not ready for repeated-use gesture interaction**

**[Static evidence]** The sheet does not reliably track an intentional drag, and its release animation conflicts with its positioning model. The long accelerating snap and whole-sheet shrink are poorly matched to a calm operations app.

**[Inference]** These choices are likely to feel jumpy, delayed, and difficult to interrupt. That is a prediction from the code—not an observed browser or device result.

## Prioritized findings

### P0 — Correctness and gesture ownership
- **[Static evidence] No active-drag guard.** Every `pointermove` received by the sheet changes `top`, including mouse hover. Returning from `pointerdown` while `animating` does not prevent subsequent moves or releases.
- **[Static evidence] No grab offset.** `startY` is recorded but unused. Assigning `clientY` directly to `top` puts the sheet’s top at the pointer rather than preserving the point grabbed. Viewport coordinates may also differ from the sheet’s positioning coordinates.
- **[Static evidence] No pointer capture, pointer identity, or cancellation handling.** A drag can lose its release outside the sheet; another pointer can interfere. `pointercancel` and lost capture have no cleanup path.
- **[Static evidence] Visual and underlying positions can diverge.** `fill: "forwards"` retains the animated `top` without committing the target to the inline position. Later writes can be masked by that animation, and repeated releases can accumulate retained effects.
- **[Static evidence] Animation completion is fragile.** Only successful completion clears `animating`; cancellation rejection is unhandled.

### P1 — Direct manipulation and settling
- **[Static evidence] Competing motion systems.** `transition: all 300ms` applies to drag-position writes and the active transform. Dragging should track input immediately, not chase it through transitions.
- **[Static evidence] Expensive positioning path.** Both dragging and settling animate `top`, which can trigger layout. The actual performance cost requires measurement.
- **[Static evidence] Release uses only position.** The call to `nearestSnapPoint` receives no release velocity. Intentional flicks and slow placements are treated alike.
- **[Design judgment] A fixed 480ms `ease-in` is an awkward settle.** It starts slowly and accelerates into an abrupt stop. Repeated use calls for prompt response and a quiet deceleration.
- **[Design judgment] Whole-sheet scaling weakens spatial stability.** Shrinking content to `0.96` on `:active` can affect ordinary presses as well as dragging. Prefer localized handle feedback.

### P1 — State and accessibility
- **[Static evidence] No explicit collapsed / half / full state is shown.** Position alone does not provide a reliable semantic state, keyboard operation, or state feedback.
- **[Static evidence] No Reduced Motion branch is shown.** The 480ms travel and active scaling remain unconditional in this excerpt.

## Concrete direct-manipulation moves

1. **Use one position model:** keep current position, drag origin, pointer origin, active pointer ID, semantic state, and active animation explicitly. Measure all snap points in the same coordinate space.
2. **Start on a dedicated handle:** preserve the grab offset; capture the initiating pointer; ignore unrelated pointers. Define touch-action on the handle deliberately, while preserving scrolling within sheet content.
3. **Track without easing:** compute `originY + (pointerY - originPointerY)`, clamp to bounds, and render through a dedicated translation layer. Remove blanket transitions and whole-sheet press scaling.
4. **Make interruption continuous:** when re-grabbed during settling, read the current visual position, cancel the old animation, and continue from that position—no jump and no input lockout.
5. **Settle from intent:** combine position with a short, filtered velocity estimate. Use bounded projection or explicit flick thresholds, plus hysteresis to prevent tiny movements from changing states.
6. **Use a restrained settle:** start with roughly **180–280ms**, distance-sensitive, using a decelerating curve or critically damped spring. Avoid overshoot by default. These are tuning candidates, not validated timings.
7. **Finish cleanly:** commit the destination position, remove the animation effect, and update semantic state. Handle release, cancellation, lost capture, and interrupted completion without stale callbacks.
8. **Preserve feedback with Reduced Motion:** keep intentional pointer tracking immediate; on release or button activation, switch directly to the chosen snap state rather than animating large travel. Remove scale effects; retain clear state labels, handle/selection styling, and accessible state feedback.
9. **Offer non-drag controls:** provide keyboard-accessible actions for collapsed, half, and full states. Preserve focus and communicate the selected state without announcing every drag frame.

## Verified / unverified boundaries

- **Verified by static inspection:** the handlers and CSS above contain the behaviors and omissions identified.
- **Unverified:** surrounding CSS and markup, snap-point math, scroll ownership, focus behavior, browser event delivery, rendered smoothness, and device performance.
- No files were edited; no browser or device validation was performed.

## Smallest runtime validation plan

Use one representative desktop browser and one real touch device:

1. **Ownership:** hover, drag from different grab offsets, release outside, cancel, and introduce a second pointer. Pass: no unintended motion, jump, or stuck gesture.
2. **Continuity:** drag to all three states; test slow release, flick, and re-grab mid-settle. Pass: predictable targets, continuous position, no retained-animation interference.
3. **Scroll and cost:** scroll sheet content, then drag the handle; capture one performance trace. Pass: correct gesture ownership and no recurring layout work from sheet-position animation.
4. **Accessible states:** operate all states by keyboard, then enable Reduced Motion. Pass: visible and accessible state feedback, stable focus, and no large animated snap travel.
