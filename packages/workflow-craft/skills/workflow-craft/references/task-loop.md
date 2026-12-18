# 任务循环

`<skill>` 为本次实际加载目录（非开发源码）。需要 Python 3.11+ 和 Git；Windows 原生可用 `py -3` 或已确认的 `python`。下文 `twc` 指 `python3 <skill>/scripts/twc.py --project <repo>`。参数不确定时先查 `<cmd> --help`，不要把一个子命令的参数套到另一个子命令。

## 只读与副作用纪律

- 只读查看/接手仅用 `resume`、`task list`、`doctor --local` 与只读 Git 查询；不因 `next_actions` 自动执行 `prepare`、`verify --execute`、`handoff`、`git config --local` 或联网，只列为待办。
- 建议命令须如实标注副作用：`git config --get user.name` 为只读；`git config --local ...` 与 `prepare`（含 `--rebind`、`--offline`）均有本地写入。命令写入/联网矩阵见 [身份与命令副作用](identity.md#命令副作用与准备示例)。
- 准备登记的新任务契约可用 `twc contract init --output .workflow/plans/<slug>.json ...` 校验并生成（放在 `.workflow/tasks/` 之外），再由 `task create` 或 `prepare` 建立正式任务目录；缺失 `task.json` 的目录会使 `check` 失败。

## 独立任务生命周期

所有生命周期写命令须带 `--session <稳定会话ID>` 或设置 `TWC_SESSION_ID`（每会话生成并复用一个短 ID，不跨会话共用）。已有未纳入生命周期的 `prepare` 契约可用 `task start --task …` 显式接续。

| 命令 | 行为 |
| --- | --- |
| `task create --task local:<slug> --contract <path> [--parent local:<p>]` | 从契约建 `planning` 记录并绑定当前会话（平台任务可加 `--offline`） |
| `task list` / `resume --task …` | 只读查看任务树、验收与完成依据有效性（无需 session） |
| `task start [--task …]` | 显式绑定并进入 `in_progress`；换分支后需显式 `--task` 重绑 |
| `task pause` | 置 `paused` 并清除本会话绑定，保留其他会话指针 |
| `task finish` | 仅清除本会话绑定，不改变任务状态 |
| `task complete` | 核对契约、全部登记检查、验收与子任务均当前有效；有缺口则拒绝 |
| `task archive [--task …]` | 归档当前完成依据仍有效的 `completed` 任务并清本会话绑定；未绑定新会话须显式 `--task` |
| `task reopen --task …` | 显式重开 `completed`/`archived` 任务，保留历史并建立当前绑定 |

纯文字验收（`needs_review`）在 `task complete` 时可附 `--reviewed AC-2 --review-evidence <repo-relative-file>`（可重复）显式记录本地评审声明；材料须为真实可提交的评审依据，不可覆盖失败/过期自动检查，也不代表人工或平台认证。`execution.state` 为历史状态，读取完成有效性以 `execution.completion`（`current`/`stale`）为准。

## 契约、验证与交接步骤

1. **接续先 `twc resume`**：核对当前任务、AC 状态、证据新鲜度、受保护/锁定路径状态、上次交接及 `commits_since_handoff`。全新云端 Clone 等无本地会话绑定场景接手生命周期任务时，按 `next_actions` 首条提示先执行 `task start --session <id> --task <ref>` 建立当前会话绑定。`configure_member_name` 时只询问称呼（见 [成员身份](identity.md)）。已授权接续实现时，按需安排验证时机：仅定位故障或建基线时先跑相关检查，否则完成改动后再验；未重验的 `stale` 保持过期。
2. **建/改契约用 `twc prepare --task local:<slug>|issue:N|pr:N --contract <path>`**：`local:<slug>` 不联网；Issue/PR 默认联网，无联网授权加 `--offline`（`prepare` 无 `--online` 参数）。契约或引用变化审阅后加 `--update-contract`；切换绑定加 `--rebind`（详见 [任务与上下文](context.md)）。
3. **验证用 `twc verify --check <name>`（或 `--tier fast` / `--layer …`）**：先预览核对命令、目录与副作用，授权覆盖后加 `--execute --approved-policy <policy_sha256>`（省略筛选会选全部登记检查，仅在确需全验时省略；详见 [验证与证据](verification.md)）。
4. **交接用 `twc handoff --draft --done … --next …`**：平台任务需刷新 PR 时加 `--online`；缺陷修复可附 `--guardrail …`（新增永久检查）与 `--proof <repo-relative-file>`（可提交去敏证明），排障接续写法见 [交接](handoff.md)。
5. **限定路径提交**：一律带 pathspec（`git add -- <paths>` 与 `git commit -m … -- <paths>`）。`resume` 报 `staged_outside_scope` 时先核对暂存区是否混入其他会话改动。CI 可运行只读 `twc check`（仅结构校验）或 `twc check --gate`（强制核验证据保鲜、范围、交接就绪与受保护门禁路径）。

```sh
python3 <skill>/scripts/twc.py --project <repo> doctor --local
python3 <skill>/scripts/twc.py --project <repo> resume
```

连接平台时按 provider 读取 [CNB](cnb.md)、[Gitea](gitea.md) 或 [GitHub](github.md)；并行工作区、清理审计与三轮审查见 [工作区和集成](collaboration.md)；关键用户流程取证见 [功能验证路径](feature-verification.md)。
