---
name: agent-context-craft
description: Audit repository agent-facing text (AGENTS.md, CLAUDE.md, GEMINI.md, .cursor/rules, skills, architecture/spec markdown), replace mechanically enforceable prose with executable code, types, lints, or tests, and run pre-registered blinded 3x3 ablation evals to prove what remaining text earns its context window. Use for repo-wide instruction hygiene, prose-to-code hardening, or model-upgrade context pruning. Do not use for ordinary coding, task tracking (workflow-craft), code/security reviews (review-craft), human proposals/READMEs (write-craft), Codex-only host tuning (codex-best-practices), or OpenViking memory management.
tags:
  - agent-context
  - ablation
  - eval
  - lint
  - pruning
  - harness
metadata:
  version: "0.4.0"
  family: "craft67-compatible"
---

# Agent Context Craft

Treat unstructured agent-facing prose as a liability until it earns its context window. Replace mechanically enforceable rules with code, types, lints, or tests, then prove remaining text empirically via bidirectionally blinded ablation.

## Scope & Exclusions

- **In scope**: repo-tracked agent instructions (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursor/rules/**`, `.agents/rules/**`, `.claude/rules/**`, `skills/**`), architecture/spec markdown aimed at agents, and executable checks that replace them.
- **Out of scope**: ordinary feature/bug work; task lifecycle (`workflow-craft`); code/security review (`review-craft`); human-facing proposals/READMEs (`write-craft`); host-specific Codex config (`codex-best-practices`); OpenViking memory operations (`openviking-memory`).
- **Protected by default (never delete blindly)**: runtime-loaded product prompts referenced by code, historical task/evidence/Trellis records (`.workflow/tasks/**`, `.workflow/contracts/**`, `.trellis/**`), `CHANGELOG*`, `LICENSE*`, and vendored/upstream submodules (`upstreams/**`, `vendor/**`). Expanding into these requires explicit user authorization.

## Workflow

Run all bundled scripts with `python3 -B` (Python 3.11+ stdlib only; no extra deps).

### 1. Inventory & Classify (read-only first)

Record the exact Git baseline (`HEAD` SHA + dirty status) and run the deterministic inventory (covers both agent-facing text and existing L2/L3/L6 deterministic guardrails):

```sh
python3 -B <skill>/scripts/inventory.py --project <repo> --format md
```

Classify every claim in non-protected files into one bucket, pushing rules as far down the determinism pyramid as possible:
1. **Restates code/types or already enforced** — already obvious in code/types or covered by detected L2/L3 guardrails → **delete**.
2. **Mechanically enforceable** — push to the lowest viable layer, then delete prose:
   - **L1 Codebase shape (best, 0 token / 0 wait)**: make illegal states unrepresentable via types/schemas, or retire dead/legacy APIs that agents copy (route complex code cuts to `review-craft` `simplification.md`).
   - **L2 Static analysis**: typecheck strictness, custom lint rules, import-boundary/dependency checks, unused-export/dead-code checks.
   - **L3–L5 Verification**: integration/contract/property/golden tests or runtime assertions/invariants.
3. **Irreducible judgment call (L7)** — policy, trade-off, or external boundary no lower layer can decide → **candidate to keep** (concise, subject to Phase 3 ablation).

Inspect actual code, types, tests, and detected guardrails before classifying; never assume a claim is unenforced or unused without checking.

### 2. Enforce Before Prune

- Implement the lowest-layer executable check (L1 shape → L2 static → L3–L5 test/assertion) for bucket #2 **before** deleting corresponding prose.
- Add a negative fixture or red-test proving each new check catches a real violation.
- Flag misleading comment-as-escape-hatch prose or dual legacy patterns as L1/L2 cleanup candidates without overstepping into `review-craft`.
- Delete verified bucket #1 and now-enforced bucket #2 prose; shrink root instructions to irreducible judgment calls only.
- Preserve unrelated working-tree WIP; never commit, push, or rewrite history without authorization.

### 3. Pre-Registered Bidirectionally Blinded Ablation Eval

Before keeping remaining instructions/skills, read [references/ablation-rubric.md](references/ablation-rubric.md) and pre-register:
- 1–2 representative real repo tasks with **organic user prompts** (zero eval vocabulary or meta-cues), automated stress probes, and **3–6 judge-only observable behavioral rubric criteria**;
- 3 clean commits (`A`: full current text, `B`: domain-only text, `C`: minimal root only / 0 extra skills) differing **only** in the text under test;
- replicate count (default `>= 3` fresh isolated runs per condition), cross-family single-pass blind judge, and numeric prune rule (e.g., drop the larger text set unless its median beats the smaller set by `>= 2.0` points without probe regressions).

Execute with the deterministic helpers:

```sh
# 1) Verify worker prompts & paths contain zero observer-effect leaks
python3 -B <skill>/scripts/ablation.py check-blinding \
  --prompt "<organic user prompt>" --path "<tmp>/ws-01"

# 2) Prove A/B/C differ ONLY in declared text globs (blocks code/test drift)
python3 -B <skill>/scripts/ablation.py verify-commits --repo <repo> \
  --commit A=<shaA> --commit B=<shaB> --commit C=<shaC> \
  --text-glob 'AGENTS.md' --text-glob 'docs/*.md' --text-glob '.agents/skills/**'

# 3) Spawn fresh detached worktrees under opaque project-shaped slugs (never A-r1)
python3 -B <skill>/scripts/ablation.py prep-worktrees --repo <repo> --out-dir <tmp>/ws-01 \
  --project-slug <repo-name> --strict-blinding \
  --commit A=<shaA> --commit B=<shaB> --commit C=<shaC> \
  --text-glob 'AGENTS.md' --text-glob 'docs/*.md' --text-glob '.agents/skills/**' --replicates 3

# 4) After isolated agent runs complete, audit raw transcripts for opened files & leaks
python3 -B <skill>/scripts/ablation.py audit-transcripts --manifest <tmp>/ws-01/run-plan.json \
  --inventory <tmp>/inventory.json --out <tmp>/transcript-audit.json

# 5) Export scrubbed blinded diffs + probe artifacts (keymap stays strictly outside judge dir)
python3 -B <skill>/scripts/ablation.py blind-export --manifest <tmp>/ws-01/run-plan.json \
  --out-dir <tmp>/judge-bundle --keymap-out <tmp>/sealed-keymap.json

# 6) After cross-family judge grades all candidates in one pass on 3-6 criteria, score
python3 -B <skill>/scripts/ablation.py score --keymap <tmp>/sealed-keymap.json \
  --grades <tmp>/judge-grades.json --transcript-audit <tmp>/transcript-audit.json \
  --min-replicates 3 --prune-threshold 2.0 --require-criteria --require-cross-family

# 7) Immediately reclaim worktrees / standalone copies (preserves logs, diffs, probes, keymap, scorecard)
python3 -B <skill>/scripts/ablation.py cleanup --manifest <tmp>/ws-01/run-plan.json
```

### 4. Report, Prune & Harden

- Report the full scorecard (per-criterion medians, `judge_audit`, `efficiency_medians`, and `hardening_queue`), exact baseline SHA, files opened vs never opened, transcript leak findings, and where extra text helped or hurt.
- Delete every doc/rule/skill that fails the pre-registered prune rule.
- Work through `hardening_queue`: convert recurring defects observed during evals into L1–L5 code/lint/test guardrails — never into new prose.
- Run `ablation.py cleanup` (after `blind-export` / `score`) so replicated Rust/Node build caches never linger on disk.

## Non-Negotiable Guards

1. **No fake empiricism**: never present inventory, static review, or incomplete replicates as a completed ablation; report static findings, executable checks, and live evals separately.
2. **Baseline integrity**: never run ablations on a dirty or unrecorded baseline; never mutate unrelated WIP in the active repo.
3. **Code-first deletion gate**: never delete enforceable prose before its replacement check passes both positive and negative (red-test) verification.
4. **Protected-zone gate**: never prune runtime-loaded prompts, historical task records, changelogs, or out-of-scope human docs merely because they are Markdown.
5. **Opened ≠ injected**: never claim a doc/skill helped unless raw transcripts prove it was actually opened (not merely sitting in the repo or system prompt).
6. **Bidirectional strict blinding**: scrub eval vocabulary (`eval`, `ablation`, `judge`, `rubric`, `candidate`, `A-r1`, meta-cues) from worker paths and organic prompts to prevent observer effects, and keep condition labels, SHAs, worktree paths, and keymaps out of the judge bundle.
7. **Authorization boundaries**: ask before paid/high-volume model runs, deleting user-facing docs, or pushing/merging pruned branches.
8. **Workspace hygiene**: always run `ablation.py cleanup` once diffs, probes, transcripts, and grades are captured; never leave compiled replicate worktrees, `snapshots/`, or `runs/*/repo` copies behind.
