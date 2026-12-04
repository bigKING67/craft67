# 项目开发模式

个人与团队共用同一套契约、验证与接续链路；模式决定新任务的协作要求，不改变用户权限、保护规则或既有任务的评审要求。单人多 Agent 可选 `personal`；团队仓库的单人任务沿用 `team`。

## 全局入口与项目固定版本

全局 Skill 只做发现与路由，任务与证据始终走项目固定副本；全局升级不自动升级项目：

```sh
python3 <global-skill>/scripts/twc.py --project <repo-or-child> entry --host codex
```

Claude 用 `--host claude`，Pi 用 `--host pi`。返回 `use_project_runtime` 时后续只用返回的 `cli` 与 `skill`；返回 `pin_project_runtime` 时，先按“首次选择”确认模式并在授权内固定副本，再由项目 CLI 初始化：

```sh
python3 <global-skill>/scripts/twc.py --project <repo> entry --host codex --apply
python3 <returned-project-cli> --project <repo> init --mode personal --apply
```

`entry --apply` 只写当前宿主的项目 Skill，不初始化模式、不改用户规则或宿主配置。

## 首次选择

未初始化项目返回 `selection_required` 时询问个人（推荐）或团队，未答复不运行 `init`。个人模式确认后预览并应用（默认以当前提交为本地基线，长期集成分支传 `--base-ref main`）：

```sh
python3 <skill>/scripts/twc.py --project <repo> init --mode personal
python3 <skill>/scripts/twc.py --project <repo> init --mode personal --apply
```

个人任务使用 `local:<slug>`（无需 remote、平台或 Token，契约可省略 `integrator`），按 [任务循环](task-loop.md) 使用 `prepare` / `verify` / `handoff --draft`。

## 团队接入

团队模式使用 `init --mode team`（无平台也可建 `local:<slug>`，但契约须填 `integrator`）。接入 CNB/Gitea/GitHub 须显式传入连接参数，并按 provider 读取 [CNB](cnb.md)、[Gitea](gitea.md) 或 [GitHub](github.md)；已有 Trellis 流程加 `--workflow-owner trellis`：

```sh
python3 <skill>/scripts/twc.py --project <repo> init --mode team \
  --provider cnb --base-url https://cnb.cool --repository company/product --base-ref origin/main
```

核对预览后加 `--apply`。

## 跨平台配置与已有项目

策略哈希绑定 `config.toml` 原始字节。新项目初始化已写入 `.workflow/.gitattributes`（`/config.toml -text`）与 UTF-8/LF，应与配置一同提交。若旧项目在 Windows/Mac 跨 clone 仅因换行出现 `stale`，核对 Git blob 与工作区字节后，在授权内把 `/config.toml -text` 合入数据目录内的 `.gitattributes` 并统一配置字节，旧记录保持原样，按正常流程补验。

## 后续切换

```sh
python3 <skill>/scripts/twc.py --project <repo> mode
python3 <skill>/scripts/twc.py --project <repo> mode --set team
python3 <skill>/scripts/twc.py --project <repo> mode --set team --apply --approved-policy <policy_sha256>
```

先预览确认对当前任务和旧验证失效的影响；授权覆盖时带预览的 `policy_sha256` 应用（首次补接平台可同时传 `--provider`/`--base-url`/`--repository`）。切换保留全部历史记录、署名与旧任务集成要求，策略变更后旧验证失效须重验。
