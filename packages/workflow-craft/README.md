# Workflow Craft

个人或团队共用的任务、验证与接续流程。命令名为 `wc`，包名和 Skill 调用名仍为 `workflow-craft`（原 `team-workflow-craft`）。

面向个人或团队、Claude Code / Codex / Pi 混用的软件工作流 Skill：统一任务契约、验证证据与交接，让任务换人、换 Agent 后仍能接续。

本版明确与项目 `AGENTS.md` / `CLAUDE.md` 分工：项目约定继续生效，Workflow Craft 只补任务接续、验证证据与交接，不自动改写规则文件。详细命令按需加载；关键功能先复用已有测试和操作说明，再补真实覆盖缺口，见 [功能验证路径](skills/workflow-craft/references/feature-verification.md) 与 [本包验证索引](docs/verification-paths.md)。

产品目标包含独立承接个人和团队的完整任务循环。0.5.0 已实现最小本地任务树、生命周期与会话绑定；针对已有 Trellis 项目的 [替代与退役验收方案](docs/trellis-retirement.md) 和只读盘点工具继续适用。AIOS 隔离副本已完成局部真实修复、限定 CNB PR 闭环及 sixseven 的新 Windows/Claude 会话接手；迁移门禁、选定候选的固定入口复核和迁移本地收尾通过，另一个业务候选完成首个 QC 输出绑定回归。集成人评审、完整应用与业务验收、原项目迁移及收益比较仍未完成，当前不能退役 AIOS 的 Trellis。

可选 [模式状态栏](skills/workflow-craft/references/statusline.md) 支持 Claude Code 和 Pi，显示 `Workflow: solo` / `Workflow: team`；配置缺失或错误会如实显示。适配器随固定产物提供，须显式启用并保留原状态栏；Codex 继续用接续开场提示。显示模式不代表检查或审批通过。

## 解决什么问题

同一个任务会跨越多个会话，也可能在不同成员、Claude Code / Codex / Pi 之间流转。容易出问题的不是写代码本身，而是这三件事：

1. **任务说的是同一件事**：目标、范围、验收和公共接口来自项目契约，平台任务关联 Issue 和引用规格，不靠聊天记录转述。
2. **"测过了"有据可查**：验证证据绑定当时的 base/head、未提交内容、命令和策略；代码或基线一变，旧证据自动失效。
3. **接手的人能直接继续**：交接写清做完了什么、还剩什么、有哪些未知和阻塞，接手者用自己的身份重新核对。

这些事实保存在随任务分支提交的 `.workflow/tasks/<task>/` 目录：契约、本地执行进度、证据摘要和最新交接都在里面。平台任务的分配、评审、合并留在 CNB/Gitea/GitHub 和 Git；模型、Agent 进程和聊天上下文留在各宿主。并行尝试使用普通分支、独立 clone 或 `git worktree`，工具检查整个 Git 根并保留 WIP 边界。

**当前源码版本为 v0.29.11（源码、本地构建产物与远端 GitHub Release 分别核对，见 [版本变更](CHANGELOG.md)）。** 新项目使用 `.workflow/` 存放配置、任务与证据；已有 `.team-workflow/` 继续可用，可预览并显式迁移，历史文件保持原字节，见 [目录迁移](skills/workflow-craft/references/project-directory.md)。模式按项目首次明确选择，后续复用并可显式切换，见 [开发模式](skills/workflow-craft/references/development-modes.md)。协议保持 3，写入锁和验证进程管理支持 POSIX 与原生 Windows；标准 `.workflow/` 的日常写入使用工作区内 `.workflow/local/mutation.lock`。

历史各版本的宿主实测、Windows/POSIX 矩阵、CNB/Gitea 试点与验收范围均按版本和日期分别记录，见 [版本变更](CHANGELOG.md)、[CNB 首轮演练](docs/cnb-pilot.md) 与 [分支保护验收](docs/gitea-policy-probe.md)。历史候选的结果不自动代表当前版本的宿主加载或线上平台已验收。

## 使用边界

- 是否建立任务取决于持久接续/交接需求；当次可完成的多文件修改也可直接按项目规范完成，不要求新 Issue、文档、子 Agent 或 CLI。
- 复用项目已有目标、范围、验收与接手信息，只补接续缺口；多人改变接口时才增加分工、共享契约和集成负责人。
- 风险与人数分开。一个人修鉴权仍需高强度验证；多人改普通界面不自动启动完整审计。
- 不需要 Trellis，默认就是独立模式。项目已经在用 Trellis 时只选一个流程控制者：Workflow Craft 只提供检查、证据和交接，不维护另一套任务状态；团队里没装 Trellis 的成员照样可以用 Workflow Craft。
- 不调用模型、不管理模型 Key/Agent 进程、不启动常驻服务、不自动提交/推送/合并/部署。

## 长会话的验收

参考 [Rethinking Claude Code best practices](https://claude.dev/blog/rethinking-claude-code-best-practices/) 中关于精简常驻指令、保护检查和独立复核的建议，Workflow Craft 将可重复判断的条件放在 CLI 和 CI 中。任务只需写清目标、边界、可观察的验收结果以及需要人工判断的部分。工具不安装 Hook，不更改宿主权限，不提供沙箱。

- 开发中按需用 `verify --tier fast` 预览。执行需核对授权和策略摘要。任一命令结束时发现代码或运行条件漂移，后续命令不会继续，修正原因后再验。
- 换会话时用 `resume` 核对上游任务的 `blocked_by` 和证明文件的 `stale_proofs`。先核实过期记录背后的变化，再决定重验或更新交接。
- PR 使用受信任基线上的 CLI 执行 `check --gate --base-ref <目标提交>`。无持久任务的改动照常检查受保护路径和基线验收锁。仅在项目要求每个 PR 都有任务时加 `--require-task`。门禁检查已有记录，受控 CI 仍要实际执行项目测试。
- 需要额外验证时，按[逐项检查独立验收](skills/workflow-craft/references/verification.md#逐项检查独立验收)配置锁定的主回归与边界检查，再选用 `wc check --gate --require-independent`。普通门禁也会核验 Workflow Craft 托管任务的人工验收材料。
- GitHub 工作流完成后，可在独立步骤中用 `check --gate --online` [核对指定工作流和全部作业](skills/workflow-craft/references/github.md#在-ci-完成后核对-actions)。本地记录不能自行声明已通过平台验证。
- 需要核对具体命令时，先用 `ci-plan check.yml:metadata` 生成可审阅的步骤，在外部固定审核过的指纹，再对照 [GitHub 作业步骤和任务验收项](skills/workflow-craft/references/github.md#核对每条检查命令)。机器接续使用 `resume --compact` 可获得相同字段与值的单行 JSON。

日常接手先用 `wc resume --card` 读取目标、验收和当前风险。需要反复查看时，首次用 `wc resume --card --adaptive`，保留卡片并在下次用 `wc resume --card --adaptive <resume_cursor>` 传回非空游标。普通风险任务会按变化返回未变通知、保留当前状态的验收增量或完整卡片。风险升高或未知时始终返回全文。游标只用于阅读，丢失上文时请重新获取全文。

若已读过整张卡片且只想看变化，用 `wc resume --card --if-changed` 获取并在下次读取时传回 `card_sha256`。长清单需要反复核对状态时，先用 `wc resume --card --delta` 取得已读摘要，再按[接续说明](skills/workflow-craft/references/context.md)传回摘要，省去已验证项的重复正文。需要完整文件清单时用 `wc resume --focus`。交接过期时，它保留阻塞与过期原因，隐藏旧待办和下一步。发现连续三次同输入、同退出码和同非空输出的失败时，先按 `repeated_failures` 排查，再决定何时复验。用 `wc resume` 追溯原文和证据。评估接续效果时，按[修复交接盲测](docs/repair-trials.md)冻结输入、封存首次提交，并将首次通过与补交结果分开统计。

## 快速开始

依赖 Python 3.11+、Git，无 Python 第三方运行依赖。POSIX 可从本包目录运行 `./skills/workflow-craft/wc --help`。跨平台入口为 `python3 skills/workflow-craft/scripts/wc.py`。独立安装后使用已核验的项目副本。

### 在项目里用 wc

macOS 和 Linux 的 `wc` 通常用于统计字数。安装器不改 PATH 或 shell 配置。在已固定本版的项目根目录，用下面的子 shell 运行同名命令，退出括号后恢复系统工具。Claude 独立固定时，把目录换成 `.claude/skills/workflow-craft`。只核对交付时可省略接续命令。

```sh
(
  WC_SKILL="$PWD/.agents/skills/workflow-craft"
  wc() { python3 -B "$WC_SKILL/scripts/wc.py" "$@"; }
  wc resume --card
  wc check --gate --require-independent
)
```

单次调用也可直接运行 `./.agents/skills/workflow-craft/wc check --gate --require-independent`。Windows 用 `py -3 .agents/skills/workflow-craft/scripts/wc.py check --gate --require-independent`。独立验收还需有效任务和已锁定的两组检查。

Windows 或忽略文件权限的仓库提交项目副本时，在明确要提交的文件中用 `git add --chmod=+x -- .agents/skills/workflow-craft/wc` 注册执行位。POSIX 的 `doctor --local` 会报告启动器可用性。无执行位时仍可用上面的 Python 入口。

### 从旧入口迁移

- 新调用统一用 `wc`。旧 `scripts/twc.py` 仅转发并保持 JSON、退出码兼容。升级全局入口后，`entry` 仍按清单和工具链锁选择旧项目原有的 CLI，不自动升级项目。已有 `.team-workflow/` 数据继续可读。
- 会话选择顺序为 `--session`、`WC_SESSION_ID`、旧 `TWC_SESSION_ID`。平台令牌沿用原 `TWC_*` 变量，按项目 `coordination.token_env` 和 `identity_token_env` 读取。只将凭据注入需要的进程。旧版检查工具无法过滤新变量，新版同时剥离两种前缀的标准令牌，不跨变量尝试凭据。
- 新的 `ci-plan` 步骤使用 `wc-`。已批准的旧步骤仍须整块精确匹配。迁移工作流时整组替换，复核完整工作流并重新固定审批指纹。

### 从源码运行

成员拿到安装副本后，先做只读的本机预检。它在 `init` 之前也可运行，不联网、不执行项目检查，缺项时退出 1 并给出 `next_steps`：

```sh
python3 skills/workflow-craft/scripts/wc.py --project /path/to/product doctor --local
```

项目尚未配置时，Agent 先询问个人或团队；推荐个人不等于自动选择。个人模式在已有提交的 Git 仓库中直接预览并应用：

```sh
python3 skills/workflow-craft/scripts/wc.py --project /path/to/product init --mode personal
python3 skills/workflow-craft/scripts/wc.py --project /path/to/product init --mode personal --apply
```

个人任务使用 `local:export-orders` 这样的标识，无需 remote、Issue 或 Token。后续可用 `mode --set team` 预览切换，按用户授权及返回策略哈希应用。团队如需平台，预览最小配置：

```sh
python3 skills/workflow-craft/scripts/wc.py --project /path/to/product init --mode team --dry-run \
  --provider cnb --base-url https://cnb.cool --repository company/product --base-ref origin/main
```

核对预览后用 `--apply` 替代 `--dry-run`。只在 `.workflow/` 内创建 `config.toml`、`toolchain.lock.json`、忽略 `local/` 的 `.gitignore`，以及保护配置原始字节的 `.gitattributes`；初始化统一写 UTF-8/LF，提交配置时一并提交该属性文件。不改根 `.gitattributes`、AGENTS.md/CLAUDE.md、宿主账号或配置。现有 `.team-workflow` 会拒绝覆盖。base_ref 必须在本地可解析；不会隐式 fetch。已有项目的换行保护见[跨平台接续](skills/workflow-craft/references/development-modes.md#跨平台配置与已有项目)。

把项目已批准检查写入配置（命令需匹配真实项目）：

```toml
[checks.unit]
argv = ["python3", "-m", "unittest", "discover", "-s", "tests"]
cwd = "."
timeout_seconds = 300
unittest_min_passed = 1
```

此例要求标准 unittest 汇总至少有一项通过，跳过和预期失败不计。使用其他测试框架时省略该字段。见[验证规则](skills/workflow-craft/references/verification.md#核对-unittest-通过数)。

```sh
python3 skills/workflow-craft/scripts/wc.py --project /path/to/product doctor
python3 skills/workflow-craft/scripts/wc.py --project /path/to/product prepare --task local:export-orders --contract docs/export-orders.json
python3 skills/workflow-craft/scripts/wc.py --project /path/to/product resume
python3 skills/workflow-craft/scripts/wc.py --project /path/to/product verify
```

`prepare` 把契约记到 `.workflow/tasks/issue-42/task.json`，验收条件自动编号为 AC-1、AC-2…。这个目录随任务分支提交，之后的证据摘要和交接也写在这里。`resume` 是接续已有 Workflow Craft 任务时的开场命令：只读，列出每条验收条件的状态、证据是否仍对应当前代码、上次交接的下一步和 `next_actions`。

联网时通过公司批准的秘密管理工具提供 `TWC_CNB_TOKEN` 和 `TWC_CNB_IDENTITY_TOKEN`（Gitea 使用 `TWC_GITEA_TOKEN`，GitHub 使用 `TWC_GITHUB_TOKEN`），只使用所需的只读权限。平台端点、权限与检查边界见 [CNB 接入](skills/workflow-craft/references/cnb.md)、[Gitea 接入](skills/workflow-craft/references/gitea.md) 与 [GitHub 接入](skills/workflow-craft/references/github.md)。不要把 Token 放命令行、配置或 URL。`doctor --online` 检查身份、仓库及可用版本信息；CNB/GitHub SaaS 版本为 unsupported；`prepare --offline` 可在网络不可用时保留未知状态。

`verify` 默认仅预览。已有授权覆盖当前检查和副作用后，用预览的策略哈希执行：

```sh
python3 skills/workflow-craft/scripts/wc.py --project /path/to/product verify \
  --execute --approved-policy <policy_sha256> --online
```

需求涉及输入格式、允许范围或例外时，可用 [`wc contract init --example`](skills/workflow-craft/references/task-loop.md#用公开样例澄清验收) 记录输入与预期。可为新行为和旧行为分别设置[可执行样例检查](skills/workflow-craft/references/verification.md#可执行的公开样例)。接续时，`repair_focus` 将通过的常规检查和失败的评估关联到同一验收项。

修复已有缺陷时，可用 [`regression`](skills/workflow-craft/references/verification.md#用历史实现复验缺陷) 在两个临时目录里运行同一份锁定脚本，验证新代码通过、旧代码重现指定错误。开发者可用[同题跨版本回放](docs/repair-trials.md#同题跨版本回放)核验不完整修复、交接接续和证据缺失时的门禁。

多轮修复时，`wc resume --card` 可提示[哪些输入修好后又退化、哪些需要继续保留](skills/workflow-craft/references/verification.md#避免同一位置反复退化)。仅使用已有的 `preserve` 对照记录。 启用边界扫描后，卡片还可提供[需要区别处理的输入对](skills/workflow-craft/references/verification.md#用成对反例避免误伤)，帮助核对改动是否影响已通过的输入。

需要确认测试能识别错误实现时，可为关键检查配置 [`negative_controls`](skills/workflow-craft/references/verification.md#用负对照检查断言)。`wc verify` 会预告执行次数，并检查指定错误样本是否被正确拒绝。

项目已用 `input_paths` 声明检查输入时，可先用 `wc verify --affected` 查看哪些检查直接或间接受影响。未覆盖的变更回退全量，暂缓项不计为通过。见[按变更选择首轮检查](skills/workflow-craft/references/verification.md)。接续时可按 `evidence_causes` 区分代码、基线、任务修订、策略和工具链差异。

快速检查执行时可加 `--next-pending`，通过后直接返回完整的补验预览。已完成快速检查时，可用 `wc verify --pending` 预览剩余命令。它只保留当前输入上有唯一通过证据且明确声明为自包含的检查。核对预览和执行授权后用 `wc verify --pending --execute --approved-policy <policy_sha256> --approved-plan <plan_sha256>`。没有待办时无需执行。交付前仍须按项目要求核对全部验收。详见[增量验证的适用条件](skills/workflow-craft/references/verification.md)。

已核对授权、希望只看执行结论时，在执行命令末尾加 `--summary`。同一次执行只输出一行 JSON，保留证据位置、失败提示、漂移和退出码。日志尾部仅在默认完整模式下当场显示。出现 `failure_guidance` 时按[验证说明](skills/workflow-craft/references/verification.md)排查，避免为了找日志盲目重跑。

命令记录真实时间、退出码、base/head、代码内容哈希、策略、契约版本及工具版本。完整记录留在本地 ignored 目录，任务目录里另写一份可提交的摘要。配置哈希只是把执行绑定到已审阅命令，不构成批准来源；输出只存摘要哈希、字节数和可识别的固定错误类别，避免把潜在凭据日志写入交接。未运行/失败/超时/内容漂移不会通过。

首次接入只需名字或团队称呼：`doctor --local` 和 `resume` 复用已有 Git `user.name`，缺失时提示提供名字，不要求邮箱。任务、验证和交接分别保留当时的称呼，离线也能显示，并标明平台身份未核验。实际 Git 提交、平台正式交接时再核对相应的完整身份；个人本地接续无需邮箱或平台账号。任务负责人、Git 作者、验证者、交接者和合并者分别追踪；换人不会沿用旧身份，离线也不会猜测账号。接入步骤见 [成员身份](skills/workflow-craft/references/identity.md)。

契约按 [任务模板](skills/workflow-craft/assets/templates/task-contract.json) 填写，`prepare --contract <repo-relative.json>` 引用；已有规格（包括 Trellis 的 prd.md）放进 `contracts` 引用，不复制。验收条件写成 `{"text": "…", "checks": ["unit"]}` 时，所列检查在当前代码上都通过才算 verified；纯文字的验收条件留给人判断。不要填第二份 owner/status。

```sh
python3 skills/workflow-craft/scripts/wc.py --project /path/to/product handoff --draft --online \
  --done "已实现并验证接口" --next "集成负责人核对组合测试和审批"
git add -- .workflow/tasks/issue-42
git commit -m "wc: hand off issue-42" -- .workflow/tasks/issue-42
```

交接写入任务目录的 `handoff.json/md`，未验证的验收条件自动列入 remaining，占位文本会被拒绝。平台交接未刷新时 `unknown`，本地任务不要求平台刷新；未提交工作、陈旧证据等为 `not_ready`；`--online` 可重新读 PR。`advisory_ready` 只表示对应 `readiness_scope` 的材料可供本地接续或平台人工审查，永远不是合并授权。提交任务目录并推送分支后，接手者 clone、切到该分支、运行 `resume` 即可继续，不需要对方的任何本地文件。提交一律带 pathspec，避免把别的会话暂存的文件带进来。

## 命令

| 命令 | 行为 |
| --- | --- |
| `entry --host codex/claude/pi [--apply]` | 只读选择项目固定副本；仅在明确接入时为新项目固定运行时，不初始化模式或升级已有项目 |
| `task list/create/start/pause/finish/complete/reopen/archive` | 只读列出（含 `scope_overlaps`、`blocked_by`、`ready_to_start`）或显式管理本地执行；写入要求会话 ID；不回写平台，Trellis 托管项目拒绝生命周期写入 |
| `mode [--set personal/team]` | 查看项目模式或预览切换；显式应用后保留记录，策略变化需要重验 |
| `doctor [--local/--online]` | `--local` 为 init 前可用的本机预检；默认检查整个 Git 根、配置/版本锁、项目安装入口并输出只读 `guardrail_advisories`；`--online` 追加只读平台诊断 |
| `init [--dry-run/--apply]` | 预览或创建最小配置，不覆盖已有配置 |
| `contract init [--dry-run/--apply]` | 校验并预览/生成符合契约 Schema、已登记检查名、任务依赖引用与可选 `--locked-path` 验收锁定的 JSON 文件，拒绝写入 `.workflow/tasks/` 或覆盖已有文件 |
| `prepare --task local:<slug>/issue:N/pr:N` | 记录契约和绑定；本地任务不读平台，平台任务获取快照；契约变化需 `--update-contract`；不认领/回写任务 |
| `resume [--card [--adaptive [游标] 或 --if-changed [摘要] 或 --delta [摘要]] 或 --focus 或 --brief 或 --compact]` | 只读查看任务范围、分支越界路径、验收、证据、阻塞与交接。默认包含提交和证据细节，`--compact` 只改变排版，`--brief` 返回摘要，`--focus` 进一步省略空的可选字段和已失效的待办指令，`--card` 合并重复的验收字段并按数量显示本任务的证据文件变更 |
| `workspace inspect/audit/create` | 全根 WIP 检查；只读分类所有 worktree 合并/WIP/活跃会话状态；并行尝试时预览并创建指定路径/分支的 worktree |
| `verify` | 默认预览。显式执行已批准命令，产出绑定代码内容的证据和可提交摘要。`--affected` 选择首轮，`--pending` 预览补验，两者均须重新核对计划摘要。执行快速或受影响检查时可加 `--next-pending`。执行时可用 `--summary` 省略日志尾部及工作区快照 |
| `handoff --draft` | 在任务目录写交接、Proof Packet 与可选独立审查记录（`--review-by` / `--review-notes`）；`--publish` 不支持 |
| `check [--gate]` | 确定性检查已提交的任务目录与依赖环；`--gate [--base-ref <ref>]` 以 CI 受信任基线或 `merge_base` 为权威核验证据新鲜度、分支 `scope`、交接无阻塞及 `protected_paths`/基线 `locked_paths` 防篡改 |

## 固定构建与项目安装

唯一安装产品为 `skills/workflow-craft/`，外层开发工具不参与运行。不会自动安装本仓库里的全部 Craft，也不会自动升级 latest。

```sh
python3 scripts/build.py --output-dir /path/to/approved-artifacts
python3 scripts/install.py --artifact /path/to/approved-artifacts/workflow-craft-0.29.11.zip \
  --project /path/to/product --host codex
# 核对目标、产物和来源后加 --apply；Claude 用 --host claude，Pi 用 --host pi。
```

安装器校验 ZIP/文件哈希，拒绝未知、漂移或 symlink 目标；固定版本重复安装幂等。项目与全局安装都必须明确目标，正常升级需要检查旧安装无漂移并显式 `--allow-upgrade --apply`。ZIP 与清单必须来自批准来源：攻击者同时换掉二者时，本地哈希无法验证真实性。

全局启用用同一固定产物，先预览，再在授权范围内加 `--apply`：

```sh
python3 scripts/install.py --artifact /path/to/approved-artifacts/workflow-craft-0.29.11.zip --global --host codex
```

Codex 与 Pi 共用 `~/.agents/skills/workflow-craft/`，Claude 写入 `~/.claude/skills/workflow-craft/`。检测到已知 Codex/Pi 另一条全局发现路径中的同名或旧名副本时，先核对迁移，不再增加重复安装。只安装选定入口，不改全局 AGENTS、CLAUDE、宿主配置或状态栏。已有同名未知/漂移安装拒绝覆盖；固定版本升级仍需 `--allow-upgrade`。宿主需重新发现 Skill，新会话可显式调用。进入具体项目后按 [全局入口与项目固定版本](skills/workflow-craft/references/development-modes.md#全局入口与项目固定版本) 选择副本，不用全局运行时直接管理项目任务。

Claude Code 在个人与项目目录存在同名 Skill 时优先加载个人副本，这是[宿主的名称解析规则](https://code.claude.com/docs/en/skills#resolve-skills-that-share-a-name)。先加载全局 Skill 不等于已经使用项目固定版本：全局入口须先执行只读 `entry --host claude`，后续按返回的项目 `skill` / `cli` 工作。项目如维护入口指针，应区分 Claude 的 `.claude` 与 Codex/Pi 的 `.agents`；共用编码规则仍保留在原 AGENTS/CLAUDE 中。AIOS 的[原生接续演练](docs/trellis-retirement.md)保留了错误选路和修正后的实际样本，不能仅凭 Skill 名称或安装文件判断加载成功。

升级按以下顺序执行；安装器保留项目的旧工具链锁：

1. 停止旧版会话写入，让项目使用的所有宿主入口安装同一批准产物。全局升级不代替项目升级。
2. 从新安装副本运行 `doctor --local`，核对安装完整性为 `matched`；旧锁此时显示 `mismatch`。核对批准的 ZIP SHA-256、安装清单和本次诊断的 `runtime`。
3. 在已授权升级范围内，仅更新**当前数据目录**中 `toolchain.lock.json` 的 `version`、`protocol_version`、`runtime_tree_sha256`，取值来自上述 `runtime`，保留锁的其余字段。现有目录为 `.team-workflow/` 时更新其中的锁；现有目录为 `.workflow/` 时更新其中的锁。两套目录并存时先处理冲突，不另建目录来存新锁。
4. 再从每个项目宿主副本运行 `doctor --local`，确认各入口与同一项目锁匹配。旧目录项目现在即可继续使用；需要改为 `.workflow/` 时，再按[目录迁移](skills/workflow-craft/references/project-directory.md)单独预览和应用。

不同内容需独立版本，不能用同版本覆盖绕过保护。历史任务和证据保留，涉及工具链变更的旧通过需重新验证。

Codex/Pi 使用 `.agents/skills/workflow-craft/`；Claude 使用 `.claude/skills/workflow-craft/`。调用分别为 `$workflow-craft`、`/skill:workflow-craft`、`/workflow-craft`。

从旧名迁移时仍使用新包安装器的 `--project ... --host ... --allow-upgrade` 先预览，再按授权加 `--apply`。它验证同目录旧安装清单和全部文件，迁移到新名称，并移除已核验的旧 Skill 副本，避免双重加载；漂移、未知副本、符号链接或新旧名称并存会拒绝。项目 `.workflow/`、AGENTS.md、CLAUDE.md 和其他 Skill 不变；旧锁需按上文另行核对升级，`skill` 标识可同步更新为 `workflow-craft`。现有用户安装不会随源码改名自动迁移。

**推荐：负责人装一次，提交进仓库。** 负责人分别用 `--host codex` 和 `--host claude` 安装，然后把这两个目录和 `.workflow/` 一起提交。成员 clone 后即可使用，只需要 Python 3.11+ 和 Git，不用另装 Workflow Craft，也不需要 Trellis。`doctor --local` 会核对 clone 下来的副本是否与安装清单一致。升级时由负责人完成上述安装、工具链锁核对与更新后提交，成员 pull 后再做本地预检。项目若忽略了 `.claude/`，需要为 `.claude/skills/workflow-craft/` 加一条例外规则。宿主规则尽量共用 AGENTS.md，Claude 如需 `CLAUDE.md` 导入由项目显式配置。工具不修改它们。三宿主发现路径与验证边界见 [本包验证索引](docs/verification-paths.md) 与 [版本变更](CHANGELOG.md)。

## 开发与验收

```sh
python3 scripts/check.py
# craft67 根：
python3 scripts/check.py --package workflow-craft
```

门禁覆盖临时 Git 工作区、受控 CNB/Gitea HTTP 模拟器、失败/漂移、安装保护及真实运行时独立包测试；不使用公司账号或付费模型。根 catalog 接入离线 CI，不能替代受控 CI、宿主或目标平台实测。

平台 CI 在 Windows 上将每个 Python 版本的检查拆成 `--suite regression` 和 `--suite mutation` 两个并行作业。两组都通过才算通过。变异组逐个确认原始测试通过，变异后只计入目标方法触发的断言失败。跳过、异常和超时都会阻止通过。本地日常验证直接运行默认全量命令即可。

进一步说明：[架构与数据合同](docs/architecture.md)、[成员接入](docs/member-onboarding.md)、[试点与运维验收](docs/operations.md)、[隔离分支保护验收](docs/gitea-policy-probe.md)、[来源与许可](docs/upstreams.md)、[版本变更](CHANGELOG.md)。AIOS 的 CNB 接入方案和已停用的 Gitea 自托管方案已迁到 AIOS 仓库（`docs/CNB_TEAM_ADOPTION.md`、`docs/archive/gitea-vps/`）。MIT；未复制 Trellis/OpenSpec 的代码或模板。
