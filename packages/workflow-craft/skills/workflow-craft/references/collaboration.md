# 工作区和集成

## 并行隔离与提交卫生

不同成员各自 clone；同机并行任务或多方案尝试使用独立 `git worktree` 与分支（已独立的工作区不再套层）。`workspace create` 默认预览，授权覆盖后加 `--apply`，使用本地 `base_ref` 且不自动 fetch：

```sh
python3 <skill>/scripts/twc.py --project <repo> workspace inspect --scope packages/example
python3 <skill>/scripts/twc.py --project <repo> workspace audit
python3 <skill>/scripts/twc.py --project <repo> workspace create --path <new-sibling-dir> --branch task/42
```

- 清理旧工作树前先跑只读 `workspace audit` 按合并状态、未提交 WIP、未跟踪文件与活跃会话绑定分类；结果仅为建议，删除前须核对活跃宿主会话并避免误删 `wip_uncommitted`。
- 多会话共用同一 clone 时，提交一律带 pathspec（`git add -- <paths>` 后 `git commit -m … -- <paths>`），提交前核对 `git diff --cached --name-only` 与 `staged_outside_scope`。
- **worktree 不是服务沙箱**：不隔离端口、数据库、Redis、对象存储、Docker 项目与构建目录。并发测试前先分配独立命名空间与清理范围。
- L2 修改前先定接口版本、分工路径、依赖顺序和集成负责人；同时改动质量门禁或根配置须独立审批，执行者不得自降门禁自证通过。可在 `.workflow/config.toml` 的 `[integration]` 配置 `protected_paths = ["scripts/check.sh", "tests/acceptance", ".workflow/config.toml"]` 保护门禁文件；多任务并行时 `task list`、`task create`、`task start` 与 `resume` 自动报告非父子活跃任务的 `scope_overlaps` 以及任务依赖阻塞（`blocked_by` / `ready_to_start`）。
- **基线权威门禁与分支新验收测试**：`protected_paths` 始终取 `merge_base` 基线与当前分支并集（PR 不能通过删改自身 `config.toml` 解除保护）；且 `merge_base` 上已存在的 `.workflow/config.toml`、`toolchain.lock.json` 与固定项目 Skill 目录在 `check --gate` 中默认受保护。若在受保护目录（如 `tests/acceptance`）下为当前任务**新增**验收测试并用 `--locked-path` 锁定且未再篡改，本地 `handoff`/`task complete` 仅记为 `protected_gate_review_required`（不硬阻断），但 CI 仍须审阅后以 `--allow-protected` 放行；修改/删除基线已有测试或添加未锁定文件则全链路阻断。
- **PR CI 与云端 Thread 兜底**：云端多会话 Thread 可能不加载仓库 `.claude/settings.json` 的 Hook/Deny 规则，因此 PR CI 须独立兜底。GitHub Actions 等 CI 须使用 `fetch-depth: 0`（拉取 `base_ref` 以便计算 `merge_base`），推荐从受信任基线或固定产物执行 `twc check --gate --base-ref origin/$GITHUB_BASE_REF --require-task --disallow-scope-overlap`（由 CI 传入受信任 `--base-ref` 防止 PR 篡改自身 `config.toml` 的 `base_ref`，并同步核查 `merge_base` 上原有任务的 `locked_paths` 未被移除或弱化），并配合 `CODEOWNERS` 保护 `.workflow/config.toml`、`scripts/check.sh` 与验收测试目录（授权门禁维护显式传 `--allow-protected`）。

## 审查与收敛

- 按风险与项目要求决定是否需要独立复核（不为小改动机械加 Agent）。把 PR 拆为三职责：**全新上下文的独立审查者**找问题、**执行会话**修复、**仓库基线规则/CI 与代码所有者**决定合并；作者解释不能替代复核。
- 推荐在仓库根目录维护精简 `REVIEW.md`：定义本仓高危失效标准、要求行为结论附文件与行号证据、跳过 CI 已检查项、并**限制风格/命名类 Nit 上限（如最多 5 条）**以避免数十轮自动修 Nit 死循环；可配合 `handoff --review-by <独立审查会话/称呼> --review-notes <文件>` 绑定审查记录（拒绝与当前作者 `--session` 相同）。
- 项目未另行约定时，以 **3 轮 review-and-fix** 为重新评估点（一轮 = 发现问题 → 修复 → 复核）。第 2 轮起聚焦修复、新增变化、未决发现及受影响调用方，出现回归时扩大排查。
- 满 3 轮仍未收敛时，保留未决问题、已尝试修复与证据交负责人裁决；不得删发现、弱化测试或改写验收强行通过。

## 组合验证与合并

- 项目既有的人工合并、合并队列或 CI 流程继续生效，本工具不接管或改写它们；配置中的 `human-serialized` 仅限定本地交接检查口径，不能认证服务端合并队列。
- 采用人工串行集成时：刷新主分支 → 任务分支合入最新基线 → 跑组合验证 → 核对当前 base/head 与审批 → 授权负责人合并。
- **平台语义差异**：Gitea 单纯合入最新主分支可能保留旧审批，base/head 变化后仍须重验组合并由审查者确认当前 head；CNB 语义见 [CNB 接入](cnb.md)。服务器分支保护与 CI 才是正式门禁。
