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

# Motion-system audit & implementation roadmap

**Recommendation:** Remove motion from the highest-frequency keyboard interaction, constrain incidental UI transitions, and make notification feedback faster and less disruptive. Preserve motion where it explains a change of state.

## 1. Recon

| Area | Assessment |
|---|---|
| Stack signals | React-style TSX, TypeScript, CSS custom properties, CSS keyframes, utility-style arbitrary animation classes, and imperative Pointer Events. No particular animation library is established. |
| Motion ownership | Shared timing tokens in `src/styles/motion.css`; component CSS for buttons and toasts; inline animation utilities for the palette; imperative drag and release logic for the queue. |
| Existing conventions | `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. |
| Local precedent | `src/components/Button.css` correctly scopes its transition, consumes existing tokens, provides subtle press feedback, and includes a Reduced Motion override. Leave it unchanged. |
| Product personality | Calm, precise, utilitarian. Immediate keyboard response takes precedence over visual flourish. Motion should communicate cause, destination, or completion. |
| Evidence level | Static excerpts only. Declarations are confirmed; actual rendering, interaction frequency, lifecycle behavior, and performance are not. |

**Frequency map — inferred from product context, not telemetry**

| Interaction | Expected frequency | Motion policy |
|---|---|---|
| Command palette | Very high | Immediate state changes |
| Buttons and popovers | High | Brief, tightly scoped feedback |
| Toast notifications | Occasional; potentially clustered | Short, readable entrance |
| Queue reordering | Workflow-dependent | Direct tracking and predictable settlement |

## 2. Vetted priorities

Ranked by expected user impact relative to implementation effort. Severity reflects design risk, not measured runtime degradation.

| # | Severity | Category | Location | Confirmed evidence → recommendation |
|---|---|---|---|---|
| 1 | High | Purpose / frequency | `src/components/CommandPalette.tsx` | Unconditional `palette_420ms_ease-in_both` utility. Remove decorative palette motion; preserve immediate visibility and focus behavior. |
| 2 | High | Responsiveness / scope | `src/styles/motion.css` | `transition: all 360ms ease-in` permits unintended property interpolation and uses slow-start timing. Restrict properties and use existing fast, responsive tokens. |
| 3 | High | Rendering / feedback | `src/components/toast.css` | Entrance animates `top` over 500ms with `ease-in`. Replace layout-affecting movement with a short transform and opacity entrance. |
| 4 | Medium | Accessibility | Palette, popover, and toast excerpts | No component-specific Reduced Motion treatment is visible in these excerpts. Establish explicit behavior in plans 1–3; global coverage remains unknown. |
| 5 | Medium | Direct manipulation | `src/components/SortableQueue.tsx` | Release requests a fixed 400ms animation to the nearest slot. Investigate interruption, coordinate handling, and reduced-motion support before changing the gesture model. |

**Deliberately excluded:** Center origin alone is not proof of incorrect popover motion without placement and transform evidence. Likewise, the queue excerpt does not establish dropped frames, incorrect pointer tracking, or an inability to interrupt settlement. No additive animation opportunity is sufficiently evidenced.

## 3. Implementation plans

### Plan 01 — Make command palette state changes immediate

**Priority:** High · **Scope:** One component · **Status:** Proposed

**Current — `src/components/CommandPalette.tsx`**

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

**Target:** Opening and closing have no decorative animation, transition delay, or animation-dependent input gating. Search, selection, and visible focus are immediately available in the appropriate state.

**Convention:** Follow the crisp-motion and visible-focus requirements in `DESIGN.md`. An instant interaction needs no duration token. Do not substitute a shorter animation merely for consistency.

**Ordered steps**

1. Inspect the palette's existing visibility selectors, keyframes, parent mounting behavior, and focus management. Establish whether the animation supplies any functional visibility state.
2. If visibility is independently controlled, remove `className="animate-[palette_420ms_ease-in_both]"`.
3. Retain `data-open={open}`, the wrapper, and `<SearchResults />`. Preserve existing open/closed semantics and focus ownership.
4. Confirm no other palette-specific transition delays opening, closing, input, or focus.

**Hard boundaries:** No replacement fade, scale, or stagger. No changes to shortcut bindings, search logic, result ordering, focus-trap architecture, or shared animation definitions.

**Reduced Motion:** Identical immediate behavior in both preference modes. The visible palette, focus indicator, and selection state provide feedback.

**Mechanical checks:** Confirm the animation utility is absent, `data-open` remains, and existing typecheck, lint, and palette tests pass. Verify closed content remains appropriately hidden and non-interactive.

**Runtime / feel checks:** Repeatedly open, type immediately, navigate results, dismiss with Escape, and reopen. Confirm no delayed first keystroke, first-frame flash, stale selection caused by motion, or lost focus. Repeat with Reduced Motion enabled.

**Stop on source drift:** If the excerpt differs materially, keyframes control visibility, or removal breaks an animation-event dependency, stop and document the actual state contract before editing.

### Plan 02 — Constrain and accelerate popover transitions

**Priority:** High · **Scope:** One shared stylesheet · **Status:** Proposed

**Current — `src/styles/motion.css`**

```css
.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

**Target:** Existing visual state changes respond quickly and reverse naturally. Unrelated positioning, sizing, and focus properties never inherit this transition.

**Convention:** Reuse `--duration-fast` (160ms) and `--ease-responsive` (`cubic-bezier(0.23, 1, 0.32, 1)`). Follow the property-specific transition and 80ms reduced-duration precedent in `src/components/Button.css`.

**Ordered steps**

1. Inspect `.popover` consumers and open/closed selectors. Identify whether `transform` controls visual entrance, placement, or both.
2. For an existing opacity-and-transform entrance with independently managed placement, replace the current rule with:

```css
.popover {
  transform-origin: center;
  transition:
    opacity var(--duration-fast) var(--ease-responsive),
    transform var(--duration-fast) var(--ease-responsive);
}

@media (prefers-reduced-motion: reduce) {
  .popover {
    transition: opacity 80ms var(--ease-responsive);
  }
}
```

3. If `transform` is exclusively positional, omit it from the normal transition too. Do not animate placement corrections.
4. Retain existing visual endpoints. Under Reduced Motion, make any decorative transform change instantaneous; preserve required positioning.

**Hard boundaries:** No `transition: all`, new timing tokens, unrelated selector changes, invented placement variables, new scale effect, or focus suppression. Preserve center origin unless actual trigger-relative scaling and placement metadata justify a separate change.

**Reduced Motion:** Only existing opacity changes may interpolate, over 80ms. Opening, closing, placement, and keyboard focus must not wait for the fade.

**Mechanical checks:** Verify the scoped rule contains no `all`, hardcoded 360ms, or `ease-in`; confirm referenced tokens resolve from the existing shared definitions. Run existing CSS checks and affected component tests.

**Runtime / feel checks:** Open and dismiss by keyboard and pointer. Reverse direction halfway through the transition. Check placement near viewport edges, focus visibility, and rapid reopen behavior. At 10% playback, verify only intended properties interpolate. Repeat with Reduced Motion enabled.

**Stop on source drift:** If the rule has changed, consumers require conflicting transition behavior, or positioning and decorative transforms cannot be separated safely, stop rather than applying a blanket shared-rule change.

### Plan 03 — Make toast entrances brief and layout-independent

**Priority:** High · **Scope:** One component stylesheet · **Status:** Proposed

**Current — `src/components/toast.css`**

```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target:** A notification becomes readable promptly, with a restrained 8px entrance that settles at its existing resting position. The entrance must not animate layout coordinates.

**Convention:** Use `--duration-fast` (160ms) and `--ease-responsive` (`cubic-bezier(0.23, 1, 0.32, 1)`). Use the existing local 80ms Reduced Motion duration precedent.

**Ordered steps**

1. Inspect toast positioning, stacking, dismissal, and transform ownership. Confirm `top: 0` is the intended resting coordinate and no other behavior owns the same transform.
2. Establish the resting position in ordinary CSS rather than relying on keyframe fill. Preserve the original positioning contract.
3. Replace the supplied entrance with the following, provided the transform is available:

```css
@keyframes toast-enter {
  from { transform: translateY(-8px); opacity: 0; }
  to { transform: translateY(0); opacity: 1; }
}

@keyframes toast-fade {
  from { opacity: 0; }
  to { opacity: 1; }
}

.toast {
  top: 0;
  opacity: 1;
  animation: toast-enter var(--duration-fast) var(--ease-responsive);
}

@media (prefers-reduced-motion: reduce) {
  .toast {
    animation: toast-fade 80ms var(--ease-responsive);
  }
}
```

4. Retain existing dismissal and notification lifetimes. Confirm removal of `forwards` does not change the resting presentation.

**Hard boundaries:** Do not change notification content, announcement semantics, timeouts, stacking order, or dismissal controls. No permanent `will-change`, new dependencies, or speculative stacking choreography.

**Reduced Motion:** Opacity-only feedback over 80ms; no entrance translation. Preserve the final readable state and existing access to actions.

**Mechanical checks:** Confirm entrance keyframes no longer animate `top` or other layout properties. Verify both animations finish visibly without fill-mode dependence. Run existing CSS checks and notification tests.

**Runtime / feel checks:** Trigger single and successive notifications; dismiss during entrance. Inspect normal and 10% playback for jumps, restarts, or neighboring-item displacement. Confirm immediate readability, visible action focus, and no translation under Reduced Motion. Use a performance trace to check whether entrance-related layout work remains.

**Stop on source drift:** If existing transforms manage stacking or dismissal, `top` is dynamically assigned, or animation completion controls lifecycle, stop and map those dependencies before changing the entrance.

## 4. Execution order and verification gaps

| Order | Work | Reason |
|---|---|---|
| 1 | Plan 01 — Command palette | Highest expected interaction frequency; removes unnecessary motion rather than adding complexity. |
| 2 | Plan 02 — Popovers | Broad potential reach; verify shared consumers before rollout. |
| 3 | Plan 03 — Toasts | Isolated feedback improvement with a clear rendering-property change. |
| 4 | Queue investigation | Requires additional implementation evidence before prescribing a settlement mechanism. |

For `src/components/SortableQueue.tsx`, inspect the `--drag-y` consumer, grab offset, pointer capture and cancellation, `currentY` ownership, `animateTo` implementation, and keyboard reorder path. Preserve nearest-slot semantics. Determine whether settlement can be interrupted from its displayed position and whether Reduced Motion can commit the same destination immediately. Do not introduce momentum projection or bounce without evidence that they improve reorder accuracy.

**Explicitly unverified:** Computed styles, generated utility output, animation lifecycle, global accessibility overrides, focus restoration, screen-reader announcements, pointer behavior, frame pacing, layout and paint costs, actual interaction frequency, and perceived responsiveness.

All verification steps above are proposed acceptance checks, not completed tests. No files were changed.


## Output B

# Motion-system audit and implementation roadmap

**Diagnosis:** The existing motion vocabulary suits a calm operations console, but several component-level implementations bypass it. The highest-value improvement is to remove unnecessary motion from repeated keyboard interactions, then standardize transient feedback and overlay transitions without changing interaction semantics.

## 1. Recon summary

| Dimension | Assessment |
|---|---|
| Stack signals | React-style TSX, CSS custom properties, CSS transitions and keyframes, an arbitrary-value animation utility, and imperative pointer handling. The animation engine behind `animateTo` is unknown. |
| Motion ownership | Shared tokens and popover rules in `src/styles/motion.css`; component-local CSS for buttons and toasts; inline animation configuration in the palette; pointer-driven updates in the queue. |
| Existing conventions | `--duration-fast` (160ms), `--duration-panel` (240ms), and `--ease-responsive` (`cubic-bezier(0.23, 1, 0.32, 1)`), a strong ease-out-like response. |
| Local precedent | `src/components/Button.css` explicitly scopes transition properties, consumes semantic tokens, provides press feedback, and includes a Reduced Motion override. Preserve it. |
| Product personality | Quiet, precise, workday utility. Motion should explain state changes, not demand attention. Keyboard input and visible focus take precedence over animation. |
| Evidence level | Supplied static excerpts only. No complete component lifecycle, dependency inventory, commit identifier, computed styles, or runtime evidence. |

**Frequency map — inferred from the product context, not measured usage:**

- **High frequency:** command palette invocation, keyboard navigation, button presses. Prefer immediate feedback without travel.
- **Repeated:** popovers and contextual controls. Use narrowly scoped, interruptible transitions.
- **Event-driven:** toast notifications. Keep feedback readable and restrained, including during bursts.
- **Task-dependent:** queue reordering. Prioritize direct tracking, interruption, and predictable placement over decorative settling.

## 2. Vetted priorities

Ranked by expected user impact, frequency, confidence in the static evidence, and implementation cost. Priorities describe remediation urgency, not observed runtime failures.

| Priority | Location | Static finding and associated risk | Smallest safe correction |
|---|---|---|---|
| **P1** | `src/components/CommandPalette.tsx` | An unconditional 420ms `ease-in` animation utility is attached to a likely high-frequency keyboard surface. Its relationship to `open` is not established. | Remove decorative wrapper animation; preserve immediate input, focus, and state changes. |
| **P2** | `src/components/toast.css` | A 500ms accelerating entrance animates `top` and opacity. `top` can incur layout work; no local reduced-motion branch is shown. | Replace positional keyframes with a short, tokenized opacity transition. |
| **P2** | `src/styles/motion.css` | `transition: all 360ms ease-in` grants broad transition ownership and bypasses existing timing conventions. | Restrict transitions to confirmed visual properties and use semantic tokens. |
| **P2 · investigate** | `src/components/SortableQueue.tsx` | Pointer movement writes raw `clientY`; release requests a fixed 400ms settle. The excerpts do not establish grab-offset preservation, cancellation, or presentation-value continuity. | Verify gesture ownership and interruption before changing physics or release behavior. |

`ease-in` starts slowly and accelerates; the existing responsive token starts quickly and decelerates. That distinction matters for operator-triggered feedback.

**Candidates deliberately set aside:**

- Popover `transform-origin: center` is not independently a defect. Trigger anchoring and actual scale behavior are unknown.
- `transition: all` does not prove layout work or dropped frames; the changing properties determine the cost.
- The palette keyframes are unavailable. Travel, opacity changes, replay behavior, and input blocking cannot be inferred.
- A CSS variable write during dragging does not establish expensive style recalculation; its consumer and inheritance scope are unknown.
- No global Reduced Motion coverage can be inferred from the presence or absence of component-local overrides.

## 3. Implementation plans

The three plans below address the strongest actionable findings. Each is independently proposed against the supplied static snapshot; no commit identifier was provided. All checks are **planned, not performed**.

### Plan 1 — Make command palette activation immediate

**Priority:** P1 · **Scope:** keyboard throughput and state continuity

**File:** `src/components/CommandPalette.tsx`

**Current excerpt**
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

**Target:** Opening the palette should immediately expose its usable state, accept typing, and display keyboard focus. Closing and reopening should require no animation completion.

**Proposed replacement**
```tsx
export function CommandPalette({ open }: { open: boolean }) {
  return (
    <div data-open={open}>
      <SearchResults />
    </div>
  );
}
```

**Ordered implementation**

1. Inspect the `palette` keyframes, generated utility, `[data-open]` selectors, parent mounting behavior, and existing focus management.
2. Confirm that the animation does not supply essential visibility, closed-state exclusion, mounting, or completion callbacks.
3. Remove the animation utility using the replacement above. Retain the existing state attribute and component structure.
4. Confirm that visibility and focus remain owned by the existing state lifecycle, independently of animation.

**Conventions and boundaries:** Immediate state feedback is preferable to adding another timing token for this interaction. Do not alter search behavior, shortcut handling, result rendering, focus ownership, or shared keyframes. Do not introduce a dependency.

**Reduced Motion:** Use the same immediate behavior in both preference modes. Preserve visible focus and the open/closed state distinction; introduce no spatial movement.

**Mechanical checks**
- Search for `palette_420ms`, `@keyframes palette`, and animation completion listeners; verify no lifecycle dependency remains.
- Run the established type, lint, and palette interaction checks. Confirm the wrapper retains `data-open` and contains no replacement animation delay.

**Runtime/feel acceptance**
- Invoke the shortcut and type immediately: the first character must reach the intended input, with visible focus.
- Exercise Escape, rapid reopen, repeated shortcut invocation, and result selection. No stale entrance, hidden focus target, or animation-dependent wait should occur.
- Repeat with Reduced Motion enabled; verify equivalent task completion and focus restoration.

**Source-drift stop:** Stop before editing if the wrapper, animation utility, keyframes, or `open` lifecycle differs materially, or if the animation currently supplies essential visibility or dismissal behavior. Resolve that ownership before removal.

---

### Plan 2 — Replace the toast entrance with restrained feedback

**Priority:** P2 · **Scope:** transient notification motion and layout-risk reduction

**File:** `src/components/toast.css`

**Current excerpt**
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target:** A toast should appear at its final location with a brief fade, without animating layout coordinates. Notification content must remain available even when entry motion is unsupported or disabled.

**Proposed replacement**
```css
.toast {
  opacity: 1;
  transition: opacity var(--duration-fast) var(--ease-responsive);
}

@starting-style {
  .toast {
    opacity: 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .toast {
    transition: none;
  }
}
```

**Ordered implementation**

1. Inspect toast positioning, insertion and removal, stacking, existing opacity rules, animation listeners, and the supported browser matrix.
2. Confirm the resting layout already produces the intended final position without the keyframe's `top: 0`. Confirm entry occurs through a compatible rendered-state change.
3. Replace the shown block with the opacity-only transition. Use the existing 160ms responsive timing; unsupported entry-transition behavior falls back to immediate visibility.
4. Verify that dismissal, lifetime management, notification announcements, and stacking remain independent of animation completion.

**Conventions and boundaries:** Follow the button's explicit-property and semantic-token pattern. Do not animate `top`, add a permanent transform, create an exit lifecycle, change notification timers, or introduce dependencies.

**Reduced Motion:** Remove the transition entirely. The toast appears immediately at full opacity, retaining its message, status styling, actions, and existing announcement behavior.

**Mechanical checks**
- Search for `toast-enter`, `animationend`, and references to `.toast`; ensure removing the keyframes leaves no dependent lifecycle.
- Run established CSS lint, build, and notification tests. Verify the replacement contains no animated layout property or persistent hidden base state.

**Runtime/feel acceptance**
- Trigger single, consecutive, and stacked notifications; dismiss during entry and retrigger. Messages should occupy their intended positions without replaying unrelated entries.
- Verify actionable toasts remain keyboard-accessible with visible focus, and announcements and dismissal timing remain intact.
- Test Reduced Motion and the immediate fallback. Capture a before/after performance trace if claiming layout-cost improvements.

**Source-drift stop:** Stop if another rule owns toast opacity, the final position depends on keyframe fill, the lifecycle waits for `animationend`, or the supported rendering lifecycle requires a different entry mechanism.

---

### Plan 3 — Constrain popover transitions to intentional state changes

**Priority:** P2 · **Scope:** shared overlay timing and property ownership

**File:** `src/styles/motion.css`

**Current excerpt**
```css
.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

**Target:** A small contextual overlay should respond promptly without inadvertently animating placement, dimensions, or unrelated style changes. Preserve positioning and keyboard behavior.

**Proposed replacement** — for a confirmed opacity-driven popover with no required animated transform:
```css
.popover {
  transform-origin: center;
  transition: opacity var(--duration-fast) var(--ease-responsive);
}

@media (prefers-reduced-motion: reduce) {
  .popover {
    transition: none;
  }
}
```

**Ordered implementation**

1. Locate all `.popover` consumers and state selectors. Identify which properties actually change, whether positioning uses transforms, and whether the overlay is centered or trigger-anchored.
2. Confirm opacity is the intended visual transition and that no required scale or translation depends on the existing broad declaration.
3. Apply the replacement. Preserve the existing origin declaration as unrelated to opacity; do not add a new scale effect.
4. Verify the existing open/closed lifecycle handles visibility, interaction exclusion, and focus without waiting for the old duration.

**Conventions and boundaries:** Use `--duration-fast` and `--ease-responsive` for a small overlay. Leave `--duration-panel`, token definitions, placement logic, and component APIs untouched. Do not invent positioning-library variables or state selectors.

**Reduced Motion:** Disable the transition. Preserve immediate visibility changes, trigger state, dismissal, and focus indication. Confirm no separate spatial animation remains active.

**Mechanical checks**
- Search all `.popover` rules and associated transition listeners. Confirm the scoped declaration no longer uses `all` or the 360ms literal.
- Run established CSS lint, build, and overlay interaction tests. Verify no positioning or focus styles were removed.

**Runtime/feel acceptance**
- Open, close, and reverse mid-transition with pointer and keyboard. Verify prompt response, Escape dismissal, and visible focus restoration.
- Inspect computed transitions and placement near viewport boundaries. Repositioning must not interpolate unintended coordinates or dimensions.
- Repeat with Reduced Motion enabled. Check the open state remains legible and the closed state is not focusable.

**Source-drift stop:** Stop if opacity is not a confirmed state property, consumers require different transition contracts, or a scale animation is essential. For an anchored scaling surface, establish its actual trigger-relative origin before proposing a separate transform change.

## 4. Execution order and remaining uncertainty

1. **Command palette first:** highest expected repetition and direct relevance to keyboard throughput.
2. **Toast second:** bounded correction with clear property-level evidence and a straightforward accessible fallback.
3. **Popover third:** shared-selector changes require a consumer inventory before implementation.

Keep the queue as a separate, evidence-gated follow-up. Verify pointer capture, grab offset, coordinate conversion, cancellation, and re-grabbing during the 400ms settle. A re-grab must start from the displayed position rather than the previous logical target. Preserve `nearestSlot(currentY)` and existing release semantics unless evidence establishes a different requirement. Do not introduce momentum projection or a new animation engine based on these excerpts alone.

**Explicitly unverified:** actual usage frequency, generated animation CSS, mounting and dismissal lifecycles, computed styles, focus behavior, assistive-technology announcements, Reduced Motion coverage, rapid interruption, drag tracking, frame pacing, layout cost, browser compatibility, and perceived responsiveness.

**Delivery status:** Static audit complete; three implementation plans proposed. No files changed, no on-disk plans created, and no runtime validation performed.


## Output C

# Motion-system audit and implementation roadmap

## 1. Recon

| Area | Static evidence and implications |
|---|---|
| Stack | React-style TSX, CSS custom properties, CSS transitions/keyframes, an arbitrary animation utility, and imperative pointer handling. Animation library and utility compiler are unidentified. |
| Motion ownership | Shared timing tokens and popover rules in `src/styles/motion.css`; component-specific motion in TSX and local CSS; drag settlement controlled imperatively. |
| Existing conventions | `--duration-fast` (160ms), `--duration-panel` (240ms), `--ease-responsive` (`cubic-bezier(0.23, 1, 0.32, 1)`). The button establishes explicit-property transitions and a localized 80ms Reduced Motion override. |
| Product personality | Calm, precise, responsive. Motion should explain state changes, not command attention or impose a waiting period. |
| Frequency map | **Likely high:** keyboard palette and button interactions. **Recurring:** popovers and notifications. **Task-dependent:** queue reordering, with continuous input during each drag. These are planning assumptions, not measured frequencies. |
| Evidence level | Static excerpts only. Declarations and handler calls are observable; actual presentation, lifecycle, responsiveness, accessibility, and performance are unverified. |

**Direction:** preserve the existing motion vocabulary. Make frequently repeated actions faster and interruptible, distinguish direct manipulation from autonomous animation, and retain meaningful feedback under Reduced Motion.

## 2. Vetted priorities

Priority reflects expected operator impact and implementation leverage, not measured severity.

| Priority | Finding | Evidence and qualification | Plan |
|---|---|---|---|
| P1 | Palette motion is detached from the visible state contract | A fixed 420ms `ease-in` animation class is present regardless of `open`. No state-specific animation or exit handling is shown. Actual replay behavior is unknown. | A |
| P1 | Popover uses overly broad, slow transitions | `all 360ms ease-in` can animate unintended eligible properties. Center origin is explicit; correct attachment geometry is unknown. | A |
| P1 | Reduced Motion coverage is not demonstrated across these interactions | Only the button excerpt shows a preference override. Global or omitted overrides may exist. | A–C |
| P1 | Queue release needs a verified continuity contract | Pointer input writes `--drag-y`; release uses `currentY` and a literal duration of `400`. Coordinate equivalence, duration units, and interruption handling are unknown. | B |
| P2 | Toast entrance uses positional animation and bespoke timing | `top` and opacity animate over 500ms with `ease-in`. This introduces potential layout work and diverges from shared timing; actual rendering cost is unmeasured. | C |

The button is a reference implementation, not a remediation target.

## 3. Implementation plans

### Plan A — Unify palette and popover state transitions

**Scope and current excerpts**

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

**Target behavior:** Opening immediately communicates availability. Closing is shorter than or equal to opening. Rapid toggles reverse from the current visual state without blocking keyboard input.

**Conventions:** Use shared semantic durations, responsive easing, explicit properties, and the existing `data-open` contract. Preserve visible focus.

**Ordered steps**

1. Locate the palette keyframes, mount/unmount owner, popover state selectors, positioning mechanism, and existing preference overrides before changing declarations.
2. Replace the palette’s fixed animation utility with a stable component class. Define open/closed visual states in `src/styles/motion.css`, keyed to `data-open`.
3. Use opacity plus an optional subtle 4–6px displacement for palette entry. Start with `--duration-panel` for opening and `--duration-fast` for closing, both using `--ease-responsive`.
4. Replace popover `all` with explicit opacity and, only where safe, transform transitions using `--duration-fast`. Derive the origin from actual trigger placement when scaling; otherwise omit scale.
5. Preserve existing presence management. If the component remains mounted, ensure its closed state cannot intercept input or expose hidden controls to keyboard navigation. Restore focus independently of visual completion.
6. Add scoped Reduced Motion rules for both surfaces.

**Hard boundaries:** No new animation dependency, arbitrary global token changes, placement-transform replacement, delayed focus, or redesign of search and dismissal behavior. Do not introduce a timeout-based exit lifecycle.

**Mechanical checks:** Confirm removal of the fixed palette utility and targeted `transition: all`; verify selectors match actual state values, transitions name only intended properties, and existing type/build checks pass. Check for conflicting keyframes and preference rules.

**Runtime/feel checks:** Test first open, repeated shortcut toggles, Escape during entry, reopening during exit, immediate typing, focus restoration, and popovers on different trigger edges. Look for flashes, positioning jumps, focus clipping, and lingering invisible hit areas.

**Reduced Motion:** Remove translation and scaling. Use immediate state changes or a short opacity-only transition following the local 80ms precedent. Retain focus and dismissal feedback.

**Source-drift stop:** Stop and re-scope if the actual palette is conditionally unmounted without a presence mechanism, the animation owns nonvisual behavior, or positioning and motion share an inseparable transform.

---

### Plan B — Make queue release continuous and interruptible

**Scope and current excerpt**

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

**Target behavior:** The dragged item follows the pointer directly. Release settles from its last displayed position to the intended slot without a discontinuity. A new drag can interrupt settlement.

**Conventions:** Keep the existing imperative interaction model. Use the shared fast timing and responsive easing where the animation API supports them; keep direct manipulation distinct from release animation.

**Ordered steps**

1. Trace `--drag-y` consumption, `currentY` updates, `nearestSlot`, `animateTo`, and the effects of `setDragging(false)`. Establish coordinate spaces, duration units, and transform ownership.
2. Establish one authoritative drag position for rendering and release calculations. Account for grab offset and scrolling only where required by the existing coordinate model.
3. Capture the displayed release position and target before clearing drag-specific presentation. Maintain visual continuity through the handoff to settlement.
4. Replace the literal duration with the equivalent of `--duration-fast` through an existing supported token bridge or CSS transition. Verify units before conversion.
5. Cancel or supersede active settlement on a new drag. Ensure stale completion callbacks cannot commit an obsolete position. Preserve existing cancellation and reorder semantics.
6. Apply the motion preference at the settlement boundary, not by suppressing direct pointer feedback.

**Hard boundaries:** No speculative coordinate conversion, pointer smoothing, added per-move easing, reorder algorithm rewrite, new physics engine, or assumption that `400` means milliseconds. Preserve keyboard reordering if present.

**Mechanical checks:** Trace position ownership from pointer event through release; verify duration conversion, cancellation cleanup, and single final-position commitment. Where existing tests permit, cover release after the last movement, interrupted settlement, and reduced-motion settlement.

**Runtime/feel checks:** Test slow drags, rapid releases, adjacent-slot moves, boundary drops, scrolling during drag where supported, immediate re-grab, and cancellation. Compare the last dragged frame with the first settlement frame. Check keyboard reorder feedback separately.

**Reduced Motion:** Preserve direct tracking; snap to the final slot without autonomous travel. Keep final ordering, focus, and existing selection or status feedback apparent.

**Source-drift stop:** Stop if the animation helper’s units or cancellation semantics cannot be established, the CSS consumer is unavailable, or drag-state teardown controls layout in a way that prevents a continuous handoff.

---

### Plan C — Simplify toast entrance and preserve notification feedback

**Scope and current excerpt**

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

**Target behavior:** Notifications become legible promptly, with a restrained entrance that does not compete with ongoing work.

**Conventions:** Reuse local CSS keyframes and shared timing tokens. Prefer opacity and a small transform over animating layout position.

**Ordered steps**

1. Inspect resting position, stacking, dismissal styles, transform ownership, and any animation-completion listeners.
2. Make the resting position explicit outside the keyframes where necessary; preserve the current intended endpoint.
3. Replace animated `top` with a small entrance translation, initially `translateY(-6px)` to the resting position, plus opacity from zero to one. If transforms are already owned, use opacity alone or an existing independent motion layer.
4. Use `--duration-fast` and `--ease-responsive`. Avoid persistent fill effects when normal styles already express the endpoint.
5. Add a scoped Reduced Motion override that retains the notification’s visible final state.

**Hard boundaries:** Do not change notification lifetime, stacking order, dismissal behavior, announcement semantics, or introduce a new wrapper solely for decorative movement.

**Mechanical checks:** Confirm the entrance no longer animates `top`, the normal style represents the visible endpoint, token references resolve, and any animation-event contract remains intact. Run existing stylesheet/build checks.

**Runtime/feel checks:** Inspect single and stacked arrivals, rapid successive notifications, dismissal during entry, and long messages. Check for positional jumps, obscured content, and unintended changes to reading time.

**Reduced Motion:** Use immediate presentation or an 80ms opacity-only entrance. Preserve content, announcement behavior, and dismissal controls.

**Source-drift stop:** Stop if placement depends on the animated `top` endpoint, another animation owns the same transform, or notification lifecycle depends on the current keyframes or duration without a verified replacement.

## 4. Execution order and validation status

1. **Plan A:** Establish consistent, keyboard-friendly overlay behavior using existing tokens.
2. **Plan C:** Apply the same timing vocabulary to a contained notification change.
3. **Plan B:** Address the more stateful drag interaction after verifying its coordinate and animation contracts.

Ship each independently, with its Reduced Motion path included rather than deferred.

**Explicitly unverified:** actual animation playback and interruption, rendered timing, computed styles, focus order and restoration, hidden-state accessibility, notification announcements, drag-coordinate correctness, frame pacing, layout or compositor cost, preference handling, and perceived operator throughput. All mechanical and runtime checks above are proposed acceptance work, not completed validation.
