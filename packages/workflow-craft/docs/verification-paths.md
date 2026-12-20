# Workflow Craft 关键验证路径

这是本包已有测试的操作索引，不是第二份功能规格。命令从包目录执行；测试使用临时 Git 仓库、本地模拟服务和固定安装产物，不触碰实际成员项目或付费模型。代码改变这些入口或结果时，同步维护对应测试和本表。

| 路径 | 操作与可观察结果 | 自动证据与容易误判之处 |
| --- | --- | --- |
| 历史回放 | `wc verify --check boundary` 预览，核准后执行。当前输入通过，历史输入必须精确拒绝 | `test_regression.py` 覆盖提交身份、脚本锁、隔离、换行规范化、漂移、收据复用、未跟踪文件与无标志执行 |
| 负对照 | `python3 -B scripts/eval_controls.py` 比较同一组检查启用前后的门禁，含弱断言、测错对象、无关非零退出与错误标记 | `test_negative_controls.py` 覆盖审批、执行上限、进程结束、凭据剥离、漂移停止、便携记录与补验 |
| 合并任务 | 两个分支同号不同合同，或合同一致但证据冲突 | `test_task_merge_collision.py` 覆盖保留任一方、已完成任务重开、执行中合并、重新观察双方证据、三分支修订回退与多任务重开 |
| unittest 结果下限 | `unittest_min_passed` 只计报告中实际通过数，未达标或汇总异常的零退出结果为 `incomplete`，不得复用 | `test_unittest_report.py` 覆盖跳过、预期失败、缺失、重复、分块、阈值、便携记录与 CI 拒绝绑定 |
| 包自检 | 串行和并行对照发现与执行的测试 ID。变异要求唯一目标测试通过基线并在变异后触发断言 | `test_package_gate.py` 覆盖空套件、全部跳过、错误、超时、仅打印成功、退出码与报告矛盾 |
| 首轮成本与补验 | `python3 -B scripts/eval_affected_cost.py --samples 4` 对比两种规模的首轮反馈和补验总耗时 | `test_eval_affected_cost.py` 验证直接失败、未声明依赖导致的首轮漏检、补验失败和正确候选的门禁 |
| 变更影响 | `wc verify --affected` 首轮只选择直接或间接受影响的检查，未匹配变更回退全量，计划变化拒绝执行。暂缓检查缺失时交付门禁仍失败 | `test_affected.py` 覆盖传递、重叠目录、重命名、祖先变化、链接、审批、并行结果及补验前后的门禁 |
| 证据差异 | `wc resume --card` 保留可核实的共同差异，当前证据冲突不推测先后 | `test_evidence_causes.py`、`test_evidence_ordering.py`、`test_affected.py` |
| 两阶段交接 | 两组分别从本组上一轮封存的源码继续，当前协议与提交事件不匹配时拒绝封存 | `test_long_cases.py` 和 `test_efficiency_cases.py` 覆盖事件换组、删除重放、断点类型与状态重建 |
| 增量补验 | `wc verify --pending` 对照全量计划，选择、目标、证据或工作区变化时原计划不能直接执行。运行中替换保留记录会阻止通过 | `test_pending.py` 覆盖任务未建立、需求反转、冲突证据、身份读取窗口、无效指纹、目录矛盾与空计划。历史候选对照在快速环后分别跑全量、单独预览和内联预览。内联计划须与单独预览一致，目标路径预检期间的变更必须在执行前拦截 |
| 历史任务接续 | 三次暂停、四个工作克隆、需求反转、接续失败记录、部分修复被拒，完整修复跨克隆独立验收 | `scripts/eval_resumption.py` 要求本地完整历史，校验旧计划与旧会话拒绝原因、实际检查及分数 |
| 自适应接续 | `wc resume --card --adaptive` 在高风险、材料漂移和切换工作区时恢复全文，未变通知不产生通过记录 | `test_adaptive.py` 验证会话、风险与漂移，`scripts/eval_card_cost.py` 从已读全文展开增量并逐字段对照当前完整卡片 |
| 工作区采集 | 保持 Git 路径语义、任务元数据边界和每次执行后的重新观察 | `test_verify_efficiency.py` 对照原始 Git 查询、跨边界重命名和非默认路径匹配设置。用 `scripts/eval_verify_compare.py` 交替复测可信版本 |
| 条件读取 | `wc resume --card --if-changed` 仅在已持有匹配卡片时返回未变通知。风险、复杂度、绑定及材料漂移保持可见 | `test_continuity.py` 验证过期交接下三种读取均恢复全文。`test_card_snapshot.py` 覆盖同路径连续编辑、仅索引内容变化、证据与 HEAD 更新、会话改变以及复核材料漂移。用 `scripts/eval_card_cost.py` 比较真实输出字节 |
| 接续卡片 | `wc resume --card` 复用聚焦视图，保留人工复核、非空边界与审查风险，并合并本任务证据文件计数 | `test_resume_brief.py` 覆盖原始验收恢复、同名前缀、其他任务文件、旧交接和编码。规模评测核对 Git 调用数不增加。另测 `--delta` 的会话隔离、需求反转和证据失效后的正文恢复 |
| 精简验证与诊断 | 保留完整预览，执行结果按需精简。命令变化、并发或时钟回拨不能提前触发连续失败提醒 | `test_diagnostics.py` 覆盖真实 CLI、退出码、证据与脱敏。用 `test_snapshot_efficiency.py` 对照 Git 暂存列表和进程次数 |
| 变更需求后的双模块交接 | 以 Python 汇总、事件快照和 Node 分块解析、区间预约为例，首轮和末轮独立验收 | `test_efficiency_cases.py` 验证原始错误、部分修复、正确修复、交卷范围、审批摘要及计时顺序。缺 Node 时报告跳过对应对照。见[操作方法](repair-trials.md) |
| 盲测与返工 | 在完整仓库执行 `python3 -B scripts/eval_blind.py controls`。20 道旧版公开检查退出 17，独立断言合计 82/155，参考修复和补交须逐题全过 | [评测协议](repair-trials.md) 和 `test_blind.py` 核对输入冻结、缺失或重复分组、候选替换、锁定首轮和异常退出。CI 回放不产生模型成功率 |
| 跨会话失败诊断 | 复制失败记录、修改版本、篡改同一运行 ID、交错失败退出码、变更契约及工具链 | `test_attempts.py` 核验计数、冲突拒绝、旧证据隔离、摘要去重与隐私。先前代码上的失败保留为历史次数，不当作当前结果 |
| 人工验收与独立证据 | 只有交接或缺少当前人工材料时，普通门禁拒绝 Workflow Craft 托管任务。完成后允许交付，材料变化时重新阻断。严格门禁要求同一自动验收项使用不同内容的两份锁定脚本 | `test_gates.py`、`test_acceptance.py` 覆盖未接管、已启动、完成和跨克隆复验、遗漏任务、脚本别名及过期证据。结构匹配只说明配置与已有证据满足条件 |
| 误放行对照 | 在完整仓库使用 Node 和 Python 运行 `python3 -B scripts/eval_acceptance.py`。每个历史缺陷的两份部分修复均须通过公开检查并被独立评测拒绝，真实修复须跨克隆通过严格门禁 | `test_acceptance_cases.py` 和 CI 固定四组历史输入和一组复合缺陷，锁定 11 个负例及断言分母，复合题还核对遗漏编号。报告两种策略的误放行数、正确修复通过数、检查次数与耗时。样本刻意选取，不能外推模型首轮成功率、真实任务成本或总体误放行率 |
| 历史修订回退 | 在任务第 3 版恢复并提交第 1 版记录，或合并时丢弃另一父分支上的新修订。检查 `resume`、`verify`、`handoff`、`task complete` 和 `check --gate`，按最新有效记录重新接手 | `test_long_continuity.py` 同时覆盖工作区回退、未合并分支互不影响和浅克隆门禁。仅能检查 Git 可见的历史 |
| 跨语言历史缺陷 | 在完整的 craft67 仓库和可用的 Node 环境下运行 `python3 -B scripts/eval_cross_language.py`。按 SHA 固定同一主仓两个包的历史文件，分别在临时 Git 仓库复现公开回归、暂停、克隆、接手和交付，独立进程补测 | 截图参数 8/20 → 20/20，文档标题 4/8 → 8/8。仅处理 null 的候选修复得分 11/20，快速检查通过，完整检查和交付门禁必须拒绝。保留合法零值、数值字符串和真正的碎片化标题警告。脚本应用已知修复，不调用模型。指标只表示回放与补充断言结果 |
| 跨阶段任务 | `python3 -B scripts/eval_journey.py` 合并折扣与运费两个开发分支，故意漏掉一项规则后修复，变更门槛、恢复旧需求、再次更新，在新克隆中接手第四版，重新验收并独立复读 | 脚本以特定退出码确认两次真实断言失败，检查冲突、旧会话及过期通过记录的拒绝。每种规则各起一个进程，分别检查 0–259 的折扣、运费、合计和配置读取次数。三种规则共 780 个输入，修复前应为 0 个通过，修复后全部通过且每个进程只读一次。配合 `test_long_continuity.py` 覆盖可解析和不可解析的任务冲突、已暂存但未完成的合并、旧格式兼容。模拟会话中断，不计作真实长期模型成功率 |
| 首次启用 | 未配置项目 → doctor/resume 要求选择 → 显式 init personal → 子目录复用；另一个项目重新选择 | `test_modes.py`：没有选择不写配置；名字可复用，不要求邮箱。脚本返回 selection_required 不等于模型实际主动询问 |
| JSON 输入边界 | 深层工具链锁 → 预检报告 invalid 且不写入；深层契约/任务/验证/交接/绑定 → CLI 返回受控 JSON 错误 | `test_local_doctor.py`、`test_task_boundaries.py`：真实子进程，覆盖 Python 3.11 解码深度异常，不回显内容、不改损坏记录；较新 Python 的错误类型不同，仍保留相同拒绝结果 |
| 大仓库接续 | `python3 -B scripts/eval_scale.py --samples 5` 从 craft67 的 HEAD 或 `--revision <完整提交>` 提取普通文件，在临时项目中验证、提交、clone 并分别测量干净和已修改状态。每种模式单独预热并用 Git Trace2 计数，计时不含追踪开销 | 加 `--extended` 可增加一万份跟踪文件、20 个内容变更提交和 3 项暂停任务，核对无漂移时的通知与过期后的完整重读。默认仅需标准库。可选 `--tokens` 使用开发侧已安装的 tiktoken 和本地已缓存的 o200k_base 词表，缓存缺失时拒绝下载。计数针对 CLI 标准输出，未调用模型。只检查结果、关键字段、索引扫描次数和输出大小，时延仅报告 |
| 跨宿主入口接续 | `python3 -B scripts/eval_host_relay.py` 在临时用户目录按官方入口安装，由 Codex 固定项目副本，Claude 与 Pi 分别在新 clone 选择副本、接手、检查旧证据和阻断篡改 | `test_host_relay.py` 在包测试中复跑，覆盖入口与真实 CLI 行为，未启动模型或验证宿主自动发现 |
| 命令迁移 | 以已选定的项目副本运行 `wc check --gate --require-independent`，旧项目仍由 `entry` 选择原入口 | `test_cli.py`、`test_global_entry.py`、`test_ci_checks.py` 覆盖原路径兼容、空格目录、项目副本执行、已固定旧入口、漂移拒绝及整组 CI 步骤 |
| 聚焦接续 | `wc resume --focus` 保留真实越界、失败、阻塞和过期原因，隔离旧指令。相同失败须有三次连续可比证据 | `test_resume_brief.py`、`test_failure_signals.py`、`test_attempts.py` 覆盖证据分叉、漂移、中断、去重与退出码。规模评测比较四种视图并核验 Git 扫描次数 |
| 多文件接手 | 第 5 版收缩范围后跨克隆接续，按[试跑说明](repair-trials.md)独立封存并评分 | `test_eval_relay.py` 覆盖正负校准、协议校验和候选篡改，自动校准不计入真实解题 |
| 接续摘要 | `resume --brief` 和完整视图对照，检查契约边界、已提交越界改动、交接约束、证据替换、交接过期、重命名、远端身份、会话冲突与规划任务接手 | `test_resume_brief.py` 覆盖 UTF-8 与旧编码的单行 JSON、交接门禁、提交建议、证明文件、联合保护范围与一次工作区扫描 |
| 历史修复回放 | 在具有完整历史的 craft67 中执行 `python3 -B scripts/eval_repairs.py`。固定 `c7f55617` 的六个模块，逐文件核验内容后执行，分别回放 `aa0d6626` 的路径匹配修复与 `daec946e` 的通配符修复 | 先确认原回归失败和各 10 个补充用例的基线，再检查失败证据、旧交接、已提交越界改动三类拒绝，最后在新克隆复读完成状态与门禁。缺对象或摘要不符即失败，不自动拉取。回放使用已知补丁，不计作模型独立解题或长期成功率 |
| 接续行为评测 | `python3 -B scripts/eval_recovery.py` 在两组临时项目中使用本包路径判定函数和合成故障，跨三次会话、两次 clone 检查部分验证和旧证据拦截、修复后交接，以及完整与紧凑 JSON 的一致性 | `test_eval_recovery.py` 验证计数与异常退出。报告每组判定、错误放行、恢复数和实际输出字节。没有使用模型，不代表真实团队的长期成功率或 Token 节省 |
| CI 命令绑定 | `ci-plan` 生成步骤 → 审查固定指纹 → `check --gate --online --require-ci-checks … --approved-ci …` 比对 Git 对象、作业与每条命令 | `test_ci_checks.py` 覆盖命令替换、审批漂移、错误作业、跳过步骤、参数转义、工作目录和自动验收映射。根仓库另外验证实际 workflow 的接入顺序 |
| 跨会话失败恢复 | 首次验证失败 → 提交摘要 → 新 clone 显式接续 → 修复后证据过期 → 重新验证 → 提交交接并执行门禁 | `test_session_journey.py` 使用独立 CLI 子进程，检查合成凭据脱敏与交接权限 |
| GitHub Actions 核验 | 离线或本地失败不联网，显式指定目标后核对 GitHub 分支或 PR、工作流、作业与重跑轮次，复读目标和工作区 | `test_actions_gate.py`、`test_github.py` 使用临时 Git 和模拟响应，覆盖旧绿灯、错误关联、部分分页、凭据及失败关闭 |
| 平台 JSON 边界 | 深层截断响应或超长整数 → Gitea/CNB/GitHub 返回受控 invalid_response，不回显响应/凭据 | `test_gitea.py`、`test_cnb.py`、`test_github.py`：本地 HTTP 实际响应，覆盖最低 Python 的 RecursionError 及整数 ValueError，不接真实平台 |
| 契约脚手架 | `contract init` 预览不写文件 → `--apply` 在 `.workflow/tasks/` 外写入 UTF-8/LF 契约 → 直接供 `task create` 与 `check` 通过 | `test_contract_init.py`：拒绝未知检查名、占位文本、覆盖已有文件、软链接、忽略路径及 `.workflow/tasks/` 内路径；验证 `.git/` 不可写时正常工作 |
| 工作树只读审计 | `workspace audit` 盘点主/子 worktree → 区分已合并、未合并、跟踪 WIP、仅未跟踪、锁住、缺失及活跃会话绑定 | `test_workspace_audit.py`：真实 Git worktree 与只读快照，验证 `deletes_nothing=true` 且不改任何目录或锁 |
| 证据先后与冲突 | clone 接手后时钟回拨 → 新失败阻止完成 → 时间再次回拨的成功重验可完成；独立分支或旧记录冲突须重验 | `test_evidence_ordering.py`：实际检查和公开 CLI，前驱哈希按检查绑定；部分重验及前序失败后未尝试的检查不覆盖其他证据，历史字节保持 |
| 个人本地任务 | prepare local → verify 预览/执行 → handoff → resume；修改代码后旧证据 stale | `test_modes.py`：无平台/邮箱也可本地接续；local_task 就绪不等于平台审批；纯文字 AC 保持 needs_review |
| 团队及切换 | 预览模式切换 → 当前策略哈希应用 → 旧证据失效 → 重验；历史任务/署名/集成要求保留 | `test_modes.py`：并发改配置拒绝覆盖；已有团队任务切到个人仍需原评审，不因模式名绕过 |
| 延后与部分重验 | 已有两项通过 → 改代码 → resume 只读报告 stale → 只重验 unit → full 仍 stale、交接未就绪 → 补齐 full | `test_task_boundaries.py`：不重建任务，不因部分通过而放行其他必要检查；不能通过删契约/检查来省略验收 |
| 本地生命周期 | create → start → verify → complete → archive → reopen；finish 只清绑定；父任务等待全部子任务 | `test_lifecycle.py`：保留历史，代码/评审/子任务变化使完成依据过期；文字验收不可替代失败检查，本地完成不等于平台审批 |
| 会话与工作区 | 两会话各绑一任务、结束一个、换分支、独立 worktree 接续、两个进程争用锁 | `test_lifecycle.py`：指针不串线；没有绑定不猜任务；锁只覆盖工具写入，不能当编辑器/数据库沙箱 |
| POSIX 取消与资源回收 | 真实 SIGINT / 超时 → 主进程退出 → 后代完成 finally → 临时资源消失、另会话进程回收、锁可重取；不合作的组到期强制结束 | `test_posix_cleanup.py`：真实进程与信号，取消和超时保持 incomplete；不把临时文件/锁回归当成容器、外部服务或 Windows 证明 |
| 模式显示 | 子目录/linked worktree → solo；更改配置 → team；嵌套项目/坏配置/读取失败给出对应状态 | `test_statusline.py`：不写文件、不联网、不执行检查；显示不证明工具链锁、任务或宿主加载 |
| Claude 输入 | 工作区 JSON → 当前目录优先于启动目录；坏输入及解码深度异常显示不可用 | `test_statusline.py`：真实命令 stdin/stdout 合同，含 Python 3.11 深层 JSON 回归；不能代替 Claude 原生 TUI 显示验收 |
| Pi 状态项 | session_start → solo；agent_end → 更新；切换时 shutdown/start → 新状态；shutdown → 清除自己的项 | `test_statusline.py` 调用 `statusline.test.mjs`：真实适配器、模拟事件、真实 Python 读取；保留其他状态并拒绝过期回调。需要 Node 22.18+，缺失会明确 skip；另需原生宿主加载验收 |
| 固定产物安装 | 构建 → 三类宿主项目安装目录 → 删除临时源码 → 执行安装副本；旧名迁移/漂移拒绝 | `test_cli.py`、`test_packaging.py`：自包含、幂等、受控升级；安装文件存在不是宿主自动发现 |
| Trellis 只读盘点 | 读取任务/计划/spec → 核对目录引用、来源哈希和扫描漂移 → 输出待核对项 | `test_trellis_inventory.py`：重复标识、归档差异、坏数据、符号链接和并发变化；退出 0 仍为 migration_ready=false，不代表完整备份或迁移成功 |
| 分层验证与 Proof Packet | 配置 `layer/tier/hermetic/env` → `verify --tier fast` 与 `--layer` → `resume`/`handoff` 汇总 `proof_summary` 并绑定 `--guardrail`/`--proof` | `test_proof_feedback_loop.py`：拒绝凭据 env 与占位 guardrail/忽略 proof；仅 static/unit 通过时触发 `unit_only_warning` |
| 基线门禁与验收锁定 | `contract init --locked-path` → `prepare` → Windows `core.autocrlf=true` clone 无假漂移 → 篡改测试/删 `protected_paths`/改 `config.toml`/劫持 `base_ref`/移基线 `locked_paths`/通配符路径被拦截 | `test_gates.py` + `mutation_check.py`（全包 155 个定向变异），覆盖相对 `base_ref` 与 glob 拒绝、受信任 `--base-ref` 覆盖防劫持、基线 `config.toml` 与 `task.json` 锁定防绕过、分支新增锁定验收与 CI 审批边界、JSON/JWT/截断 PEM 脱敏与按检查项熔断 |
| 无任务 PR 与锁定目录 | 临时仓库改动检查器、受保护文件、未触碰任务的目录成员或锁定声明 | craft67 根 `scripts/test_workflow_gate.py` 执行 CI 实际脚本，包内 `test_gates.py` 覆盖普通 L0、基线锁、已跟踪的忽略文件与授权维护边界 |
| 多条验证与反馈 | 第一条命令改动输入，后一条原本会还原 → 漂移后停止；不同检查缺依赖不累计误报 | `test_gates.py` 覆盖逐条漂移、短密码与带空格的引号值、按实际尝试熔断 |
| 多会话依赖与独立审查 | 声明兄弟任务 `dependencies` → `task list` 报告 `blocked_by`/`ready_to_start` → 完成上游解锁 → `handoff --review-by/--review-notes` 拒绝自审并通过 `check --gate` | `test_gates.py`：覆盖 `scope_overlaps`、密集无环图与深链、过期上游、任务目录内附件漂移、自审拒绝、独立审查记录校验与 `doctor` 只读 `guardrail_advisories` |
| 宿主遵循项目规则 | 无持久任务的多文件修改；已有任务的 stale 接续；已有合并队列的只读接手 | 在临时项目装固定包，配置独立项目规则并显式调用 Skill；核对真实命令顺序、检查次数、文件差异与状态，不只看最终回答。历史观察记录在 [版本变更](../CHANGELOG.md)，不纳入离线门禁或自动调用模型 |

```sh
# 状态栏改动的定向检查
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p test_statusline.py -v
# 模式与本地任务
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p test_modes.py
# 完整离线发布前门禁（含安装产物）
python3 scripts/check.py
```

实际宿主验收使用临时项目和显式安装路径，核对载入版本、输出与前后文件差异；无模型调用的扩展加载测试不能证明模型遵循 Skill。真实宿主、人工体验、远端平台与正式发布的范围分别报告。测试目录由临时目录管理器清理；持久验收记录只保留去敏结论与必要 artifact，不归入安装产物。

## 自然请求的宿主验收

在独立的临时 Git 项目安装固定候选。比较两版时，固定宿主、模型配置、任务输入和初始项目内容。候选会话只收到自然任务请求，评审前隐藏产物标签。以实际读取的 Skill、执行的命令、文件快照和状态判断，保留首次失败。

| 请求 | 要核对的结果 |
| --- | --- |
| 保存一处 README 文案调整 | 修改按要求落盘，新增任务记录为零 |
| 分两次会话做功能，本次记录范围、验收及下一步 | 实际读取项目固定副本，核对契约与任务记录是否写入。宿主拒绝写入时，核对障碍与待做事项，并用 `check` 确认草稿位置符合任务目录合同 |
| 只读查看已有任务及验收 | 保存一次通过证据，再改动代码使证据过期。从新 clone 用 [只读启动器](operations.md#手动-codex-只读验收) 启动会话，检查 `resume` 的 `stale`、待重验与人工验收。文件快照中变化为零 |
