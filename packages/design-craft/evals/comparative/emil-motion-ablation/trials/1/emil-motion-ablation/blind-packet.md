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
**[Static evidence] Needs interaction corrections before motion polish.** The snippet does not reliably bind movement to an active drag, preserve the grab offset, or support interruption. **[Design judgment]** A delayed, accelerating settle and whole-sheet shrink are poor defaults for a calm tool used repeatedly.

### Prioritized findings and concrete moves

**1 · P1 — Drag ownership and coordinates are incorrect**
- **Evidence:** `startY` is recorded but unused; every `pointermove` writes viewport `clientY` directly to `top`. There is no active-pointer check, capture, or cancellation handling.
- **Risk / unknown:** Hover can reposition the sheet; grabbing away from its top can cause a jump. Exact displacement depends on positioning and containing-block geometry.
- **Move:** Track one primary pointer and an explicit idle/dragging/settling state. Capture the pointer; handle `pointercancel` and lost capture. Use one coordinate space: `y = initialSheetY + (clientY - initialPointerY)`. Apply a small intent threshold without a threshold-crossing jump; distinguish handle dragging from content scrolling.
- **Acceptance:** Hover does nothing; different grab locations preserve their offset; leaving the handle, cancellation, and extra pointers do not strand or move the sheet unexpectedly.

**2 · P1 — Settling blocks re-grabs without actually blocking movement**
- **Evidence:** `animating` guards only `pointerdown`; moves and releases remain active. `fill: "forwards"` retains animation ownership, with no committed final position or animation cleanup. Rejected `.finished` promises are not handled.
- **Risk / unknown:** Concurrent animations and competing position writes can produce discontinuities; their exact appearance requires runtime inspection.
- **Move:** Keep one animation owner. On re-grab, sample the current displayed position and velocity, cancel the old settle, and continue from that position—not the previous target. Commit the final position and collapsed/half/full state, then clear the animation. Make cleanup cancellation-safe.
- **Acceptance:** Re-grabbing early, midway, and near completion produces no jump or dead interval; rapid releases leave exactly one authoritative state.

**3 · P1 — Reduced Motion and non-drag operation are absent from the snippet**
- **Evidence:** No preference branch, alternate state controls, or semantic state feedback is shown.
- **Risk / unknown:** Whole-product accessibility cannot be inferred from this excerpt.
- **Move:** Under Reduced Motion, remove automatic large-travel settling, bounce, and sheet scaling. Apply the destination immediately, retaining clear state feedback through labels, selected controls, or a brief non-spatial change. Keep any direct dragging unsmoothed and user-controlled. Provide keyboard-operable controls for all three states, with stable focus and appropriate state semantics.
- **Acceptance:** With the preference enabled, every state remains reachable and identifiable without an animated spatial transition; dragging is never the sole means of operation.

**4 · P2 — Release motion ignores momentum and accelerates into arrival**
- **Evidence:** Target selection uses current position alone; all releases use `480ms` and `ease-in`, with no velocity sampling.
- **Risk / unknown:** Sluggish pickup and abrupt arrival are likely design consequences, not observed results. The intended snap-selection contract is unspecified.
- **Move:** Measure recent pointer samples with monotonic timestamps; express release velocity in **CSS px/s**. Start a critically damped, non-bouncy settle from the displayed position with bounded release velocity, converted to the animation API’s units. Treat roughly **0.3s response** as a tuning hypothesis, not a fixed-duration requirement.
- **Target semantics:** Preserve nearest-current-position selection unless momentum targeting is approved. As a separate experiment, compute `projectedY = clamp(y + velocity * horizonSeconds, fullY, collapsedY)`; if authorized, select the nearest valid snap to that bounded endpoint. Projection does not replace velocity handoff.
- **Acceptance:** Slow drags and fast flicks follow the agreed target rule; release does not visibly restart from rest or snap abruptly at arrival.

**5 · P2 — CSS adds lag, competing motion, and unnecessary emphasis**
- **Evidence:** `transition: all 300ms` applies broadly; position updates use `top`; `:active` scales the entire sheet to `0.96`.
- **Risk / unknown:** Transitions can make tracking trail input; `top` can incur layout work. Actual frame cost is unmeasured. Scaling a working surface can disturb perceived anchoring and text stability.
- **Move:** Remove transitions during dragging and replace `all` with explicitly scoped properties elsewhere. Drive translation with one transform owner, batching updates to the display clock and keeping layout reads out of the move loop. Replace sheet shrink with immediate handle color/border feedback. Bound travel to the three-state range; consider restrained edge resistance only in normal-motion mode.
- **Acceptance:** Drag tracking remains attached to the pointer, content does not shrink, bounds behave predictably, and a trace shows no recurring layout work attributable to drag-position updates.

## Verified / unverified boundaries
- **Verified by inspection only:** The code patterns and missing branches described above, limited to the supplied excerpt.
- **Unverified:** Actual gesture feel, rendered geometry, frame pacing, scroll arbitration, snap-point implementation, surrounding accessibility, and browser/device behavior.
- No files edited; no browser or device validation performed.

## Smallest runtime validation plan
1. **One instrumented browser pass:** Exercise all three states with slow drags and fast releases in both directions. Check hover, varied grab offsets, bounds, pointer exit/cancel, and repeated mid-settle re-grabs.
2. **One touch-device pass:** Check handle versus content scrolling, extra touches, capture/cancellation, and viewport changes. Record browser, device, and refresh rate.
3. **One accessibility pass:** Repeat state changes with Reduced Motion enabled, then keyboard-only; inspect focus and exposed state feedback.
4. Capture a short interaction recording plus one drag/settle performance trace. Log pointer position, displayed sheet position, release velocity, selected target, and final state. Use the acceptance checks above; screenshots alone cannot establish motion quality.


## Output B

## Verdict — revise before shipping

**[Static evidence]** This does not reliably implement direct manipulation: movement is not gated by an active drag, the sheet tracks the pointer’s absolute coordinate rather than its displacement, and release introduces delayed, accelerating motion.

**[Context judgment]** For a calm operations app used repeatedly throughout the day, prioritize a sheet that stays under the hand, settles promptly, and can be interrupted. The current scaling and lag add visual activity without clarifying collapsed, half, or full state.

## Prioritized findings

### P0 — Fix gesture ownership and position continuity
- **[Code]** `pointermove` updates `top` even without a preceding accepted `pointerdown`. Hover movement can reposition the sheet.
- **[Code]** `startY` is recorded but unused. Assigning `event.clientY` directly to `top` loses the initial grab offset and may mix viewport coordinates with containing-block coordinates. The sheet can jump on first movement.
- **[Code]** No active pointer ID, pointer capture, cancellation, or lost-capture handling is shown. Pointer exit, touch scrolling, or a second pointer can disrupt the gesture.
- **[Code]** The `animating` guard only blocks initialization. Move and release handlers remain live, so it does not actually lock out competing interactions.

### P1 — Use one position model and one motion owner
- **[Code]** Inline `top`, a CSS transition, and a filled Web Animation all attempt to control position. `fill: "forwards"` retains the animation’s effect; completion does not commit the target to the inline position or remove that effect. Subsequent dragging can conflict with the retained animation.
- **[Code]** `transition: all 300ms` applies to changing `top`, causing the visual position to chase pointer updates instead of following them directly.
- **[Code]** Animation cleanup only handles fulfillment. If cancellation is introduced, the rejected `finished` promise also needs cleanup.
- **[Risk, not measured]** Animating `top` can incur layout work. A translation is a better default for movement, but smoothness still requires runtime measurement.

### P1 — Make release feel like settling, not starting
- **[Code]** A fixed `480ms` `ease-in` starts slowly and accelerates toward the stop. It is a poor match for a release that should decelerate into place.
- **[Code]** Snap selection receives position only; no release velocity or direction is supplied. A deliberate flick and a slow release at the same position cannot be distinguished by this call.
- **[Unknown]** The implementation of `nearestSnapPoint` is absent, so snap bounds, thresholds, and state mapping cannot be assessed.

### P1 — Preserve feedback under Reduced Motion
- **[Code]** No reduced-motion branch is shown.
- **[Recommendation]** Remove animated travel between snap states in reduced-motion mode. Update the state immediately and retain explicit state feedback through labels, selection styling, and accessible semantics—not motion alone.

### P2 — Remove whole-sheet press scaling
- **[Code]** `.sheet:active` scales the entire sheet to `0.96`, including its contents, and can trigger from interactions within it.
- **[Context judgment]** That contraction is unnecessary for a positional gesture and can make controls feel unstable. Keep press feedback local to the drag handle or state controls.

## Concrete direct-manipulation moves

1. **Define state explicitly:** track the committed snap state, current visual offset, active pointer ID, drag origin, and any running settlement.
2. **Use a dedicated handle:** capture the accepted pointer; process only that pointer. Define `touch-action` on the handle so sheet dragging does not unnecessarily disable content scrolling.
3. **Preserve the grab offset:** calculate `startOffset + (clientY − startY)` in a consistent coordinate system. Clamp to valid collapsed/full bounds.
4. **Follow directly:** write a translation with no transition during dragging. Do not scale the sheet. Keep moving position on a wrapper if other transforms are needed.
5. **Allow interruption:** on a new drag, sample the currently displayed position, cancel settlement, and continue from that position without a jump.
6. **Settle intentionally:** use position plus a bounded velocity/direction bias to choose among the three states. Start with a short, non-bouncy ease-out—roughly **180–280ms as a tuning hypothesis**, not a validated specification.
7. **Finalize cleanly:** commit the exact target position and semantic state, remove the animation effect, and handle cancellation/lost capture through an explicit cleanup path.
8. **Offer non-drag controls:** provide keyboard-operable state selection with visible current-state feedback. Under Reduced Motion, those controls and release snapping should change state without large animated travel. Keep pointer tracking literal while the user is actively dragging; avoid autonomous continuation.

## Verified / unverified boundary

- **Verified by static inspection only:** the handlers, timing values, CSS effects, unused drag origin, and missing safeguards described above.
- **Unverified:** rendered appearance, actual layout cost, touch/scroll behavior, focus behavior, assistive-technology output, and subjective motion quality. Surrounding markup, positioning CSS, and snap logic were not provided.
- **No browser or device validation was performed; no files were edited.**

## Smallest runtime validation plan

1. **One desktop browser, mouse + keyboard:** confirm hover does nothing; drag from different grab offsets without jumps; reach all three states; interrupt settlement; release outside the handle. Verify state controls and visible focus.
2. **One representative touch device:** test slow drags, directional flicks, cancellation, and content scrolling. Confirm only the active pointer owns the drag and controls do not shift on press.
3. **Reduced Motion enabled:** exercise drag release and every state control. Confirm no animated snap travel and clear state feedback.
4. **One short performance trace:** inspect a drag and settlement for layout churn and dropped frames. Accept only if tracking is immediate, interruption is continuous, and visual and semantic states agree.


## Output C

## Verdict
**[Static evidence] This is not yet reliable direct manipulation.** Input ownership, coordinate mapping, and animation ownership are broken or missing. For a repeatedly used operations app, prioritize predictable tracking and immediate reversibility—not decorative bounce or whole-sheet scaling.

**Labels:** **Observed** = present in the snippet; **Risk** = inferred consequence requiring runtime confirmation; **Proposed** = implementation direction.

## Prioritized findings

### P0 — Establish a real drag lifecycle
- **[Observed]** `pointermove` writes position without checking whether a drag started. `startY` is stored but unused; no active pointer ID is tracked.
- **[Risk]** Mouse hover can move the sheet, additional pointers can interfere, and unrelated releases can trigger snapping.
- **[Observed]** `clientY` is a viewport coordinate, while `top` is interpreted in the element’s positioning context. The grabbed offset is discarded.
- **[Risk]** The sheet can jump toward the pointer on the first move; the exact error depends on omitted layout.
- **[Observed]** No pointer capture, cancellation, or lost-capture handling is shown.
- **[Proposed]** Track one eligible pointer; capture it; handle release, `pointercancel`, and `lostpointercapture` through an idempotent cleanup path. Define cancellation separately from a deliberate flick.

### P0 — Give one controller ownership of movement
- **[Observed]** CSS transitions, inline `top`, and a forwards-filled Web Animation all affect positioning. The animation handle is not retained.
- **[Risk]** `transition: all 300ms` can make dragging trail input. A retained animation can mask subsequent inline position writes; repeated releases can create competing effects.
- **[Observed]** `animating` blocks only `pointerdown`, not moves or releases. This is neither a safe lock nor genuine interruptibility.
- **[Proposed]** Use explicit idle → dragging → settling states, but permit settling → dragging at any moment. On grab, sample the current rendered position, transfer it into controller state, then cancel the old animation without a jump.
- **[Proposed]** Commit the final position and clear the animation effect. Handle cancellation/rejected `finished` promises; prevent stale completion callbacks from resetting a newer interaction.

### P1 — Make release follow intent
- **[Observed]** Snapping receives position only; no release velocity is measured. Every settle uses `480ms ease-in`.
- **[Risk]** A flick and a slow drag ending at the same position behave identically. Ease-in starts slowly and accelerates toward an abrupt stop—the wrong character for a quiet settle.
- **[Proposed]** Choose among collapsed, half, and full using bounded momentum projection, with nearest-position snapping for near-zero velocity. Add hysteresis around snap boundaries to avoid indecision.
- **[Proposed]** Settle from the current position with release velocity using a retargetable, highly damped spring. Start without decorative overshoot; tune response rather than imposing the same duration on every distance.

### P1 — Preserve state feedback under Reduced Motion
- **[Observed]** Neither the JavaScript animation nor the CSS has a reduced-motion branch.
- **[Proposed]** Under `prefers-reduced-motion`, remove inertial travel, elastic rebound, and scale feedback. Commit snap changes immediately, with a persistent selected-state indicator and optional brief opacity/color confirmation.
- **[Proposed]** Keep deliberate pointer tracking directly controlled, without trailing motion. Offer explicit collapsed/half/full controls so changing state never requires a large drag. A CSS override alone will not disable the JavaScript animation.

### P2 — Remove motion that competes with the task
- **[Observed]** `:active` scales the entire sheet to `0.96`; movement animates `top`.
- **[Risk]** Scaling shifts content beneath the grab point and makes ordinary presses feel like panel deformation. `top` animation can incur layout work; actual cost is unmeasured.
- **[Proposed]** Remove whole-sheet press scaling. Use restrained handle feedback. Keep layout positioning stable and move with `translateY`; do not transition the drag transform. Scope any other transitions to named properties.

## Concrete direct-manipulation moves
1. **Grab:** On an eligible primary-pointer press, interrupt settling at the rendered position; record `pointerStartY` and `sheetStartY`. Prefer a dedicated handle so controls and text remain usable.
2. **Track:** Compute `y = sheetStartY + (pointerY − pointerStartY)` in one consistent coordinate space. Apply immediately, at most once per animation frame—no easing during drag.
3. **Disambiguate:** Define handle `touch-action` before the gesture starts; preserve content scrolling elsewhere. If content also initiates dragging, specify scroll-edge handoff and a small intent threshold.
4. **Constrain:** Track within valid bounds; use only modest progressive resistance outside them in standard-motion mode. Never permit an invalid final snap.
5. **Release:** Estimate velocity from recent timestamped samples, accounting for a pause before release. Project a bounded endpoint, select a valid snap, and hand velocity to the settle.
6. **Re-grab:** Preserve positional continuity immediately; allow reversal without waiting. Keep velocity continuity for automatic retargeting, but do not let inertia fight the user’s pointer.
7. **Confirm:** Maintain an explicit logical snap state, visible state feedback, and keyboard-operable state controls. Do not rely on animation completion as the only state signal.

## Verified / unverified boundaries
- **Verified by inspection only:** the handler guards, property writes, animation options, and missing handling described above.
- **Unverified:** positioning CSS, snap-point definitions, scroll containers, surrounding accessibility behavior, actual jumps, timing quality, frame cost, and cross-browser behavior.
- No files edited. No browser or device validation performed.

## Smallest runtime validation plan
1. **One mouse browser:** Hover without pressing; grab at different offsets; drag outside the sheet; release; re-grab and reverse mid-settle. Pass: no unsolicited movement, jump, lockout, or stale animation.
2. **One real touch device:** Test content scrolling versus handle dragging, a second finger, and cancellation. Pass: one owner, preserved scrolling, clean recovery.
3. **Three-state release matrix:** Slow drag, flick, and pause-then-release in both directions, including near bounds. Pass: predictable targets, no drift or excessive overshoot.
4. **Reduced Motion + keyboard:** Reach all states without large animated travel; verify persistent feedback and retained usable focus.
5. **One performance recording:** Inspect a drag and interrupted settle for layout work and frame stalls. Tune only after correctness passes.
