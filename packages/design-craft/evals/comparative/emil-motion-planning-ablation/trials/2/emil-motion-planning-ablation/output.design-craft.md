## 1. Recon summary

**Diagnosis:** The snippets show several slow-starting, hard-coded animations that diverge from the existing crisp motion vocabulary; state ownership and Reduced Motion coverage need verification before implementation.

- **Stack signals:** React-style TSX, CSS transitions/keyframes, an arbitrary animation utility class, and an unidentified imperative `animateTo` API. The utility framework and animation library are not established.
- **Motion locations:** Shared tokens/popover rules in `src/styles/motion.css`; palette animation in `src/components/CommandPalette.tsx`; toast keyframes in `src/components/toast.css`; drag/release handlers in `src/components/SortableQueue.tsx`.
- **Conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. That curve is strongly ease-out-like, not ease-in-out.
- **Local precedent:** `src/components/Button.css` uses an explicit property, existing tokens, restrained press feedback, and an 80ms Reduced Motion override. Preserve it; do not interpret it as permission to retain large spatial travel elsewhere.
- **Personality:** Calm, utilitarian, responsive. Motion should explain changes without delaying typing, focus, dismissal, or subsequent actions.
- **Frequency map — inferred, not measured:** Button feedback and palette access are likely frequent; popovers recur during tasks; toasts are event-driven; queue dragging is episodic but pointer updates are high-frequency within each gesture.
- **Evidence level:** Supplied static excerpts only. No full-file inspection, revision identifier, computed styles, browser/device validation, performance measurements, or accessibility testing. The stated `DESIGN.md` requirements are the governing authority.

## 2. Vetted priorities

Priorities express implementation order, not observed production severity.

| ID / priority | Static evidence | Finding and smallest correction | Unknown / acceptance evidence |
|---|---|---|---|
| F1 / P1 | Palette has unconditional `animate-[palette_420ms_ease-in_both]`; `open` is exposed only through `data-open` in the excerpt. | High-frequency access uses a long, slow-starting literal. Replace with state-bound, token-based feedback; input and focus must not wait for animation. | Keyframes, mounting, and external state selectors are unknown. Test initial closed state, immediate typing, dismissal, and rapid reopen. |
| F2 / P2 | `.popover` uses `transition: all 360ms ease-in` and `transform-origin: center`. | Broad property ownership and timing mismatch. Explicitly transition only intended visual properties; verify origin against actual placement. | Changed properties and whether the surface is anchored are unknown. Verify placement flips, interruption, and focus. No layout-cost claim follows from `all` alone. |
| F3 / P2 | Toast animates `top: -24px → 0` over `500ms ease-in`. | Positional animation is a layout-work risk and bypasses tokens. Use bounded translation/opacity with responsive timing. | Positioning mode determines whether `top` currently affects placement; frame cost is unmeasured. Verify stacking and trace before claiming improvement. |
| F4 / P2 | Queue release calls `animateTo(nearestSlot(currentY), { duration: 400 })`. | Hard-coded settle timing bypasses the shared vocabulary. Align duration while preserving nearest-slot semantics. | API units, position ownership, cancellation, and re-grab behavior are unknown. Verify continuous dragging and interruption before expanding scope. |
| F5 / P2 | Only the button excerpt includes a Reduced Motion branch. | Coverage for the other surfaces is unestablished. Add explicit local paths where full-source review confirms none exists. | Global overrides may already apply. Verify effective styles and JS behavior with preference enabled and changed during use. |

**Vetted out:** No proven dropped frames, focus trap, pointer-offset bug, missing capture, stale `currentY`, or broken palette lifecycle. Center origin is not inherently wrong. Do not introduce springs, momentum targeting, or a new animation dependency on this evidence.

## 3. Implementation plans

All three plans are proposed, not executed. Before editing, identify the current revision and inspect each cited full file plus its directly referenced state/animation definitions. Discover existing validation scripts rather than inventing package commands.

### Plan A — Make palette and popover feedback state-owned and immediate
**Covers:** F1, F2, and overlay portion of F5.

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
**Target/conventions:** Use `--duration-fast` and `--ease-responsive` for restrained opacity feedback. Keep palette input and visible focus immediate; animate the surface, never each result update. Preserve shared token values.

**Ordered steps**
1. Locate palette keyframes, stylesheet loading, mount/presence ownership, focus management, and popover positioning/transform ownership. Confirm whether either surface already has effective Reduced Motion rules.
2. Replace the palette utility with a named component rule in the established stylesheet location. Bind visibility to the existing open/presence contract, not mount alone. Use opacity-only feedback; the initial closed state must not animate.
3. Replace popover `all` with an explicit opacity transition using the fast/responsive tokens. Keep positioning transforms outside transition ownership. Do not add scale or translation.
4. Retain centered origin for a genuinely centered surface. If existing scaling remains on an anchored surface, bind its origin to the existing placement mechanism; stop if that mechanism is unavailable.
5. Preserve existing immediate hide/unmount behavior unless an existing presence mechanism already supports exits. Never add an exit delay that traps focus or blocks reopening.

**Reduced Motion:** Remove overlay spatial animation; use an 80ms opacity transition as a bounded local fallback consistent with the button’s reduced timing precedent. Keep focus indication instantaneous; hidden content must remain noninteractive through the existing semantic visibility mechanism.

**Hard boundaries:** No primitive migration, new dependency, search changes, token-value changes, or button edits. If state ownership lies outside these files, identify the exact owner and approve that extension before editing.

**Mechanical checks:** Run existing targeted type/lint/build and component tests; assert no unconditional palette animation, no popover `transition: all`, correct initial closed state, and no animation replay on result changes. Test rapid state reversal and effective reduced rules.

**Runtime/feel checks — future:** Open by keyboard and type immediately; verify visible focus, Escape, focus return, repeated reopen, popover placement flips, and no hidden tabbable content. Check both motion preferences and mid-transition reversal.

**Source-drift stop:** Stop if the cited utility, `data-open` contract, token values, visibility owner, or placement/transform ownership differs materially. Reconcile existing global reduced rules before adding local ones.

### Plan B — Make toast entry short, bounded, and non-layout-driven
**Covers:** F3 and toast portion of F5.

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
**Target/conventions:** Enter from a modest `translateY(-8px)` with opacity over `--duration-fast`, using `--ease-responsive`; finish at the same resting geometry. The 8px travel is a proposed local starting value, not an existing token.

**Ordered steps**
1. Inspect resting positioning, stack layout, existing transforms, dismissal, and timer ownership. Confirm `top: 0` is already the resting position or preserve its established equivalent outside keyframes.
2. Replace keyframe `top` changes with `transform: translateY(-8px) → translateY(0)` and retain opacity `0 → 1`. Use the existing duration/easing tokens.
3. Put final visibility and geometry in the resting rule so they do not depend on persistent `forwards` fill. If transforms already belong to positioning or stacking, stop and identify a safe animation layer rather than overwrite them.
4. Leave dismissal timing, announcement semantics, and auto-dismiss duration unchanged.

**Reduced Motion:** Override the entry keyframes to opacity-only over 80ms; retain the complete resting position throughout. Keep status content and actions available without waiting for entry completion.

**Hard boundaries:** Edit only `src/components/toast.css` unless a separately approved transform layer is necessary. No toast-manager rewrite, new dependency, global token changes, or new exit effect.

**Mechanical checks:** Run existing CSS/build checks and toast tests; assert no `top` animation, correct token references, no transform collision, final state without animation fill, and an opacity-only reduced override.

**Runtime/feel checks — future:** Trigger single and stacked toasts, rapid replacement, action clicks during entry, dismissal during entry, and long messages. Compare resting geometry before/after; collect a trace only if making performance claims.

**Source-drift stop:** Stop if keyframes differ, `top` controls a different resting geometry, transforms are already owned elsewhere, or toast lifecycle/timer behavior depends on animation completion.

### Plan C — Align queue settling without changing reorder semantics
**Covers:** F4 and queue portion of F5.

**Exact path/current excerpt**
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
**Target/conventions:** Preserve direct pointer tracking and `nearestSlot(currentY)` selection. Use the existing 240ms panel duration for normal settling, with no new bounce or projected destination.

**Ordered steps**
1. Inspect `animateTo` definition/import, duration units, cancellation behavior, `currentY` updates, and the CSS consumer of `--drag-y`. Establish viewport-versus-local coordinates and transform ownership before touching tracking.
2. Resolve `--duration-panel` through the existing CSS-to-JS token bridge. If none exists, add a narrowly scoped conversion at the interaction boundary, outside pointer-move handling; convert CSS time units to the API’s verified units.
3. Replace only the literal settle duration. Preserve destination selection and current easing unless the existing API and project convention establish a supported responsive-easing mapping.
4. Inspect re-grab and cancellation. If already supported, preserve them; if not, stop this limited patch and scope a separate correction with the actual API. Do not invent cancellation/read-position methods.
5. Add the reduced-preference branch using the existing preference mechanism. Commit the same selected slot immediately rather than run a spatial settle; verify the API’s immediate-set path, including cleanup.

**Reduced Motion:** Keep essential 1:1 pointer tracking; remove autonomous release travel. Preserve final order, selected/drop-target feedback, and focus. A preference change during settling must finish at the selected slot and clean up the active animation.

**Hard boundaries:** No changes to snap selection, reorder persistence, pointer thresholds, or keyboard semantics; no new library or velocity sampling. Momentum would require separate evidence and approval: velocity in CSS px/s, bounded projection, clamping to valid slots, then authorized target selection—not an assumed improvement.

**Mechanical checks:** Run existing type/lint and queue tests; assert unchanged nearest-slot arguments, correct duration conversion, immediate reduced completion, cleanup, and no new reads/allocations in pointer-move handling.

**Runtime/feel checks — future:** Check grab offset, pointer capture outside bounds, scrolling coordinates, release near slot boundaries, cancellation, rapid re-grab, and keyboard reorder parity. Confirm presentation continuity rather than infer it from source.

**Source-drift stop:** Stop if handler shape, `currentY` meaning, token value, `animateTo` signature/units, or nearest-slot contract differs; also stop if no safe immediate-set or interruption path exists.

## 4. Execution order and unverified states

1. **Plan A first:** Highest likely throughput benefit; confirm state/focus ownership before timing edits.
2. **Plan B second:** Small, isolated correction with explicit geometry and transform-ownership gates.
3. **Plan C third:** API and coordinate-system reconnaissance are prerequisites; do not let speculative gesture work expand the patch.

**Explicitly unverified:** Actual motion frequency, palette keyframes and lifecycle, focus semantics, popover anchoring, toast positioning/stacking, drag coordinates/capture/interruption, keyboard reorder support, global Reduced Motion coverage, runtime preference changes, frame pacing, compositing, and perceived responsiveness.

No files were edited or plans written to disk. All mechanical and runtime checks above remain to be performed.
