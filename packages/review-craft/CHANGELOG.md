# Changelog

## 0.7.4 — source update 2026-10-17 (not published)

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
This update adds no schema, runtime dependency, automated multi-pass workflow, target
source mutation, or runtime history comparison.
It does not claim a new model evaluation, host acceptance, installation, tag, or publication.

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
