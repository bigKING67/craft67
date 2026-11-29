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
