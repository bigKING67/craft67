## 1. Recon summary

- **Stack signals:** React/TSX, CSS transitions/keyframes, an arbitrary-value animation utility, and imperative pointer handlers. The utility framework and `animateTo` implementation are not identified.
- **Motion locations:** shared tokens and popover styling in `src/styles/motion.css`; palette animation in `src/components/CommandPalette.tsx`; toast keyframes in `src/components/toast.css`; gesture handling in `src/components/SortableQueue.tsx`.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. `src/components/Button.css` correctly uses explicit properties, semantic tokens, subtle press feedback, and an 80ms Reduced Motion override. Preserve it.
- **Product personality:** calm, crisp, workday tooling. Prefer immediate keyboard responses and short causal transitions; avoid decorative entrances, stagger, and bounce.
- **Frequency map — inferred, not measured:** palette and buttons likely high-frequency; popovers recurring; toasts event-driven; queue sorting task-dependent. Actual daily counts are unknown.
- **Evidence level:** supplied static excerpts only. Findings concern declarations and visible control flow—not observed latency, frame drops, focus failures, or complete accessibility behavior. No additional project files were inspected.

## 2. Vetted priorities

Priority reflects likely leverage in this product, not measured runtime severity.

| # | Priority | Location | Supported finding | Recommended action |
|---|---|---|---|---|
| 1 | P1 | `src/components/CommandPalette.tsx` | Declares a 420ms `ease-in` animation on a keyboard-centric surface. The class is unconditional; actual playback depends on unseen keyframes and lifecycle. | Remove palette motion; make open/close and input availability immediate. |
| 2 | P1 | `src/styles/motion.css` | `.popover` uses `transition: all 360ms ease-in`, bypassing existing tokens and potentially transitioning unrelated properties. | Limit transitions to intended visual properties; use the 160ms responsive tokens. |
| 3 | P1 | `src/components/toast.css` | Entrance animates `top` for 500ms with `ease-in`. Whether `top` affects layout here depends on unseen positioning. | Replace positional animation with transform/opacity and shorten to 160ms. |
| 4 | P2 | `src/components/SortableQueue.tsx` | Release requests a fixed 400ms settle. The excerpt does not establish cancellation, coordinate conversion, or velocity handling. | Specify a short, interruptible settle and verify the underlying animation contract before implementation. |
| 5 | P2 | Palette, popover, toast, queue excerpts | No local Reduced Motion path is shown for these surfaces; only the button demonstrates one. A global override may exist. | Inspect existing coverage, then provide explicit non-spatial feedback paths without suppressing state or focus. |

**Not promoted to findings:** centered popover origin is wrong only if a trigger-anchored scale is actually used. The custom-property drag write alone does not establish descendant invalidation or a performance defect. There is no evidence supporting additional decorative motion.

## 3. Implementation plans

### Plan A — Make command-palette interaction immediate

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

**Target behavior:** no entrance, exit, or result-row animation for palette interaction. Opening, typing, navigation, selection, and closing must not wait for motion.

**Project conventions:** respect `DESIGN.md` requirements for crisp response, visible focus, and preserved feedback. The token-based button in `src/components/Button.css` remains unchanged; a frequent keyboard surface need not animate simply because tokens exist.

**Ordered steps**
1. Inspect the complete component, its open-state visibility rules, the `palette` keyframes, and existing focus/lifecycle handling.
2. Remove `className="animate-[palette_420ms_ease-in_both]"`; retain `data-open={open}` and `SearchResults`.
3. Ensure existing open/closed visibility does not depend on the removed animation or its fill mode. If it does, stop and obtain a narrowly scoped visibility/lifecycle amendment before editing.
4. Preserve immediate focus entry, focus return, Escape handling, and result updates. Do not add timers or animation-completion dependencies.

**Hard boundaries:** no search, ranking, shortcut, markup, or focus-model redesign. No dependencies. Do not delete shared keyframes without checking all consumers.

**Mechanical checks:** verify the palette utility is absent; inspect remaining palette animation/transition rules; run the project's declared typecheck and relevant tests after discovering their actual commands. Test that closing leaves no interactive hidden palette.

**Runtime/feel checks — to perform:** repeatedly open, type immediately, navigate results, select, and press Escape. Confirm no delayed input, replayed entrance, hidden focus target, or stale result transition; verify focus returns correctly.

**Reduced Motion:** identical immediate behavior. Visible focus, selected-result styling, and open/closed state remain feedback; no replacement fade is required.

**Source-drift stop:** stop if the component differs materially from this excerpt, the animation controls visibility, or focus/unmount logic depends on animation completion. Do not infer missing behavior.

### Plan B — Normalize popover and toast entrances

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

**Current evidence — `src/components/toast.css`:**
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target behavior:** popovers respond over 160ms using explicit properties; toasts enter over 160ms from `translateY(-24px)` to `translateY(0)` with opacity `0 → 1`. No added dismissal delay or decorative scaling.

**Project conventions:** reuse `--duration-fast` and `--ease-responsive` exactly; leave `--duration-panel` unchanged. Follow `src/components/Button.css`'s explicit-property transition and local Reduced Motion pattern, including its established 80ms duration.

**Ordered steps**
1. Inspect popover open/closed states, positioning transforms, toast positioning, and existing Reduced Motion overrides. Confirm shared tokens reach both surfaces.
2. Replace the popover declaration with:
   ```css
   transition: transform var(--duration-fast) var(--ease-responsive),
               opacity var(--duration-fast) var(--ease-responsive);
   ```
   Retain existing endpoints. If only opacity changes, omit `transform`; do not invent movement.
3. Leave `transform-origin: center` unchanged unless inspection confirms trigger-anchored scaling. In that case, use the positioning system's verified origin value; stop for an amendment if none exists.
4. Replace toast keyframe `top` declarations with `transform: translateY(-24px)` and `transform: translateY(0)`. Set animation to `toast-enter var(--duration-fast) var(--ease-responsive) forwards`.
5. Preserve the toast's final static position: if the keyframe currently supplies its only `top: 0`, move that value to its base rule. Do not overwrite another transform or stack-positioning animation.
6. Add local Reduced Motion overrides: popover opacity-only transition at `80ms var(--ease-responsive)` with spatial animation disabled; toast opacity-only keyframes at `80ms var(--ease-responsive)`. Keep static positioning transforms intact.

**Hard boundaries:** only these two files unless an amendment is approved. No positioning-system replacement, new library, toast lifetime changes, or unrelated token/button edits. Retain one-shot toast keyframes only if they are genuinely entrance-only; do not apply them to stack reordering.

**Mechanical checks:** confirm removal of `transition: all`, animated `top`, and the 360/500ms `ease-in` declarations in these rules. Verify Reduced Motion rules win in the cascade. Run declared CSS checks/build and relevant component tests; inspect transform ownership and keyframe consumers.

**Runtime/feel checks — to perform:** open/close popovers rapidly, resize/reposition them, and test keyboard focus. Trigger multiple toasts, dismiss during entry, and check stacking. At normal and slowed playback, confirm no position snap, transform collision, replay on unrelated updates, or blocked interaction.

**Reduced Motion:** no animated spatial change; retain the short opacity response and all messages, actions, and focus indicators. Validate preference changes while surfaces are open.

**Source-drift stop:** stop if either selector/keyframe has materially changed, positioning owns the same transform, existing toast reuse requires retargetable motion, or visibility depends on an unaccounted animation. Revise the plan rather than composing transforms blindly.

### Plan C — Make queue release short and safely interruptible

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

**Target behavior:** direct pointer tracking remains unsmoothed. Release settles from the currently rendered position to the nearest slot over **160ms**, using `cubic-bezier(0.23, 1, 0.32, 1)`, with no bounce. A new drag immediately takes control from the current visual position.

**Project conventions:** derive settle timing/easing from the existing `--duration-fast` and `--ease-responsive` through the project's existing JS/token bridge, if present. Do not introduce parallel timing tokens. Preserve visible focus and existing reorder feedback.

**Ordered steps**
1. Inspect `animateTo`, `currentY`, pointer-down/cancel handlers, the `--drag-y` consumer, coordinate conversion, and reorder commit timing. Establish duration units, easing support, animation ownership, and cancellation semantics.
2. Confirm pointer coordinates and slot coordinates share a coordinate space after scroll and grab-offset handling. Do not change the custom-property write solely on a presumed performance benefit.
3. Replace the 400ms settle with the verified API equivalent of 160ms and the responsive curve. Keep order commitment independent of visual completion; prevent duplicate commits.
4. On a new pointer-down during settlement, capture the current rendered position, cancel the old settle, and initialize the next drag from that position. Prevent stale completion callbacks from overwriting the new drag.
5. Preserve existing pointer capture/cancel cleanup. Add tests for rapid release/re-grab and canceled gestures; do not add velocity or spring behavior without a separately approved interaction change.
6. Use the existing motion-preference subscription. Under Reduced Motion, cancel settlement and place the item directly in its destination; retain direct user-controlled tracking.

**Hard boundaries:** this file only unless review identifies a required helper change and approves its exact path. No new animation dependency, drag-system rewrite, reorder algorithm change, or guessed `animateTo` options. Keyboard reordering must not acquire a new delay.

**Mechanical checks:** test the duration/easing adapter, cancellation, stale callbacks, coordinate consistency, and exactly-once order commitment. Test Reduced Motion at release and during settlement. Run declared typecheck and queue tests.

**Runtime/feel checks — to perform:** drag slowly and quickly, release between slots, re-grab mid-settle, scroll during dragging, and cancel outside the queue. Confirm no pickup jump, old-target pullback, overshoot, or delayed keyboard reorder. Verify destination/focus feedback remains clear with Reduced Motion.

**Reduced Motion:** no automatic settle travel. Final placement, selection/focus, and existing reorder announcements remain immediate; a preference change cancels active automatic motion.

**Source-drift stop:** stop if the excerpt has changed, `animateTo` lacks interruption/easing support, its units cannot be established, coordinates are inconsistent, or shared helpers require edits. Report the missing contract and revise this plan before implementation.

## 4. Execution order and unverified states

1. **Plan A:** highest likely throughput benefit and smallest intended change.
2. **Plan B:** consolidate passive surface motion using existing conventions.
3. **Plan C:** inspect the gesture contract first; implement only after its prerequisites are confirmed.

The plans do not require one another to land. No files were edited and no plans were written to disk.

**Explicitly unverified:** actual animation playback; palette keyframes and mount behavior; computed styles/token availability; popover anchoring; toast positioning, reuse, and stacking; drag coordinate/animation contracts; global Reduced Motion coverage; focus and accessibility semantics; browser support; frame performance; device behavior; user frequency and perceived feel. All runtime checks above are proposed acceptance checks, not completed validation.
