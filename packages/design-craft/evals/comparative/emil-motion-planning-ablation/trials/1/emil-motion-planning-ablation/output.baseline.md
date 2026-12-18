# Motion-system audit and implementation roadmap

## 1. Recon summary

| Dimension | Observation |
|---|---|
| Stack signals | React-style TSX, CSS custom properties, CSS transitions/keyframes, an arbitrary-value animation utility, and imperative pointer-driven animation. The utility compiler and animation engine are unconfirmed. |
| Motion ownership | Shared tokens and popover rules in `src/styles/motion.css`; component-local motion in TSX and CSS; queue movement controlled through imperative event handlers. |
| Existing conventions | `--duration-fast` (160ms), `--duration-panel` (240ms), `--ease-responsive` (responsive ease-out curve), property-specific transitions, and an 80ms Reduced Motion precedent. |
| Product personality | Quiet, precise, work-oriented. Motion should explain state changes, not advertise the interface. Immediate input response takes priority over visual flourish. |
| Design authority | Reuse semantic tokens, preserve visible focus, provide equivalent Reduced Motion feedback, and favor crisp interactions. |
| Evidence level | Static excerpts only. Declarations and handler structure are observable; rendered behavior, timing, performance, accessibility, and perceived quality are unverified. |

### Frequency map

Expected exposure based on the product context, not measured usage:

| Surface | Expected frequency | Motion policy |
|---|---|---|
| Command palette | Very high for keyboard-heavy operators | Immediate availability; minimal entrance; interruptible dismissal. |
| Popovers | High, repeated throughout workflows | Short, locally anchored state changes. |
| Buttons | Very high | Preserve existing restrained feedback. |
| Toasts | Event-driven, potentially bursty | Quick acknowledgment without competing for attention. |
| Queue sorting | Task-dependent; continuous during manipulation | Direct tracking during drag, short settlement after release. |

**Motion budget:** use 160ms for routine feedback and 240ms only where a larger spatial change warrants it. Treat durations as visual budgets, never as input or state-update delays.

## 2. Vetted priority table

Priorities reflect expected exposure, potential disruption, and strength of static evidence—not measured severity.

| Priority | Finding | Static evidence | Recommended action |
|---|---|---|---|
| P1 | Palette motion is long and not visibly tied to open state | Unconditional `palette_420ms_ease-in_both` class alongside `data-open={open}`. Keyframes and lifecycle are absent. | Make presentation state-driven, responsive, and interruptible. |
| P1 | Popover transition is overly broad and slow for repeated use | `transition: all 360ms ease-in` and fixed center origin. | Restrict animated properties, reuse tokens, and anchor to placement where supported. |
| P1 | Reduced Motion coverage needs reconciliation | Only the button excerpt explicitly handles the preference. Global overrides are unknown. | Establish equivalent feedback for each changed surface; inspect existing overrides first. |
| P2 | Queue release uses a fixed 400ms settlement | Pointer movement writes a custom property; release calls `animateTo` after changing drag state. | Verify coordinate and animation ownership; shorten and make settlement interruptible. |
| P2 | Toast entrance combines a positional property with a long ease-in | `top: -24px → 0`, opacity, and `500ms ease-in forwards`. | Prefer a small transform/opacity entrance with stable resting styles. |

The button is a **preserve-and-reference** case, not a remediation target. There is insufficient evidence to assert dropped frames, focus loss, broken dismissal, or actual motion-preference violations.

## 3. Implementation plans

### Plan A — State-driven command palette and popovers

**Priority:** P1 · **Scope:** frequent, transient interactive surfaces

**Current excerpts**

`src/styles/motion.css`
```css
.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

`src/components/CommandPalette.tsx`
```tsx
<div
  data-open={open}
  className="animate-[palette_420ms_ease-in_both]"
>
  <SearchResults />
</div>
```

**Target behavior**

- Palette: immediately usable on open; fade from transparent with at most 4px of vertical travel. Default to 160ms responsive easing.
- Popovers: transition opacity and, where safe, a subtle transform over 160ms. Origin should correspond to the trigger-facing edge when placement information exists.
- Closing should feel no slower than opening. Rapid reversals should respond to the latest state without waiting for an animation to finish.

**Conventions:** use `--duration-fast` and `--ease-responsive`; reserve `--duration-panel` for a demonstrably larger panel transition. Follow the button’s explicit-property approach.

**Ordered steps**

1. Locate the palette keyframes, generated utility, mount/unmount owner, open/closed styles, focus management, and any global motion overrides.
2. Identify whether popover positioning already owns `transform` and whether placement metadata or an origin variable is available.
3. Replace the unconditional palette animation utility with a stable component selector and explicit open/closed presentation states using the existing `data-open` attribute.
4. Implement transitions between supported states. If mounted only when open, use a compatible entry mechanism; do not introduce delayed unmounting merely to obtain an exit animation.
5. Replace popover `all` with an explicit property list. Use placement-aware origin if available; otherwise prefer opacity-only motion over speculative geometry.
6. Add scoped Reduced Motion rules and verify that semantic visibility remains controlled independently of animation completion.

**Hard boundaries:** no changes to keyboard shortcuts, focus trapping/restoration, search behavior, overlay positioning, or dismissal semantics. Never use opacity alone to make closed interactive content inaccessible. Do not overwrite positioning transforms.

**Mechanical checks:** type-check and build; confirm selectors match rendered state values; verify the old palette utility and broad popover transition are removed from these targets; check for conflicting animations, fill modes, and transform ownership.

**Runtime/feel checks:** repeatedly open, type immediately, navigate results, dismiss with Escape, and reopen mid-transition. Confirm visible focus, correct focus return, no stale interactive layer, and stable popover attachment across supported placements.

**Reduced Motion:** remove spatial travel and scaling; use an 80ms-or-shorter opacity change or immediate visibility. Preserve focus indication and open/closed feedback.

**Source-drift stop:** stop and reassess if the actual palette lifecycle, animation definition, popover positioning contract, or global motion rules differ from these assumptions. Do not invent missing lifecycle APIs.

---

### Plan B — Quiet, layout-independent toast entrance

**Priority:** P2 · **Scope:** notification presentation

**Current excerpt — `src/components/toast.css`**
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target behavior:** acknowledge an event promptly with a restrained 4–8px entrance and opacity change over 160ms. Resting placement should belong to normal component styles, not depend on retained animation values.

**Conventions:** use `--duration-fast` and `--ease-responsive`; keep component-specific keyframes local. Avoid new global tokens for a single displacement.

**Ordered steps**

1. Inspect toast positioning, stacking, dismissal, swipe behavior, and transform ownership. Determine whether `top: 0` is currently required for resting placement.
2. Establish the correct visible resting state outside the keyframes, preserving the existing positioning contract.
3. Replace animated `top` with a small translation toward the resting position and an opacity transition. Use opacity only if translation would conflict with another owner.
4. Replace `500ms ease-in` with the existing fast duration and responsive easing. Remove reliance on `forwards` once resting styles are explicit.
5. Add a scoped Reduced Motion override with a guaranteed visible final state.

**Hard boundaries:** do not alter notification content, live-region semantics, timeout duration, dismissal behavior, stack ordering, or placement. Do not introduce persistent `will-change` declarations.

**Mechanical checks:** build CSS; confirm the entrance no longer animates `top`; verify the resting state remains visible with animation disabled; inspect competing transforms and keyframe-name collisions.

**Runtime/feel checks:** trigger individual and burst notifications, dismiss during entry, and exercise supported stack positions. Check for jumps, overlap, excessive attention capture, and interference with active keyboard work. Profile only if performance claims are needed.

**Reduced Motion:** remove translation; use an 80ms-or-shorter fade or immediate appearance. Preserve the notification, its readable duration, and dismissal controls.

**Source-drift stop:** stop if another mechanism controls the same transform, `top` participates in dynamic stacking, or completion events depend on the existing keyframe timing. Resolve ownership before changing the animation.

---

### Plan C — Direct queue manipulation and interruptible settlement

**Priority:** P2 · **Scope:** pointer tracking and release animation

**Current excerpt — `src/components/SortableQueue.tsx`**
```tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}

function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

**Target behavior:** preserve direct manipulation while dragging. On release, settle to the correct slot with a short, non-oscillating response, normally within the 160ms fast budget. A new drag must take control immediately.

**Conventions:** retain the existing imperative interaction model. Reuse the semantic timing and easing values through a verified CSS-to-JavaScript integration or existing motion configuration.

**Ordered steps**

1. Trace `--drag-y` consumption, `currentY` updates, coordinate spaces, grab offset, scrolling, slot calculation, and the implementation of `animateTo`.
2. Verify that pointer movement is not unintentionally eased and that the release coordinate represents the latest relevant pointer position.
3. Ensure drag and settlement have one visual-position owner at a time. Cancel or supersede prior settlement when a new drag begins.
4. Capture the release position and target before any state change that could invalidate them. Preserve the existing logical reorder contract.
5. Replace the fixed 400 duration with the fast semantic budget using the animation engine’s verified units and easing format. Avoid animation when already aligned.
6. Handle Reduced Motion, interruption, cancellation, and cleanup without making reorder correctness depend on animation completion.

**Hard boundaries:** no new animation dependency, spring system, speculative pointer-event throttling, or rewrite of sorting semantics. Do not assume `clientY`, `currentY`, and slot coordinates share a coordinate space. Preserve existing keyboard reordering and focus behavior.

**Mechanical checks:** type-check; test target selection, latest-coordinate handling, cancellation, repeated release, and zero-distance settlement. Verify duration units, preference handling, and cleanup of obsolete callbacks.

**Runtime/feel checks:** exercise slow and fast drags, reversal, release near slot boundaries, scrolling where supported, immediate re-grab, and pointer cancellation. Check for jumps, lag, stale settlement, and disagreement between visual and logical order.

**Reduced Motion:** retain user-controlled direct tracking; snap to the committed slot without autonomous travel. Preserve existing selection, insertion, and reorder confirmation feedback.

**Source-drift stop:** stop if the animation engine, coordinate model, cancellation mechanism, or reorder-commit lifecycle cannot be established. Do not mechanically substitute `160` for `400` without verifying the API.

## 4. Recommended execution order

1. **Verify shared contracts first:** token availability, global Reduced Motion rules, component lifecycles, and animation ownership.
2. **Implement Plan A:** highest expected interaction frequency and greatest potential benefit to keyboard throughput.
3. **Implement Plan B:** contained CSS improvement with a relatively small change surface.
4. **Implement Plan C:** address the more state-sensitive interaction after confirming its coordinate and cancellation contracts.
5. **Run a cross-surface acceptance pass:** normal and reduced preferences, rapid interruption, keyboard-only operation, visible focus, and repeated workflows.

**Explicitly unverified:** actual rendered animations, utility generation, computed styles, mounting behavior, placement metadata, focus and accessibility-tree behavior, animation-engine semantics, frame performance, device behavior, and user-perceived responsiveness. All checks above are proposed acceptance criteria, not completed validation. No files were changed.
