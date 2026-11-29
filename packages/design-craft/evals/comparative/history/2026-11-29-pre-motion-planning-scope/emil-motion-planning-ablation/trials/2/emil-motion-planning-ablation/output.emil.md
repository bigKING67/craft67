## 1. Recon summary

- **Stack signals:** React-style TSX, CSS transitions/keyframes, an arbitrary animation utility, and imperative pointer handlers. Utility framework and `animateTo` implementation are unidentified.
- **Motion locations:** shared tokens and popover rules in `src/styles/motion.css`; local palette, toast, queue, and button code.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. `src/components/Button.css` correctly uses explicit properties and semantic tokens, with an 80ms Reduced Motion override. Preserve it.
- **Product personality:** quiet, crisp, workday tooling. Favor immediate keyboard response, restrained transient feedback, and continuous direct manipulation—not decorative entrances.
- **Frequency map, inferred rather than measured:** palette and buttons likely frequent; popovers recurring; toasts event-dependent; sorting workflow-dependent. No daily counts are available.
- **Evidence level:** static excerpts only. Findings establish declarations and missing local evidence, not actual latency, dropped frames, broken focus, or globally absent accessibility support.

## 2. Vetted priorities

Priority reflects expected leverage for this product, not measured runtime severity.

| Priority | Location | Supported finding | Recommended action |
|---|---|---|---|
| P1 | `src/components/CommandPalette.tsx` | Unconditional `palette_420ms_ease-in_both` declaration on a keyboard-oriented surface; no animation binding to `open` is shown. Keyframes and mounting behavior are unknown. | Remove wrapper animation; preserve immediate visibility and focus behavior. |
| P1 | `src/styles/motion.css` | `.popover` uses `transition: all 360ms ease-in`, bypassing existing timing conventions and potentially transitioning unrelated properties. | Explicit opacity/transform transitions using fast/responsive tokens. |
| P1 | `src/components/toast.css` | Entry animates `top` over 500ms with `ease-in`. Positional animation can incur layout work; actual cost is unmeasured. | Use a short transform/opacity entry with existing tokens. |
| P2 | `src/components/SortableQueue.tsx` | Release requests a fixed `duration: 400`; cancellation, current-position handoff, and velocity handling are not shown. | Verify the helper, then establish interruption-safe release behavior without changing slot selection. |
| P2 | Palette, popover, toast, queue excerpts | No local Reduced Motion path is shown for these surfaces; only the button demonstrates one. Global coverage is unknown. | Verify the cascade and JS preference handling; add explicit, feedback-preserving paths where needed. |

`transform-origin: center` is **not independently a defect** without evidence of scaling and trigger anchoring. Likewise, `--drag-y` alone does not establish expensive descendant invalidation. Neither warrants a speculative rewrite.

## 3. Implementation plans

### Plan 1 — Make command access immediate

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

**Target:** no timed entrance or exit on the palette wrapper, regardless of input modality. Search, selection, and focus respond without waiting for motion.

**Project conventions:** honor `DESIGN.md`’s crisp motion and visible focus requirements. Existing tokens are 160ms/240ms with `cubic-bezier(0.23, 1, 0.32, 1)`, but this high-frequency surface needs no replacement animation. Leave `src/components/Button.css` unchanged.

**Ordered steps:**
1. Inspect the `palette` keyframes, `data-open` styles, mounting owner, and focus lifecycle before editing. Determine whether animation fill currently supplies essential visibility.
2. Remove `className="animate-[palette_420ms_ease-in_both]"`; retain `data-open`, markup, and `SearchResults`.
3. Preserve the existing open/closed state mechanism. If removing animation exposes a dependency on its final frame, stop and specify the required static state rules before proceeding.
4. Remove a keyframe definition only if its exact location and lack of other consumers are established; otherwise leave it alone.

**Hard boundaries:** no focus-system rewrite, search changes, result stagger, replacement fade, new dependency, or global animation override. Do not assume `data-open` itself hides content.

**Mechanical checks:** confirm the utility is absent; inspect all palette animation selectors and event callbacks; use existing declared typecheck/lint/test scripts. Add or run lifecycle tests proving removal does not alter visibility or focus behavior.

**Runtime/feel checks — future work:** repeatedly open, type, select, Escape, and reopen using the keyboard. Confirm immediate interaction, visible focus, correct return focus, and no closed palette in the tab sequence. Check pointer opening too.

**Reduced Motion:** the same instant state changes apply; feedback remains through visibility, focus, selected-result styling, and content.

**Source-drift stop:** stop if the utility differs, keyframes implement essential state, animation callbacks drive lifecycle, or the visibility/focus owner cannot be established from source.

### Plan 2 — Normalize lightweight overlay feedback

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

**Target:** popover transitions limited to `transform` and `opacity`, at 160ms with the responsive token. Toast entry preserves its existing 24px direction using `translateY(-24px)` → `translateY(0)` plus opacity, at 160ms. No new exit choreography.

**Project conventions:** reuse `--duration-fast` and `--ease-responsive`; retain `--duration-panel` unchanged. Follow `src/components/Button.css`’s explicit-property approach and 80ms Reduced Motion precedent.

**Ordered steps:**
1. Inspect popover state selectors, positioning transforms, toast base positioning, stacking transforms, dismissal behavior, and existing media-query overrides. Confirm token availability.
2. Replace the popover transition with:
   ```css
   transition:
     transform var(--duration-fast) var(--ease-responsive),
     opacity var(--duration-fast) var(--ease-responsive);
   ```
3. Preserve current popover endpoints. Keep center origin unless existing scaling is demonstrably trigger-anchored; then use the positioning system’s documented origin value, not a guessed library variable.
4. Replace toast keyframes with opacity `0` → `1` and transform `translateY(-24px)` → `translateY(0)`; set animation to `toast-enter var(--duration-fast) var(--ease-responsive) both`.
5. Preserve the intended final static `top: 0` where positioning requires it. Do not overwrite a transform used for stacking or placement; a separate motion layer requires an explicit scope update.
6. Add Reduced Motion overrides: popover transitions **opacity only, 80ms**, with its open-state transform applied immediately; toast uses a separate opacity-only `0` → `1` keyframe, **80ms**, with the responsive token. Preserve final geometry.

**Hard boundaries:** no token renaming, `transition: all`, new dependencies, global disable rule, arbitrary scale introduction, focus changes, or toast lifetime changes. Keep a one-shot toast entry; do not invent a mounting system to replace it.

**Mechanical checks:** verify no animated `top` remains in `toast-enter`; no broad popover transition remains; both use existing tokens. Confirm Reduced Motion selectors win in the cascade. Run declared style/build checks and overlay lifecycle tests, especially animation-event-dependent code.

**Runtime/feel checks — future work:** open and reverse popovers rapidly; check immediate interaction and continuity from the current state. Trigger, stack, and dismiss toasts during entry. At normal and slowed playback, inspect placement, clipping, stacking, and fill-mode conflicts. Profile layout/paint if performance is in question; do not infer compositor execution from property choice alone.

**Reduced Motion:** no interpolated spatial movement; brief opacity feedback remains. Focus, toast content, announcements, and dismissal must not depend on animation completion.

**Source-drift stop:** stop if tokens differ, transforms have another owner, `top` has a different final layout role, lifecycle depends on 500ms/360ms completion, or source requires edits outside the two named files.

### Plan 3 — Make queue release interruptible, with a discovery gate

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

**Target:** preserve pointer-relative tracking and nearest-slot semantics. Release begins at the current displayed position; a new grab immediately cancels or retargets settling without jumping. Do not delay reorder commitment or subsequent input until animation ends.

**Project conventions:** respect crisp, restrained feedback and existing semantic timing. Use `--duration-panel: 240ms` and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)` for an interruption-safe tween if that is the existing mechanism. Do not assume a spring API or add a motion dependency.

**Ordered steps:**
1. In `src/components/SortableQueue.tsx`, trace `animateTo`, `currentY`, pointer-down/cancel handlers, and every `--drag-y` consumer. Establish coordinate units, scroll handling, transform ownership, preference handling, and cancellation support.
2. **Gate:** if those definitions are external or the helper cannot retarget from its displayed value, stop and propose a precisely scoped helper change. Do not paste invented options into `animateTo`.
3. Preserve existing direct tracking if correct. Verify that release uses the latest drag position, not a stale state snapshot; retain grab offset and existing pointer capture.
4. For an existing cancellable tween, replace the literal 400ms budget with the resolved 240ms panel token and responsive curve using the helper’s actual API. Keep a single animation owner.
5. On a new grab, capture the displayed position before cancelling the old motion and use it as the new drag baseline. Cancel pending work on pointer cancellation and unmount, preserving existing reorder policy.
6. If the helper is already a velocity-aware spring, retain its interruption mechanism rather than forcing tween semantics; stop for a spring-specific parameter review.
7. Add a Reduced Motion branch: retain direct pointer tracking, but apply the final slot immediately on release and cancel settling if the preference changes during it.

**Hard boundaries:** no momentum-projected slot selection, bounce, reorder algorithm change, new keyboard model, or parent-variable rewrite without inspecting consumers. Do not overwrite unrelated transforms or treat shortening duration as proof of interruptibility.

**Mechanical checks:** test latest-position release, cancellation, unmount cleanup, and one active animation owner. Test re-grab from the displayed intermediate position and Reduced Motion final placement. Run existing declared TypeScript/lint/tests; resolve token units explicitly rather than passing CSS strings to an unknown numeric API.

**Runtime/feel checks — future work:** drag slowly, release quickly, grab mid-settle, reverse direction, scroll while dragging, and leave the element bounds. Confirm no jump, delayed input, or stale slot selection. Verify existing keyboard reorder and visible focus remain intact.

**Reduced Motion:** direct manipulation stays coupled to the pointer; autonomous settling is removed. Preserve the drop indicator, final order, focus, and existing reorder announcements.

**Source-drift stop:** stop on unknown helper behavior, external implementation ownership, ambiguous coordinate systems, conflicting transform writers, or absent preference integration. This plan is deliberately gated—not an executable helper patch from the excerpt alone.

## 4. Execution order and unverified states

1. **Plan 1:** highest likely throughput benefit, smallest intended change.
2. **Plan 2:** align overlay timing and remove positional keyframes; verify lifecycle dependencies first.
3. **Plan 3:** complete the discovery gate before committing to a release implementation.

No files were edited or plans written to disk. No runtime checks were performed. Still unverified: actual usage frequency, keyframe definitions, mounting and focus behavior, computed styles, global Reduced Motion coverage, stacking and transform ownership, helper semantics, pointer capture, keyboard reorder accessibility, browser compatibility, frame cost, and perceived feel.
