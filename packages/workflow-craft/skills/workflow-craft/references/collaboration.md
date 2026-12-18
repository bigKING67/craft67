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
- L2 修改前先定接口版本、分工路径、依赖顺序和集成负责人；同时改动质量门禁或根配置须独立审批，执行者不得自降门禁自证通过。可在 `.workflow/config.toml` 的 `[integration]` 配置 `protected_paths = ["scripts/check.sh", "tests/acceptance", ".workflow/config.toml"]` 保护门禁文件；多任务并行时 `task list`、`task create`、`task start` 与 `resume` 自动报告非父子活跃任务的 `scope_overlaps`。
- PR CI 可运行 `twc check --gate [--require-task] [--disallow-scope-overlap]` 确定性校验当前代码证据新鲜度、分支改动未越出任务 `scope`、交接无阻塞以及 `protected_paths`/`locked_paths` 未被擅改（授权门禁维护显式传 `--allow-protected`）。

## 审查与收敛

- 按风险与项目要求决定是否需要独立复核（不为小改动机械加 Agent）。发起审查时提供目标、当前 diff、约束与验证证据，让审查者独立判断；作者解释不能替代复核。
- 项目未另行约定时，以 **3 轮 review-and-fix** 为重新评估点（一轮 = 发现问题 → 修复 → 复核）。第 2 轮起聚焦修复、新增变化、未决发现及受影响调用方，出现回归时扩大排查。
- 满 3 轮仍未收敛时，保留未决问题、已尝试修复与证据交负责人裁决；不得删发现、弱化测试或改写验收强行通过。

## 组合验证与合并

- 项目既有的人工合并、合并队列或 CI 流程继续生效，本工具不接管或改写它们；配置中的 `human-serialized` 仅限定本地交接检查口径，不能认证服务端合并队列。
- 采用人工串行集成时：刷新主分支 → 任务分支合入最新基线 → 跑组合验证 → 核对当前 base/head 与审批 → 授权负责人合并。
- **平台语义差异**：Gitea 单纯合入最新主分支可能保留旧审批，base/head 变化后仍须重验组合并由审查者确认当前 head；CNB 语义见 [CNB 接入](cnb.md)。服务器分支保护与 CI 才是正式门禁。
