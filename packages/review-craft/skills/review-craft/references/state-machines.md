# Implicit State Machines and Bounded Verification

Use this reference on demand when a review inspects a bounded, high-consequence stateful
core whose correctness depends on transition ordering, concurrency, retries, timeouts, or
crash recovery. It refines candidate discovery, validation, and evidence registration; it
does not define a new Review Craft mode, score, ledger, report, runtime dependency, or
source-editing authority.

This reference is independently written for Review Craft, informed by implicit
state-machine extraction and formal model-checking practices (such as TLA+/TLC), without
requiring any JVM or external formal-verification toolchain.

## Contents

1. Trigger criteria and non-triggers
2. Stage 1: Extract the implicit state machine
3. Stage 2: Tiered bounded exhaustive verification
4. Stage 3: Counterexample trace-back falsification gate
5. Recording evidence and proportional decisions

## Trigger criteria and non-triggers

Trigger this guidance only for bounded, high-consequence stateful cores where scattered
state variables and asynchronous or failure-driven transitions govern correctness, such as:

- lock, lease, ownership arbitration, or leader/worker handoff;
- connection, session, cache, stream, or process lifecycles and disposal;
- payment, billing, order, job-queue, or idempotent retry loops;
- crash recovery, checkpointing, multi-step persistence, or migration protocols;
- multi-actor coordination or async cancellation where booleans, nullable handles, timers,
  queues, and persisted fields implicitly encode state.

Explicit non-triggers:

- ordinary CRUD endpoints, stateless transformations, or pure formatting/parsing utilities;
- static configuration, schema declarations, or presentation/UI layout;
- whole-repository shotgun modeling. Model only the bounded stateful core that owns the
  risk.

## Stage 1: Extract the implicit state machine

Before writing any explorer, formal spec, or refactor proposal, extract the machine
directly from current read-only source:

1. **State variables**: enumerate every in-memory flag, enum, nullable handle, queue,
   timer/lease deadline, controller/callback, and persisted field that participates in the
   lifecycle. Cross-reference [simplification.md](simplification.md) lifecycle ownership
   mapping when parallel mechanisms represent overlapping transitions.
2. **Events and adversarial transitions**: list both normal calls and edge/failure events —
   duplicate delivery, out-of-order messages, timeout/expiry, cancellation, re-entrant
   callbacks, concurrent callers, partial I/O failure, and crash/restart recovery.
3. **Invariants**:
   - **Safety** ("nothing bad ever happens"): e.g., at most one active writer/owner, no
     double commit or charge, no post-dispose state mutation, no half-applied durable write
     exposed as committed.
   - **Liveness / progress** ("eventually makes progress under fair scheduling"): e.g., no
     permanent deadlock, orphaned lease, or unrecoverable stuck state.
4. **State × Event transition matrix**: map each reachable state and event to surface
   representable invalid states (impossible flag combinations), unhandled `(state, event)`
   pairs, and non-idempotent retries or re-entry windows.

Even when verification stops at Stage 1, a complete source trace proving an unhandled
transition, representable invalid state, or non-idempotent failure window is valid static
evidence under the normal validation rules in [finding-lifecycle.md](finding-lifecycle.md).

## Stage 2: Tiered bounded exhaustive verification

Keep the target repository strictly read-only. Write any temporary explorer script, formal
specification, model configuration, or trace output outside the target repository (for
example, under the run directory or system temporary directory). Never install Java,
TLA+, Z3, or third-party packages by default; `allowInstall` and `allowNetwork` boundaries
in [authority-and-scope.md](authority-and-scope.md) remain in force.

Choose the lightest verification method that matches the failure class:

| Failure class | Preferred method | Boundary |
| --- | --- | --- |
| Small lifecycle/protocol interleavings and deadlocks | Tier 1 zero-dependency BFS/DFS explorer | Default; stdlib only, written outside target |
| Randomized operation sequences and edge-case invariants | Existing stateful property-based test runner (Hypothesis / fast-check / proptest) | Only when already installed and authorized |
| Policy, permission, routing, pricing, or interval/overlap constraints | Tier 2 SMT / Design-by-Contract check (e.g., local Z3) | Optional; only when locally installed, never auto-installed |
| Real-code clock, retry, persistence, or fault-injection interleavings | Seeded Deterministic Simulation Testing (DST) / record-and-replay over real code | Eliminates code-to-model abstraction drift when a read-only harness exists |
| Critical multi-actor temporal concurrency or crash-recovery protocols | Tier 2 formal model checking (TLA+ / TLC) | Optional; only when explicitly requested or `assured` and locally installed |

### Tier 1: Zero-dependency bounded exploration (default)

Prefer zero-external-dependency exploration first:

- author a small, deterministic bounded BFS/DFS state-space explorer outside the target
  repository (for example, using Python standard library) over abstract state tuples and
  events to check Safety invariants and terminal deadlocks within small explicit bounds
  (such as 2–3 actors, 1–2 keys/resources, and bounded retry counts);
- where a read-only harness can drive the real code with a deterministic PRNG seed,
  simulated clock, and fault injection (**Seeded DST / record-and-replay**), prefer it to
  test actual implementation transitions without code-to-model abstraction drift; or
- reuse an existing stateful property-based test runner (such as Hypothesis, fast-check, or
  proptest) only if already installed in the target environment and authorized.

Keep domains minimal so exploration terminates deterministically and quickly without
exploding state space.

### Tier 2: Optional formal model checking (TLA+ / TLC) and SMT (Z3)

Use formal model checking or SMT verification only when explicitly requested by the user or
during an `assured` review of a critical concurrency, policy, or persistence protocol **and**
a local `tlc`, `tla2tools.jar`, or `z3` installation is already available:

- for temporal state protocols, author a minimal `.tla` specification and `.cfg` model
  configuration outside the target repository and run TLC read-only;
- for constraint-heavy policy, permission, routing, or interval invariants, author a minimal
  read-only SMT script outside the target repository to search for counterexample inputs;
- preserve the spec, config/script, and raw stdout/stderr (including any counterexample
  trace or model assignment);
- never auto-install a JVM or TLA+ toolchain or third-party solver; if formal checking is
  warranted but unavailable locally, fall back to Tier 1 or record the exact tooling gap
  rather than claiming formal verification.

## Stage 3: Counterexample trace-back falsification gate

A model counterexample is a **candidate lead, never automatic `CONFIRMED` proof**.
Code-to-model abstraction drift — omitted guards, over-approximated concurrency, missing
locks, or idealized I/O — frequently produces spurious counterexamples that cannot happen
in real code.

Before promoting any counterexample into a finding, trace every transition step back to
exact source locations and actively search for existing controls that block the path
(locks, transactions, single-threaded event-loop turns, serialization queues, atomic
compare-and-swap guards, or caller preconditions):

- **`CONFIRMED`**: every step maps to real target control flow, no existing control blocks
  the interleaving, and the failure is backed by an executable reproduction or a complete,
  unblocked source causal trace.
- **`LIKELY`** or **`BLOCKED`**: the path maps to real source flow, but one bounded
  runtime assumption remains unverified (for example, scheduler preemption, cross-process
  timing, or external broker reordering); name the exact missing check or assumption.
- **`REJECTED`**: an existing source control genuinely prevents the modeled transition;
  record the concrete control that falsified the model lead so false positives remain
  auditable.

A clean model run ("0 errors" from BFS or TLC) is **not** proof of bug absence in the
implementation. It proves only that the abstracted model satisfies the checked invariants
within its finite bounds, fairness assumptions, and modeled failure modes. Unmodeled I/O
faults, serialization bugs, or omitted callers remain outside that guarantee; state the
exact bounds and assumptions explicitly.

## Recording evidence and proportional decisions

In canonical `review-craft.run.v5` runs, register decisive external explorer scripts,
`.tla`/`.cfg` files, and raw check or counterexample outputs through `register-evidence`
and cite them as `artifact:<id>`; anchor every affected target span with `anchor-location`.
Never cite raw temporary paths directly in canonical artifacts.

Keep reviews read-only: never mutate target source to "fix all state-machine bugs" during
review. Recommend the smallest invariant-preserving remediation — such as replacing
scattered booleans with an explicit discriminated union or enum state machine, guarding a
transition atomically, adding an idempotency key, or serializing terminal disposal —
rather than a speculative rewrite. Any `REWRITE` decision still requires the full
compatibility, migration, rollback, and verification gates in
[finding-lifecycle.md](finding-lifecycle.md).
