## 1. Recon summary

- **Stack signals:** React-style TSX, CSS transitions/keyframes, and a utility-style arbitrary animation class. The utility compiler and `animateTo` implementation are unknown; no motion library is established.
- **Motion locations:** shared tokens and popover rules in `src/styles/motion.css`; palette animation in `src/components/CommandPalette.tsx`; toast keyframes in `src/components/toast.css`; gesture logic in `src/components/SortableQueue.tsx`.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. `src/components/Button.css` demonstrates explicit-property transitions, restrained press feedback, and an 80ms Reduced Motion override. Preserve it.
- **Authority/personality:** `DESIGN.md` requires crisp, token-based motion, visible focus, and preserved feedback under Reduced Motion. This console needs immediate keyboard response and quiet state continuity—not decorative entrances.
- **Frequency map — inferred, not measured:** palette and buttons are likely high-frequency; popovers recurring; toast frequency workload-dependent; sorting task-dependent, with continuous updates during each drag.
- **Evidence level:** static excerpts only. Declarations are confirmed; effective styles, mounting behavior, timing experienced by users, rendering cost, and accessibility behavior are not.

## 2. Vetted priorities

Priority reflects expected leverage, not measured runtime severity. Locations use selectors/functions because file line numbers were not supplied.

| Priority | Location | Confirmed evidence and bounded concern | Recommendation |
|---|---|---|---|
| P1 | `src/components/CommandPalette.tsx` — root class | Declares `palette_420ms_ease-in_both`, without an animation condition tied to `open`. Effective keyframes and replay behavior are unknown. A long entrance is a poor fit for frequent keyboard access. | Remove palette motion; keep state and focus changes immediate. Plan 1. |
| P1 | `src/styles/motion.css` — `.popover` | `transition: all 360ms ease-in` bypasses available tokens and can animate unintended changed properties. Actual affected properties are unknown. | Explicit property list, 160ms responsive easing. Plan 1. |
| P2 | `src/components/toast.css` — `toast-enter` | Animates `top` for 500ms with `ease-in`. Positional rendering work depends on positioning; dropped frames are not established. | Use transform/opacity and 240ms responsive easing. Plan 2. |
| P2 | `src/components/SortableQueue.tsx` — pointer handlers | Writes viewport `clientY` to a CSS variable and requests a 400-duration settle. Units, consumers, coordinate conversion, cancellation, and velocity handling are unseen. | Trace ownership first; ensure direct tracking and interruptible settling. Plan 3. |
| P2 | Palette, popover, toast, queue excerpts | No Reduced Motion branches are shown for these surfaces. This does **not** establish their absence elsewhere. | Verify existing coverage, then implement scoped equivalents in each plan. |

**Not promoted to findings:** centered popover origin is only wrong if an anchored surface actually scales; inherited-variable fan-out requires inspecting consumers; missing focus behavior cannot be inferred from these excerpts. No additive animation is justified by the supplied evidence.

## 3. Implementation plans

### Plan 1 — Make command access immediate; constrain popover transitions

**Scope/current excerpts**

`src/components/CommandPalette.tsx`:
```tsx
<div
  data-open={open}
  className="animate-[palette_420ms_ease-in_both]"
>
  <SearchResults />
</div>
```

`src/styles/motion.css`:
```css
.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

**Target and conventions**
- Palette opens/closes without decorative animation, regardless of input modality; typing, navigation, and focus never wait for motion.
- Popovers retain existing endpoint geometry but transition only opacity and any verified, motion-owned transform.
- Follow `src/components/Button.css`: explicit properties with `var(--duration-fast)` and `var(--ease-responsive)`—160ms and `cubic-bezier(0.23, 1, 0.32, 1)`.
- No token renaming or changes to the 240ms panel token.

**Ordered steps**
1. Inspect palette keyframes, state selectors, focus ownership, and animation-event dependencies. Inspect popover positioning and transform ownership before editing.
2. Remove the palette animation class. Preserve `data-open`, children, visibility semantics, focus entry/restoration, and search state. Do not delete shared keyframes without proving they are unused.
3. Replace `.popover`’s transition with `opacity var(--duration-fast) var(--ease-responsive)`. Add `transform var(--duration-fast) var(--ease-responsive)` only if that transform belongs to the entrance—not positioning.
4. Keep current endpoints. If scaling is confirmed on a trigger-anchored popover, use the positioning system’s verified origin value; otherwise leave origin unchanged. Do not guess a library-specific variable.
5. Under `prefers-reduced-motion: reduce`, use opacity-only transition at 80ms with the responsive easing; remove decorative scale/translation from state endpoints while preserving positioning transforms.

**Hard boundaries**
- No new dependency, search behavior changes, result staggering, focus-ring changes, or delayed unmounting.
- Do not manufacture an exit animation or fix unrelated overlay semantics within this plan.

**Mechanical checks**
- Verify the palette animation class and `.popover`’s `transition: all` are gone.
- Inspect generated styles for token resolution, explicit property lists, and Reduced Motion overrides.
- Use existing project typecheck/lint/test scripts after discovering their actual names; add checks for immediate palette state and existing focus behavior.

**Runtime/feel checks — to perform**
- Repeated shortcut open/type/Escape/reopen: no entrance replay, missed keystrokes, or delayed focus restoration.
- Rapid popover reversal and placement flips: no snap from an old endpoint, positioning drift, or animated layout changes; inspect at normal and slow playback.
- Reduced Motion: palette remains immediate; popover feedback remains visible without decorative movement.

**Source-drift stop:** stop if excerpts differ materially, lifecycle depends on animation completion, or positioning and entrance transforms cannot be separated within these files. Report the exact additional owner/path before expanding scope.

### Plan 2 — Shorten toast arrival without moving layout geometry

**Scope/current excerpt — `src/components/toast.css`**
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}
.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target and conventions**
- Preserve the existing 24px arrival direction, replacing animated `top` with `translateY`.
- Use `var(--duration-panel)`—240ms—and `var(--ease-responsive)`—`cubic-bezier(0.23, 1, 0.32, 1)`.
- Follow `src/components/Button.css`’s scoped Reduced Motion pattern with 80ms opacity-only feedback.
- Retain one-shot keyframes only if this is genuinely an independent arrival, not the driver of stacking or dismissal.

**Ordered steps**
1. Inspect toast positioning, base `top`, transform ownership, mount identity, dismissal, and stacking behavior. Confirm entrance completion is not a timer or lifecycle dependency.
2. Make the existing final `top: 0` geometry static where applicable; remove `top` from keyframes.
3. Set entrance endpoints to `transform: translateY(-24px); opacity: 0` and `transform: translateY(0); opacity: 1`.
4. Set `.toast` animation to `toast-enter var(--duration-panel) var(--ease-responsive) forwards`.
5. Add a separate opacity-only keyframe under the existing naming convention. Select it in the Reduced Motion query with duration 80ms; keep final placement identical.

**Hard boundaries**
- No toast lifetime, queue ordering, announcement, dismissal, or content changes.
- Do not overwrite an existing stacking/drag transform or add a wrapper without approval.
- No blanket `animation: none` that leaves initial opacity hidden.

**Mechanical checks**
- Confirm no positional properties remain in `toast-enter`; duration/easing use the existing tokens.
- Verify opacity reaches 1 in both preference modes and persistent fill does not override later dismissal/stacking styles.
- Run discovered stylesheet lint/build checks and existing toast tests; confirm timer and announcement behavior is unchanged.

**Runtime/feel checks — to perform**
- Single arrival, burst arrivals, multiline content, and dismissal during entry: readable immediately, stable stacking, no replay on content update.
- Inspect at slow playback for geometry shifts, then normal speed for unobtrusive arrival.
- Reduced Motion: no slide; 80ms fade preserves arrival feedback and final visibility.

**Source-drift stop:** stop if transforms already belong to stacking/gestures, entry can be reversed on the same node, or completion events control lifecycle. Those cases need a lifecycle-aware transition plan and verified component paths—not a CSS-only substitution.

### Plan 3 — Make queue release continuous and re-grabbable

**Scope/current excerpt — `src/components/SortableQueue.tsx`**
```tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}
function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

**Target and conventions**
- Pointer tracking remains immediate and preserves grab offset. Release starts from the displayed position; re-grabbing cancels settling without a jump.
- Preserve `nearestSlot(currentY)` destination semantics: no momentum-based slot selection or extra reorder operations.
- Prefer an existing velocity-aware spring with damping ratio 1 and response 0.4 seconds; this is a proposed tuning target, not a known `animateTo` API or fixed completion time.
- Respect `DESIGN.md`’s crisp feedback and visible focus. CSS feedback should reuse the 160ms/240ms tokens and responsive curve; do not pass CSS strings into an unknown JS API.

**Ordered steps**
1. Trace `animateTo`, `currentY`, `queueRef`, every `--drag-y` consumer, pointer-down/cancel handling, and keyboard reorder behavior. Record coordinate spaces and cancellation/velocity capabilities.
2. Preserve or establish local drag displacement using starting position plus pointer delta, including existing scrolling compensation. Do not replace viewport coordinates blindly if consumers already convert them.
3. Keep updates on the motion-owning item; change variable writes only if tracing confirms unnecessary inheritance or competing writers. Do not assume the variable itself causes a performance problem.
4. On release, sample displayed position and release velocity; retain the existing nearest-slot choice. Replace fixed settling only through a verified cancellable implementation, using the no-bounce target above.
5. On new pointer-down, cancel settling and use the displayed position as the new origin. Handle pointer cancellation and unmount cleanup without duplicate commits.
6. Use the existing Reduced Motion subscription, or a scoped `matchMedia` listener with cleanup: retain direct pointer tracking, settle immediately on release, and preserve selection/focus/order feedback. A preference change during settling must finish at the chosen slot.

**Hard boundaries**
- No new animation dependency or custom physics engine under this plan; unsupported spring capabilities require a separate approved scope.
- No new momentum projection, drag thresholds, ordering rules, or keyboard delays.
- Do not change `setDragging(false)` timing until its styling and state effects are understood.

**Mechanical checks**
- Tests must cover grab offset, coordinate conversion, cancellation, re-grab from displayed position, exactly one reorder commit, and listener/animation cleanup.
- Verify velocity units against the actual animation API; never assume milliseconds, seconds, or normalized velocity.
- Run discovered typecheck/lint/tests; check Reduced Motion before release and when changed during settling.

**Runtime/feel checks — to perform**
- Slow drag, fast release, immediate reverse/re-grab, scrolled queue, and pointer cancellation: no snap, frozen input, unintended slot change, or duplicate commit.
- Check keyboard reorder and visible focus independently.
- Reduced Motion: pointer still tracks directly; release completes immediately with understandable final order.

**Source-drift stop:** this plan is discovery-gated. Stop before edits if animation ownership lies outside the named file, cancellation/velocity support is unavailable, or coordinate conversion remains ambiguous. Report verified paths and required scope rather than inventing APIs.

## 4. Execution order and unverified states

1. **Plan 1:** highest likely daily leverage; palette removal is the smallest change.
2. **Plan 2:** bounded toast correction after positioning/transform checks.
3. **Plan 3:** perform ownership discovery first; implement only after its capability gate passes.

**Explicitly unverified:** effective CSS and utility generation; keyframes and mount/unmount behavior; overlay placement/origins; focus and accessibility-tree behavior; toast stacking/announcements; drag coordinate spaces, capture, cancellation, velocity, and keyboard support; global Reduced Motion coverage; rendering performance and perceived feel.

No files were edited or plans written to disk. No builds, runtime checks, browser/device validation, traces, recordings, or user tests were performed.
