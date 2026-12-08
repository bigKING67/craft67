# Changelog

## 0.4.1 — 2026-12-08

- Remove unused private helper `_extract_tool_strings_from_jsonl` from `scripts/ablation.py`
  (caught by the repository L2 dead-code guardrail).
- Extend `scripts/inventory.py` `probe_guardrails` with content-based detection of
  declarative `guardrails.json` contracts (`importBoundaries`, `deadCode`, `complexity`)
  and refactor manifest probing into a smaller helper.

## 0.4.0 — 2026-12-08 (included in 0.4.1 release)

- Upgrade Phase 1/2 classification to **Pyramid Descent** (`L1 Codebase Shape` >
  `L2 Static Analysis` > `L3–L5 Verification` > `L7 Irreducible Judgment`) so enforceable
  rules sink to the lowest-cost deterministic layer before pruning prose.
- Add read-only `guardrails` surface probing to `scripts/inventory.py` (scanning tracked
  configs and `pyproject.toml`/`package.json` scripts for typecheck, lint/format,
  architecture boundaries, dead-code detectors, test runners, and CI gates while excluding
  vendored/upstream directories).
- Add run-efficiency telemetry (`assistant_turns`, `tool_calls`, and optional `usage`
  tokens without fabricating missing token counts) to `ablation.py audit-transcripts` and
  optional `--transcript-audit` join/deltas in `ablation.py score`.
- Add deterministic `hardening_queue` aggregation in `ablation.py score` to cluster
  recurring judge `defects` across replicates/conditions and suggest target hardening
  layers instead of adding new prose.

## 0.3.0 — 2026-12-05

- Package `agent-context-craft` as an independent sibling package in `craft67` with an
  offline gate (`scripts/check.py`) and zero third-party runtime dependencies.
- Add bidirectional anti-observer-effect blinding (`check-blinding` command + opaque
  natural project-shaped worktree slugs `<out>/work/<project-slug>-<hex>` in
  `prep-worktrees` + optional `--strict-blinding`) so workers never see `A-r1` or eval
  vocabulary in paths or prompts.
- Support judge-only 3–6 concrete behavioral rubric criteria (`criteria_scores`) in `score`
  with exact sum validation, per-condition criterion medians (`criteria_medians`), and
  optional `--require-criteria` enforcement.
- Add single-pass unified-scale cross-model-family judge auditing (`worker_model_family`,
  `judge_model_family`, `scoring_mode: single_pass_comparative`, `judge_audit` warnings,
  and optional `--require-cross-family` enforcement), selectively informed by
  `poteto-mode` (`pstack` `playbooks/eval.md`) while retaining pre-registration and
  prune-by-default discipline.

## 0.2.0

- Deterministic read-only inventory with runtime-prompt code-reference protection,
  `verify-commits`, `prep-worktrees`, `audit-transcripts`, `blind-export`, `score`, and
  `cleanup`.
