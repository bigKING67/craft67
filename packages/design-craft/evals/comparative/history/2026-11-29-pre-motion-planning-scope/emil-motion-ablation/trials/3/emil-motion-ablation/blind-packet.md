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

**[Static evidence]** This is not yet a reliable direct-manipulation sheet: movement is not owned by an active drag, settling cannot be properly interrupted, and no Reduced Motion path is shown.  
**[Design judgment]** For a calm, frequently used operations app, prioritize immediate tracking, restrained settling, and explicit state feedback—not whole-sheet shrink effects.

### Prioritized findings and concrete moves

**1 · P1 — Drag ownership and coordinates are incomplete**
- **Evidence:** `pointermove` writes on every event, including mouse hover; `startY` is unused. `clientY` is viewport-relative, while `top` depends on positioning context. No pointer ID, capture, cancellation, or bounds are shown.
- **Risk / unverified:** Initial jumps, unintended movement, lost releases outside the sheet, and conflicts with content scrolling.
- **Move:** Track one primary pointer and an explicit idle/dragging/settling state. Preserve the grab offset with `y = initialSheetY + (clientY - initialPointerY)` in a consistent coordinate space. Capture the pointer; handle `pointercancel` and lost capture. Prefer a dedicated handle with deliberate `touch-action`, preserving content scrolling. Start with an approximately 8–12 CSS-pixel intent threshold; apply restrained resistance beyond full/collapsed bounds.
- **Acceptance:** Hover does nothing; dragging from different grab positions preserves the offset; leaving bounds, cancellation, and a second finger never strand the sheet.

**2 · P1 — Animation ownership and interruption are unsafe**
- **Evidence:** `animating` blocks only `pointerdown`; move/up handlers still run. No animation handle is retained. `fill: "forwards"` retains an animated value without committing it to the underlying style; completion only clears a boolean.
- **Risk / unverified:** Competing animations, stale completion callbacks, masked drag writes, and discontinuities when re-grabbing.
- **Move:** Give position one owner. On re-grab, sample current displayed position and velocity, cancel the settle, and begin tracking there—not at the previous target. On completion, commit the final position and semantic state, then remove the animation effect. Handle cancellation and ignore stale completion callbacks.
- **Acceptance:** Grab, reverse, and release repeatedly during settling with no position jump, input lock, or stale state update.

**3 · P1 — Reduced Motion and non-drag state access are missing from the excerpt**
- **Evidence:** Neither the JS animation nor CSS includes a preference branch; no alternative controls or state semantics are shown.
- **Risk / unverified:** Large automatic travel remains enabled; keyboard access and state comprehension cannot be established.
- **Move:** Check `prefers-reduced-motion` in both motion paths, including preference changes. Under reduction, commit snap changes without interpolated travel, bounce, or shrink; retain a brief color/opacity cue and explicit collapsed/half/full feedback. Keep any pointer-following movement directly user-controlled, without inertial continuation. Provide labeled keyboard-operable state controls and preserve appropriate focus and hidden-content behavior.
- **Acceptance:** All three states remain reachable and understandable without dragging; Reduced Motion introduces no large animated settle or programmatic travel.

**4 · P2 — Release motion discards gesture velocity**
- **Evidence:** Every release uses a fixed `480ms` `ease-in` animation. No velocity samples are collected; selection uses nearest current position.
- **Risk / unverified:** Slow initial response and abrupt stopping are plausible; actual feel is untested. Nearest-position targeting itself is not necessarily wrong.
- **Move:** Measure recent movement using monotonic timestamps, in **CSS px/s**. Feed bounded release velocity into an interruptible, critically damped settle; approximately **0.25–0.3s response** is a tuning starting point, not a guaranteed duration. Preserve nearest-position targeting unless momentum targeting is approved.
- **Optional experiment:** Compute `projectedY = clamp(y + velocity * 0.15, fullY, collapsedY)`—a bounded **150ms projection**—then choose the nearest valid snap only if that behavior is intended. Projection selects a target; velocity handoff separately governs the settle.
- **Acceptance:** Compare slow releases and fast flicks in both directions; confirm predictable snap selection, restrained stopping, and no accidental state skipping.

**5 · P2 — Layout motion and decorative scaling undermine directness**
- **Evidence:** Both drag and settle write `top`; CSS applies `transition: all 300ms` and scales the entire active sheet to `0.96`.
- **Risk / unverified:** Layout work and transition-retargeting lag are plausible. Whole-sheet scaling can shift the visual grab point and shrink operational content; neither performance nor appearance is measured.
- **Move:** Use a dedicated translation layer with `translateY`, updated at most once per animation frame. Disable transitions during tracking; remove `transition: all`. Replace whole-sheet scaling with immediate handle color/border feedback. If any local scale remains, isolate it from translation ownership.
- **Acceptance:** The sheet tracks 1:1 after intent recognition, text does not shrink on press, and a performance trace shows no repeated sheet-position layout work.

### Verified / unverified boundaries

- **Verified by inspection only:** The handler structure, property choices, configured durations/easing, and missing safeguards in the supplied excerpt.
- **Not established:** Surrounding positioning CSS, `nearestSnapPoint` behavior, full accessibility implementation, touch scrolling, actual smoothness, frame cost, or visual feel.
- No files were edited. No browser or device validation was performed.

### Smallest runtime validation plan

1. **Desktop browser:** Exercise all three states; hover, offset grabs, outside releases, cancellation, rapid reversal, and mid-settle re-grab. Record a short video plus pointer/position/state samples for findings 1–2.
2. **Representative touch device:** Repeat slow drags and flicks; test handle-versus-content scrolling, boundaries, and a second touch for findings 1 and 4.
3. **Keyboard + Reduced Motion:** Reach every state without dragging, check focus and state feedback, and toggle the preference during settling for finding 3.
4. **One performance recording under representative app load:** Inspect tracking and settling for finding 5. Record refresh rate; use its frame interval as a provisional budget—16.7ms at 60Hz or 8.3ms at 120Hz—and investigate missed frames rather than inferring smoothness from transform use alone.


## Output B

## Verdict

**[Static evidence] Not yet a dependable gesture sheet.** The main problems are gesture ownership, coordinate handling, and competing animation mechanisms—not merely the easing.  
**[Expected effect, untested]** Jumping, trailing the pointer, and unreliable re-grabs would undermine a calm app used repeatedly.

### Prioritized findings

| Priority | Evidence in the snippet | Consequence |
|---|---|---|
| **P0 — Gesture ownership** | `pointermove` writes unconditionally; no active pointer ID or dragging flag. `startY` is stored but unused. | Hover movement can reposition the sheet; unrelated pointers can interfere. |
| **P0 — Position continuity** | `clientY` becomes `top` directly. | The grab offset is lost. Viewport coordinates may also differ from the positioned element’s coordinate system. |
| **P0 — Broken interruption** | `animating` blocks only `pointerdown`, not moves or releases. The animation handle is discarded. | This neither safely locks interaction nor supports interruption; repeated releases can launch overlapping animations. |
| **P0 — Reduced Motion** | No preference handling is shown; release always animates position for 480ms. | The supplied implementation does not meet the reduced-travel requirement. |
| **P1 — Competing motion owners** | CSS transitions `all`; drag writes `top`; WAAPI also animates `top` with forward fill. | CSS can make tracking lag, while retained animation effects can mask subsequent inline updates. There is no explicit settled-position handoff. |
| **P1 — Incomplete lifecycle** | No capture, `pointercancel`, or lost-capture handling. Only successful animation completion clears the flag. | Leaving the sheet can lose release tracking; cancellation and cleanup have no defined path. |
| **P1 — Release ignores intent** | Nearest snap uses position only; fixed `ease-in` ignores release velocity. | Slow placement and deliberate flicks receive the same treatment. Ease-in accelerates toward arrival rather than settling gently. |
| **P2 — Unnecessary motion / rendering risk** | Whole-sheet `scale(0.96)` on press; position animated through `top`. | Scaling changes the apparent grab geometry and shrinks content on every press. `top` can incur layout work; actual frame cost is unmeasured. |

## Concrete direct-manipulation moves

1. **Give the gesture one owner.** Use explicit `idle → dragging → settling` states and one active pointer ID. Accept the primary button/pointer only; ignore unrelated moves and releases. Prefer a dedicated handle so content controls and scrolling remain usable.

2. **Preserve the grab point.** On press, record the current displayed sheet position and pointer Y. During dragging:
   ```js
   y = startSheetY + (event.clientY - startPointerY);
   ```
   Keep positions in one coordinate system. Capture the accepted pointer; define cleanup for release, cancellation, and lost capture.

3. **Track directly, without easing.** Use one translation value rendered through `transform`, with no positional CSS transition during dragging. Remove `transition: all` and the whole-sheet active scale. Give the handle immediate, restrained color or border feedback instead.

4. **Make settling interruptible.** Retain the animation/controller. On re-grab, sample its current displayed position **before** cancelling, persist that position, then establish a fresh pointer baseline. No jump to the previous target and no waiting period. Guard completion callbacks so an old animation cannot finalize a newer gesture.

5. **Respect momentum without making the sheet playful.** Estimate velocity from recent timestamped samples, discounting stale movement after a pause. Select among collapsed, half, and full using a bounded projected endpoint, such as `y + velocity * projectionTime`; tune projection and state-skipping rules explicitly. Settle with a strongly damped, velocity-aware spring. Start with no decorative bounce; preserve velocity through retargeting.

6. **Define boundaries and scroll arbitration.** Keep ordinary tracking 1:1; use modest resistance only beyond full/collapsed limits. Choose `touch-action` before the gesture—for example, `none` on a dedicated drag handle, not indiscriminately across scrollable content. A cancelled gesture should settle predictably, not count as a flick.

7. **Make state durable and accessible.** Store the named snap state, commit the final position, and retire animation effects. Offer keyboard-operable state controls with visible selected-state feedback. Keep focus stable and recompute snap geometry when the viewport changes.

### Reduced Motion

**[Proposed behavior]** Do not merely shorten the 480ms slide.

- Keep explicit state controls available; change layout immediately to the chosen state.
- Preserve feedback with a selected-state label, handle styling, and optionally a brief local opacity change.
- Remove automatic travel, bounce, and press scaling.
- To meet the strict “without large spatial travel” requirement during gestures too, let dragging preview the destination through a stationary indicator, then apply the chosen layout on release. Make that alternative behavior clear rather than silently making the sheet feel stuck.
- Handle preference changes in JavaScript as well as CSS; CSS alone does not disable this WAAPI animation.

## Evidence boundary

**Verified by inspection:** the handlers and declarations above, their missing guards, and the absence of reduced-motion handling in the supplied code.  
**Unverified:** surrounding layout, snap-point logic, other application-level accessibility handling, actual visual artifacts, frame performance, and device behavior. No files were edited; no browser or device validation was performed.

## Smallest runtime validation plan

1. **Ownership and tracking:** hover without pressing; grab at different offsets; drag outside bounds; release; introduce a second pointer and cancellation. Pass: no unsolicited movement, jump, or stuck gesture.
2. **Continuity and intent:** slow-drag and flick between all three states; pause before release; re-grab and reverse mid-settle. Pass: predictable targets, no discontinuity, no stale completion.
3. **Input and accessibility:** test one desktop browser and one touch device, including content scrolling, keyboard state controls, and Reduced Motion. Pass: preserved scrolling/focus and clear state feedback without large animated travel.
4. **One short performance recording:** capture drag → release → re-grab with representative content. Inspect frame timing and layout work before claiming smoothness.


## Output C

## Verdict — revise before shipping

**[Static evidence]** The sheet does not reliably implement direct manipulation: it follows any pointer movement, can jump on contact, and settles through competing animation mechanisms.

**[Context judgment]** For a calm operations app used repeatedly, prioritize predictable tracking, interruptible settling, and clear snap-state feedback—not a slow accelerating arrival or whole-sheet press shrink.

## Prioritized findings

### P0 — Gesture ownership and position are incorrect
- **[Code]** `pointermove` runs without an active drag, including pointer hover where supported. The `animating` guard only blocks `pointerdown`; moves and releases still run.
- **[Code]** `startY` is recorded but unused. Assigning `clientY` directly to `top` loses the grab offset and mixes viewport coordinates with a potentially different positioning coordinate system.
- **[Code]** There is no active-pointer ID, pointer capture, `pointercancel`, or lost-capture cleanup. Leaving the sheet or introducing another pointer can disrupt the interaction.

**Move:** On an eligible press, record the active pointer, pointer Y, and current rendered sheet position. Track `originY + (pointerY - startY)`, constrained to the supported range. Capture that pointer and ignore all others. Define cancellation behavior explicitly.

### P0 — Settling has no coherent state or interruption model
- **[Code]** Each `pointerup` can create another animation—even without a valid drag. Its handle is not retained.
- **[Code]** `fill: "forwards"` retains a visual effect rather than committing the final inline position. Subsequent `offsetTop` reads can reflect animated presentation; they are not a dependable source of canonical snap state.
- **[Code]** Completion only clears a Boolean. The snippet does not establish collapsed, half, or full as committed state, nor handle canceled animation promises.

**Move:** Keep one motion owner, one active animation, and explicit `idle / dragging / settling` states. A new drag should sample the displayed position, cancel settling, and continue from that position without a jump. On completion, commit the target position and named state, then remove the animation effect. Guard stale completions and handle cancellation.

### P1 — Motion choices undermine tracking and arrival
- **[CSS]** `transition: all 300ms` can make repeated drag-position changes lag behind the pointer and animate unrelated changes.
- **[Code]** The fixed `480ms ease-in` settle accelerates toward its endpoint instead of slowing into rest. It treats a tiny correction like a full-height move.
- **[CSS]** `:active { transform: scale(0.96) }` shrinks the entire sheet during press, changing its geometry and weakening the sense that it is attached to the pointer.

**Move:** Disable transitions while dragging; use a single pixel-based `translateY` motion channel instead of repeatedly animating layout-dependent `top`. Remove whole-sheet scaling. Start with a short, distance-aware, decelerating settle or a well-damped spring with little or no overshoot. Tune timing at runtime rather than declaring one duration correct.

### P1 — Snap intent and Reduced Motion are incomplete
- **[Code]** The release path supplies only position to `nearestSnapPoint`. No velocity-aware intent is visible; the helper’s implementation is unknown.
- **[Code/CSS]** No Reduced Motion branch is shown. Removing only the CSS transition would leave the JavaScript animation intact.

**Move:** For slow releases, choose the nearest snap; use a bounded recent velocity estimate to let deliberate flicks reach an adjacent state without accidental multi-state jumps. Under Reduced Motion, retain immediate user-controlled tracking but commit release/programmatic state changes without a large animated traverse. Preserve feedback through a visible state label, updated controls, and optionally a brief non-spatial emphasis.

## Concrete interaction contract

1. **Begin:** Accept only an eligible primary-pointer drag, preferably from a dedicated handle. Preserve content scrolling and interactive controls.
2. **Track:** Capture the pointer, preserve grab offset, and update only the translation—no easing or duration between pointer and sheet. Avoid per-move layout reads.
3. **Release:** Resolve one of the three states using position plus restrained velocity intent; settle once and commit it.
4. **Interrupt/cancel:** Re-grab from the visible position. On cancellation or capture loss, clear drag ownership and resolve to a defined valid state.
5. **Provide alternatives:** Offer keyboard-accessible expand/collapse controls with appropriate state semantics. Choose handle-specific `touch-action` rules so browser scrolling does not unexpectedly steal the gesture or become unnecessarily blocked.

## Verified / unverified boundaries

- **[Verified by snippet inspection only]** Missing drag gating, unused `startY`, direct `clientY → top`, broad transition, press scaling, fixed accelerating settle, and absence of visible cancellation or Reduced Motion handling.
- **[Unverified]** Actual positioning context, snap values/helper behavior, surrounding accessibility support, browser gesture arbitration, rendering performance, and perceived motion quality.
- No files were edited. No browser or device validation was performed.

## Smallest runtime validation plan

On one desktop browser with mouse/keyboard and one touch device:

1. **Ownership:** Hover without pressing; drag from different grab offsets; leave the sheet bounds; cancel or add a second touch. Expect no unintended movement, jumps, or stuck drag state.
2. **State/interruption:** Exercise all three snaps with slow releases and flicks; re-grab mid-settle repeatedly. Expect one final state, continuity on re-grab, and no stale animation effects or rejected-promise errors.
3. **Scroll/accessibility:** Scroll sheet content and operate its controls by pointer and keyboard. Expect no accidental drags and understandable state feedback.
4. **Reduced Motion:** Enable the preference and repeat drag releases plus control-driven changes. Expect correct final states and explicit feedback without large automatic travel.
5. **Tracking:** Record one drag-and-settle performance trace. Check pointer tracking and layout work; confirm perceived smoothness separately on the touch device.
