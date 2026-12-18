# Current cross-agent evidence status

Generated from `evidence-status.json`; do not edit by hand.

| Host | Status | Reason |
|---|---|---|
| codex | pending | Codex CLI on this runner uses OAuth token auth in ~/.codex/auth.json; isolated cross-agent runs require API-key auth to prevent token rotation inside temporary CODEX_HOME. Earlier 0.8.1 tranche remains in git history. |
| pi | observed | Current 0.10.0 behavior projection (openai/gpt-6.3-astra, medium), with retained host output and score v5. |
| cursor | pending | cursor-agent CLI is not installed on this runner; no current-source 0.10.0 run has been admitted. |
| claude | pending | Claude CLI on this runner is not logged in; no current-source 0.10.0 run has been admitted. |
