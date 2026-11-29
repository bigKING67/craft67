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
