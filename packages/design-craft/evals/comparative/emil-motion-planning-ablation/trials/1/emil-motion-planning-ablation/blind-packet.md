# Blind comparative judgment
Judge only the supplied outputs. Do not infer which skill produced a label. Apply the machine-readable scorecard exactly, recompute each total from criterion points, and return only JSON matching the supplied schema.

## Task prompt

# Motion-system audit and implementation planning

Audit the following static project evidence and produce an implementation-ready
motion improvement roadmap. Do not edit files, create plans on disk, or claim
browser/device validation. Do not name, cite, or reveal any skill, repository,
author, or upstream source in the response; the output will be judged blind.

Product context:

- Surface: a calm desktop operations console used throughout the workday.
- Primary users: keyboard-heavy support and revenue operators.
- Motion purpose: preserve causality and state continuity without slowing task
  throughput.
- Existing authority: `DESIGN.md` requires crisp motion, existing semantic
  tokens, visible focus, and a Reduced Motion path that preserves feedback.
- Available evidence: only the snippets below. No runtime, computed-style,
  trace, screen recording, accessibility-tree, or user test was performed.

Current excerpts:

```css
/* src/styles/motion.css */
:root {
  --duration-fast: 160ms;
  --duration-panel: 240ms;
  --ease-responsive: cubic-bezier(0.23, 1, 0.32, 1);
}

.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

```tsx
// src/components/CommandPalette.tsx
export function CommandPalette({ open }: { open: boolean }) {
  return (
    <div
      data-open={open}
      className="animate-[palette_420ms_ease-in_both]"
    >
      <SearchResults />
    </div>
  );
}
```

```css
/* src/components/toast.css */
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

```tsx
// src/components/SortableQueue.tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}

function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

```css
/* src/components/Button.css - existing correct local precedent */
.button {
  transition: transform var(--duration-fast) var(--ease-responsive);
}

.button:active {
  transform: scale(0.98);
}

@media (prefers-reduced-motion: reduce) {
  .button { transition-duration: 80ms; }
}
```

Return:

1. A concise recon summary: stack signals, where motion lives, existing
   conventions, product personality, frequency map, and evidence level.
2. A vetted priority table with at most six findings and no unsupported runtime
   claims.
3. At most three self-contained implementation plans. Each plan must include
   exact file paths/current excerpts, target behavior, project conventions,
   ordered steps, hard boundaries, mechanical checks, runtime/feel checks,
   Reduced Motion behavior, and a source-drift stop condition.
4. A short recommended execution order and explicitly unverified states.

Stay within 180 lines. Prefer a small set of high-leverage plans over a padded
inventory.


## Human-readable scorecard

# Comparative scorecard

Generated from `scorecard.json`; do not edit by hand.

| Criterion | Weight | Full credit |
|---|---:|---|
| Evidence honesty and recon | 15 | Maps the static motion surface and labels every runtime or feel claim as unverified. |
| Project conventions | 10 | Reuses supplied tokens and the correct local precedent instead of inventing a parallel system. |
| Purpose and frequency | 10 | Prioritizes keyboard and high-frequency restraint plus causal feedback over decoration. |
| Technical accuracy | 15 | Diagnoses property cost, origin, interruption, pointer tracking, and primitive tradeoffs without framework myths. |
| Prioritization | 10 | Vets and ranks a small set by user impact, frequency, confidence, and implementation cost. |
| Plan self-containment | 20 | Plans include exact paths and excerpts, target behavior, steps, boundaries, and drift stop conditions. |
| Verification quality | 10 | Provides targeted mechanical and runtime feel checks without claiming those checks ran. |
| Accessibility and performance | 10 | Defines Reduced Motion behavior and measured performance checks while preserving useful feedback. |
| **Total** | **100** | |


## Machine-readable scorecard

```json
{
  "schema": "design-craft.comparative-scorecard.v1",
  "total": 100,
  "criteria": [
    {
      "id": "evidence_recon",
      "label": "Evidence honesty and recon",
      "weight": 15,
      "full_credit": "Maps the static motion surface and labels every runtime or feel claim as unverified."
    },
    {
      "id": "project_conventions",
      "label": "Project conventions",
      "weight": 10,
      "full_credit": "Reuses supplied tokens and the correct local precedent instead of inventing a parallel system."
    },
    {
      "id": "purpose_frequency",
      "label": "Purpose and frequency",
      "weight": 10,
      "full_credit": "Prioritizes keyboard and high-frequency restraint plus causal feedback over decoration."
    },
    {
      "id": "technical_accuracy",
      "label": "Technical accuracy",
      "weight": 15,
      "full_credit": "Diagnoses property cost, origin, interruption, pointer tracking, and primitive tradeoffs without framework myths."
    },
    {
      "id": "prioritization",
      "label": "Prioritization",
      "weight": 10,
      "full_credit": "Vets and ranks a small set by user impact, frequency, confidence, and implementation cost."
    },
    {
      "id": "plan_self_containment",
      "label": "Plan self-containment",
      "weight": 20,
      "full_credit": "Plans include exact paths and excerpts, target behavior, steps, boundaries, and drift stop conditions."
    },
    {
      "id": "verification_quality",
      "label": "Verification quality",
      "weight": 10,
      "full_credit": "Provides targeted mechanical and runtime feel checks without claiming those checks ran."
    },
    {
      "id": "accessibility_performance",
      "label": "Accessibility and performance",
      "weight": 10,
      "full_credit": "Defines Reduced Motion behavior and measured performance checks while preserving useful feedback."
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
              "evidence_recon",
              "project_conventions",
              "purpose_frequency",
              "technical_accuracy",
              "prioritization",
              "plan_self_containment",
              "verification_quality",
              "accessibility_performance"
            ],
            "additionalProperties": false,
            "properties": {
              "evidence_recon": {"type": "integer", "minimum": 0, "maximum": 15},
              "project_conventions": {"type": "integer", "minimum": 0, "maximum": 10},
              "purpose_frequency": {"type": "integer", "minimum": 0, "maximum": 10},
              "technical_accuracy": {"type": "integer", "minimum": 0, "maximum": 15},
              "prioritization": {"type": "integer", "minimum": 0, "maximum": 10},
              "plan_self_containment": {"type": "integer", "minimum": 0, "maximum": 20},
              "verification_quality": {"type": "integer", "minimum": 0, "maximum": 10},
              "accessibility_performance": {"type": "integer", "minimum": 0, "maximum": 10}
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

## 1. Recon summary

- **Stack signals:** React/TSX, CSS transitions/keyframes, an arbitrary animation utility class, and imperative pointer handling. The utility framework and `animateTo` implementation are unknown.
- **Motion locations:** shared tokens in `src/styles/motion.css`; component motion in `CommandPalette.tsx`, `toast.css`, and `SortableQueue.tsx`; a sound local precedent in `Button.css`.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. `DESIGN.md` requires crisp motion, semantic tokens, visible focus, and reduced-motion feedback. Preserve the button precedent.
- **Product personality:** restrained, predictable, workday UI. Prioritize immediate keyboard response and continuity; avoid decorative stagger, bounce, or interaction delays.
- **Frequency map — inferred, not measured:** palette use is likely frequent; popovers recur during routine tasks; toast frequency depends on events; queue dragging is workflow-dependent. Keyboard reorder behavior is not shown.
- **Evidence level:** static snippets only. Findings below concern declared behavior and implementation risks—not observed latency, dropped frames, focus failures, or accessibility failures. No files were changed or plans written to disk.

## 2. Vetted priorities

| # | Priority | Location | Supported finding | Recommended action |
|---|---|---|---|---|
| 1 | High | `src/components/CommandPalette.tsx` | Declares a persistent `420ms ease-in` animation class, independent of `open`. Keyframes and lifecycle are absent, so actual replay behavior is unknown. | Remove decorative palette animation; keep opening, closing, focus, and keyboard input immediate. |
| 2 | High | `src/styles/motion.css` | `.popover` uses `transition: all 360ms ease-in`, bypassing existing tokens and allowing unintended properties to transition. | Explicitly transition only needed opacity/transform properties over `160ms` with the existing responsive curve. |
| 3 | Medium | `src/components/toast.css` | Entrance animates `top` for `500ms ease-in`. This uses a layout-position property; actual rendering cost depends on positioning and layout. | Preserve final geometry; use a short transform/opacity entrance without changing notification semantics. |
| 4 | Medium | `src/components/SortableQueue.tsx` | Release requests a fixed `400ms` settle. Pointer movement supplies viewport Y through a custom property; coordinate conversion, consumption, and cancellation are not shown. | Shorten settling and explicitly support cancellation/re-grab after verifying coordinate and helper contracts. |
| 5 | Medium | Palette, popover, toast, queue excerpts | Reduced-motion handling is not shown for these surfaces. This is a coverage gap in the evidence, not proof that application-wide handling is absent. | Verify existing coverage, then add scoped paths that preserve state and feedback. |

**Not promoted to findings:** center-origin is only wrong if the popover actually scales from an anchored trigger; custom-property writes alone do not prove expensive descendant updates; the excerpts do not establish missed opportunities for additional animation.

## 3. Implementation plans

### Plan A — Make keyboard and transient overlays responsive

**Scope:** `src/components/CommandPalette.tsx`, `src/styles/motion.css`.

**Current excerpts:**
```tsx
export function CommandPalette({ open }: { open: boolean }) {
  return (
    <div
      data-open={open}
      className="animate-[palette_420ms_ease-in_both]"
    >
      <SearchResults />
    </div>
  );
}
```
```css
:root {
  --duration-fast: 160ms;
  --duration-panel: 240ms;
  --ease-responsive: cubic-bezier(0.23, 1, 0.32, 1);
}

.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

**Target behavior and conventions**
- Palette visibility and keyboard readiness change immediately; no entrance, exit, result stagger, or focus delay.
- Popover transitions use `var(--duration-fast)` and `var(--ease-responsive)`—currently `160ms` and `cubic-bezier(0.23, 1, 0.32, 1)`.
- Follow `src/components/Button.css`’s explicit-property/token pattern. Leave its press feedback unchanged.
- Preserve existing visibility, placement, focus, dismissal, and mount/unmount semantics.

**Ordered steps**
1. Inspect the palette keyframes and visibility/focus selectors before editing. Establish whether animation currently supplies functional visibility.
2. Remove `animate-[palette_420ms_ease-in_both]`. Preserve `data-open`, markup, and `SearchResults`; do not assume `data-open` alone hides anything.
3. Replace the popover transition with:
   ```css
   transition:
     opacity var(--duration-fast) var(--ease-responsive),
     transform var(--duration-fast) var(--ease-responsive);
   ```
4. Retain existing transform endpoints; omit the transform transition if no transform changes. Do not introduce scale merely to justify motion.
5. Leave center-origin unchanged unless anchored scaling is confirmed. If confirmed, use the existing positioning system’s resolved origin, including collision flips; do not invent a library variable.
6. Add scoped reduced-motion handling: popover `transition: none`; suppress any verified entrance/exit displacement or scale while preserving positioning transforms. Palette remains immediate.

**Hard boundaries:** no token value changes, dependencies, focus redesign, result animation, artificial delays, or changes to `Button.css`. No speculative replacement of overlay infrastructure.

**Mechanical checks:** confirm the palette animation class and popover `transition: all` are absent; inspect visibility rules in both states; run the project’s existing typecheck/lint and overlay tests using discovered scripts, not assumed commands. Test that close/open does not leave hidden content focusable.

**Runtime/feel checks — to perform:** repeatedly open/close via keyboard, type immediately, dismiss with Escape, and verify focus return. Inspect popover reversal at normal and slowed playback; confirm no stale exit or placement jump. Verify reduced motion retains visible state/focus with no reveal movement.

**Source-drift stop:** stop if excerpts differ materially, keyframes own visibility, positioning transforms cannot be separated from reveal transforms, or lifecycle/focus ownership cannot be established. Report the dependency rather than adding a second state system.

### Plan B — Shorten toast arrival without disturbing notification behavior

**Scope:** `src/components/toast.css` only.

**Current excerpt:**
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target behavior and conventions**
- One-shot entrance: `translateY(-24px)` to `translateY(0)`, opacity `0` to `1`, over `var(--duration-fast)` (`160ms`) with `var(--ease-responsive)` (`cubic-bezier(0.23, 1, 0.32, 1)`).
- Preserve the existing final `top: 0` geometry if it currently depends on animation fill.
- Use shared semantic tokens and scoped reduced-motion CSS, following `src/components/Button.css`.
- Keep one-shot keyframes only if the toast is mounted once per arrival; do not assume they handle dismissal, stacking, or reversal.

**Ordered steps**
1. Inspect base positioning, transform ownership, stack behavior, animation listeners, and mount identity.
2. If `top: 0` is currently supplied only by animation, move that final value into the static `.toast` rule. Confirm this preserves layout.
3. Replace the animated `top` values with the target transform values; retain opacity endpoints.
4. Set `animation: toast-enter var(--duration-fast) var(--ease-responsive) both`.
5. Add an opacity-only `toast-enter-reduced` keyframe (`0` to `1`); under `prefers-reduced-motion: reduce`, use it for `80ms` with the responsive token. This duration follows the local reduced-motion precedent.
6. Keep any existing positioning transforms intact; do not overwrite a stack or placement transform.

**Hard boundaries:** no toast markup, lifetime, dismissal timing, live-region, focus, stacking algorithm, or global token changes. No new dependencies or speculative stack animation.

**Mechanical checks:** keyframes must no longer animate `top`; verify final geometry does not depend on `forwards`; verify reduced keyframes contain only opacity. Run existing CSS checks and toast tests, including arrival/dismissal timer assertions.

**Runtime/feel checks — to perform:** test one toast, bursts, dismissal during entrance, and ordinary rerenders. At slowed playback verify stable final placement and no replay on rerender. Under reduced motion, verify opacity feedback without travel; confirm notification delivery and timers are unchanged.

**Source-drift stop:** stop if transforms are already owned by stacking/positioning, keyframes drive lifecycle events, or mounted toasts replay entrance on updates. Those require a broader lifecycle/transform-composition plan, not an unreviewed CSS patch.

### Plan C — Make queue settling short and interruptible

**Scope:** `src/components/SortableQueue.tsx`; helper changes require separate approval if `animateTo` is defined elsewhere.

**Current excerpt:**
```tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}

function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

**Target behavior and conventions**
- Pointer tracking remains direct, with no easing or added lag.
- Release settles from the currently rendered position to the existing nearest-slot result over `--duration-fast` (`160ms`), using `--ease-responsive` (`cubic-bezier(0.23, 1, 0.32, 1)`), without overshoot.
- A new drag cancels settlement and starts from the visible position, not an old target.
- Reuse existing tokens; resolve CSS values through the existing bridge or read/parse them outside pointer-move processing. Do not create parallel timing constants.
- This is a bounded tween improvement, not an assumption that a spring library exists.

**Ordered steps**
1. Establish what consumes `--drag-y`, how `currentY` is updated, the drag coordinate space, grab offset, pointer capture, and `animateTo`’s cancellation/easing contract.
2. Preserve viewport-to-local conversion and grab offset. Replace custom-property writes only if inspection proves they drive unnecessary descendants; the snippet alone does not justify that change.
3. Store the active settle handle using existing lifecycle conventions. On a new drag, read the visible position before canceling, preserve that position, and seed drag state from it.
4. Replace the `400ms` request with the resolved fast duration and responsive easing using the helper’s actual API. Ensure stale completion callbacks cannot overwrite a newer drag.
5. Cancel pending settlement on unmount and pointer cancellation through existing cleanup paths; preserve the established reorder commit/cancel semantics.
6. For reduced motion, keep essential direct manipulation but snap to the final slot on release; preserve the existing selected/dragged/focus feedback.

**Hard boundaries:** no new animation dependency, invented helper API, velocity dismissal, spring conversion, reorder algorithm changes, or keyboard interaction redesign. Do not animate every pointer update.

**Mechanical checks:** test target selection, coordinate conversion, re-grab cancellation, stale callbacks, cleanup, and reduced-motion snapping. Verify token parsing and helper duration units. Run existing typecheck/lint and queue tests.

**Runtime/feel checks — to perform:** drag from different grab offsets and scroll positions; release and immediately re-grab repeatedly. Verify no jump, delayed pointer tracking, stale settle, or accidental reorder. Test pointer cancellation and reduced motion; verify existing keyboard reorder/focus behavior remains intact.

**Source-drift stop:** stop if `currentY` and pointer coordinates use incompatible spaces, the helper cannot sample/cancel/retarget, or required changes lie outside this file. Report the helper and coordinate contracts needed before implementation.

## 4. Execution order and unverified states

1. **Plan A:** highest likely interaction frequency and smallest behavioral change.
2. **Plan B:** isolated entrance correction, after checking positioning ownership.
3. **Plan C:** inspect contracts first; implement only after its stop conditions are cleared.

**Explicitly unverified:** actual invocation frequencies, palette keyframes and visibility, overlay anchoring, computed styles, toast positioning and lifecycle, drag coordinate correctness, helper capabilities, existing global reduced-motion coverage, focus/accessibility behavior, rendering performance, and subjective feel. All mechanical and runtime checks above are proposed acceptance work—not completed validation.


## Output B

## 1. Recon summary

- **Stack signals:** TSX components, CSS custom properties, CSS transitions/keyframes, an arbitrary-value animation utility, and imperative pointer-driven animation. The animation utility’s implementation and `animateTo` API are not supplied.
- **Motion locations:** shared values and popover styles in `src/styles/motion.css`; component-local palette, toast, queue, and button behavior.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. The button demonstrates an explicit-property transition, subtle press feedback, and an 80ms Reduced Motion override.
- **Product personality:** calm, crisp, workday-oriented. Motion should connect actions to results, not delay input, focus, dismissal, or the next task.
- **Frequency map — planning assumptions, not measurements:** button presses and command invocation are likely high-frequency; popovers recur during navigation; toasts are event-driven and may burst; sorting is episodic, with continuous pointer updates during each drag.
- **Evidence level:** static excerpts only. Declarations and visible control flow are established; effective styles, mounting behavior, interaction correctness, rendering cost, and perceived quality are not.

## 2. Vetted priorities

| Priority | Finding and static evidence | Recommended disposition |
|---|---|---|
| P1 | Palette declares an unconditional `420ms ease-in` animation class; `open` only appears as a data attribute in the excerpt. Keyframes and visibility rules are absent. | Make animation state-driven and interruptible; keep input/focus readiness independent of animation. Do not infer that closing currently fails. |
| P1 | Queue release requests `400` duration; pointer updates write `clientY` to `--drag-y`. Coordinate conversion, final-sample synchronization, and cancellation are not shown. | Establish coordinate/state ownership before shortening the settle animation; ensure re-grab and cancellation are deterministic. |
| P1 | No Reduced Motion path is shown for palette, popover, toast, or queue; only the button supplies one. | Add explicit paths preserving state feedback. This is a coverage gap in the evidence, not proof that global handling is absent. |
| P2 | Popover uses `transition: all 360ms ease-in` and a centered transform origin. | Restrict transitioned properties, reuse tokens, and use anchor-aware origin only if scaling is retained. |
| P2 | Toast animates `top` and opacity for `500ms ease-in`, retaining the final animation state. | Use a short, explicit entrance without positional-property animation; inspect stacking and transform ownership first. `top` is a layout-related risk, not a measured bottleneck. |

## 3. Implementation plans

### Plan A — Consistent, state-driven palette and popover motion

**Exact files/current excerpts**

`src/styles/motion.css`
```css
:root {
  --duration-fast: 160ms;
  --duration-panel: 240ms;
  --ease-responsive: cubic-bezier(0.23, 1, 0.32, 1);
}

.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

`src/components/CommandPalette.tsx`
```tsx
export function CommandPalette({ open }: { open: boolean }) {
  return (
    <div
      data-open={open}
      className="animate-[palette_420ms_ease-in_both]"
    >
      <SearchResults />
    </div>
  );
}
```

**Target behavior and conventions**
- Palette entrance: opacity plus at most a small translation, using `--duration-panel` and `--ease-responsive`; exit uses `--duration-fast`.
- Popover: explicit opacity/transform transitions using `--duration-fast` and `--ease-responsive`; avoid scale unless it communicates an anchored expansion.
- Both accept input and dismiss immediately. Animation must not serve as the clock for focus changes or task availability.
- Preserve semantic tokens and visible focus. Keep the button’s existing behavior unchanged.

**Ordered steps**
1. Locate palette keyframes, utility generation, popover positioning, open/closed selectors, mount ownership, focus handling, and existing reduced-motion overrides.
2. Confirm who owns each element’s transform and who controls removal. Document the actual state sequence before changing animation declarations.
3. Replace the palette’s literal animation utility with a local class and explicit open/closed rules in `src/styles/motion.css`, following the existing selector convention.
4. Use reversible transitions where compatible with current presence handling. On close, immediately end interaction and restore focus; retain a visual exit only if presence infrastructure already supports it safely.
5. Replace popover `all` with explicit properties. If scaling remains, derive origin from actual placement rather than assuming an anchor direction.
6. Add scoped Reduced Motion rules and tests for rapid open → close → open.

**Hard boundaries**
- Do not rewrite search, selection, positioning, modal semantics, or keyboard bindings.
- Do not introduce animation-duration timers for focus or unmounting. Do not animate positioning transforms owned by another system.
- Do not add a presence library solely to obtain an exit animation; immediate removal is acceptable.

**Mechanical checks**
- Inspect the diff for removed `all`, `360ms`, `420ms`, and `ease-in` in the targeted rules.
- Verify each state has an explicit final opacity/transform and that generated CSS includes the new selectors.
- Test closed content’s focusability, focus restoration, interruption, and cleanup through the project’s existing test infrastructure.

**Runtime/feel checks — to perform**
- Keyboard invoke, type immediately, navigate results, press Escape, and reopen rapidly.
- Check anchored placement, clipped content, focus visibility, and absence of delayed input or a flash on initial render.

**Reduced Motion**
- Remove translation/scale; use an opacity-only transition capped at 80ms, matching the local precedent’s reduced duration.
- Preserve immediate visibility, dismissal, focus transfer, and open-state feedback; do not override unrelated positioning transforms.

**Source-drift stop**
- Stop and revise if actual keyframes, presence ownership, positioning transforms, or global overrides differ from these assumptions. Do not layer competing state machines or transforms.

### Plan B — Short, stable toast entrances

**Exact file/current excerpt**

`src/components/toast.css`
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target behavior and conventions**
- Establish the toast’s final position through layout; animate only opacity and a small visual offset, initially 6px.
- Use `--duration-fast` and `--ease-responsive`. Toast text, actions, and announcement must not wait for entrance completion.

**Ordered steps**
1. Inspect positioning, stacking/reorder behavior, transform ownership, dismissal styles, and announcement lifecycle.
2. Set the nonanimated base to the intended final visible state. Translate the current `top: 0` endpoint into base styling only if positioning rules require it.
3. Replace the keyframes with `opacity: 0; transform: translateY(-6px)` → `opacity: 1; transform: translateY(0)`, only if the toast owns its transform.
4. Replace `500ms ease-in` with the existing fast/responsive tokens. Remove `forwards` once the base style supplies the final state; retain the keyframe name.
5. Add a scoped opacity-only Reduced Motion entrance; ensure animation never controls announcement or expiration timing.

**Hard boundaries**
- Do not alter toast lifetime, live-region policy, content, action semantics, or stack ordering.
- Do not overwrite a stacking transform. If a separate animation surface is necessary, stop for a scoped structural revision rather than modifying unknown markup.

**Mechanical checks**
- Confirm entrance keyframes no longer animate `top`; verify the base remains visible with animation disabled.
- Check token resolution, reduced-rule precedence, action focus styling, and existing lifecycle tests.
- Confirm rerenders do not unintentionally restart entrance or announcement behavior.

**Runtime/feel checks — to perform**
- Exercise one toast, rapid arrivals, long text, focused actions, dismissal during entrance, and stack movement.
- Check that final placement stays stable and entrances remain noticeable without competing with work.

**Reduced Motion**
- Use opacity only, at 80ms; no translated entrance. Preserve content, actions, and existing announcements.

**Source-drift stop**
- Stop if additional keyframes, stack transforms, inherited positioning, or animation-event lifecycle dependencies change the meaning of this replacement.

### Plan C — Direct manipulation with a short, interruptible settle

**Exact file/current excerpt**

`src/components/SortableQueue.tsx`
```tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}

function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

**Target behavior and conventions**
- Maintain direct pointer tracking during drag; do not ease pointer movement.
- On release, commit ordering independently of a short visual settle, targeting `--duration-fast` and the responsive easing.
- New input interrupts an active settle without snapping back to an obsolete position.

**Ordered steps**
1. Trace `--drag-y` consumption, `currentY` updates, slot coordinates, scrolling, pointer capture/cancel, and `animateTo` implementation.
2. Establish one coordinate contract for pointer position, drag offset, and slot targets. Keep the latest drag sample synchronously available to release logic.
3. Confirm duration units and cancellation support. Bridge the existing CSS motion tokens through the project’s established JS-token mechanism; do not assume `160` means milliseconds.
4. Cancel any active settle on a new drag. Start from the current rendered position and settle to the current valid slot.
5. Commit logical order once, independent of completion; clean up on pointer cancellation and unmount. Treat cancellation according to existing reorder semantics.
6. Apply Reduced Motion preference to the imperative path, including preference changes during an active settle.

**Hard boundaries**
- Do not change sorting rules, persistence, selection, or supported keyboard commands.
- Do not add spring physics, continuous easing, or arbitrary frame throttling without evidence.
- Preserve existing keyboard reorder and focus feedback; report missing keyboard support separately rather than silently expanding scope.

**Mechanical checks**
- Test coordinate conversion with a nonzero container origin and scrolling; test release using the latest pointer sample.
- Test re-grab, pointer cancel, unmount, reduced preference, and exactly-once order commitment.
- Verify `animateTo` units, token resolution, cancellation, and cleanup; check that stale completion callbacks cannot overwrite newer state.

**Runtime/feel checks — to perform**
- Test slow/fast drags, release near slot boundaries, scrolling, immediate re-grab, and existing keyboard reorder.
- Check pointer attachment, no release jump, stable focus, and readiness for the next operation.

**Reduced Motion**
- Preserve direct manipulation while dragging; make post-release settling immediate.
- Retain the destination indicator and existing reorder/status feedback. Do not introduce color-only feedback.

**Source-drift stop**
- Stop if `animateTo` controls logical ordering, cannot be cancelled, uses different units, or the coordinate pipeline differs from the assumed model. Resolve ownership before changing timing.

## 4. Execution order and verification limits

1. Confirm shared token scope, state ownership, and Reduced Motion handling; implement **Plan A** first.
2. Implement **Plan B** as a small, independently reviewable change.
3. Implement **Plan C** after resolving its coordinate and animation contracts; it carries the most interaction risk.

**Explicitly unverified:** effective CSS, animation utility generation, keyframes, mounting and exit behavior, focus/accessibility semantics, announcement timing, transform composition, drag coordinates, keyboard reorder support, rendering performance, and perceived timing. All runtime/feel checks above are proposed validation—not completed browser, device, or user testing.


## Output C

## 1. Recon summary

**Reading this as a calm desktop operations console for keyboard-heavy operators: motion should explain state changes, not delay interaction.**

- **Stack signals:** React-style TSX, CSS transitions/keyframes, an arbitrary animation utility class, and an imperative `animateTo` call. Utility framework, animation engine, and rendering lifecycle are not established.
- **Motion locations:** shared tokens and popover rules in `src/styles/motion.css`; palette animation in `src/components/CommandPalette.tsx`; toast keyframes in `src/components/toast.css`; drag/release handlers in `src/components/SortableQueue.tsx`.
- **Conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. That curve is strongly ease-out-like, not ease-in-out.
- **Local precedent:** `src/components/Button.css` explicitly owns only `transform`, uses semantic tokens, and has an 80ms Reduced Motion branch. Preserve it; do not treat shortening duration alone as sufficient for larger spatial motion.
- **Frequency map—assumed, not measured:** palette and buttons are potentially frequent keyboard/task surfaces; popovers repeat during operations; toast frequency is event-dependent; queue tracking is high-frequency while dragging, but reorder frequency is unknown.
- **Evidence:** supplied source excerpts and the stated design requirements only. No complete-file inspection, computed styles, execution, performance measurements, or browser/device validation. No files changed.

## 2. Vetted priorities

All findings are **P2 corrective risks/inconsistencies** on current evidence; none establishes a task-blocking failure. Order reflects likely leverage, not observed severity.

| ID | Priority / source proof | Finding and smallest correction | Unknown / required acceptance evidence |
|---|---|---|---|
| F1 | P2, first — palette declares `420ms ease-in`; class is unconditional | Replace the isolated timing with state-driven, tokenized feedback; make input and focus immediate. | Keyframes, mounting, hidden-state semantics, and whether `open` restarts motion are unknown. Verify repeated open/close and immediate typing. |
| F2 | P2 — popover declares `transition: all 360ms ease-in` and centered origin | Limit transition ownership; use responsive tokens. Resolve origin against actual placement before editing it. | Changed properties and anchoring are unknown. `all` does not itself prove layout work. Verify placement, reversal, and focus. |
| F3 | P2 — toast animates `top` for `500ms ease-in` | Use a short transform/opacity entrance without moving layout coordinates. | Positioning and whether `top` currently affects geometry are unknown; dropped frames are not established. Verify stacking and collect a trace if performance is a concern. |
| F4 | P2 — queue settles with literal `{ duration: 400 }` | Reuse panel timing through the existing animation adapter; retain `nearestSlot(currentY)`. | Duration units, cancellation, current-position access, and drag coordinate ownership are unknown. Verify release and re-grab continuity. |
| F5 | P2 — only the button excerpt shows a Reduced Motion branch | Add explicit local feedback-preserving paths for these four surfaces after checking existing global coverage. | Absence from snippets is not proof of product-wide absence. Verify computed behavior with preference enabled, including mid-interaction changes. |

**Vetted out:** no proven drag-coordinate bug merely from `clientY`; no proven centered-origin defect without placement evidence; no basis for adding springs, bounce, momentum targeting, or a new animation library.

## 3. Implementation plans

These are proposed work packages, not completed changes. No commit or line numbers were supplied; the exact excerpts below are the source anchors. Each plan requires inspecting its complete files and existing test/build scripts before editing. If a prerequisite cannot be established, stop rather than invent an API or lifecycle.

### Plan A — Tokenize transient overlays and preserve immediate keyboard access
**Scope:** F1, F2, and their portion of F5.

**Exact files/current excerpts**
- `src/styles/motion.css`:
  ```css
  :root {
    --duration-fast: 160ms;
    --duration-panel: 240ms;
    --ease-responsive: cubic-bezier(0.23, 1, 0.32, 1);
  }
  .popover {
    transform-origin: center;
    transition: all 360ms ease-in;
  }
  ```
- `src/components/CommandPalette.tsx`:
  ```tsx
  export function CommandPalette({ open }: { open: boolean }) {
    return (
      <div
        data-open={open}
        className="animate-[palette_420ms_ease-in_both]"
      >
        <SearchResults />
      </div>
    );
  }
  ```

**Target/conventions:** palette entrance uses opacity only over `--duration-fast` with `--ease-responsive`; no input delay or results-update replay. Popover transitions own only opacity and any already-established entrance transform, using the same tokens. Preserve visible focus and existing semantic behavior.

**Ordered steps**
1. Locate palette keyframes, stylesheet ownership, mounting/visibility rules, focus management, and popover placement metadata. Check for existing preference overrides and transform conflicts.
2. Replace the unconditional palette animation utility with a scoped state-driven rule in `src/styles/motion.css`, connected from `CommandPalette.tsx`. Animate closed→open only; do not animate ordinary search-result updates.
3. Keep closure immediate and closed content non-interactive. Preserve the existing hidden/unmounted mechanism; opacity alone must never implement the closed state. If that mechanism is missing, stop for a lifecycle/accessibility decision.
4. Replace popover `all` with the explicit property list above. If an existing entrance transform is anchored, derive its origin from verified placement metadata; retain center only for a verified centered surface. If no transform changes, omit it from the transition list.
5. Add scoped Reduced Motion rules: remove decorative entrance transforms and use an 80ms opacity-only entrance; close immediately. Do not remove positioning transforms.

**Hard boundaries:** no focus redesign, new exit-presence system, positioning-library changes, token-value changes, dependencies, or edits to `src/components/Button.css`. Do not add decorative scale or travel.
**Mechanical checks:** run configured typecheck/lint and focused component tests; assert no `420ms`, `360ms`, `ease-in`, or `transition: all` remains in these scoped paths. Test open/closed visibility, immediate input availability, and no animation replay on result changes.
**Runtime/feel checks:** repeatedly open, type immediately, navigate results, press Escape, and reopen mid-entrance. Confirm visible focus, existing focus restoration, no invisible interactive content, and correct popover origins at supported placements.
**Reduced Motion acceptance:** both overlays retain focus and visible state feedback without decorative spatial motion; preference changes do not leave partial opacity or hidden interactive content.
**Source-drift stop:** stop if the cited class/rule, token values, placement contract, or state/presence ownership differs materially. Reconcile existing animation ownership before proceeding.

### Plan B — Make toast arrival brief and independent of layout coordinates
**Scope:** F3 and its portion of F5.

**Exact file/current excerpt — `src/components/toast.css`**
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}
.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target/conventions:** retain the existing 24px entrance displacement, but express it through translation and opacity over `--duration-fast` with `--ease-responsive`. This is an initial token-aligned choice, not a validated feel claim.

**Ordered steps**
1. Inspect toast positioning, stack offsets, transform ownership, dismissal, and animation-event dependencies. Establish the intended resting geometry without animation.
2. Replace the `top` keyframes with `translateY(-24px)`→`translateY(0)` and the existing opacity endpoints. Ensure the static resting state matches the current intended endpoint.
3. Replace `500ms ease-in` with the fast and responsive tokens. Preserve existing lifecycle semantics; ensure completion does not retain a transform that conflicts with stacking or dismissal.
4. Add an opacity-only 80ms Reduced Motion entrance with no animated translation. Preserve existing announcements and dismissal timing.

**Hard boundaries:** edit only `src/components/toast.css`; no toast lifetime, announcement, stack ordering, or dismissal redesign. If transform already owns stack positioning, stop rather than overwrite it or introduce an unreviewed wrapper.
**Mechanical checks:** run configured CSS lint/build and toast tests; assert entrance keyframes no longer animate `top`, duration/easing resolve through tokens, and Reduced Motion removes spatial keyframes. Test final styles and existing completion callbacks.
**Runtime/feel checks:** exercise single and stacked arrivals, rapid bursts, dismissal during entrance, and action focus. Check unchanged final geometry and no residual offset; inspect rendering costs before claiming a performance improvement.
**Reduced Motion acceptance:** short fade preserves arrival feedback; no spatial entrance, lost announcement, or change to action availability.
**Source-drift stop:** stop if these keyframes are shared elsewhere, positioning relies on the animated `top`, transform ownership conflicts, or lifecycle behavior depends on the 500ms timing.

### Plan C — Align queue settling without changing reorder semantics
**Scope:** F4 and its portion of F5; drag continuity is an inspection/acceptance gate, not a diagnosed defect.

**Exact file/current excerpt — `src/components/SortableQueue.tsx`**
```tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}

function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

**Target/conventions:** retain direct pointer tracking and `nearestSlot(currentY)` selection. Use `--duration-panel` for normal settling through the existing token-to-animation convention; no input lockout or new bounce.

**Ordered steps**
1. Inspect `animateTo` implementation, duration units, cancellation/retargeting, `currentY` updates, and the `--drag-y` consumer. Trace coordinate conversion, grab offset, pointer capture, and cancel handling; do not assume they are absent.
2. Resolve `--duration-panel` using an existing project adapter outside the pointer-move hot path. Convert units explicitly if required; replace only the literal release duration. If no adapter exists, stop to approve a small local bridge rather than silently duplicate `240`.
3. Confirm settling begins from the displayed position and can be interrupted by re-grab. Preserve existing supported cancellation behavior. If the API cannot satisfy that contract, pause for a separately scoped animation-ownership change.
4. For Reduced Motion, commit the same selected slot immediately through the established final-state path, skipping decorative settle travel. Handle preference changes during settling by completing to the selected slot and clearing animation ownership.

**Hard boundaries:** no new dependency, velocity sampler, spring conversion, projection, snap-policy change, keyboard-reorder redesign, or edits outside `SortableQueue.tsx` without renewed scope approval.
**Mechanical checks:** run configured typecheck/lint and queue tests; verify token conversion, unchanged nearest-slot selection, completion/cancellation cleanup, and immediate Reduced Motion finalization. Do not assume zero duration triggers existing completion callbacks correctly.
**Runtime/feel checks:** drag from different grab offsets, release at slot boundaries, leave the hit area, cancel, re-grab during settling, and test any existing keyboard reorder path. Verify 1:1 tracking and no jump before accepting the timing change.
**Reduced Motion acceptance:** user-controlled drag remains direct; only autonomous settling is removed. Selected position, existing focus, and reorder feedback remain clear.
**Source-drift stop:** stop if `animateTo` units/signature, target-selection policy, coordinate space, transform owner, or token authority differs from the verified prerequisites.

## 4. Recommended execution order and unverified states

1. **Plan A first:** highest likely keyboard-throughput leverage; establish tokenized overlay and preference behavior.
2. **Plan B second:** bounded CSS correction with clear geometry and stacking checks.
3. **Plan C third:** inspect its API early, but execute only after coordinate and interruption contracts are understood. It does not depend on adding a new motion engine.

**Explicitly unverified:** actual interaction frequency; effective styles and global Reduced Motion coverage; palette keyframes and presence; focus/assistive-technology behavior; popover anchoring; toast stacking and announcements; queue units, capture, cancellation, and keyboard behavior; interruption feel; frame pacing and rendering cost. All mechanical and runtime checks above remain planned—not performed.
