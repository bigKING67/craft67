## 1. Recon summary

**Diagnosis:** The excerpts mix a crisp, tokenized local precedent with slower one-off entrances and settling. The highest-value change is consistent, interruptible feedback—not additional animation.

- **Stack signals:** React-style TSX, CSS transitions/keyframes, an arbitrary animation utility, and imperative pointer handlers. Utility framework, animation library, rendering model, and desktop host are unconfirmed.
- **Motion locations:** `src/styles/motion.css`; component-local palette, toast, and button styling; imperative queue movement in `src/components/SortableQueue.tsx`.
- **Conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. This curve is strongly ease-out-like, not ease-in-out.
- **Local precedent:** `src/components/Button.css` explicitly transitions only `transform`, uses tokens, and has an 80ms Reduced Motion branch. Preserve this correct local example; its branch is not a universal prescription for spatial entrances.
- **Personality:** Calm, crisp desktop utility. Feedback should establish cause and state immediately, without gating typing, navigation, or repeated actions.
- **Frequency map, inferred rather than measured:** Button presses and command access are likely frequent; popovers repeated; toast frequency event-dependent; queue dragging episodic but pointer updates continuous during a drag.
- **Evidence level:** Supplied static excerpts only. No complete files, commit identifier, computed styles, lifecycle implementation, animation helper definition, or runtime observations. All checks below are future acceptance work.

## 2. Vetted priorities

P1 denotes high-value accessibility or primary-workflow work to resolve before approval—not an observed task-blocking defect.

| ID | Priority | Source proof and finding | Smallest correction | Unknown / acceptance evidence |
|---|---|---|---|---|
| F1 | P1 | Palette has an unconditional `palette_420ms_ease-in_both` class; `open` only appears as a data attribute in the excerpt. Explicit open/close animation ownership is not shown. | Make motion state-driven; use the fast token and responsive easing; keep input and focus immediate. | Mount policy, keyframes, hidden-state semantics, and replay behavior need source inspection and repeated-open tests. |
| F2 | P1 | Only the button excerpt shows a Reduced Motion branch. Coverage for the other surfaces is unestablished. | Add or verify scoped CSS and imperative preference handling; remove decorative travel while retaining state feedback. | Global overrides may already exist. Verify actual reduced-mode outcomes and preference changes. |
| F3 | P2 | `.popover` uses `transition: all 360ms ease-in` and `transform-origin: center`. Broad ownership and timing depart from the local convention. | Restrict properties, tokenize timing, and verify origin against placement before retaining spatial motion. | Changed properties and anchoring are unknown; `all` alone does not prove layout work. |
| F4 | P2 | Toast enters through `top` and opacity over `500ms ease-in`. Positional animation is a rendering-cost risk and uses one-off timing. | Use a short tokenized opacity/transform entrance after establishing positioning and transform ownership. | `top` may be ineffective depending on positioning; no dropped frames or compositing behavior are established. |
| F5 | P2 | Queue release uses `animateTo(nearestSlot(currentY), { duration: 400 })`; pointer movement writes `clientY` into `--drag-y`. | Tokenize settle duration, retain nearest-slot selection, and establish reduced-mode final-state behavior. | Coordinate conversion, cancellation, capture, current-position ownership, and interruption are not shown. Test them rather than declaring them broken. |

**Vetted out:** No demonstrated need for a new animation dependency, spring, bounce, global button rewrite, or momentum-based snap selection. Center origin and raw `clientY` are inspection questions, not proven defects.

## 3. Implementation plans

All three plans are **proposed**, based only on the supplied excerpts. Before editing, inspect full cited files and applicable authority; establish the source revision and available validation scripts. Do not infer missing APIs or silently expand scope.

### Plan A — State-owned command access and popover feedback
**Covers:** F1, F2, F3.

**Exact paths / current excerpts**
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
**Target / conventions:** Both surfaces respond immediately with a 160ms opacity entrance using `--duration-fast` and `--ease-responsive`. Use opacity-only motion initially: it avoids inventing anchor geometry or palette keyframes. Close immediately; no exit-presence machinery is needed for this bounded correction. Preserve visible focus and existing semantic tokens.

**Ordered steps**
1. Locate the `palette` keyframes, palette mount/visibility policy, popover state selectors, positioning owner, and focus-management owner. Confirm shared styles reach both surfaces.
2. Replace the palette utility with a named, state-owned class. Animate only a genuine closed-to-open transition or open mount—not result updates. Keep closed content noninteractive through the existing visibility mechanism.
3. Replace `.popover`’s broad transition with an opacity-only transition using the existing fast/easing tokens. Preserve positioning transforms; remove only verified decorative entrance transforms.
4. Leave origin inert for opacity-only motion. If spatial motion must be retained by existing authority, stop and establish placement-relative origin instead of assuming center.
5. Add scoped Reduced Motion rules: no decorative translation/scale; immediate final opacity and visibility. Preserve focus, selection, and search feedback.

**Hard boundaries:** No token-value changes, search behavior changes, dependency additions, focus-manager replacement, or edits to `src/components/Button.css`. Do not make input readiness depend on animation completion.

**Mechanical checks:** Use the actual project type/lint/test commands after discovering them. Add state tests for initially closed, initially open, open→close→open, and results rerender; verify focus/hidden-state behavior through the existing implementation. Check that neither surface retains `transition: all` or the 420ms utility.

**Runtime / feel checks:** Keyboard-open, type immediately, navigate results, Escape, and rapidly reopen. Confirm visible focus from the first usable frame, no stale fade, no invisible focus target, and no result-update replay. Check popovers at available placements.

**Reduced Motion acceptance:** Open/close is immediate, with readable content and visible focus; no decorative spatial entrance.

**Source-drift stop:** Stop if cited tokens, palette `open` contract, keyframe ownership, popover state ownership, or visibility/focus semantics differ materially from these assumptions. Revise scope before touching additional owner files.

### Plan B — Short, non-layout toast entrance
**Covers:** F2, F4.

**Exact path / current excerpt**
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
**Target / conventions:** Preserve the existing 24px entrance direction while moving decorative displacement to `translateY`; use `--duration-fast` and `--ease-responsive`. Keep the toast’s final layout position unchanged.

**Ordered steps**
1. Inspect positioning, stack offsets, dismissal rules, transforms, and containing blocks. Confirm `top: 0` is the intended resting position and that toast entrance owns its transform.
2. Move the resting position into normal `.toast` styling where required; replace animated `top: -24px → 0` with `transform: translateY(-24px) → translateY(0)`, retaining opacity `0 → 1`.
3. Replace `500ms ease-in` with the existing fast/easing tokens. Define explicit visible resting styles so completion does not rely on a lingering animation fill.
4. Under Reduced Motion, disable entrance animation and show the toast immediately at its final position and opacity.

**Hard boundaries:** No toast lifetime, dismissal, announcement, action, stacking, or focus-policy changes. No global timing changes, new wrapper architecture, permanent `will-change`, or dependency additions. A transform conflict blocks this patch rather than authorizing an overwrite.

**Mechanical checks:** Run the discovered CSS lint/build checks; confirm keyframes no longer animate `top`, tokens resolve through existing imports, and resting styles remain visible without animation. Test normal completion, early dismissal, and repeated insertion using existing tests.

**Runtime / feel checks:** Exercise single and stacked toasts, long messages, actionable notifications, and rapid dismissal. Compare entrance direction and final geometry; confirm no stack displacement or hidden action. Use a trace before making performance claims.

**Reduced Motion acceptance:** Immediate readable notification, same duration and actions, no spatial travel; announcements remain unchanged.

**Source-drift stop:** Stop if the toast uses transforms for stacking/dragging, `top` has another positional meaning, or a global rule already owns entrance/reduced-mode behavior. Reconcile those owners before implementation.

### Plan C — Tokenized queue settling with preserved reorder semantics
**Covers:** F2, F5.

**Exact path / current excerpt**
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
**Target / conventions:** Keep direct manipulation unlagged and retain `nearestSlot(currentY)`. Use the existing panel duration, 240ms, for normal settling; Reduced Motion commits immediately to the same slot with persistent reorder/focus feedback.

**Ordered steps**
1. Inspect `animateTo`, its units, cancellation/completion behavior, `currentY`, and the CSS consumer of `--drag-y`. Establish pointer capture, grab offset, scroll-coordinate conversion, and the existing reorder commit path.
2. Resolve `--duration-panel` through an existing token bridge; if none exists, parse the computed token once at interaction setup, outside pointer-move handling. Verify `animateTo` accepts milliseconds before replacing `400`.
3. Preserve the existing release easing/physics and target rule. Do not add a CSS transition to pointer tracking.
4. Use the existing preference mechanism, or a component-scoped `matchMedia` subscription with cleanup, to commit the final slot without animated settling in reduced mode. Verify whether zero-duration animation runs required completion logic; otherwise use the established immediate commit path.
5. If the preference changes during settling, cancel through the supported API and finalize the same target once. If re-grab testing exposes a jump, pause acceptance and scope a presentation-position cancellation fix against the actual API.

**Hard boundaries:** No new velocity sampler, projection, spring, snap policy, reorder semantics, or animation library. Do not rewrite pointer coordinates without proving the consumer’s coordinate contract.

**Mechanical checks:** Run discovered type/lint/tests. Test unchanged nearest-slot outcomes, token-unit parsing, exactly-once completion, reduced-mode immediate commit, subscription cleanup, cancellation, and preference changes during settle.

**Runtime / feel checks:** Drag from different grab offsets, scroll while dragging, release near slot boundaries, leave bounds, cancel, and re-grab mid-settle. Verify continuous displayed position, no input lockout, and existing keyboard reorder/focus behavior.

**Reduced Motion acceptance:** Pointer-attached tracking remains direct; autonomous settle travel is removed. Final order, destination indication, focus, and existing announcements remain available.

**Source-drift stop:** Stop if `animateTo` is not duration-based in milliseconds, cannot safely finalize/cancel, or `currentY`/`nearestSlot` no longer describe the stated snap rule. Do not invent helper capabilities.

## 4. Execution order and unverified states

1. **Plan A first:** Highest likely keyboard frequency; resolves motion ownership and primary-access feedback.
2. **Plan B next:** Small, isolated correction with clear static evidence.
3. **Plan C last:** Requires the most ownership/API inspection. Its preflight can occur earlier; an observed input or accessibility failure would raise its priority.

**Explicitly unverified:** Actual usage frequency; all open/closed, interrupted, rapid-repeat, and reduced-motion outcomes; focus and accessibility-tree behavior; queue coordinate correctness and keyboard equivalence; toast stacking; token availability at runtime; frame pacing, compositing, and task-throughput impact. No files were edited, no plan files were created, and no browser/device validation or project checks were performed.
