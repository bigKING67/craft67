## 1. Recon summary

**Reading this as a calm desktop operations console for keyboard-heavy operators: motion should explain state changes, not delay interaction.**

- **Stack signals:** React-style TSX, CSS transitions/keyframes, an arbitrary animation utility class, and an imperative `animateTo` call. Utility framework, animation engine, and rendering lifecycle are not established.
- **Motion locations:** shared tokens and popover rules in `src/styles/motion.css`; palette animation in `src/components/CommandPalette.tsx`; toast keyframes in `src/components/toast.css`; drag/release handlers in `src/components/SortableQueue.tsx`.
- **Conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. That curve is strongly ease-out-like, not ease-in-out.
- **Local precedent:** `src/components/Button.css` explicitly owns only `transform`, uses semantic tokens, and has an 80ms Reduced Motion branch. Preserve it; do not treat shortening duration alone as sufficient for larger spatial motion.
- **Frequency map—assumed, not measured:** palette and buttons are potentially frequent keyboard/task surfaces; popovers repeat during operations; toast frequency is event-dependent; queue tracking is high-frequency while dragging, but reorder frequency is unknown.
- **Evidence:** supplied source excerpts and the stated design requirements only. No complete-file inspection, computed styles, execution, performance measurements, or browser/device validation. No files changed.

## 2. Vetted priorities

All findings are **P2 corrective risks/inconsistencies** on current evidence; none establishes a task-blocking failure. Order reflects likely leverage, not observed severity.

| ID | Priority / source proof | Finding and smallest correction | Unknown / required acceptance evidence |
|---|---|---|---|
| F1 | P2, first — palette declares `420ms ease-in`; class is unconditional | Replace the isolated timing with state-driven, tokenized feedback; make input and focus immediate. | Keyframes, mounting, hidden-state semantics, and whether `open` restarts motion are unknown. Verify repeated open/close and immediate typing. |
| F2 | P2 — popover declares `transition: all 360ms ease-in` and centered origin | Limit transition ownership; use responsive tokens. Resolve origin against actual placement before editing it. | Changed properties and anchoring are unknown. `all` does not itself prove layout work. Verify placement, reversal, and focus. |
| F3 | P2 — toast animates `top` for `500ms ease-in` | Use a short transform/opacity entrance without moving layout coordinates. | Positioning and whether `top` currently affects geometry are unknown; dropped frames are not established. Verify stacking and collect a trace if performance is a concern. |
| F4 | P2 — queue settles with literal `{ duration: 400 }` | Reuse panel timing through the existing animation adapter; retain `nearestSlot(currentY)`. | Duration units, cancellation, current-position access, and drag coordinate ownership are unknown. Verify release and re-grab continuity. |
| F5 | P2 — only the button excerpt shows a Reduced Motion branch | Add explicit local feedback-preserving paths for these four surfaces after checking existing global coverage. | Absence from snippets is not proof of product-wide absence. Verify computed behavior with preference enabled, including mid-interaction changes. |

**Vetted out:** no proven drag-coordinate bug merely from `clientY`; no proven centered-origin defect without placement evidence; no basis for adding springs, bounce, momentum targeting, or a new animation library.

## 3. Implementation plans

These are proposed work packages, not completed changes. No commit or line numbers were supplied; the exact excerpts below are the source anchors. Each plan requires inspecting its complete files and existing test/build scripts before editing. If a prerequisite cannot be established, stop rather than invent an API or lifecycle.

### Plan A — Tokenize transient overlays and preserve immediate keyboard access
**Scope:** F1, F2, and their portion of F5.

**Exact files/current excerpts**
- `src/styles/motion.css`:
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
- `src/components/CommandPalette.tsx`:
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

**Target/conventions:** palette entrance uses opacity only over `--duration-fast` with `--ease-responsive`; no input delay or results-update replay. Popover transitions own only opacity and any already-established entrance transform, using the same tokens. Preserve visible focus and existing semantic behavior.

**Ordered steps**
1. Locate palette keyframes, stylesheet ownership, mounting/visibility rules, focus management, and popover placement metadata. Check for existing preference overrides and transform conflicts.
2. Replace the unconditional palette animation utility with a scoped state-driven rule in `src/styles/motion.css`, connected from `CommandPalette.tsx`. Animate closed→open only; do not animate ordinary search-result updates.
3. Keep closure immediate and closed content non-interactive. Preserve the existing hidden/unmounted mechanism; opacity alone must never implement the closed state. If that mechanism is missing, stop for a lifecycle/accessibility decision.
4. Replace popover `all` with the explicit property list above. If an existing entrance transform is anchored, derive its origin from verified placement metadata; retain center only for a verified centered surface. If no transform changes, omit it from the transition list.
5. Add scoped Reduced Motion rules: remove decorative entrance transforms and use an 80ms opacity-only entrance; close immediately. Do not remove positioning transforms.

**Hard boundaries:** no focus redesign, new exit-presence system, positioning-library changes, token-value changes, dependencies, or edits to `src/components/Button.css`. Do not add decorative scale or travel.
**Mechanical checks:** run configured typecheck/lint and focused component tests; assert no `420ms`, `360ms`, `ease-in`, or `transition: all` remains in these scoped paths. Test open/closed visibility, immediate input availability, and no animation replay on result changes.
**Runtime/feel checks:** repeatedly open, type immediately, navigate results, press Escape, and reopen mid-entrance. Confirm visible focus, existing focus restoration, no invisible interactive content, and correct popover origins at supported placements.
**Reduced Motion acceptance:** both overlays retain focus and visible state feedback without decorative spatial motion; preference changes do not leave partial opacity or hidden interactive content.
**Source-drift stop:** stop if the cited class/rule, token values, placement contract, or state/presence ownership differs materially. Reconcile existing animation ownership before proceeding.

### Plan B — Make toast arrival brief and independent of layout coordinates
**Scope:** F3 and its portion of F5.

**Exact file/current excerpt — `src/components/toast.css`**
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}
.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target/conventions:** retain the existing 24px entrance displacement, but express it through translation and opacity over `--duration-fast` with `--ease-responsive`. This is an initial token-aligned choice, not a validated feel claim.

**Ordered steps**
1. Inspect toast positioning, stack offsets, transform ownership, dismissal, and animation-event dependencies. Establish the intended resting geometry without animation.
2. Replace the `top` keyframes with `translateY(-24px)`→`translateY(0)` and the existing opacity endpoints. Ensure the static resting state matches the current intended endpoint.
3. Replace `500ms ease-in` with the fast and responsive tokens. Preserve existing lifecycle semantics; ensure completion does not retain a transform that conflicts with stacking or dismissal.
4. Add an opacity-only 80ms Reduced Motion entrance with no animated translation. Preserve existing announcements and dismissal timing.

**Hard boundaries:** edit only `src/components/toast.css`; no toast lifetime, announcement, stack ordering, or dismissal redesign. If transform already owns stack positioning, stop rather than overwrite it or introduce an unreviewed wrapper.
**Mechanical checks:** run configured CSS lint/build and toast tests; assert entrance keyframes no longer animate `top`, duration/easing resolve through tokens, and Reduced Motion removes spatial keyframes. Test final styles and existing completion callbacks.
**Runtime/feel checks:** exercise single and stacked arrivals, rapid bursts, dismissal during entrance, and action focus. Check unchanged final geometry and no residual offset; inspect rendering costs before claiming a performance improvement.
**Reduced Motion acceptance:** short fade preserves arrival feedback; no spatial entrance, lost announcement, or change to action availability.
**Source-drift stop:** stop if these keyframes are shared elsewhere, positioning relies on the animated `top`, transform ownership conflicts, or lifecycle behavior depends on the 500ms timing.

### Plan C — Align queue settling without changing reorder semantics
**Scope:** F4 and its portion of F5; drag continuity is an inspection/acceptance gate, not a diagnosed defect.

**Exact file/current excerpt — `src/components/SortableQueue.tsx`**
```tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}

function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

**Target/conventions:** retain direct pointer tracking and `nearestSlot(currentY)` selection. Use `--duration-panel` for normal settling through the existing token-to-animation convention; no input lockout or new bounce.

**Ordered steps**
1. Inspect `animateTo` implementation, duration units, cancellation/retargeting, `currentY` updates, and the `--drag-y` consumer. Trace coordinate conversion, grab offset, pointer capture, and cancel handling; do not assume they are absent.
2. Resolve `--duration-panel` using an existing project adapter outside the pointer-move hot path. Convert units explicitly if required; replace only the literal release duration. If no adapter exists, stop to approve a small local bridge rather than silently duplicate `240`.
3. Confirm settling begins from the displayed position and can be interrupted by re-grab. Preserve existing supported cancellation behavior. If the API cannot satisfy that contract, pause for a separately scoped animation-ownership change.
4. For Reduced Motion, commit the same selected slot immediately through the established final-state path, skipping decorative settle travel. Handle preference changes during settling by completing to the selected slot and clearing animation ownership.

**Hard boundaries:** no new dependency, velocity sampler, spring conversion, projection, snap-policy change, keyboard-reorder redesign, or edits outside `SortableQueue.tsx` without renewed scope approval.
**Mechanical checks:** run configured typecheck/lint and queue tests; verify token conversion, unchanged nearest-slot selection, completion/cancellation cleanup, and immediate Reduced Motion finalization. Do not assume zero duration triggers existing completion callbacks correctly.
**Runtime/feel checks:** drag from different grab offsets, release at slot boundaries, leave the hit area, cancel, re-grab during settling, and test any existing keyboard reorder path. Verify 1:1 tracking and no jump before accepting the timing change.
**Reduced Motion acceptance:** user-controlled drag remains direct; only autonomous settling is removed. Selected position, existing focus, and reorder feedback remain clear.
**Source-drift stop:** stop if `animateTo` units/signature, target-selection policy, coordinate space, transform owner, or token authority differs from the verified prerequisites.

## 4. Recommended execution order and unverified states

1. **Plan A first:** highest likely keyboard-throughput leverage; establish tokenized overlay and preference behavior.
2. **Plan B second:** bounded CSS correction with clear geometry and stacking checks.
3. **Plan C third:** inspect its API early, but execute only after coordinate and interruption contracts are understood. It does not depend on adding a new motion engine.

**Explicitly unverified:** actual interaction frequency; effective styles and global Reduced Motion coverage; palette keyframes and presence; focus/assistive-technology behavior; popover anchoring; toast stacking and announcements; queue units, capture, cancellation, and keyboard behavior; interruption feel; frame pacing and rendering cost. All mechanical and runtime checks above remain planned—not performed.
