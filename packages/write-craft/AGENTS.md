# Write Craft Repository Guidance

`skills/write-craft/` (with its zero-dependency Python 3.10+ scripts) is the sole installable product; package-root directories (`scripts/`, `tests/`, `evals/`, `docs/`, `upstreams/`) are governance-only and must never become runtime dependencies.

## Scope & Fidelity Boundary

- Maintain **dual fidelity tracks** (**Source-Bound** strict zero-leak reorganization vs **Craft-Driven** insight prose within hard truth boundaries), preserving uncertainty, trade-offs, machine-readable literals, and the distinction between planned, implemented, and verified behavior.
- Push deterministic copy, typography, paragraph-unwrapping, Han-budget, link, and style heuristics into `skills/write-craft/scripts/` rather than expanding prose rules.
- Exclude advertising copy, promotional advertorials, product UI microcopy, complete API reference manuals, document-platform write operations (Feishu/Word), and pure visual formatting.
- Default to producing a complete draft when material is sufficient; ask questions only when missing facts alter the decision, scope, cost, acceptance, or material risk.

## Adding a Scenario & Source Hygiene

- Keep `SKILL.md` restricted to cross-scenario rules, routing, and script pointers; place scenario-specific rules in a flat `skills/write-craft/references/<scenario>.md` file defining reader, reading order, preserved commitments, delivery companions, and any core-rule overrides (such as labeled hypotheses in postmortems).
- Pair every new scenario with behavior cases and a neighbor-exclusion routing case, updating routing metadata without dropping required discrimination phrases.
- Verify license terms per upstream source path before adapting concepts; write independent implementations rather than copying text with missing or unclear reuse terms.
