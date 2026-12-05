# Changelog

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
