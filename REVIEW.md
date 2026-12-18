# Review Instructions

Failure in `craft67` means weakening a package's safety/read-only boundary, leaking credentials or machine-local paths into shared artifacts, bypassing a deterministic gate or test to get a green build, or breaking a frozen exchange schema/protocol. Those are always Important (`P0`/`P1`).

- Every claim about runtime behavior or a defect requires a concrete `file:line` citation or reproducible counterexample.
- If a defect is part of a broader pattern across helpers or sibling modules, call out the pattern so all in-scope cases are fixed together.
- When `catalog.json`, `contracts/guardrails.json`, or a package `VERSION` changes, verify version mirrors (`scripts/versions.py --check`), package isolation, and L3 mutation coverage so gates are never silently relaxed.
- When a skill runtime (`skills/**`) changes, verify stdlib/declared dependency boundaries, symlink/path-traversal defenses, and read-only vs explicit-apply command contracts.
- Skip lockfiles, read-only `upstreams/` submodules, generated outputs, and formatting/import/complexity checks already enforced by CI and `scripts/guardrails.py`.
- Style, naming, and wording suggestions are a Nit. Report five of those at most, and on re-review focus on new changes, unresolved findings, and directly affected callers.
