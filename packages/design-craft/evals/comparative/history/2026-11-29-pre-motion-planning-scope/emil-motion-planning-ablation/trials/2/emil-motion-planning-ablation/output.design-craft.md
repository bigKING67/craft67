## 1. Recon summary

**Diagnosis:** The excerpts mix an existing crisp, token-driven convention with slower, hard-coded entrances and settling. The highest-leverage work is to standardize transient feedback and verify drag continuity—not add more animation.

- **Stack signals:** React-style TSX, CSS transitions/keyframes, a utility-style arbitrary animation class, and imperative pointer handling. The utility compiler and `animateTo` implementation are unknown.
- **Motion locations:** Shared tokens/popover rules in `src/styles/motion.css`; palette animation in `src/components/CommandPalette.tsx`; toast keyframes in `src/components/toast.css`; drag/release logic in `src/components/SortableQueue.tsx`.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. That curve is strongly ease-out-like, not ease-in-out.
- **Local precedent:** `src/components/Button.css` explicitly transitions `transform`, uses semantic tokens, and supplies an 80ms Reduced Motion override. Preserve this correct local precedent; it does not automatically define the appropriate fallback for larger movement.
- **Personality:** Calm, crisp utility for keyboard-heavy operators. Feedback should explain state changes without delaying typing, selection, dismissal, or reordering.
- **Frequency map—hypotheses, not measured usage:** Palette and buttons likely recur frequently; popovers recur contextually; toasts are event-driven and potentially bursty; reorder frequency is unknown, but pointer updates are continuous during dragging.
- **Evidence level:** Supplied static excerpts only. No full-file inspection, commit identifier, runtime validation, or measured performance. `DESIGN.md` authority is known only through the supplied description.

## 2. Vetted priorities

P1 denotes an early verification/remediation priority, not a proven release blocker. No P0 failure is established.

| ID / priority | Static proof | Finding and runtime unknown | Smallest correction / acceptance |
|---|---|---|---|
| F1 / P1 | Palette: unconditional `animate-[palette_420ms_ease-in_both]`; `open` only appears as `data-open` in the excerpt | Slow-starting, hard-coded animation conflicts with the crisp convention. Opening, closing, mounting, and keyframe behavior are unknown. | State-owned, tokenized feedback; typing/focus must not wait for animation; rapid reopen must not replay stale motion. |
| F2 / P2 | Popover: `transition: all 360ms ease-in`; `transform-origin: center` | Broad property ownership and timing inconsistency. Origin is questionable only if anchored and transformed; actual changed properties are unknown. | Explicit property list, responsive easing, placement-derived origin where applicable; verify no positioning conflict. |
| F3 / P2 | Toast: animated `top: -24px → 0`, 500ms `ease-in`, `forwards` | Positional-property animation is a performance risk, not proof of layout cost or dropped frames; effectiveness depends on positioning. | Short tokenized entrance using opacity and, where appropriate, transform; confirm final geometry and retained styles. |
| F4 / P1 verification | Drag writes `event.clientY`; release calls `animateTo(nearestSlot(currentY), { duration: 400 })` | Coordinate conversion, grab offset, freshness of `currentY`, cancellation, and interruption are not shown. A 400ms settle is hard-coded. | Verify those contracts first; preserve nearest-slot semantics and ensure retargeting from the visible position. |
| F5 / P1 verification | Only the button excerpt includes `prefers-reduced-motion` | Other surfaces’ Reduced Motion coverage is unestablished, not proven absent. | Explicit component coverage that removes autonomous spatial travel while retaining focus, state, and completion feedback. |

**Set aside:** No evidence justifies a library migration, a global token retune, a button redesign, a GPU-compositing claim, or momentum-based reorder targeting.

## 3. Implementation plans

These are proposed work packages, not completed changes. All checks below are future acceptance work. Full-source inspection is a prerequisite; missing contracts must be resolved before editing.

### Plan A — Unify palette and popover state feedback
**Covers:** F1, F2, F5.

**Exact paths/current excerpts**
- `src/styles/motion.css`: `--duration-fast: 160ms;`, `--duration-panel: 240ms;`, `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1);`
- Same file: `.popover { transform-origin: center; transition: all 360ms ease-in; }`
- `src/components/CommandPalette.tsx`: `export function CommandPalette({ open }: { open: boolean })` and `<div data-open={open} className="animate-[palette_420ms_ease-in_both]">`.
- Convention reference, unchanged: `src/components/Button.css`, `transition: transform var(--duration-fast) var(--ease-responsive);`.

**Target behavior and conventions**
- Palette: opacity-only 160ms feedback; open state, focus, and search input become actionable immediately.
- Popover: explicitly transition opacity and only a verified, owned transform at 160ms with `--ease-responsive`; no bounce or new spatial effects.
- Use existing semantic tokens and visible focus as required by `DESIGN.md`; leave token definitions unchanged.

**Ordered steps**
1. Locate `palette` keyframes, overlay mounting/visibility rules, positioning ownership, and existing focus/dismissal handling. Determine whether popovers are anchored or centered.
2. Replace the palette’s unconditional arbitrary animation with class-based, `data-open`-driven opacity rules in `src/styles/motion.css`; ensure the stylesheet is actually loaded.
3. Keep the existing semantic open/closed lifecycle authoritative. Hidden content must not remain focusable or clickable; do not postpone focus transfer or dismissal for a fade.
4. Replace popover `transition: all` with the verified property list. If a positioning engine owns `transform`, do not animate that transform.
5. For anchored scale effects, derive origin from existing placement metadata, including flipped placement. Retain center for genuinely centered surfaces; if placement data is unavailable, use opacity only.
6. Allow rapid state reversal without queued entrances or stale completion callbacks. Do not add an exit-presence system solely to obtain a fade.

**Hard boundaries:** Only the two target files above unless inspection establishes a required lifecycle owner; pause for scope approval then. No dependency additions, positioning rewrite, result animation, focus-ring transition, or button/token changes.

**Reduced Motion:** Disable overlay spatial animation and transitions; show the final visible state immediately. Preserve focus visibility, selection feedback, and semantic dismissal.

**Mechanical checks:** Verify class generation/imports, explicit transitioned properties, token references, and reduced-motion cascade; add state tests for closed/open/reopened and hidden tab stops. Run the project’s discovered typecheck, lint, and targeted test scripts—script names are not supplied.

**Runtime/feel checks:** Repeated shortcut invocation, immediate typing, Escape, outside dismissal, rapid reopen, and focus return; check anchored placement flips and Reduced Motion toggling. Acceptance: no input lock, focus disappearance, positioning jump, or replay during result updates.

**Source-drift stop:** Stop if the cited class, token meanings, `open` contract, positioning ownership, or `DESIGN.md` requirements differ materially. Do not override an unseen overlay primitive.

### Plan B — Make toast entrance brief and spatially optional
**Covers:** F3, F5.

**Exact path/current excerpt — `src/components/toast.css`**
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
- Use `--duration-fast` and `--ease-responsive` for entrance.
- Where translation ownership is safe, replace the 24px positional travel with a restrained `translateY(-8px) → translateY(0)` plus opacity.
- Final toast geometry must be owned by normal styles, not an indefinitely retained entrance animation.

**Ordered steps**
1. Inspect positioning, stacking/reflow, existing transforms, mount timing, dismissal, and auto-dismiss ownership. Establish whether `top` currently affects geometry.
2. Preserve final layout explicitly; do not assume `top: 0` is safe for every toast position.
3. Replace keyframes with the translation/opacity entrance. If transforms already belong to stack positioning, use opacity-only entrance rather than overwrite them.
4. Set `.toast` to `animation: toast-enter var(--duration-fast) var(--ease-responsive) both;`; establish visible base styles and remove the entrance animation after completion through the existing lifecycle if needed.
5. Ensure arrival animation does not restart on content updates or alter announcement and dismissal timing.

**Hard boundaries:** `src/components/toast.css` only for the initial patch. If lifecycle changes are necessary, identify the owner and obtain scope approval. No toast timer changes, stack redesign, new dependencies, global token changes, or `will-change` blanket rules.

**Reduced Motion:** Override with a dedicated opacity-only entrance using `--duration-fast`; remove entrance translation entirely. Final content, dismissal controls, and announcements remain available.

**Mechanical checks:** Verify no positional properties remain in entrance keyframes, safe transform ownership, explicit base opacity/geometry, token resolution, and Reduced Motion specificity. Run discovered CSS lint/build checks and existing toast tests.

**Runtime/feel checks:** Single toast, bursts, replacement, dismissal during entry, long text, and all supported placements; inspect stacking and focus. Compare traces only if making a performance claim; transform use alone proves no compositing outcome.

**Source-drift stop:** Stop if keyframes, positioning contract, stack transform ownership, global animation policy, or toast lifetime differs from these prerequisites.

### Plan C — Establish interruptible, token-consistent reorder settling
**Covers:** F4, F5.

**Exact path/current excerpt — `src/components/SortableQueue.tsx`**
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
- Direct manipulation remains 1:1 without easing under the pointer; release settles without bounce or input lock.
- Preserve `nearestSlot(currentY)` semantics. Use `--duration-panel`’s 240ms and `--ease-responsive` through the existing supported JS token bridge/API, not new duplicated literals.

**Ordered steps**
1. Inspect `--drag-y` consumption, `currentY` ownership, coordinate conversion, pointer-down/cancel handlers, slot geometry, and the complete `animateTo` signature and cancellation API.
2. Confirm pointer capture and release, preserve the initial grab offset, and convert viewport CSS-pixel coordinates into the queue’s existing coordinate system, including scrolling. Repair only demonstrated gaps.
3. Make release read the latest drag position. Ensure `setDragging(false)` cannot reset visible translation before settle takes ownership.
4. Cancel an active settle on re-grab; initialize the new drag from its current presentation position, not its old target. Use one transform owner.
5. Tokenize settling only through supported API options. Measure recent velocity in CSS px/s if the existing primitive supports velocity handoff; convert units explicitly. If required continuity cannot be implemented with that primitive, stop for a scoped API decision.
6. Preserve existing keyboard reordering and cancellation behavior; if no keyboard equivalent exists, record a separate accessibility prerequisite rather than silently broadening this motion patch.

**Target-selection boundary:** A future momentum experiment would compute `clamp(position + velocity × horizonSeconds, validBounds)` and then select a slot. Neither projection-based targeting nor a new spring is authorized here; measured velocity handoff must not change nearest-current-position semantics.

**Hard boundaries:** No data-ordering redesign, new drag library, speculative frame batching, artificial gesture threshold, or new momentum behavior. Supporting CSS/API edits require identified paths and separate scope confirmation.

**Reduced Motion:** Retain pointer-attached movement needed for control; remove autonomous release travel and neighbor reorder animation. Commit directly to the chosen slot with persistent focus, selected/drop-state feedback, and existing completion announcements.

**Mechanical checks:** Test coordinate conversion, grab offsets, stale-position prevention, nearest-slot boundaries, cancellation, rapid re-grab, and preference changes during settle. Verify token units and animation cleanup; run discovered typecheck/lint/targeted tests.

**Runtime/feel checks:** Drag from different row offsets, scroll during drag, leave bounds, cancel, release near slot boundaries, and re-grab mid-settle. Exercise keyboard reorder and Reduced Motion. Acceptance: no jump, lagging attachment, stale target, lost focus, or locked input; feel remains unverified until exercised.

**Source-drift stop:** Stop if the handlers, coordinate contract, nearest-slot semantics, token bridge, or `animateTo` capabilities differ materially—or cannot be established from full source.

## 4. Execution order and remaining uncertainty

1. **Reconcile prerequisites first:** Full source, motion authority, state ownership, and animation API; verify Reduced Motion coverage across all three plans.
2. **Plan A:** Highest expected value for keyboard-heavy repeated work.
3. **Plan C:** Resolve direct-manipulation continuity before treating duration as the fix.
4. **Plan B:** Small, isolated entrance correction. Leave the button precedent unchanged.

**Explicitly unverified:** Actual usage frequency; computed styles and cascade; palette keyframes and visibility; focus/assistive-technology behavior; popover anchoring; toast layout and announcement timing; drag geometry, velocity and cancellation; Reduced Motion outside the button excerpt; build compatibility; frame pacing; and perceived responsiveness. No files were edited and no browser/device validation was performed.
