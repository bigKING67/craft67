# Changelog

## 0.7.10 — 2026-12-18

### Workflow-craft v2 handoff envelope & task-commit freshness compatibility

- Fix real `workflow-craft` v2 handoff interoperability in
  `skills/review-craft/lib/review_craft/workflow_proof.py`: accept canonical
  `"kind": "Handoff"` envelopes produced by `twc handoff --draft` alongside legacy
  `"record_type": "Handoff"` fixtures, and treat trailing commits on top of
  `handoff.json["code"]["head"]` that advance `HEAD` strictly via `.workflow/tasks/**` or
  `.team-workflow/tasks/**` (verified with `git merge-base --is-ancestor` and
  `git diff --no-renames --name-only -z`) as `HEAD_MATCH_CLEAN` / `HEAD_MATCH_DIRTY` rather
  than false-positive `STALE_HEAD`. Any post-handoff commit modifying source, docs, config,
  or `.workflow/` policy/contracts continues to emit `STALE_HEAD` (`handoff_stale_head`).
- Expand L3 targeted security & integrity mutation checks in `scripts/mutation_check.py` from
  25/25 to 27/27 kills covering v2 `kind == "Handoff"` envelope intake and task-record-only
  `HEAD` advance bounds. Frozen `review-craft.run.v5` schemas and read-only target boundaries
  are unchanged.

This release does not claim npm registry publication or a new model-quality/real-host
evaluation.

## 0.7.9 — 2026-12-18

### Executable REVIEW.md base-commit trust & nit-cap governance

- Add strictly read-only `REVIEW.md` trust-boundary enforcement in
  `skills/review-craft/lib/review_craft/review_policy.py`, exposed via the new
  `review-policy --target <dir> [--mode review|diff|focus] [--base <rev>]` CLI subcommand
  and surfaced as an optional advisory `reviewPolicy` summary in `preflight` stdout when
  `REVIEW.md` is present. In `diff` mode, `REVIEW.md` is loaded directly from the immutable
  Git `base` commit blob (`git ls-tree` + `git cat-file`, rejecting `120000` symlinks):
  worktree edits or deletions fall back to the base commit (`BASE_AUTHORITATIVE_DIFF_MODIFIED`),
  and unmerged `REVIEW.md` files newly added in the diff are quarantined
  (`UNTRUSTED_ADDED_IN_DIFF`).
- Enforce asymmetric read-only `REVIEW.md` guardrails and Nit-storm prevention: scan trusted
  `REVIEW.md` text for forbidden P0/P1 waiver, coverage-exclusion, or command/network
  policy-override directives (`authoritativeForCommands: false`, `waivesCoverage: false`,
  `waivesHighPriority: false`), extract declared Nit caps clamped to `0..5` (default `5`),
  and codify the 5-nit-per-pass cap plus recurring defect-pattern promotion in
  `references/finding-lifecycle.md`. Frozen `review-craft.run.v5` canonical schemas are
  unchanged; L3 targeted security mutation checks expand from 22/22 to 25/25 kills.

This release does not claim npm registry publication or a new model-quality/real-host
evaluation.

## 0.7.8 — 2026-12-08

- **High-assurance L4 DST verification**: add 100-seed deterministic simulation testing (`tests/test_dst_review_machine.py`) verifying review ledger transitions, remediation gating, and evidence integrity alongside the 22/22 baseline-verified L3 security mutation gate (`scripts/mutation_check.py`) and full `scripts/release_gate.py` candidate verification.

## 0.7.7 — 2026-12-08

### Workflow proof intake & security mutation gate

- Add strictly read-only `.workflow/tasks/*/handoff.json` (and legacy `.team-workflow/`)
  proof-packet inspection in `skills/review-craft/lib/review_craft/workflow_proof.py`,
  exposed via the new `workflow-proof --target <dir>` CLI subcommand and surfaced as an
  optional advisory `workflowProof` summary in `preflight` stdout when handoffs exist.
  Every handoff is treated as untrusted advisory claims (`authoritative: false`,
  `waivesCoverage: false`, `waivesPriority: false`) with symlink/path-traversal rejection,
  live Git `HEAD`/dirty freshness classification, independent SHA-256 re-verification of
  declared `proof_artifacts`, and explicit warnings for `merge_authorized: true`, stale
  `HEAD`, dirty worktrees, `unit_only_warning`, and `non_hermetic_checks`. Frozen
  `review-craft.run.v5` schemas and read-only target boundaries are unchanged.
- Add zero-dependency targeted security & integrity mutation testing in
  `scripts/mutation_check.py` (22 mutants across `contract_core.py`, `contracts.py`,
  `score_validation.py`, `review_validation.py`, `run_evidence_validation.py`,
  `evidence.py`, `assurance.py`, and `workflow_proof.py`, verified with `tests_run >= 1`
  real assertion kills in isolated temp copies) wired into `scripts/release_gate.py`.
- Close 6 test blind spots exposed by the initial mutation run in
  `tests/unit/test_security_invariants.py` (`safe_relative` traversal rejection,
  `configFingerprint` tampering, unresolved `P0/P1` findings blocking final scorecards,
  mutated command receipts refused for `E2`, scorecard deduction arithmetic conservation,
  and `PENDING` coverage rejection on final validation) and ensure `tests/__init__.py`
  registers the runtime library path for order-independent standalone test runs.

This release does not claim npm registry publication or a new model-quality/real-host
evaluation.

## 0.7.6 — 2026-12-08

### Runtime cleanup

- Remove dead private helper wrappers (`_matches` and `_is_in_scope`) in
  `skills/review-craft/lib/review_craft/repository.py` superseded by the compiled
  matchers in 0.7.4 (caught by the repository L2 dead-code guardrail). Canonical
  schemas, CLI behavior, and read-only boundaries are unchanged.

This release does not claim npm registry publication or a new model-quality/real-host
evaluation.

## 0.7.5 — 2026-12-08 (included in 0.7.6 release)

### Review guidance

- Add **differential testing** (comparing baseline and candidate implementations over a
  shared corpus of real, boundary, or generated inputs) and **syntax-tree codemods** for
  multi-site legacy API retirement to `references/simplification.md` (`Verify an
  authorized cut`).
- Add **dual-pattern contagion** (surviving legacy APIs, deprecated parallel paths, or
  comment-as-escape-hatch hacks that cause human and agent edits to copy broken patterns)
  as an investigation lead in `references/simplification.md` and a future-amplification
  priority signal in `references/finding-lifecycle.md`.
- Strengthen anti-tautology test-sensitivity guidance in `references/quality-model.md`
  and `references/finding-lifecycle.md`: flag mock-heavy unit tests that bypass claimed
  integration/contract/persistence boundaries, and guide bounded mutation-sensitivity
  inspection and red-before-green remediation verification while keeping reviews strictly
  read-only and dependency-free.
- Expand `references/state-machines.md` Stage 2 with a verification-method selection
  matrix adding **Seeded Deterministic Simulation Testing (DST) / record-and-replay**
  over real code and optional local **SMT / Design-by-Contract (Z3)** alongside Tier 1
  BFS/DFS and Tier 2 TLA+/TLC, while preserving `allowInstall=false` and Stage 3
  counterexample trace-back gates.
- Frame `SKILL.md` delivery as **proof-first** (lead with proven invariants, decisive
  proof artifacts, and unproven/rejected boundaries rather than line-by-line diff
  commentary) without adding a new schema, mode, or runtime dependency.

This release adds no schema, mode, or runtime dependency and does not claim npm registry
publication or a new host/model evaluation.

## 0.7.4 — 2026-12-05

### Review guidance

- Describe whether a finding is introduced, exposed, pre-existing, or undetermined relative
  to an explicit change boundary. Require causal base/current evidence and keep attribution
  separate from validation, severity, and priority through existing free-text fields.
- Guide explicitly requested host re-review toward the new diff and affected behavior,
  retain prior candidate dispositions, and reassess the approach after three non-converging
  review-and-fix rounds. Keep unchanged-source command retries and immutable canonical
  evidence separate from host review rounds.
- Add project-specific failure-mode examples and accepted-tradeoff guidance to the quality
  model and engineering-context template. Connect observable failures to invariants and
  decisive checks while preserving repository trust and command-authorization boundaries.
- Define an asymmetric read-only `REVIEW.md` trust boundary in `authority-and-scope.md`
  and `quality-model.md`: separate automated checks, scoped `AGENTS.md`,
  `.review-craft.json`, and `REVIEW.md`; bind `REVIEW.md` to the immutable `base` commit
  in `diff` mode; allow domain focus and style/nit exclusions while forbidding command
  execution, canonical coverage removal, policy relaxation, or P0/P1 waivers.
- Add on-demand `references/state-machines.md` for bounded high-consequence stateful
  cores: extract scattered state variables, events, and Safety/Liveness invariants; run
  zero-dependency bounded exploration first with optional local TLA+/TLC when available;
  enforce counterexample trace-back against real source controls before `CONFIRMED`
  promotion; and register decisive external artifacts as `artifact:<id>`.

Selectively informed by [How the Claude Code team does code review](https://claude.dev/blog/solving-code-review-at-anthropic/)
and implicit state-machine model-checking workflows.
This release adds no schema, runtime dependency, automated multi-pass workflow, target
source mutation, or runtime history comparison.
It does not claim npm registry publication or a new model-quality/real-host evaluation.

### Scope selection

- Normalize repeated leading `./` prefixes in current scope selectors so equivalent
  directory, file, and root spellings retain the same canonical inventory. Keep literal
  filename whitespace and POSIX backslashes unchanged, and preserve frozen run.v3/v4
  selection semantics through the existing private compatibility path.
- Add real-Git and filesystem inventory regressions, root-selector union checks, and a
  CLI preflight/validation regression. Refresh only the Alibaba reference pin and reviewed
  blobs for this selective adaptation; keep earlier adaptation provenance and exclusions.

### Runtime performance

- Replace $O(N^2)$ Python suffix import scans in `build_dependency_map` with a precomputed
  unique-suffix index, traverse only Python statement containers instead of all expression
  AST nodes, pre-filter JS/TS import lines, and avoid repeated `PurePosixPath` allocations.
- Compile repository glob/scope matchers once per inventory pass, parallelize independent
  read-only Git checks, submodules, and large-inventory file hashing in coarse chunks,
  reduce per-file `stat` calls to a single `os.lstat`, and add a lightweight `git_status`
  helper to eliminate redundant `inspect_git` and `fingerprint_inventory` calls.
- Lazy-load CLI subcommand modules in `cli_parser.py`, remove per-node schema-dict copies
  and repeated `$ref` parsing in `schema_validation.py`, and add optional `--batch` support
  to `anchor-location` to anchor multiple locations in a single verified projection pass.

## 0.7.3 — source update 2026-09-23 (not published)

### Verification

- Add the read-only `verification-input --run-dir` command and
  `review-craft.assurance-verification.v2`. Bind independent assessments to the complete
  canonical findings document using `findingsSha256`, in addition to run and source identity.
- Require exactly one receipt matching the current findings content. Preserve stale receipts
  without accepting them for finalization; material changes require renewed assessment.
- Keep sealed v1-only historical runs validation-readable. New assured finalization requires
  v2; existing draft v1 receipts do not qualify. No automatic migration is performed.
- Serialize verification input as ASCII-safe JSON for Windows redirected output. JSON decoding
  preserves Unicode findings and their canonical digest.

### Git and upstream references

- Preserve whitespace in current Git repository root identities without changing frozen
  legacy identity semantics. Cover special filenames, renames, and deletions with real Git tests.
- Register `cloudflare/security-audit-skill` as a selectively absorbed reference, with pinned
  source blobs, license attribution, candidate falsification guidance, precise blockers, and
  reassessment requirements. Do not import its full security-audit or multi-agent workflow.
- Refresh Cursor and Alibaba reference pins and selected Alibaba path-handling surfaces.
  Enforce the upstream check's offline default in tests.

This entry records the source version and installed runtime update only. It is not evidence
of a published tag, GitHub Release, npm package, or new host-quality evaluation.
