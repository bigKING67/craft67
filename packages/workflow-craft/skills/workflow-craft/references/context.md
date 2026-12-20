# 任务与上下文

只需要本轮工作要点时用 `wc resume --card`。它从 `--focus` 的同一份快照生成单行 JSON。相邻且状态与检查列表相同的验收项归为一组，`items` 按原顺序保留编号与完整正文，人工复核待办只引用编号。保留非空边界、风险、证据缺口、失败提示及过期交接的限制。

此视图省略 HEAD 标识、任务定位来源和正常的基线及指纹标志。当前任务下符合生成命名格式的证据文件变更汇总为 `changed_evidence_files`，包括修改和删除，不能据此推断变更安全。审查文件、核实提交或需要完整交接时按 `detail` 展开。原有视图的 JSON 结构不变。

若契约已声明风险和复杂度，各接续视图都在 `bounds.risk` 和 `bounds.complexity` 中显示。旧记录缺字段时保持未知。两者不授予权限。

## 同一会话的重复读取

只读一次、已换人或丢失上文时，直接用 `wc resume --card`。若还持有原文，可选以下一种方式。每次都会重新检查当前任务和工作区，不写缓存。不同选项的返回值不能混用，也不能批准执行或合并。

- **自动选择读取方式**。用 `wc resume --card --adaptive` 保存首次完整卡片。仍持有卡片时，用 `wc resume --card --adaptive <resume_cursor>` 传回最近一次非空值。普通风险任务在同一工作区、会话、分支和契约下，快照相同则返回 `card_unchanged`，保留原有阻塞、失败和人工复核要求。快照改变时只可用 `known_ids` 引用当前仍已验证的条目，其余验收始终带正文。跨工作区、上下文改变或无法复用时重发全文。风险升高、风险未知、指纹不完整或复核材料漂移时返回全文与空游标。任务中断、没有任务等情况直接处理原诊断。丢失上文就省略游标重新获取全文。
- **只在变化时看全文**。首次用 `wc resume --card --if-changed`，保存完整响应。取得非空 `card_sha256` 后再用 `wc resume --card --if-changed <card_sha256>`。仅当返回 `status=card_unchanged` 时沿用原卡片，原有失败、阻塞和人工复核要求继续有效。此状态不表示验证通过。需要全文时按 `reload` 重读。首次和有变化时会多传一个摘要。
- **每次都看验收状态**。首次用 `wc resume --card --delta` 取得完整卡片及 `context_sha256`，后续用 `wc resume --card --delta <context_sha256>`。任务、修订、契约、策略、运行时、分支与会话匹配且输入未漂移时，仅当前 `verified` 组用 `known_ids` 引用已读条目，其他组保留 `items`。

条件读取还会对比当前工作区、HEAD、基线、代码内容、暂存变更、交接和任务证据。交接已过期，或会话绑定、契约来源、锁定文件、复核材料发生漂移时，三种方式均恢复验收全文。此时 `--adaptive` 和 `--if-changed` 不提供新的复用值。核实当前要求和证据后再按需更新交接。指纹不完整或输入漂移时，`card_sha256` 为空。无任务或 Git 操作中断等情况保留诊断，按实际状态处理。摘要只覆盖本地观察到的信息，不能证明远端状态或外部服务未变。

日常接续先用 `wc resume --focus`。已定位任务时，省略空的可选字段和空问题列表，保留验收、范围、非空风险、证据状态和建议动作。交接过期时先核对当前契约，`instructions_omitted=true` 表示旧交接的待办和下一步已隐藏，阻塞、未知项、约束与过期原因仍可见。按 `detail` 查看历史原文。无任务、冲突或历史不完整时仍显示原有诊断。所有视图都只读，不能授权合并。

出现 `repeated_failures` 时，当前检查有至少三次可确定先后的相同失败。先核对输入、失败断言和修复假设再重试。相同输出和退出码不能证明根因相同。仅统计相同代码、基线、契约修订、策略、工具链和命令下的连续失败，遇到并发分叉、空输出、漂移或缺失前驱时不跨越推断。建议不会替代验证，也不会改变门禁。

证据过期或不完整时，各接续视图可用 `evidence_causes` 查看每项检查的可核实差异。任务版本或契约变化时先重读当前验收，策略或工具链变化时重新核对运行环境和批准，代码或基线变化时核对当前工作区。指纹缺失须先恢复可验证状态。并行证据冲突时复核全部分支，确认当前输入后重新验证。

多份旧记录只报告共有差异，无共同差异时返回 `multiple_stale_histories`。当前命令变化和输入漂移也要求当前候选一致。原因码不包含日志、路径或操作者，不指定某条记录最新，也不能代替证据本身。

`resume --brief` 对仍有效的交接只在 `acceptance` 列出完整验收正文，`last_handoff.remaining` 末尾重复的自动条目缩为 ID 和状态。人工备注和已过期交接的待办原文保留。用完整 `resume` 查看历史原文。

接续失败任务时，先看 `checks.<name>.status`。只有当前的失败证据能确定一个退出码时才展示 `exit_code`。多个并发失败退出码不同、结果过期或存在冲突时，不推断最后一次失败原因。

有 `failure_guidance` 时按[验证说明](verification.md)排查。只有当前各条证据的命令都匹配且提示一致时才显示。记录中的 `reason` 可能包含固定的错误类别，原始日志和匹配到的报错行不会进入接续视图。

用 `verification_attempts` 看每个检查在当前任务修订、策略和工具链下的历史。相同执行记录的副本只计一次，相同运行 ID 出现冲突时先核实原始证据。每行的 `attempts` 包括已通过、失败及未完整结束的执行，跳过的检查不计。`failed` 统计失败，`incomplete` 包括执行期间发生漂移的记录，`current` 统计代码与基线仍匹配的完整执行次数，可能包含失败或已被后续证据取代的尝试。精简视图只保留失败、未完成或重复执行的行。历史次数不能推断先后顺序或代替当前验收状态。

本地任务标识为 `local:<slug>`（目录 `local-<slug>`，不读平台）；平台任务为 `issue:N` 或 `pr:N`（目录 `<type>-<N>`）。`prepare` 将契约记入 `.workflow/tasks/<dir>/task.json`（随分支提交），平台快照写入忽略目录 `.workflow/local/packets/`，并绑定当前工作区与分支。无联网授权时加 `--offline`；审阅契约变更后加 `--update-contract`；明确切换任务时加 `--rebind`（不认领平台任务）。

```sh
# 一步生成并通过 schema/检查名校验的契约文件（默认预览，确认后加 --apply）
python3 <skill>/scripts/wc.py --project <repo> contract init \
  --output .workflow/plans/export-orders.json \
  --goal "按日期导出退款明细" --scope app.py \
  --checked-acceptance "unit:导出条目与金额符合口径" \
  --locked-path tests/acceptance/test_export.py \
  --acceptance "人工核对界面导出入口与无权限提示" --apply
python3 <skill>/scripts/wc.py --project <repo> prepare --task local:export-orders --contract .workflow/plans/export-orders.json
python3 <skill>/scripts/wc.py --project <repo> resume
python3 <skill>/scripts/wc.py --project <repo> --session <id> resume --brief --task <task>
```

`resume --brief` 保留精简视图的空字段与历史待办，不展开提交历史、执行者、证据路径和完整层级统计。遇到证据冲突、交接过期、范围变动或需要追溯时，在同一会话按 `detail` 提示读取完整视图。`--compact` 保留完整字段并压成单行，三个视图参数互斥。

任务视图都提供 `bounds`。动手前核对允许改动的 `scope`、明确排除的 `non_goals`、锁定的 `locked_paths` 和契约来源 `sources`。上次交接写入的 `last_handoff.guardrails_added` 仅作历史提示，不能扩大权限或取代当前契约。

工作区干净时仍要看 `branch_outside_scope`，它按当前任务检查从共同基线起的分支改动及本地改动。交接出现 `branch_scope_review_required` 时，先核实这些路径是否归其他任务。多任务交付以 `check --gate` 对所选任务范围的合并检查为准，不自动撤销他人改动。

遇到 `status=blocked` 时先读 `conflicts.code`、`conflicts.task_metadata` 和 `git_operation`。用 `git status` 核对双方改动，按授权处理并结束当前 Git 操作后重新接续。暂存解决结果不会自动结束合并，禁止用交接或任务写入覆盖冲突文件。

出现 `binding_drift` 表示本会话绑定的契约已变化。核对最新修订、来源与验收项，再按 `next_actions` 显式接手。即使需求从 A 改到 B 又改回 A，第一次的验证和交接也不能认证第三版。缺修订号的旧验证记录只能用于初始修订，原有证据文件保留。

若 `resume` 返回 `reason=task_revision_rollback`，对照 `task`、`revision` 和 `highest_committed_revision` 查看该任务在当前 HEAD 各父分支中的历史，包括迁移前的目录。保留未提交的工作，核实并恢复最新有效记录。确需恢复旧需求时，用 `prepare --update-contract` 将其作为新修订，再重新验证。不要直接修改修订号或删除证据。

接续只读取本地可见的祖先，不访问网络。若出现 `shallow_task_history`，浅克隆无法排除隐藏的修订回退。请在完整克隆中接续、写入和验收任务，或按授权补全历史后重新检查。其他分支尚未合入的改动、已改写掉的历史和未提交过的修订无法由这项检查证明。

只有确认接手后才运行对应的 `task start`。已绑定另一任务时优先使用新的会话 ID，不覆盖原有绑定。启动后仍需检查 `blocked_by` 和重叠范围，启动本身不会解除上游阻塞。

## 从目标到最小可用交付

- 准备 L1/L2 契约时，先从用户目标、已有规格或 Issue 明确目标用户、问题、期望结果与硬约束；已有背景直接引用，只补问影响范围、验收、成本或不可逆后果的关键缺口，常规实现细节由 Agent 现场判断。
- **模糊请求先查事实再确认**：一句话指向多种结果时（例如“自动收尾”可能是结束会话、完成任务或归档），先用 `resume` 查清状态、验收与完成依据；仍有实质分歧时再向用户确认目标步骤。
- 把大目标拆为可独立验收的垂直首版；动手前简述范围、受影响行为、验证方式及回滚限制。需求外的新功能、配置或跨模块改动先说明影响并确认范围。

示例（客服减少手工整理退款，仅演示写法，复制 [任务模板](../assets/templates/task-contract.json) 后替换真实内容）：
- `goal`：客服能按日期导出退款明细，用于每周核对。
- `non_goals`：本次不做定时发送、新配置页或其他订单改造。
- `scope`：读代码后列实际受影响的相对文件/目录（非 glob）。
- `acceptance`：日期边界符合口径；导出条目与金额一致；空记录有明确提示；无权限用户无法获取数据；客服能在实际界面完成操作。

验收先写可观察行为，再按真实覆盖关联检查名（单元测试通过不代表权限、界面或端到端流程已覆盖）；无法自动判定的体验保留为纯文字 AC（`needs_review`）。涉及真实用户流程时开工前先看 [功能验证路径](feature-verification.md)。

## 合并后遇到同号不同合同

`wc resume` 报告 `task_revision_collision` 时，先比较合并各方的任务目标、验收条件与锁定文件。即使 Git 已经选定一份完整文件，保留任一方的修订号也会使证据归属不清。

- 按 `next_actions` 处理被阻断的任务。已完成或归档的任务先用 `wc task reopen --task <任务>` 重开。审定合同后运行 `wc prepare --task <任务> --contract <路径> --update-contract`。当前会话仍绑定另一份合同时，核对任务与分支后再加 `--rebind`。
- 采用原有任一份合同也会产生下一修订。重新验证并更新交接，旧修订的证据不能支撑新修订。
- 若双方合同一致，检查结果冲突且无法确定先后，接续会给出 `evidence_order_unresolved`。核对后重跑相应检查覆盖两条记录，再更新交接，无需为此改合同。

## 契约要点与当前任务解析

- `contracts` 引用仓库内已有规格文件（如 `.trellis/tasks/<t>/prd.md`），不复制长文档；`dependencies` 支持外部权威 `http(s)://` URL 或仓内任务引用（`local:<slug>`、`issue:<N>`、`pr:<N>`），用于声明多会话/多任务先后依赖（`task list` 报告 `blocked_by`/`ready_to_start`，`resume` 提示等待上游，`check` 检测依赖环）。可选 `locked_paths`（或 `contract init --locked-path`）在 `prepare` 时按 Git 规范化内容锁定先行编写并提交的验收测试文件/目录哈希（跳过 Git 忽略缓存、兼容 Windows `core.autocrlf=true` 跨平台检出），后续任何实质篡改、删除或目录内注入新文件均触发 `locked_acceptance_modified` 阻塞。`acceptance` 条目将来若会增删排序，建议写显式 `id`（如 `AC-1`）避免自动重编号；团队或平台任务须填 `integrator`，个人新本地任务可省。字段格式见 [任务模板](../assets/templates/task-contract.json)。
- 当前任务解析顺序：1) 显式 `--task`；2) 当前会话/工作区绑定；3) 未用 `--session` 的旧流程下，本分支自离开 base 以来改动过的唯一任务目录（新 clone 无需对方本地文件）。使用 `--session` 后只认该会话绑定，不继承旧 `binding.json` 或按分支猜测。
- 按当前任务最小加载直接相关的接口、代码与测试，不加载全仓或完整聊天记录；已有任务不因新会话重跑 `prepare`。
