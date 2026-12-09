# Historical cross-agent evidence

Historical snapshots are immutable evidence for the exact prompt, scorecard,
Skill tree, and runner contract used at collection time. They are excluded
from active release validation and cannot satisfy current-source gates.

`v0.7.0/` preserves the score-v5/run-v3 Codex and Pi projection tranche
collected on 2026-09-19 against the pre-monorepo `0.7.0` source (`ab0ca11`,
`2c4cc3c`). Those commits are not in the craft67 history and the Skill has
changed since, so the tranche cannot satisfy a current-source gate.

Validate archived tranches separately with:

```bash
python3 scripts/design_craft_cross_agent_validate.py \
  --history-root evals/cross-agent/history
```

Earlier superseded tranches (`2026-07-11-v2/`, `2026-07-12-v3/`, `v0.5.0/`,
`v0.5.4/`, `2026-10-11/`, and `2026-10-23-pre-upstream-adoption/`) are
preserved in git history.
