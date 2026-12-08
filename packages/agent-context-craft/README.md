# Agent Context Craft

Audit repository agent-facing text (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursor/rules`,
`skills/**`, architecture/spec markdown), convert mechanically enforceable rules into
executable checks (code, types, lints, tests), and prove whether remaining prose earns its
context window via pre-registered, bidirectionally blinded ablation evals.

## Product Boundary

- **In scope**: repo-tracked agent instructions, rules, skills, and agent-targeted spec
  markdown, plus executable checks that replace them and deterministic ablation helpers.
- **Out of scope**: ordinary feature/bug coding, code/security reviews (`review-craft`),
  task tracking (`workflow-craft`), human-facing proposals/READMEs (`write-craft`), and
  Codex-only host tuning (`codex-best-practices`).
- **Protected by default**: runtime-loaded product prompts referenced by code, historical
  task/evidence/Trellis records, changelogs, licenses, and vendored/upstream submodules.

## Install

Copy `skills/agent-context-craft` into your shared Agent Skills directory (for example
`~/.agents/skills/agent-context-craft`). All bundled scripts run with `python3 -B` using
only the Python 3.11+ standard library.

## Deterministic Helpers

- `scripts/inventory.py`: read-only inventory of agent-facing text with automatic
  code-reference detection for runtime prompts, protected zones, and a read-only
  `guardrails` probe of existing L2/L3/L6 checks (typecheck, lint/format, architecture
  boundaries, dead-code detection, test runners, CI gates).
- `scripts/ablation.py`:
  - `verify-commits`: proves condition commits (`A`/`B`/`C`) differ only in declared text globs.
  - `check-blinding`: scans worker-visible paths and organic task prompts for observer-effect
    vocabulary (`eval`, `ablation`, `judge`, `rubric`, `candidate`, `A-r1`, meta-cues).
  - `prep-worktrees`: spawns detached worktrees with opaque natural project slugs
    (`<out>/work/<project-slug>-<hex>`) so workers never see condition/replicate labels.
  - `audit-transcripts`: distinguishes files actually opened via tools from files merely
    present in the repo or system prompt, extracts optional turn/tool-call/token efficiency
    telemetry, and catches global-skill or cross-worktree leaks.
  - `blind-export`: exports scrubbed candidate diffs + probes with a sealed external keymap
    and single-pass unified-scale judge instructions.
  - `score`: unblinds grades, validates 3–6 behavioral criteria consistency and cross-family
    single-pass judge metadata, joins optional `--transcript-audit` efficiency medians/deltas,
    aggregates recurring `defects` into a layered `hardening_queue` (`L1_codebase_shape` →
    `L2_static_analysis` → `L3_testing_probe` → `L4_L5_state_or_runtime`), and applies the
    pre-registered prune rule.
  - `cleanup`: reclaims worktrees, snapshots, and build caches while preserving transcripts,
    diffs, probes, keymaps, and scorecards.

## Verification

```sh
python3 scripts/check.py
```
