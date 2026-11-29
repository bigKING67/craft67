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

- **Stack signals:** TSX components suggest React; CSS supplies tokens, transitions, and keyframes. The palette uses an arbitrary-animation utility class; its generator/configuration is not shown.
- **Motion locations:** shared styles in `src/styles/motion.css`; component CSS for toasts and buttons; inline animation configuration in the palette and queue.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive`. The button demonstrates a property-specific transition, token reuse, and a local Reduced Motion override.
- **Authority:** `DESIGN.md` requires crisp motion, existing semantic tokens, visible focus, and feedback-preserving Reduced Motion. Its full contents were not supplied.
- **Personality:** calm, utilitarian, responsive. Motion should explain opening, arrival, and placement—not delay input or decorate repeated work.
- **Frequency map — product-based expectations, not measurements:** button feedback and keyboard navigation are frequent; palette/popover use is recurrent; toast frequency depends on events; queue dragging is episodic, but pointer updates are continuous during a drag.
- **Evidence level:** static snippets only. Durations and declarations are directly observable; actual animation activation, appearance, focus behavior, frame performance, and accessibility are not established.

## 2. Vetted priorities

| Priority | Finding and static evidence | Why act / scope |
|---|---|---|
| P1 | Palette declares `420ms ease-in`; `open` only changes `data-open` in the excerpt. Keyframes and state selectors are absent. | Repeated command access deserves immediate availability. Verify state wiring before replacing timing; do not infer that reopening currently animates or fails. |
| P1 | Popover uses `transition: all 360ms ease-in` and a centered origin. | Unbounded transition scope can capture unrelated changes. Specify properties and use shared timing; choose origin only after learning placement behavior. |
| P1 | Toast animates `top` over `500ms ease-in`. | Replace positional animation with a small transform/opacity entrance. Layout cost and even whether `top` has an effect cannot be established here. |
| P1 | Queue release requests a fixed `400` duration; pointer input writes viewport `clientY`, while release reads `currentY`. | Tune settling and establish coordinate/state consistency. The excerpt does not prove stale state, lag, or a coordinate bug. |
| P1 | Reduced Motion handling is shown only for the button. | Coverage for these other surfaces is unproven. Add explicit paths while preserving state and feedback; do not claim a project-wide absence. |

Priorities reflect expected task exposure and implementation leverage, not measured defect severity.

## 3. Implementation plans

### Plan A — Shared timing, popovers, and command palette

**Exact locations/current excerpts**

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

**Target behavior**
- Popovers acknowledge opening promptly with opacity and, only if useful, a small translation.
- Palette presentation uses the panel token as its initial timing ceiling; search focus and typing must not wait for animation.
- Closing and rapid reversal must leave the correct visible, interactive state.

**Conventions**
- Keep existing token values unchanged initially. Use `--duration-fast` for small overlays and `--duration-panel` for the palette, with `--ease-responsive`.
- Follow the button’s explicit-property pattern. Preserve visible focus; do not copy its press scale onto overlays.

**Ordered steps**
1. Locate palette keyframes, `data-open` selectors, mount/unmount logic, focus management, and popover positioning/transform ownership.
2. Replace `transition: all` with only the properties actually used by popover state changes.
3. If a positioning system owns `transform`, animate an existing inner surface or a narrowly scoped wrapper instead.
4. Replace the palette’s hard-coded animation class with a scoped rule in `src/styles/motion.css`, using the existing state contract and tokens.
5. Keep stable end-state styles independent of animation fill modes. Ensure closed content cannot remain an unintended keyboard target.
6. Use placement-aware origin only if scaling remains necessary and placement metadata already exists; otherwise omit scale.
7. Add scoped Reduced Motion rules for both surfaces.

**Hard boundaries**
- No global duration retuning, positioning rewrite, new animation library, focus-ring suppression, or focus delay.
- Do not change search behavior or invent a modal/focus-trap contract from this snippet.

**Mechanical checks**
- Confirm these surfaces no longer use `transition: all` or the hard-coded palette timing.
- Verify state selectors, token resolution through imports, initial open/closed styles, and rapid reversal/unmount tests.
- Check keyboard tests for immediate input, Escape handling, and focus restoration where the existing contract requires it.

**Runtime/feel checks — to perform**
- Repeated keyboard open/type/close, pointer opening near different edges, and interrupted transitions.
- Check for delayed input, first-frame flashes, lost focus, clipping, and positioning jumps.

**Reduced Motion**
- Remove translation/scale; use immediate state changes or an opacity-only transition of at most 80ms.
- Focus, visibility, and interaction state change immediately; no cleanup may depend solely on animation events.

**Source-drift stop**
- Stop and revise if actual keyframes, state ownership, positioning transforms, or stylesheet scope differ from these assumptions. Do not layer a second animation onto an existing controller.

### Plan B — Toast arrival without positional animation

**Exact location/current excerpt**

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

**Target behavior**
- Toast arrives quietly, with a proposed 4px vertical offset and opacity change over `--duration-fast`.
- Content and actions remain available immediately; entrance does not determine notification lifetime.

**Conventions**
- Reuse `--ease-responsive` and existing semantic timing. Keep styling scoped to toast presentation.

**Ordered steps**
1. Inspect positioning, stacking, transform ownership, dismissal, lifetime logic, and notification semantics.
2. Establish the toast’s final position in its ordinary layout/positioning rules; do not rely on keyframes to set `top: 0`.
3. Replace animated `top` with `transform: translateY(-4px)` to `translateY(0)` and retain opacity interpolation.
4. Set duration/easing to the shared fast/responsive tokens; make the ordinary visible style the stable final state.
5. If stack placement owns transforms, use a separate presentation layer rather than overwriting that transform.
6. Add Reduced Motion and tests for immediate removal and multiple arrivals.

**Hard boundaries**
- Do not alter lifetime, stacking order, live-region roles, announcement cadence, focus, or dismissal behavior.
- Do not introduce exit/reflow choreography as part of this entrance fix.

**Mechanical checks**
- Confirm keyframes no longer animate `top`; verify the final position remains unchanged without animation.
- Verify token availability, class scope, no transform collision, and no lifetime/removal dependency on `animationend`.

**Runtime/feel checks — to perform**
- Single and burst arrivals, long text, action buttons, dismissal during entry, and keyboard use.
- Check legibility, stack stability, clipping, and that notifications never steal focus.

**Reduced Motion**
- Disable translation; use immediate visibility or an opacity-only entrance of at most 80ms.
- Preserve the message, action affordances, lifetime, and existing announcement behavior.

**Source-drift stop**
- Stop if toast placement relies on animated `top`, another controller owns transforms, or animation events control lifecycle. Resolve ownership before replacing the rule.

### Plan C — Direct queue dragging and restrained settling

**Exact location/current excerpt**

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

**Target behavior**
- Drag position tracks user input directly, without easing behind the pointer.
- Release provides a short, interruptible settle to the chosen slot; the committed order does not wait for decorative motion.

**Conventions**
- Use the fast token as the initial settle duration, with responsive easing if supported.
- Adapt CSS token values through the existing JS motion mechanism; verify units instead of copying `160` into another timing system.

**Ordered steps**
1. Trace `--drag-y`, `currentY`, slot coordinates, scroll offsets, pointer capture/cancel, and `animateTo`’s API.
2. Establish one authoritative latest drag position in the coordinate space expected by `nearestSlot`; preserve the initial grab offset.
3. Ensure direct manipulation has no CSS transition. Add frame scheduling only if needed; never introduce a tween per pointer event.
4. Replace the fixed release timing using the existing token bridge, or a small local adapter if none exists; verify duration units and easing support.
5. Cancel an in-flight settle on a new drag or teardown. Handle cancellation without accidentally committing a reorder.
6. Preserve the existing keyboard reorder path and focus. If absent, flag a separate accessibility requirement rather than claiming pointer polish solves it.

**Hard boundaries**
- No speculative spring library, sorting algorithm rewrite, or unsupported performance claim.
- Do not defer order commitment, persistence, or keyboard availability until an animation callback.

**Mechanical checks**
- Test coordinate conversion, scrolling, latest-position release, slot selection, cancel, repeated drag, and interrupted settling.
- Verify duration conversion, cancellation cleanup, and immediate final placement under Reduced Motion.

**Runtime/feel checks — to perform**
- Short/long drags, scroll during drag, quick release/regrab, and keyboard reorder where supported.
- Check pointer attachment, settle overshoot, focus continuity, and agreement between visual and committed order.

**Reduced Motion**
- Preserve direct pointer tracking; remove release tweening and place the item immediately.
- Retain destination/selection indicators and existing reorder feedback.

**Source-drift stop**
- Stop if `animateTo` has different units or ownership, `currentY` is already normalized elsewhere, or a drag library controls lifecycle. Revise around that contract rather than duplicating it.

## 4. Execution order and unverified states

1. Inspect ownership and state contracts; implement **Plan A** without changing global token values.
2. Implement **Plan B**, reusing the established timing and Reduced Motion pattern.
3. Implement **Plan C** after confirming coordinate spaces and the animation API.

**Explicitly unverified:** rendered appearance, generated utility CSS, token import coverage, animation activation/replay, computed styles, focus/accessibility behavior, notification announcements, frame performance, scrolling/drag correctness, browser/device behavior, and perceived speed. All checks above are proposed acceptance work, not validation already performed.


## Output B

## 1. Recon summary

**Diagnosis:** The supplied motion declarations diverge from an existing crisp, token-based convention; the highest-value work is state-coupled feedback, restrained transient motion, and continuity during drag interruption—not additional animation.

- **Stack signals:** React-style TSX, CSS transitions/keyframes, an arbitrary animation utility, and an imperative `animateTo` call. The utility framework, animation library, and runtime host are not established.
- **Motion locations:** shared tokens/popover rules in `src/styles/motion.css`; palette animation in `src/components/CommandPalette.tsx`; toast keyframes in `src/components/toast.css`; drag handlers in `src/components/SortableQueue.tsx`.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`—a strong ease-out-like response. `src/components/Button.css` demonstrates explicit property ownership, token reuse, and an 80ms Reduced Motion override.
- **Personality:** calm, utilitarian desktop software. Feedback should establish causality immediately without delaying typing, focus, dismissal, or subsequent actions.
- **Frequency map—hypotheses, not usage measurements:** button feedback is frequent; palette activation is likely frequent for keyboard-heavy users; popovers are repeated contextual interactions; toast frequency is event-dependent; dragging has continuous high-frequency updates while active.
- **Evidence level:** supplied static excerpts only. No full-file inspection, commit identifier, computed styles, runtime behavior, performance measurements, or accessibility validation. The stated `DESIGN.md` requirements are the design authority.

## 2. Vetted priorities

P1 denotes a correctness/accessibility contract to resolve first, not a demonstrated release blocker. P2 denotes a source-supported inconsistency or bounded risk.

| ID | Priority | Source proof | Finding / runtime unknown | Smallest correction and acceptance |
|---|---|---|---|---|
| F1 | P1 | Palette has an unconditional `palette_420ms_ease-in_both` class; `open` only sets `data-open` in the excerpt. | Animation ownership is not visibly coupled to state. External selectors, mounting, and focus behavior are unknown. | Bind visibility/presence to `open`; accept after rapid open/close/reopen and immediate keyboard-input checks. |
| F2 | P1 | Only the button excerpt shows a Reduced Motion branch. | Other supplied paths do not demonstrate compliance; global overrides may exist. | Verify effective coverage, then remove autonomous spatial motion while retaining feedback; test CSS and imperative paths. |
| F3 | P2 | Popover uses `transition: all 360ms ease-in` and `transform-origin: center`. | Broad property ownership and timing conflict with local precedent. Origin is questionable only if anchored and scaled. | Explicit animated properties, existing tokens, and placement-aware origin where applicable; inspect all supported placements. |
| F4 | P2 | Toast animates `top` and opacity for `500ms ease-in forwards`. | Layout-property animation is a risk, not proof of layout cost or dropped frames. Positioning and stacking are unknown. | Use transform/opacity without replacing positioning transforms; verify stacking and final-state cleanup. |
| F5 | P1 investigation | Drag writes `event.clientY`; release calls `nearestSlot(currentY)` with `duration: 400`. | Coordinate conversion, freshness, capture, cancellation, and presentation-value interruption are not shown. Their absence cannot be asserted. | Establish those contracts before changing settle timing; preserve nearest-position targeting and test re-grab/cancel. |

**Vetted out:** no evidence supports a button rewrite, a new animation dependency, mandatory spring migration, momentum-based slot selection, or a claim that transforms guarantee compositor execution.

## 3. Implementation plans

All plans below are **proposed, not executed**. Each starts by inspecting the named files and their directly referenced state/style owners. Unknown ownership is a stop gate, not permission to invent an API.

### Plan A — State-owned palette and popover feedback
**Addresses:** F1–F3.

**Exact paths/current excerpts**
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
**Target/conventions:** use opacity-only palette entry at `--duration-fast` with `--ease-responsive`; input and focus become available immediately. Dismissal is immediate, with no new exit-presence machinery. Popovers use explicit opacity and, only if existing states require it, transform transitions at the same tokens. Preserve token definitions and visible focus.

**Ordered steps**
1. Locate `palette` keyframes, `data-open` selectors, mounting/presence behavior, and existing focus ownership; establish whether the popover is anchored or centered.
2. Remove the unconditional animation utility. Couple entry to the existing open/presence mechanism; ensure closed content is absent or hidden from focus, pointer interaction, and accessibility exposure—not merely transparent.
3. Preserve existing focus entry/restoration ownership; do not wait for animation completion. Stop if no usable focus/state contract exists and scope that prerequisite separately.
4. Replace `transition: all` with the properties actually owned by popover motion. If scaling an anchored surface, derive origin from existing resolved placement; retain centered origin for a genuinely centered surface.
5. Ensure interruption does not queue effects or replay palette entry when search results update. Add Reduced Motion overrides in the established styling location.

**Hard boundaries:** no new dependencies, token-value changes, button changes, search logic changes, positioning-engine migration, or invented placement selectors. Preserve existing external dismissal and focus APIs; if immediate dismissal conflicts with their contract, stop.

**Mechanical checks:** use the project’s discovered typecheck/lint/test scripts; verify removal of the arbitrary 420ms class and `transition: all`; test `open=false`, opening, dismissal, reopening, and result updates. Check closed content’s actual hidden-state implementation.

**Runtime/feel checks—future:** type immediately on opening; repeat shortcut/Escape quickly; dismiss outside; confirm focus returns correctly, hidden content cannot receive input, and popover placement changes do not reverse the apparent origin.

**Reduced Motion:** remove palette/popover translation and scale; allow only an 80ms opacity entry using the local reduced-duration precedent. Close immediately; preserve focus, selection, and static open-state cues.

**Source-drift stop:** stop if cited tokens, `open` signature, animation class, popover rules, design authority, or discovered presence/focus contract differ materially before editing.

### Plan B — Tokenized toast entry without layout-property motion
**Addresses:** F2, F4.

**Exact path/current excerpt**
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
**Target/conventions:** brief causal entry using `--duration-fast` and `--ease-responsive`; proposed travel is 8px toward the final position, not the current 24px. Final positioning belongs to normal styles, not animation fill.

**Ordered steps**
1. Inspect positioning, stack/reflow rules, dismissal styles, and transform ownership. Verify whether `top: 0` currently supplies required final geometry.
2. Establish that same final geometry in normal styles where necessary; replace `top` keyframes with `translateY(-8px)` to `translateY(0)` plus opacity 0→1.
3. Reuse an existing inner motion layer if an outer transform owns positioning. If no safe layer exists, stop and explicitly scope the required markup change rather than overwriting transforms.
4. Apply the fast duration/responsive easing tokens. Remove `forwards` once normal styles express the final visible state; avoid entry replay on content updates.
5. Add the Reduced Motion branch; retain existing dismissal and announcement timing.

**Hard boundaries:** modify `src/components/toast.css` only unless separately authorized. Do not change notification lifetime, queue ordering, announcement semantics, dismissal controls, or global token values.

**Mechanical checks:** run discovered CSS lint/build and relevant tests; assert no `top` animation remains, tokens resolve, final opacity/geometry are defined, and reduced rules override entry travel without affecting stack positioning.

**Runtime/feel checks—future:** exercise single and burst arrivals, long text, stacked toasts, dismissal during entry, and rerenders. Inspect geometry before/after animation and focus visibility on actionable toasts. Trace before claiming any performance improvement.

**Reduced Motion:** opacity-only entry at 80ms; no animated displacement. Keep the message, action, dismissal affordance, and existing announcement behavior available immediately.

**Source-drift stop:** stop if the keyframes are shared with other surfaces, cited rules/tokens changed, or positioning/dismissal ownership contradicts the assumed isolated entry effect.

### Plan C — Drag continuity before settle tuning
**Addresses:** F2, F5.

**Exact path/current excerpts**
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
**Target/conventions:** pointer tracking remains 1:1, preserves grab offset, and can interrupt settling without jumping. Keep `nearestSlot(currentY)` semantics. Use `--duration-fast` as the proposed settle duration through the existing supported token bridge; do not duplicate 160 as an unexplained JS literal.

**Ordered steps**
1. Inspect pointer-down/capture/cancel handlers, the `--drag-y` consumer, `currentY` ownership, slot coordinate space, and the actual `animateTo` signature—including cancellation, position sampling, easing, and velocity support.
2. Establish one coordinate system in CSS pixels: convert viewport `clientY` using queue geometry, scrolling, and captured grab offset. Keep the release position synchronous with the latest pointer sample; do not animate pointer-following updates.
3. On re-grab, sample the presented position, cancel the active settle, and begin tracking from that position. Maintain capture through out-of-bounds movement; handle pointer cancellation/unmount without committing an unintended reorder.
4. Measure release velocity from recent monotonic samples in CSS px/s. Preserve nearest-current-position targeting; feed bounded velocity into settlement only through verified API support and units. If unsupported, stop for an explicit API decision rather than inventing parameters.
5. Once continuity is established, use the fast token and responsive easing if supported by the existing duration-based primitive; retain immediate input availability. Prevent stale completion callbacks from committing a superseded reorder.
6. For a separately authorized momentum experiment only: compute `clamp(currentY + velocity × horizonSeconds, minSlot, maxSlot)` before nearest-slot selection. Do not ship that targeting change in this plan.

**Hard boundaries:** no dependency addition, spring migration, automatic momentum targeting, queue-data redesign, or changes to reorder eligibility. Do not add frame throttling solely from suspicion; measure first. Scope any missing keyboard-reorder capability separately.

**Mechanical checks:** run discovered typecheck/lint/reorder tests; cover coordinate conversion with scrolling, final-sample freshness, nearest-slot selection, cancellation, re-grab, stale completion prevention, and preference changes. Confirm token-to-API units.

**Runtime/feel checks—future:** grab at different offsets; drag outside bounds; release near slot boundaries; re-grab mid-settle; scroll during drag; cancel; repeat with keyboard reordering where supported. Record tracking and frame behavior before making smoothness claims.

**Reduced Motion:** retain direct pointer-following feedback; remove autonomous settle travel and commit immediately to the selected slot. Preserve insertion indication, visible keyboard focus, and existing reorder announcements. Preference changes during settlement cancel travel and resolve the pending target once.

**Source-drift stop:** stop if handlers, `--drag-y` semantics, `currentY` coordinates, nearest-slot contract, token bridge, or `animateTo` capabilities differ from the established prerequisites.

## 4. Execution order and unverified states

1. **Resolve Plan C’s correctness/API gates first**; this is investigation, not evidence that dragging is broken.
2. **Implement Plan A**, prioritizing keyboard throughput and hidden-state correctness.
3. **Implement Plan B**, then complete Plan C once its ownership/API decisions are settled.
4. Validate each plan independently in normal and Reduced Motion modes; revert that plan’s changes if its state, focus, or targeting contract regresses.

**Explicitly unverified:** effective cascade and global Reduced Motion coverage; palette keyframes/mounting/focus; popover placement/origin; toast positioning, stacking, announcements and lifetime; drag capture, coordinates, velocity, cancellation and keyboard alternatives; all timing feel, computed styles, frame pacing, browser compatibility, and accessibility-tree behavior. No files were edited or plans written to disk.


## Output C

## 1. Recon summary

- **Stack signals:** React-style TSX, CSS transitions/keyframes, an arbitrary-value animation utility, and imperative pointer handlers. Utility framework, animation engine, and positioning library are **not established**.
- **Motion locations:** shared tokens and popover rules in `src/styles/motion.css`; palette animation in `src/components/CommandPalette.tsx`; toast keyframes in `src/components/toast.css`; drag/release logic in `src/components/SortableQueue.tsx`.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. `src/components/Button.css` demonstrates property-specific transitions, subtle press feedback, and an 80ms Reduced Motion override. Preserve that correct local precedent.
- **Product personality:** restrained, crisp, continuity-focused. Immediate keyboard response matters more than decorative entrances.
- **Frequency map — hypotheses, not measurements:** palette and button interactions likely frequent; popovers likely repeated; toast frequency depends on workload; sorting frequency is unknown.
- **Evidence level:** supplied excerpts only. `DESIGN.md` requirements are provided context, not an inspected document. No runtime behavior or accessibility outcome has been verified.

## 2. Vetted priorities

Priority reflects likely leverage, not a claim of observed breakage.

| # | Priority | Location | Supported finding | Recommended response |
|---|---|---|---|---|
| 1 | P1 | `src/components/CommandPalette.tsx` | Unconditional class declares a 420ms ease-in animation; `open` only sets an attribute in this excerpt. Actual keyframes and visibility rules are absent. | Remove palette entrance animation; preserve immediate visibility, focus, and keyboard feedback. |
| 2 | P1 | `src/styles/motion.css` | `.popover` uses `transition: all 360ms ease-in`, bypassing available semantic tokens and allowing unintended properties to transition. | Allowlist necessary properties; use 160ms responsive timing. |
| 3 | P2 | `src/components/toast.css` | Entrance animates `top` over 500ms with ease-in. `top` is layout-affecting when applicable; actual positioning and frame cost are unknown. | Replace animated `top` with transform/opacity; shorten to tokenized timing. |
| 4 | P2 | `src/components/SortableQueue.tsx` | Release requests a fixed 400ms animation. Pointer coordinates are written to a custom property, but its consumer, coordinate system, and cancellation semantics are absent. | Inspect those contracts, then make settling short, interruptible, and coordinate-consistent. |
| 5 | P2 | All four surfaces above | No Reduced Motion treatment appears in these excerpts; the button has one. This is a coverage question, **not proof of global absence**. | Verify inherited handling and add local paths where needed, retaining state and focus feedback. |

`transform-origin: center` is **not independently a confirmed defect**: its relevance depends on whether the popover scales and how it is anchored. No additive animation is justified by this evidence.

## 3. Implementation plans

### Plan 1 — Make command-palette operation immediate

**Scope/current evidence — `src/components/CommandPalette.tsx`:**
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

**Target behavior:** opening, closing, and result navigation have no decorative animation or animation-completion gate. Preserve existing visibility and focus behavior; removing animation must not leave a closed palette visible or interactive.

**Project conventions:** follow the supplied `DESIGN.md` requirements for crisp motion and visible focus. Shared motion tokens remain authoritative; do not replace 420ms with a new bespoke timing. Instant operation needs no token.

**Ordered steps**
1. Inspect this component’s full implementation, `palette` keyframes, `[data-open]` selectors, and its existing visibility/focus owner.
2. Establish whether animation fill currently supplies required visibility or transform state. If so, move that state to the existing open/closed mechanism before removal.
3. Remove `className="animate-[palette_420ms_ease-in_both]"`; retain `data-open={open}`, content, and semantic behavior.
4. Remove a `palette` keyframe definition only if its exact path and lack of other consumers are confirmed; otherwise leave it untouched.

**Hard boundaries:** no result stagger, replacement fade, dependency, search changes, or focus-management rewrite. Changes outside the named file require a confirmed owning rule and explicit scope approval.

**Mechanical checks:** verify the arbitrary animation class is absent; test open and closed rendering through the existing test setup. Verify focus calls and visibility updates do not wait for animation events. Run existing configured typecheck/lint/tests; command names are not supplied.

**Runtime/feel checks — to perform:** repeatedly open/type/navigate/select/Escape using the keyboard; verify immediate typing, visible focus, focus restoration, and no hidden focusable palette. Check pointer opening too.

**Reduced Motion:** same instant state changes; retain result selection, loading/error feedback, and focus indication.

**Source-drift stop:** stop if the excerpt no longer matches, keyframes carry unexplained functional state, or visibility/focus ownership cannot be established. Do not infer missing behavior from `data-open` alone.

### Plan 2 — Normalize popover and toast feedback

**Scope/current evidence — `src/styles/motion.css`:**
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

**Scope/current evidence — `src/components/toast.css`:**
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}
.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target behavior**
- Popover: transition only the properties its states actually change, restricted to opacity and, if already used, transform; **160ms** with `var(--ease-responsive)`.
- Toast: entrance from `translateY(-24px)`/opacity `0` to `translateY(0)`/opacity `1`, using **`var(--duration-fast)`** and **`var(--ease-responsive)`**. Keep its existing final layout position.
- Avoid new scale effects, stagger, or exit delays. Reuse existing lifecycle handling rather than inventing a second one.

**Project conventions:** reuse tokens from `src/styles/motion.css` unchanged. Match the explicit-property style of `src/components/Button.css`; its Reduced Motion duration is **80ms**.

**Ordered steps**
1. Inspect popover open/closed selectors, positioning transforms, toast positioning/stacking rules, animation consumers, and global Reduced Motion overrides.
2. Replace popover `all` with explicit opacity/transform transitions at the values above; omit transform if it is not animated. Never transition a positioning transform unintentionally.
3. Keep the current origin unless an existing scale and trigger-placement contract establish the correct anchor. Use only the positioning system’s confirmed origin metadata; do not invent a library variable.
4. Replace toast keyframe `top` changes with the specified translation, preserving the final static layout formerly reached at `top: 0`.
5. Compose with existing transforms safely. If positioning owns the same transform, stop for an approved ownership solution rather than overwriting it.
6. Retain the entrance keyframe for a confirmed one-shot mount. If existing lifecycle state supports reversal, use its state-driven transition instead; do not add lifecycle machinery without evidence.
7. Add local Reduced Motion rules only where equivalent global handling is absent.

**Hard boundaries:** only the two named files by default; no shared-token retuning, button changes, new dependency, positioning rewrite, toast lifetime changes, or live-region changes.

**Mechanical checks:** confirm `.popover` has no `transition: all`; toast keyframes contain no `top` animation; normal durations/easing reference existing tokens. Check selector precedence and transform composition. Run configured CSS validation and existing component tests.

**Runtime/feel checks — to perform:** rapidly reopen popovers; check dismissal, clipping, focus, and anchor continuity at different placements. Trigger multiple toasts and dismiss during entry; inspect stacking and layout at normal speed and slow playback. Profile before asserting a performance gain.

**Reduced Motion:** popover opacity-only transition at **80ms**; suppress entrance scale/translation without removing positioning transforms. Toast opacity-only entrance at **80ms**, with no animated translation. Preserve content, dismissal, and announcement behavior.

**Source-drift stop:** stop if excerpts differ materially, consumers depend on the old animation name/events, visibility relies on fill state, or positioning/stacking transforms cannot be safely separated.

### Plan 3 — Make queue settling interruptible without changing sorting semantics

**Scope/current evidence — `src/components/SortableQueue.tsx`:**
```tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}
function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

**Target behavior:** direct manipulation tracks the grabbed item without easing. Release settles to the existing nearest slot within **160ms**, using the existing responsive curve. Re-grabbing cancels settling and starts from the displayed position. No bounce or new momentum-based destination selection.

**Project conventions:** `--duration-fast` is **160ms** and `--ease-responsive` is **`cubic-bezier(0.23, 1, 0.32, 1)`**. Use the existing JS token bridge if available; otherwise resolve those CSS tokens through the established configuration layer, not a new parallel motion scale.

**Ordered steps**
1. Trace `--drag-y`, `currentY`, `nearestSlot`, pointer-down/cancel handling, and `animateTo`. Establish duration units, cancellation support, and transform ownership.
2. Verify pointer coordinates and slot coordinates share a space, including scroll offsets and grab offset. Fix only confirmed mismatches; the excerpt does not prove a jump.
3. Ensure release uses the latest pointer position rather than a potentially stale render value, while preserving current destination selection.
4. Replace the 400-duration settle with the token-resolved 160ms responsive settle using the helper’s confirmed API. Do not assume its easing or cancellation option names.
5. On re-grab, cancel the active settle and seed drag state from the current displayed position before further pointer movement. Maintain existing pointer capture/cancel cleanup.
6. Respect Reduced Motion in the JS settle path, including preference changes during an active settle.

**Hard boundaries:** no dependency, spring-engine migration, reorder algorithm change, CSS-variable removal without consumer evidence, or new keyboard interaction model. If the helper lacks required capabilities, stop and propose a separately scoped change at its confirmed path.

**Mechanical checks:** existing tests should cover latest-position release, same-slot release, cancellation, re-grab mid-settle, scroll-coordinate consistency, and Reduced Motion. Check no callback from a canceled settle overwrites a newer drag. Run configured typecheck/lint/tests.

**Runtime/feel checks — to perform:** drag slowly and quickly, release between slots, re-grab mid-settle, scroll during dragging, and cancel a drag. Verify no jump, delayed pointer following, stale settle, or lost focus; also test the existing keyboard reorder path.

**Reduced Motion:** retain direct pointer tracking; snap to the destination on release without animated travel. Preserve existing destination/selection styling, visible focus, and reorder announcements. Do not introduce movement to communicate completion.

**Source-drift stop:** stop if the excerpt differs, units or coordinate ownership remain ambiguous, token access is unavailable, or safe cancellation requires edits beyond the confirmed scope.

## 4. Execution order and unverified states

1. **Plan 1:** highest likely throughput benefit and smallest intended change.
2. **Plan 2:** align shared feedback with existing tokens; validate each surface separately.
3. **Plan 3:** inspect contracts first, then implement; uncertainty is greatest here.

**Explicitly unverified:** actual interaction frequency; generated animation CSS; palette keyframes and visibility; focus/accessibility semantics; inherited Reduced Motion rules; popover anchoring; toast positioning and stacking; drag coordinates and cancellation; browser support; computed styles; frame costs; perceived responsiveness. All runtime checks above are future acceptance work, not completed validation. No files were edited or plans written to disk.
