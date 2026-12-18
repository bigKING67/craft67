# Motion-system audit and implementation roadmap

**Direction:** Make motion a short, responsive acknowledgment of state changes. Keep frequent keyboard actions immediate, preserve spatial continuity where it helps orientation, and remove movement that competes with the operator’s next action.

## 1. Recon summary

| Dimension | Assessment |
|---|---|
| Stack signals | React-style TSX, authored CSS, CSS custom properties, utility-style arbitrary animation syntax, and imperative pointer/animation handling. Exact build tooling and animation libraries are unknown. |
| Motion ownership | Shared tokens and popover rules in `src/styles/motion.css`; component-level animation declarations in `CommandPalette.tsx` and `toast.css`; imperative interaction motion in `SortableQueue.tsx`. |
| Existing conventions | `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. The button establishes explicit property transitions, restrained movement, and an 80ms Reduced Motion precedent. |
| Product personality | Calm, precise, utilitarian. Favor immediate response and predictable settling over expressive entrances, bounce, or decorative anticipation. |
| Frequency map | **Highest expected:** keyboard palette invocation and button feedback. **Frequent:** contextual popovers. **Event-driven:** toast notifications. **Task-dependent:** queue sorting, with continuous input during dragging. These are contextual estimates, not usage measurements. |
| Evidence level | Static excerpts only. Declared properties, durations, and control flow are observable; effective styles, actual motion, lifecycle behavior, performance, and perceived responsiveness are not. |

**Design rule:** Reuse the existing motion vocabulary before introducing new tokens. Treat duration as a budget for visual continuity, never as a prerequisite for accepting input or committing state.

## 2. Vetted priorities

Priority reflects expected interaction frequency, implementation risk, and departure from existing conventions—not measured user impact.

| Priority | Finding | Static evidence | Recommended action |
|---|---|---|---|
| P1 | Palette motion is long and not explicitly coupled to open state | Fixed `420ms ease-in` animation class; `open` only appears in a data attribute in the excerpt. | Make presentation state-driven and interruptible; preserve immediate keyboard access. |
| P1 | Popover transitions are overly broad and slow | `transition: all 360ms ease-in` and centered origin. | Transition only intended properties using shared tokens; align origin with verified placement. |
| P1 | Reduced Motion coverage is not demonstrated across affected surfaces | Only the button excerpt contains a preference-specific rule; queue settling uses a JS duration. | Include explicit preference handling in every change, including imperative motion. |
| P2 | Queue release uses a fixed, comparatively long settle | `animateTo(..., { duration: 400 })` follows drag-state clearing. | Establish release-state ownership and implement a short, interruptible settle. |
| P2 | Toast entrance uses positional animation and prolonged acceleration | `top: -24px → 0` over `500ms ease-in`. | Use a smaller translation and opacity entrance with responsive timing. |

The button is a **preserve**, not a remediation target. No evidence establishes dropped frames, focus loss, incorrect snapping, or a missing application-wide accessibility override.

## 3. Implementation plans

### Plan A — Restore immediate, state-driven command palette feedback

**File:** `src/components/CommandPalette.tsx`  
**Current excerpt:**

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

**Target behavior:** Opening acknowledges the invocation immediately. Use a restrained opacity entrance, optionally with up to 4px of translation, over `--duration-fast` with `--ease-responsive`. Closing should be immediate unless an existing presence mechanism supports a short, interruptible exit without delaying dismissal. Reopening must not wait for an earlier animation.

**Conventions:** Retain `data-open`, existing semantic tokens, visible focus, and the established component styling mechanism. Do not introduce another animation dependency.

**Ordered steps**
1. Locate the `palette` keyframes, applicable `data-open` selectors, component callers, mounting behavior, and focus/dismissal owner.
2. Establish whether the palette remains mounted or is conditionally mounted. Select state transitions for persistent DOM or an entrance animation for mount-driven presentation.
3. Remove the fixed arbitrary animation class. Define the presentation through the existing styling mechanism, explicitly limiting animated properties to opacity and, if justified, transform.
4. Ensure the open state is usable immediately and closed content cannot receive unintended focus or pointer input. Preserve the existing focus trap, restoration, and Escape contracts where present.
5. Make rapid open/close changes supersede unfinished presentation motion. Keep search-result updates independent of palette entrance.

**Hard boundaries:** Do not delay focus, search, selection, or dismissal with timers. Do not redesign search behavior, invent a second visibility state, or remove shared keyframes without checking consumers.

**Mechanical checks:** Verify the old `420ms` class is absent; selectors match actual rendered states; token references resolve through the styling pipeline; existing type, build, and component checks pass. Add state-toggle and keyboard lifecycle coverage using existing test infrastructure.

**Runtime/feel checks:** Invoke repeatedly by keyboard, type during entrance, select immediately, Escape during entrance, and reopen before completion. Confirm uninterrupted typing, visible focus, correct restoration, and no stale visual state.

**Reduced Motion:** Remove translation. Use immediate visibility changes or an opacity-only acknowledgment of at most the existing 80ms precedent. Never defer focus or interactivity.

**Source-drift stop:** Stop and reassess if another component owns animation/presence, the keyframes perform nonvisual state work, or actual mounting and focus contracts differ from the excerpt. Do not layer a second animation controller over existing ownership.

### Plan B — Normalize popover and notification motion

**Files:** `src/styles/motion.css`, `src/components/toast.css`  
**Current excerpts:**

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

**Target behavior:** Popovers respond promptly and appear connected to their trigger. Toasts acknowledge events without demanding sustained attention or moving surrounding content as part of their entrance.

**Conventions:** Preserve the shared token definitions. Use `--duration-fast` and `--ease-responsive` for both surfaces initially. Reserve `--duration-panel` for confirmed larger, spatially meaningful transitions rather than treating it as a universal default.

**Ordered steps**
1. Inventory popover consumers, open/closed selectors, placement metadata, positioning transforms, toast stacking rules, keyframe consumers, and animation-completion listeners.
2. Replace `transition: all` with explicit opacity and, only where already appropriate, transform transitions. Do not introduce scale solely to justify a transform origin.
3. Where scale is used, derive the origin from verified trigger placement or existing positioning metadata. If placement is unavailable, prefer opacity-only feedback over guessed geometry.
4. Replace the toast’s animated `top` with a proposed `translateY(-8px) → translateY(0)` and `opacity: 0 → 1`. Keep the resting position in base styles and preserve any existing transform ownership.
5. Apply shared timing tokens. Remove unnecessary persistent animation fill only after confirming that base styles represent the intended resting state.
6. Add scoped Reduced Motion rules and verify that completion-dependent lifecycle logic remains valid when animation is shortened or removed.

**Hard boundaries:** Do not alter global token values, positioning algorithms, notification lifetime, stacking order, live-region semantics, or focus management. Do not overwrite transforms used for positioning or stack displacement.

**Mechanical checks:** Confirm the affected rules contain no `transition: all`, old hardcoded durations, or animated `top`; verify explicit property lists and token references. Check selector specificity, keyframe references, resting-state equivalence, and existing style/build tests.

**Runtime/feel checks:** Exercise keyboard and pointer opening, rapid dismissal and reopening, edge-of-window placement, successive notifications, multiline toasts, and dismissal during entrance. Confirm stable anchoring, readable content, clear focus, and no residual displacement.

**Reduced Motion:** Remove scale and translation from presentation motion. Use immediate state changes or opacity-only feedback up to 80ms. Preserve positioning transforms, message visibility, dismissal, and announcement behavior.

**Source-drift stop:** Stop the affected component change if positioning and presentation share an inseparable transform, keyframes drive lifecycle events, or shared selectors affect materially different surfaces. Resolve ownership before modifying the rule; the other component can proceed independently.

### Plan C — Separate direct manipulation from queue settling

**File:** `src/components/SortableQueue.tsx`  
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

**Target behavior:** Dragging remains directly coupled to input. On release, commit the intended slot without waiting for a decorative animation, then settle visually using a short responsive transition. A new interaction can interrupt settling without a jump.

**Conventions:** Preserve the existing pointer architecture and animation primitive if suitable. Reuse the fast duration and responsive easing through an established CSS-to-JS token bridge; do not assume `animateTo` accepts CSS values or a particular duration unit.

**Ordered steps**
1. Trace `currentY`, `--drag-y`, coordinate conversion, slot measurement, `setDragging`, reorder persistence, pointer cancellation, and `animateTo` implementation.
2. Establish one authoritative release position in the coordinate system expected by `nearestSlot`. Verify the final pointer sample is included.
3. Keep pointer tracking free from easing and trailing transitions. Preserve the current direct-update path unless profiling later demonstrates a reason to change it.
4. Capture release geometry before drag cleanup can invalidate it. Commit the logical destination through the existing reorder contract, then animate only the residual visual displacement.
5. Target `--duration-fast` equivalent timing with responsive deceleration. Skip zero-distance animation; cancel or supersede an in-flight settle when another interaction starts.
6. Integrate preference handling and cleanup into existing lifecycle utilities. Preserve any keyboard reorder path and its feedback.

**Hard boundaries:** Do not change slot-selection policy, persistence semantics, pointer capture, list order rules, or keyboard commands. Do not add inertia, overshoot, speculative throttling, or per-pointer-move layout measurement.

**Mechanical checks:** Test final-coordinate handling, nearest-slot boundaries, zero-distance release, cancellation, interrupted settling, and exactly-once reorder commits. Verify animation API units, easing compatibility, preference handling, and cleanup on unmount.

**Runtime/feel checks:** Try slow and fast drags, immediate release after movement, reverse direction, repeated grabs during settling, scrolling where supported, and keyboard reorder. Confirm direct tracking, predictable landing, stable focus, and no visible snap-back.

**Reduced Motion:** Preserve direct pointer tracking because it communicates manipulation. Snap residual displacement immediately on release while retaining destination indicators, committed order, focus, and existing non-motion feedback.

**Source-drift stop:** Stop before changing release sequencing if `animateTo` also commits order, `currentY` has an unresolved coordinate contract, or an external drag controller owns settling. Resolve those contracts before selecting an implementation.

## 4. Recommended execution order

1. **Plan A — Command palette:** Address the highest expected keyboard-frequency surface first.
2. **Plan B — Popovers and toasts:** Consolidate declarative motion around existing tokens, checking shared-selector impact before rollout.
3. **Plan C — Sortable queue:** Tackle the more stateful interaction after establishing animation ownership and release semantics.

Include Reduced Motion and interruption checks in each implementation, not as a subsequent cleanup pass. Keep changes independently reversible.

**Explicitly unverified:** Effective CSS and keyframes, mounting and focus behavior, animation API contracts, pointer-coordinate correctness, preference coverage outside the excerpts, actual usage frequency, rendering cost, frame pacing, assistive-technology behavior, and perceived responsiveness. All proposed timings and movement distances are implementation targets pending runtime evaluation, not validated outcomes. No files were modified.
