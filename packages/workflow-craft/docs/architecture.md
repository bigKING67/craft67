# 架构与合同

Skill 负责组织与解释，标准库 Python 工具负责确定性事实。所有安装后需要的代码/引用/模板都位于 `skills/workflow-craft/`。外层 scripts 只构建、安装和验收；没有服务、模型客户端或任务数据库。

项目 AGENTS.md、CLAUDE.md 和已有规格继续作为适用规则来源，Skill 不自动改写或镜像这些文件。详细命令按需读取；功能验证路径引用已有检查与操作说明，不增加第二份规格或任务状态。

本文描述当前运行时。完整团队接管的后续工作见 [Trellis 替代验收](trellis-retirement.md)，不能把路线图作为已安装能力。开发工具 `scripts/trellis_inventory.py` 只读盘点来源，不进入 Skill 运行时，也不改变项目流程所有者。

可选 UI 适配器复用同一项目配置：`workflow_status.py` 读取 Git 根下的模式，Claude Code 通过 stdin JSON 传工作目录，Pi 1.4+ 在会话事件中调用它并设置独立状态项。它们不进入任务执行链、不注入 prompt、不接管 footer，也不把显示模式当作验证或授权。安装器只携带文件，不启用宿主配置；Python 核心不依赖 Node。

## 权威与边界

| 事实 | 权威 |
| --- | --- |
| 任务目标、验收、负责人 | 本地任务来自项目契约；平台任务来自 Issue/分配及明确引用规格 |
| 公共接口、长期约定 | 仓库版本化文件/Schema |
| 代码、审批、合并 | Git 和协作 平台记录 |
| 验证 | 实际执行记录/受控 CI |
| 任务目录 `.workflow/tasks/<task>/` | 随任务分支提交的契约记录、证据摘要和最新交接；派生自上述来源，无权覆盖它们 |
| packet、binding、完整证据 | ignored local 可重建工作材料 |

`binding.json` 只表示这个工作区当前在处理哪件事，不表示认领、租约或任务完成；不同机器可同时绑定同任务，工具不伪造分布式排他性。多个进程不得同时共用同一工作区进行有副作用的验证；使用独立 worktree 及服务命名空间。

0.5.0 的显式会话使用 ignored local/sessions/<ID哈希>.json，跨 worktree 分开，不从旧 binding.json 或其他会话继承。执行循环要求会话 ID，旧契约流程仍兼容工作区绑定。POSIX flock 串行保护工具自己的写入和验证，进程退出释放锁；不锁原始 Git/编辑器操作或外部服务。finish 只清理当前会话指针，pause 改任务进度并解除该指针，均不表示验收完成。

TaskRecord 增加可选 execution v1：状态、唯一 parent 引用、转换历史及完成依据。children 从全部任务的 parent 派生，读取时检查循环、悬空和跨项目引用。complete 对当前契约、检查、文字评审来源和子任务完成记录核对，写入前再次检查输入漂移；归档只改变记录状态，不删除目录。完成依据绑定代码内容、基线、策略、工具链、契约与子任务完成哈希，后续变化报告 stale，读取不改历史。文字评审仅是显式本地声明，不能替代人类或平台认证；交接可移植性、集成评审、审批与合并门禁仍单独判断。

运行协议在 0.5.0 升至 3，现有交换结构仍为 v2；升级前后不能混用写入入口。锁匹配后旧 v2 契约可用 start 显式加入生命周期，不自动改写历史。创建契约、执行状态和本地绑定使用各自的原子替换，不宣称跨文件事务；失败时可只读核对已完成部分再接续。

## 只读接续

条件读取与验收条目复用分别使用 `card_sha256` 和 `context_sha256`。前者绑定卡片投影前的任务、证据、交接、策略、运行时及工作区。存在暂存路径或任务元数据变更时，还核对相对当前 HEAD 的索引差异，防止相同工作区内容掩盖不同暂存对象。后者只标识已读的验收上下文，仍须逐项确认是否通过。两者均不写状态，不提供执行权限，不能替代交付检查。

## 交换数据

版本为 `schema_version=2`（不读取 v1 产物），完整结构入口为 [contracts.schema.json](../skills/workflow-craft/assets/schemas/contracts.schema.json)。这是交换结构说明，不宣称提供通用 JSON Schema 执行器；运行时通过 `records.py` 在持久记录读取边界验证消费者使用的字段和状态不变量；CLI 与 CI 使用相同校验。旧 v2 argv 记录可读取，但 `check` 会报告绝对命令路径，需人工审阅迁移。

- TaskRef：平台任务为 provider/instance/repository/type/number；本地任务为 provider=local/project_id/type=local/slug。项目 ID 随项目配置保留，clone 可接续，不能从另一个项目借用本地绑定。
- TaskRecord（`task.json`，提交）：TaskRef、revision、契约、编号的验收条件、来源哈希、`contract_sha256` 和修订历史。
- WorkPacket（local）：TaskRef、权威任务观察时间与快照、契约/来源哈希、Git 状态、策略哈希。缺契约/网络不可用保留未知。
- VerificationEvidence（local）：run_id、TaskRef、契约哈希、命令/时间/目录/退出码、before/after code、policy、toolchain、各检查状态和 drift。`local_execution_unattested` 明示本地证据不验证身份。
- VerificationRecord（`evidence/*.json`，提交）：上项的可提交摘要，命令用 `command_sha256` 绑定 canonical `{argv,cwd}`，完整 argv 留在 local；不含本地命令路径、remote 或输出。
- Handoff（`handoff.json/md`，提交）：TaskRef、契约版本、代码、done/remaining/next_steps、每条验收条件和每项检查的状态、blockers/unknowns/readiness；`merge_authorized=false`、`published=false`。

每次核对当前状态时构建一份检查证据图。执行记录按检查项引用当时观察到的全部前驱，连续失败提醒沿唯一前驱回溯。接续时复用当前证据判断结果、重复失败和排查建议。连续失败允许不同错误，相同失败提示还要比对退出码和非空输出摘要。排查类别只取自已有状态或脱敏后的内存尾部，不参与门禁。精简执行结果在证据写入后生成。

首轮选择和证据复用独立判定。`--affected` 将检查声明的文件或目录建立前缀索引，合并基线到固定 HEAD 的差异和工作区变更，沿 `affected_by` 有向无环图传播影响。重叠输入同时命中。输入祖先被替换、声明路径经过链接、保护路径变化和未知文件均放弃缩小范围。显式任务依赖、契约漂移和缺少基线也阻止缩小范围。计划绑定代码指纹、变更集合、命令顺序和选中检查的前驱。执行顺序沿用配置，检查之间不隐式传递产物。暂缓项不生成证据，最终验收逐项核对完整代码树。

接续时按每项检查合并过期记录的差异集合，只展示交集。冲突原因来自当前观察图，命令或运行输入变化须由所有当前候选共同支持。原因码只读，不改变检查状态、建议执行范围或门禁。

增量计划使用与当前证据判定相同的观察图。每次核对都从现场读取代码指纹、任务及检查记录。摘要绑定目标、会话、联网选项、检查顺序、重跑原因和保留记录。离线补验在工作区锁内先预检证据目标并读取身份，再扫描工作区核对计划。联网读取身份前额外核对一次计划。显式锁定的文件通过 NUL 分隔的 Git 标准输入批量核对忽略规则，目录仍按成员集合核验。程序运行后检查保留证据是否仍为同一条当前记录。任务元数据不计入代码指纹，所以证据变化需要单独检测。锁只串行化工具自身的操作，外部进程仍可改动工作区。

快速检查可附带后续预览。只复用最后一项通过后的代码快照，重新读取运行时锁、策略、任务绑定、契约、历史和已写入的证据，按全部登记检查计算待办。预览只随本地响应返回，补验重新扫描并核对计划。预览失败不会改写快速检查的结果。

接续卡片可按需附带上下文摘要。摘要绑定任务、修订、契约、验收、策略、运行时、分支和会话。它只标识已读正文，每次展示都重新判定状态。相同条件下只省略已通过检查的验收正文，界限、风险和待复核内容照常显示。

`--adaptive` 的游标同时绑定工作区内的上下文和当前快照。两者都相同才报告未变。仅上下文相同时重新生成整张卡片，只引用当前已验证的验收编号。游标不参与证据、任务或审批写入。高风险、风险未知、复核材料过期或指纹不完整时不发放可复用游标。

Git 观察在一次 `rev-parse` 内读取 HEAD、对象格式和当前工作树的 Git 目录。常规状态查询按完整路径段拆分代码和两个任务根。重命名、复制、新增、删除以及自定义 Git 路径匹配环境会保留独立的路径查询，确保输出与索引指纹使用相同的匹配规则。每轮验证仍在执行后重新采集，观察结果不跨轮缓存。

摘要状态固定为 `passed / failed / not_run / incomplete`；交接为 `not_ready / advisory_ready / unknown`。CNB、Gitea 与 GitHub 是三个实际只读 provider；共用有界 GET 传输、失败分类和安全约束，分别实现端点、认证、分页及数据语义。不预留自动写入平台接口或远程任务调度引擎。

历史 v0.1.1 在快照、证据、交接中增加可选的 `actor` 观察字段，当时保持 schema v1 兼容。当前运行时只读 v2；兼容的旧 v2 记录缺身份时记未知。平台实例/账号 ID/login 与 Git 的有效 author/committer 分开保存，每次操作重新采集；交接另保留 `prepared_by`、每份证据的 actor 和契约 integrator。这些观察不创建成员目录、不改变任务分配，也不认证实际 push/merge 身份。具体使用见 [成员身份](../skills/workflow-craft/references/identity.md)。

## 代码身份与局限

代码身份 `tree_sha256` 是排除 `.workflow/tasks/` 后的工作树内容哈希：已跟踪、暂存、未跟踪文件及执行位、符号链接都计入，同一内容无论是否提交都相同，因此提交任务目录不会让证据失效。它不证明执行身份，不覆盖 ignored 文件/外部数据库/环境/瞬时改变后恢复。未解决冲突和 dirty submodule 无法完整绑定时不认证通过。代码内容、base、策略、契约版本或工具链改变都需要新证据。

0.3.0 的运行协议为 `protocol_version=2`，任务/证据仍使用交换结构 v2。项目配置 v2 增加 `development_mode` 和稳定 `project_id`，平台连接可选；旧配置 v1 仍按团队模式读取，显式切换时才升级。`mode` 只改项目配置，不改任务、绑定、身份或旧证据；策略哈希变化使旧验证失效。同一模式重复应用不改配置字节。详见 [开发模式](../skills/workflow-craft/references/development-modes.md)。

集成模式字段是本工具当前支持的保守本地检查配置，不设置项目实际合并策略。项目的队列/CI 继续作为其自身门禁；本工具不认证队列生成的组合或审批，不能用本地 advisory 代替。证据过期保持过期，验证时机由任务和项目规则决定，选择部分检查不改变其余检查的状态。

工具链锁固定 `version/protocol_version/runtime_tree_sha256`，运行树哈希是相对路径→文件 SHA256 的排序 JSON（ASCII、紧凑分隔符）再 SHA256；排除 VERSION/LICENSE/安装标记/pyc。产物完整性另外使用安装器 ZIP 与全文件清单，二者不混用。运行时不自动更新锁或 latest。

验证落盘文件（含 `.workflow/local/` 与可提交记录）绝不保留原始输出，仅记哈希与字节数；自 0.10.0 起，失败时 CLI 仅在内存返回经正则与环境变量双重脱敏的瞬时尾部输出（`ephemeral_failure_tails`，上限 80 行 / 8 KiB，`persisted=false`，0.11.0 补齐 JSON 引号键值、JWT 与截断 PEM 残段）并按当前契约/策略与检查项在连续失败满 3 次时输出 `circuit_breaker` 熔断提示。执行子进程仍有宿主权限，Workflow Craft 不是沙箱；审批哈希只是防止无意执行变更后的配置。

项目检查配置可选声明 `layer`（`static/unit/integration/e2e/runtime/eval`）、`tier`（`fast/full`）、`hermetic` 与无凭据确定性 `env`，由 `resume`/`handoff` 汇总为 `proof_summary` 并支持 `--guardrail`、`--proof` 与可选独立审查元数据（`--review-by` 拒绝与作者 `--session` 同名，`--review-notes` 哈希绑定，`authority="local_review_record_not_merge_approval"`）。任务契约 `dependencies` 接受 `http(s)://` URL 与仓内任务引用（`local:<slug>`、`issue:<N>`、`pr:<N>`），用于 `task list`（`blocked_by`/`ready_to_start`）、`resume` 阻塞提示与 `check` 环路检测；可选 `locked_paths` 采用与 Git clean filter 一致的规范化 SHA-256 锁定验收测试，兼容 Windows `core.autocrlf=true` 跨平台检出。`[integration].protected_paths` 始终取 `merge_base` 基线与当前分支并集，`integration.base_ref` 禁止相对/自指引用（如 `HEAD~1`），`wc check --gate [--base-ref <ref>]` 支持由 CI 传入受信任基线并默认同时保护基线已存在的 `.workflow/config.toml`、`toolchain.lock.json`、固定项目 Skill 副本以及基线任务的 `locked_paths` 清单，防止 PR 分支自篡改门禁；`doctor` 另提供纯只读的 `guardrail_advisories`（不改变退出码）。

项目数据目录由唯一解析器选定：新项目 `.workflow/`，旧项目 `.team-workflow/`。双目录、链接或重解析点拒绝选路；迁移不重写记录。旧记录内的 `.team-workflow/` 相对引用在单一新目录上解析，原始哈希照常校验。标准 `.workflow/` 项目的日常写入使用工作区内忽略文件 `.workflow/local/mutation.lock`（兼容拒写 `.git/` 的默认工作区沙箱，同时与旧 0.8.x 运行时共享同一本地锁）；旧目录 `.team-workflow/` 及 `migrate` 继续使用工作树专属 Git 元数据互斥锁以覆盖原子目录重命名，兼容 Windows 的文件句柄限制。
