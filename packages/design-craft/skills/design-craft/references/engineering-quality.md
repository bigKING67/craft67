# Engineering quality

Use this when changing frontend code, components, state, data flow,
interactions, or a reusable component library.

## Code elegance

- Express business intent in names and boundaries.
- Keep components small enough to understand, not artificially tiny.
- Separate domain decisions from visual primitives.
- Prefer explicit props over hidden global behavior.
- Avoid "temporary" boolean props that encode multiple concepts.
- Add comments only for non-obvious constraints, not for line-by-line narration.

## Component boundaries

Split when:

- A child has a distinct responsibility or lifecycle.
- A piece is reused with the same intent in at least two places.
- A heavy interactive leaf should be isolated from server/static layout.
- Testing or state ownership becomes clearer.

Do not split merely to reduce file length if cohesion is still high.

## State and data

- Keep state near the owner; use URL/query state for navigation state and
  server/cache state for fetched data instead of duplicating it locally.
- Audit implicit state machines: when multiple loose booleans (`isLoading`,
  `isOpen`, `hasError`, `step`) can combine into impossible states, replace
  them with an explicit discriminated union or state machine. When previewing
  component states, enumerate only code-reachable branches, not a cross product.
- Do not use React state for high-frequency scroll/pointer values; validate
  external API data at the boundary when shape is uncertain.

## Lifecycle ownership

- Every route into the same state must run the same required finalization side
  effects. Prefer one transition or finalization boundary over duplicating
  cleanup, progress, interaction, and notification work across observers,
  recovery paths, callbacks, or normal user actions.
- Async resource setup that crosses an `await` must be invalidatable by
  teardown. Use an `AbortSignal`, a generation token, or epoch; re-check it
  after every meaningful `await` and immediately before publishing DOM,
  canvas, WebGL, object-URL, or other externally visible resources. Remove
  orphaned nodes and release handles when construction loses ownership.
- When one logical component may have multiple live instances, resolve its
  owner by stable identity and semantic validity instead of the first DOM
  match. Capture the instance set before a batch mutation, then restore or
  release the same captured instance set.

## Errors and observability

- Loading, empty, error, permission, and partial-data states are UI states, not
  afterthoughts; never swallow errors to appear successful, keep fallbacks
  visible and traceable, and log diagnostic context without leaking secrets.
- Pair client-side upload/form checks (MIME, byte size, dimensions, preserving
  the previous valid asset on replacement failure) and permission-aware UI
  gating with explicit server-side authorization, payload validation, and
  version/concurrency checks (`409` conflict reconciliation).

## Dependencies

- Check `package.json` before importing.
- Prefer existing project libraries and primitives.
- Do not add a large dependency for a simple local behavior.
- One icon family per surface unless the project already mixes families.
- For design systems, use official packages when the brief clearly maps to one
  and the project can accept the dependency.

## Reusable component craft

- Make the common path low-friction, but keep state ownership and failure
  behavior explicit. A tiny API that hides global side effects is not a better
  API.
- Invest in excellent defaults before adding option count. Most consumers keep
  the default timing, spacing, copy, focus, and accessibility behavior.
- Name components and actions for their user-visible role. Memorability is
  useful only when discoverability, semantics, and package conventions remain
  clear.
- Handle invisible lifecycle edges: interruption, focus restoration, pointer
  capture, Reduced Motion, hidden-document timers (pause remaining-time timers
  on `visibilitychange` per `motion-patterns.md`), unmount during async work,
  rapid reinvocation, and stable hover/pointer regions across stacked motion.
- For distributed components, provide interactive examples with copyable usage,
  states, and accessibility behavior; prefer one cohesive behavior over an
  untestable matrix of independent timing knobs.

## Review checklist

- Confirm task clarity, minimal changed surface, stable module boundaries,
  observable failure paths, rollback safety, and simpler native/browser
  primitives before shipping.
- Respect explicit output budgets strictly: when a review or plan specifies a
  line limit (such as `<= 150` or `<= 180` lines), target ~85% of the cap
  (e.g., `<= 155` lines for `180`) using compact Markdown tables for findings,
  fixes, and acceptance checks instead of multi-paragraph per-finding sections.
