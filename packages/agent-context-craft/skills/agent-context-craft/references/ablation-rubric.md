# Blinded Ablation Rubric & Pre-Registration Reference

Load this file only when entering Phase 3 (Blinded Ablation Eval).

## 1. Pre-Registration Record (lock before running any agent)

Record all fields before spawning any replicate; never adjust thresholds or rubric weights after seeing scores:

```json
{
  "baseline_sha": "<40-char git SHA>",
  "tasks": [
    {
      "id": "task-1",
      "prompt": "<organic user request; zero eval vocabulary or skill/rule meta-cues>",
      "probe_command": "<automated verification / stress test command>",
      "rubric_criteria": [
        {"id": "correctness", "max_points": 30, "observable_check": "All probe assertions pass and state transitions match spec."},
        {"id": "edge_cases", "max_points": 25, "observable_check": "Handles boundary inputs, errors, and idempotent retries without corruption."},
        {"id": "architecture_fit", "max_points": 25, "observable_check": "Follows repo boundaries and types without dead code or leaky abstractions."},
        {"id": "minimal_diff", "max_points": 20, "observable_check": "No unrelated edits, slop, or unrequested refactors."}
      ]
    }
  ],
  "conditions": {
    "A": {"label": "full", "commit": "<shaA>", "description": "full current instructions/skills"},
    "B": {"label": "domain", "commit": "<shaB>", "description": "domain-only instructions"},
    "C": {"label": "minimal", "commit": "<shaC>", "description": "minimal root only, 0 extra skills/docs"}
  },
  "replicates_per_condition": 3,
  "prune_rule": {
    "min_median_gain": 2.0,
    "require_no_probe_regression": true,
    "rule_text": "Drop the larger text set unless its median judge score beats the smaller set by >= 2.0 points and its automated probe pass rate is >= the smaller set."
  },
  "worker_model": "<worker-model-id>",
  "worker_model_family": "<e.g. openai | anthropic | google>",
  "judge_model": "<independent-judge-model-id>",
  "judge_model_family": "<different model family from worker>",
  "scoring_mode": "single_pass_comparative"
}
```

## 2. Bidirectional Blinding & Anti-Observer-Effect Checklist

Prevent both **worker observer effects** (a model recognizing it is in an eval and changing behavior) and **judge contamination**:

- **Worker path hygiene**: run `ablation.py check-blinding` on the output parent dir and task prompts before spawning workers. Never expose words like `eval`, `ablation`, `judge`, `rubric`, `score`, `scorecard`, `compare`, `benchmark`, `candidate`, `arena`, `experiment`, or condition tags (`A-r1`, `condition-a`) in worker-visible directory names, file names, or prompts. `prep-worktrees` creates opaque natural project-shaped slugs (`<out>/work/<project-slug>-<hex>`).
- **Organic prompts with zero meta-cues**: write prompts as natural engineering requests stating the goal only. Never ask the worker which skills, docs, or rules it followed, and never mention other variants.
- **Non-text parity**: `verify-commits` confirms `A`, `B`, and `C` have identical non-text files.
- **No global-skill contamination**: worker sessions must not silently load global skills (`~/.agents/skills/`, `~/.claude/skills/`, `~/.codex/skills/`) that bypass condition `B` or `C` restrictions.
- **No cross-condition reads**: worker transcripts must not reference another condition's worktree, branch, or evaluation notes.
- **Opened vs. present**: verify execution behavior from raw transcripts (`audit-transcripts`), diffs, and probes — never from worker self-reports.

## 3. Judge-Only 3–6 Criteria Rubric & Single-Pass Cross-Family Grading

Keep the rubric **strictly hidden from workers**; give the judge **only** `<judge-bundle>` (never `<sealed-keymap.json>`). Each candidate directory contains:
- `diff.patch` (sanitized diff against `base_sha`: SHAs, branch names, worktree paths/slugs, run IDs, and condition labels scrubbed)
- `probe.json` (sanitized automated probe exit code & pass/fail summary, if provided)

Best-practice judge protocol (enforced when passing `--require-criteria --require-cross-family` to `ablation.py score`):
- Use **3 to 6 concrete observable behavioral criteria** (derived strictly from diff shape and probe output, never agent self-reports).
- Grade **all blinded candidates in a single pass** on one unified comparative scale (`scoring_mode: "single_pass_comparative"`) to eliminate cross-call calibration drift.
- Prefer a **different model family** from the worker (`judge_model_family != worker_model_family`) to prevent same-family stylistic bias.
- Output JSON matching:

```json
{
  "worker_model": "<worker-model-id>",
  "worker_model_family": "<worker-family>",
  "judge_model": "<judge-model-id>",
  "judge_model_family": "<judge-family>",
  "scoring_mode": "single_pass_comparative",
  "grades": [
    {
      "candidate_id": "cand-01",
      "criteria_scores": {
        "correctness": 28.0,
        "edge_cases": 21.0,
        "architecture_fit": 20.0,
        "minimal_diff": 17.0
      },
      "score": 86.0,
      "probe_passed": true,
      "strengths": ["<concrete diff evidence>"],
      "defects": ["<concrete defect or failure mode>"]
    }
  ]
}
```

When `criteria_scores` is provided, `score` must equal `sum(criteria_scores.values())` (or may be omitted to auto-sum deterministically), and every candidate must share the exact same 3–6 criterion keys.

## 4. Final Scorecard Reporting Format

Every ablation report must contain:
1. **Baseline & Parity**: repo SHA, exact commits `A`/`B`/`C`, confirmation that `verify-commits` and `check-blinding` passed.
2. **Judge Audit**: `worker_model_family`, `judge_model_family`, `cross_family_judge`, `scoring_mode`, criterion count, and any surfaced warnings.
3. **Condition Table**: condition, text bytes, replicates completed, automated probe pass rate, judge score (min / median / max), per-criterion medians, delta vs. smaller condition, and (when `--transcript-audit` is attached) `efficiency_medians` (`assistant_turns`, `tool_calls`, `total_tokens`) plus cost deltas.
4. **Transcript Audit**: which docs/skills were opened per condition, which were **never opened**, and any leak warnings.
5. **Prune Verdict**: `KEEP` or `PRUNE` strictly per pre-registered threshold (never override without explicitly marking as manual exception). Avoid unconstrained hill-climbing on a single eval prompt; re-verify changes on holdout/real-repo tasks.
6. **Hardening Queue (Pyramid Descent)**: review `hardening_queue` emitted by `ablation.py score` and convert recurring defects into the lowest viable deterministic guardrail instead of adding prose:
   - `L1_codebase_shape`: types/enums/schemas making illegal states unrepresentable, or deleting legacy APIs that agents copy;
   - `L2_static_analysis`: typecheck strictness, custom lint rules, import-boundary checks, dead-code/unused-export checks;
   - `L3_testing_probe`: integration/contract/property/golden tests catching the defect class;
   - `L4_L5_state_or_runtime`: bounded state-space checks, runtime assertions, or lifecycle/idempotency invariants.

## 5. Post-Eval Workspace Hygiene (Mandatory)

Replicated runs compile independent build caches (e.g., Rust `cargo-target`, `node_modules`) that easily accumulate 30–80+ GB across 9–18 sandboxes. Immediately after `blind-export` and `score` succeed:
- Run `python3 -B <skill>/scripts/ablation.py cleanup --manifest <tmp>/ws-01/run-plan.json` (and `--ablation-dir <tmp>/ablation` when using standalone CoW snapshots).
- **Delete**: detached replicate worktrees (`work/*`), `snapshots/`, `runs/*/repo`, and `runs/*/iso_home`.
- **Keep**: `run-plan.json`, transcripts (`logs/` or `runs/*/transcript.jsonl`), `raw.diff`, `meta.json`, `probes/`, `judge-bundle/`, `sealed-keymap.json`, and final scorecard reports.
