## 1. Recon summary

**Diagnosis:** The supplied motion declarations diverge from an existing crisp, token-based convention; the highest-value work is state-coupled feedback, restrained transient motion, and continuity during drag interruption—not additional animation.

- **Stack signals:** React-style TSX, CSS transitions/keyframes, an arbitrary animation utility, and an imperative `animateTo` call. The utility framework, animation library, and runtime host are not established.
- **Motion locations:** shared tokens/popover rules in `src/styles/motion.css`; palette animation in `src/components/CommandPalette.tsx`; toast keyframes in `src/components/toast.css`; drag handlers in `src/components/SortableQueue.tsx`.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`—a strong ease-out-like response. `src/components/Button.css` demonstrates explicit property ownership, token reuse, and an 80ms Reduced Motion override.
- **Personality:** calm, utilitarian desktop software. Feedback should establish causality immediately without delaying typing, focus, dismissal, or subsequent actions.
- **Frequency map—hypotheses, not usage measurements:** button feedback is frequent; palette activation is likely frequent for keyboard-heavy users; popovers are repeated contextual interactions; toast frequency is event-dependent; dragging has continuous high-frequency updates while active.
- **Evidence level:** supplied static excerpts only. No full-file inspection, commit identifier, computed styles, runtime behavior, performance measurements, or accessibility validation. The stated `DESIGN.md` requirements are the design authority.

## 2. Vetted priorities

P1 denotes a correctness/accessibility contract to resolve first, not a demonstrated release blocker. P2 denotes a source-supported inconsistency or bounded risk.

| ID | Priority | Source proof | Finding / runtime unknown | Smallest correction and acceptance |
|---|---|---|---|---|
| F1 | P1 | Palette has an unconditional `palette_420ms_ease-in_both` class; `open` only sets `data-open` in the excerpt. | Animation ownership is not visibly coupled to state. External selectors, mounting, and focus behavior are unknown. | Bind visibility/presence to `open`; accept after rapid open/close/reopen and immediate keyboard-input checks. |
| F2 | P1 | Only the button excerpt shows a Reduced Motion branch. | Other supplied paths do not demonstrate compliance; global overrides may exist. | Verify effective coverage, then remove autonomous spatial motion while retaining feedback; test CSS and imperative paths. |
| F3 | P2 | Popover uses `transition: all 360ms ease-in` and `transform-origin: center`. | Broad property ownership and timing conflict with local precedent. Origin is questionable only if anchored and scaled. | Explicit animated properties, existing tokens, and placement-aware origin where applicable; inspect all supported placements. |
| F4 | P2 | Toast animates `top` and opacity for `500ms ease-in forwards`. | Layout-property animation is a risk, not proof of layout cost or dropped frames. Positioning and stacking are unknown. | Use transform/opacity without replacing positioning transforms; verify stacking and final-state cleanup. |
| F5 | P1 investigation | Drag writes `event.clientY`; release calls `nearestSlot(currentY)` with `duration: 400`. | Coordinate conversion, freshness, capture, cancellation, and presentation-value interruption are not shown. Their absence cannot be asserted. | Establish those contracts before changing settle timing; preserve nearest-position targeting and test re-grab/cancel. |

**Vetted out:** no evidence supports a button rewrite, a new animation dependency, mandatory spring migration, momentum-based slot selection, or a claim that transforms guarantee compositor execution.

## 3. Implementation plans

All plans below are **proposed, not executed**. Each starts by inspecting the named files and their directly referenced state/style owners. Unknown ownership is a stop gate, not permission to invent an API.

### Plan A — State-owned palette and popover feedback
**Addresses:** F1–F3.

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
**Target/conventions:** use opacity-only palette entry at `--duration-fast` with `--ease-responsive`; input and focus become available immediately. Dismissal is immediate, with no new exit-presence machinery. Popovers use explicit opacity and, only if existing states require it, transform transitions at the same tokens. Preserve token definitions and visible focus.

**Ordered steps**
1. Locate `palette` keyframes, `data-open` selectors, mounting/presence behavior, and existing focus ownership; establish whether the popover is anchored or centered.
2. Remove the unconditional animation utility. Couple entry to the existing open/presence mechanism; ensure closed content is absent or hidden from focus, pointer interaction, and accessibility exposure—not merely transparent.
3. Preserve existing focus entry/restoration ownership; do not wait for animation completion. Stop if no usable focus/state contract exists and scope that prerequisite separately.
4. Replace `transition: all` with the properties actually owned by popover motion. If scaling an anchored surface, derive origin from existing resolved placement; retain centered origin for a genuinely centered surface.
5. Ensure interruption does not queue effects or replay palette entry when search results update. Add Reduced Motion overrides in the established styling location.

**Hard boundaries:** no new dependencies, token-value changes, button changes, search logic changes, positioning-engine migration, or invented placement selectors. Preserve existing external dismissal and focus APIs; if immediate dismissal conflicts with their contract, stop.

**Mechanical checks:** use the project’s discovered typecheck/lint/test scripts; verify removal of the arbitrary 420ms class and `transition: all`; test `open=false`, opening, dismissal, reopening, and result updates. Check closed content’s actual hidden-state implementation.

**Runtime/feel checks—future:** type immediately on opening; repeat shortcut/Escape quickly; dismiss outside; confirm focus returns correctly, hidden content cannot receive input, and popover placement changes do not reverse the apparent origin.

**Reduced Motion:** remove palette/popover translation and scale; allow only an 80ms opacity entry using the local reduced-duration precedent. Close immediately; preserve focus, selection, and static open-state cues.

**Source-drift stop:** stop if cited tokens, `open` signature, animation class, popover rules, design authority, or discovered presence/focus contract differ materially before editing.

### Plan B — Tokenized toast entry without layout-property motion
**Addresses:** F2, F4.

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
**Target/conventions:** brief causal entry using `--duration-fast` and `--ease-responsive`; proposed travel is 8px toward the final position, not the current 24px. Final positioning belongs to normal styles, not animation fill.

**Ordered steps**
1. Inspect positioning, stack/reflow rules, dismissal styles, and transform ownership. Verify whether `top: 0` currently supplies required final geometry.
2. Establish that same final geometry in normal styles where necessary; replace `top` keyframes with `translateY(-8px)` to `translateY(0)` plus opacity 0→1.
3. Reuse an existing inner motion layer if an outer transform owns positioning. If no safe layer exists, stop and explicitly scope the required markup change rather than overwriting transforms.
4. Apply the fast duration/responsive easing tokens. Remove `forwards` once normal styles express the final visible state; avoid entry replay on content updates.
5. Add the Reduced Motion branch; retain existing dismissal and announcement timing.

**Hard boundaries:** modify `src/components/toast.css` only unless separately authorized. Do not change notification lifetime, queue ordering, announcement semantics, dismissal controls, or global token values.

**Mechanical checks:** run discovered CSS lint/build and relevant tests; assert no `top` animation remains, tokens resolve, final opacity/geometry are defined, and reduced rules override entry travel without affecting stack positioning.

**Runtime/feel checks—future:** exercise single and burst arrivals, long text, stacked toasts, dismissal during entry, and rerenders. Inspect geometry before/after animation and focus visibility on actionable toasts. Trace before claiming any performance improvement.

**Reduced Motion:** opacity-only entry at 80ms; no animated displacement. Keep the message, action, dismissal affordance, and existing announcement behavior available immediately.

**Source-drift stop:** stop if the keyframes are shared with other surfaces, cited rules/tokens changed, or positioning/dismissal ownership contradicts the assumed isolated entry effect.

### Plan C — Drag continuity before settle tuning
**Addresses:** F2, F5.

**Exact path/current excerpts**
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
**Target/conventions:** pointer tracking remains 1:1, preserves grab offset, and can interrupt settling without jumping. Keep `nearestSlot(currentY)` semantics. Use `--duration-fast` as the proposed settle duration through the existing supported token bridge; do not duplicate 160 as an unexplained JS literal.

**Ordered steps**
1. Inspect pointer-down/capture/cancel handlers, the `--drag-y` consumer, `currentY` ownership, slot coordinate space, and the actual `animateTo` signature—including cancellation, position sampling, easing, and velocity support.
2. Establish one coordinate system in CSS pixels: convert viewport `clientY` using queue geometry, scrolling, and captured grab offset. Keep the release position synchronous with the latest pointer sample; do not animate pointer-following updates.
3. On re-grab, sample the presented position, cancel the active settle, and begin tracking from that position. Maintain capture through out-of-bounds movement; handle pointer cancellation/unmount without committing an unintended reorder.
4. Measure release velocity from recent monotonic samples in CSS px/s. Preserve nearest-current-position targeting; feed bounded velocity into settlement only through verified API support and units. If unsupported, stop for an explicit API decision rather than inventing parameters.
5. Once continuity is established, use the fast token and responsive easing if supported by the existing duration-based primitive; retain immediate input availability. Prevent stale completion callbacks from committing a superseded reorder.
6. For a separately authorized momentum experiment only: compute `clamp(currentY + velocity × horizonSeconds, minSlot, maxSlot)` before nearest-slot selection. Do not ship that targeting change in this plan.

**Hard boundaries:** no dependency addition, spring migration, automatic momentum targeting, queue-data redesign, or changes to reorder eligibility. Do not add frame throttling solely from suspicion; measure first. Scope any missing keyboard-reorder capability separately.

**Mechanical checks:** run discovered typecheck/lint/reorder tests; cover coordinate conversion with scrolling, final-sample freshness, nearest-slot selection, cancellation, re-grab, stale completion prevention, and preference changes. Confirm token-to-API units.

**Runtime/feel checks—future:** grab at different offsets; drag outside bounds; release near slot boundaries; re-grab mid-settle; scroll during drag; cancel; repeat with keyboard reordering where supported. Record tracking and frame behavior before making smoothness claims.

**Reduced Motion:** retain direct pointer-following feedback; remove autonomous settle travel and commit immediately to the selected slot. Preserve insertion indication, visible keyboard focus, and existing reorder announcements. Preference changes during settlement cancel travel and resolve the pending target once.

**Source-drift stop:** stop if handlers, `--drag-y` semantics, `currentY` coordinates, nearest-slot contract, token bridge, or `animateTo` capabilities differ from the established prerequisites.

## 4. Execution order and unverified states

1. **Resolve Plan C’s correctness/API gates first**; this is investigation, not evidence that dragging is broken.
2. **Implement Plan A**, prioritizing keyboard throughput and hidden-state correctness.
3. **Implement Plan B**, then complete Plan C once its ownership/API decisions are settled.
4. Validate each plan independently in normal and Reduced Motion modes; revert that plan’s changes if its state, focus, or targeting contract regresses.

**Explicitly unverified:** effective cascade and global Reduced Motion coverage; palette keyframes/mounting/focus; popover placement/origin; toast positioning, stacking, announcements and lifetime; drag capture, coordinates, velocity, cancellation and keyboard alternatives; all timing feel, computed styles, frame pacing, browser compatibility, and accessibility-tree behavior. No files were edited or plans written to disk.
