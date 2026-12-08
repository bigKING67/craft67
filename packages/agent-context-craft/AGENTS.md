# agent-context-craft

- `skills/agent-context-craft/` is the installable Skill product; keep it strictly separate from `review-craft` (read-only code review lives in `packages/review-craft`; prose-to-code hardening and blinded ablation evals live here).
- Run `python3 scripts/check.py` before committing (enforces stdlib-only imports, `SKILL.md` <= 140 lines, version parity, and hygiene); sync `~/.agents/skills/agent-context-craft` (excluding `__pycache__`) when Skill contents change and verify with `diff -rq`.
