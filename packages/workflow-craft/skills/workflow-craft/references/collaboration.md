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
- **基线权威门禁与分支新验收测试**：`protected_paths` 始终取 `merge_base` 基线与当前分支并集（PR 不能通过删改自身 `config.toml` 解除保护）；且 `merge_base` 上已存在的 `.workflow/config.toml`、`toolchain.lock.json` 与固定项目 Skill 目录在 `check --gate` 中默认受保护。若在受保护目录（如 `tests/acceptance`）下为当前任务**新增**验收测试并用 `--locked-path` 锁定且未再篡改，本地 `handoff`/`task complete` 仅记为 `protected_gate_review_required`（不硬阻断），但 CI 仍须审阅后以 `--allow-protected` 放行。其他越出任务范围的受保护改动会阻断本地交接。任务范围内的门禁维护也需独立审阅。

### CI 运行顺序

交接草稿会保存生成时的 `readiness`。接续时同时查看 `last_handoff.freshness` 和 `stale_reasons`。源码或基线、工作区干净状态、契约、所选验证记录、证明附件变化，以及 Git 远端与项目身份不匹配均会影响交接有效性。相同代码再次验证后，旧交接仍引用前一次的证据。复核新结果再更新交接即可，不需要为了刷新交接再次运行已通过的检查。手工审批、平台状态与历史交接分开核验。

以下步骤在项目测试开始前执行。GitHub 项目如需复核已经完成的工作流，另见 [核对 Actions](github.md#在-ci-完成后核对-actions)。

云端会话可能不加载本地权限规则或 Hook。GitHub Actions 等 CI 须使用 `fetch-depth: 0`，确保可解析目标提交和共同基线。配合 `CODEOWNERS` 保护工作流、项目配置、检查脚本与验收测试。

从目标提交或经核验的固定产物加载 CLI，在运行候选分支的项目脚本前，对完整检出的候选仓库执行以下命令。基线参数取自 CI 事件，项目中配置的基线必须解析到同一提交。

```sh
python3 -E -s -B "$TRUSTED_SKILL/scripts/twc.py" --project "$CANDIDATE" \
  check --gate --base-ref "$BASE_SHA" --disallow-scope-overlap
```

即使没有任务目录变化也执行门禁。L0 可以没有任务，要求任务的仓库再加 `--require-task`。基线已有的目录锁包含新成员，不能只保留当前文件的哈希。受保护的维护变更须由可信审批流程决定是否传 `--allow-protected`，该参数不豁免当前证据过期、越界修改或工作区不干净等问题。保护 CI 定义与审批来源，另在受控环境实际运行项目检查。

## 审查与收敛

- 按风险与项目要求决定是否需要独立复核（不为小改动机械加 Agent）。把 PR 拆为三职责：**全新上下文的独立审查者**找问题、**执行会话**修复、**仓库基线规则/CI 与代码所有者**决定合并；作者解释不能替代复核。
- 推荐在仓库根目录维护精简 `REVIEW.md`：定义本仓高危失效标准、要求行为结论附文件与行号证据、跳过 CI 已检查项、并**限制风格/命名类 Nit 上限（如最多 5 条）**以避免数十轮自动修 Nit 死循环；可配合 `handoff --review-by <独立审查会话/称呼> --review-notes <文件>` 绑定审查记录（拒绝与当前作者 `--session` 相同）。
- 项目未另行约定时，以 **3 轮 review-and-fix** 为重新评估点（一轮 = 发现问题 → 修复 → 复核）。第 2 轮起聚焦修复、新增变化、未决发现及受影响调用方，出现回归时扩大排查。
- 满 3 轮仍未收敛时，保留未决问题、已尝试修复与证据交负责人裁决；不得删发现、弱化测试或改写验收强行通过。

## 组合验证与合并

- 项目既有的人工合并、合并队列或 CI 流程继续生效，本工具不接管或改写它们；配置中的 `human-serialized` 仅限定本地交接检查口径，不能认证服务端合并队列。
- 采用人工串行集成时：刷新主分支 → 任务分支合入最新基线 → 跑组合验证 → 核对当前 base/head 与审批 → 授权负责人合并。
- **平台语义差异**：Gitea 单纯合入最新主分支可能保留旧审批，base/head 变化后仍须重验组合并由审查者确认当前 head；CNB 语义见 [CNB 接入](cnb.md)。服务器分支保护与 CI 才是正式门禁。
