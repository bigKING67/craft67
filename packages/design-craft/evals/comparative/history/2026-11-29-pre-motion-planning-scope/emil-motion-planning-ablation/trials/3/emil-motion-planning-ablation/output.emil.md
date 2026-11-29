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
