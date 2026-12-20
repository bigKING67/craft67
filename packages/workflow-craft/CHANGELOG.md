# Changelog

## 0.28.0 — 2026-12-20

- 给关键检查增加可选的 `negative_controls`。预览显示最多执行次数，正常检查通过后逐例复跑，核对指定退出码、用例名与完整输出。接续、补验和交付门禁重新核对结果。未配置时不增加命令，协议 3 和记录 v2 保持不变。
- 合并遇到同一任务同一修订号下的不同合同时阻断验收。接续提示如何重开、重新绑定和显式产生下一修订。验证中途若 HEAD 改变，重新核对绑定任务的历史。
- 在 Windows 上按大小写不敏感的变量名剥离平台凭据，覆盖继承环境与检查配置。新增 14 个定向变异和一组离线负对照实验。

## 0.27.0 — 2026-12-20

- 交接过期后，`wc resume --card` 的三种重复读取方式均恢复验收正文和过期提示，避免旧游标掩盖新证据。更新交接后可恢复增量读取。
- 新增可选 `unittest_min_passed`。`wc verify` 遇到汇总缺失、冲突或通过数不足时拒绝把零退出记为通过。接续、补验和门禁重新核对便携结果。未配置的检查保持原行为。协议 3 和记录 v2 不变。
- 包回归与变异检查改用 unittest 事件核对测试身份、执行和断言。修正九个变异涉及的异常路径，新增七个定向变异。空套件、全部跳过、超时、异常或退出码与报告冲突均阻止通过。
- 增加三次暂停后的跨克隆接续、双文件复合缺陷和万级文件离线评测。复合题同时核对分数与具体遗漏项。

## 0.26.0 — 2026-12-20

- 新增 `wc resume --card --adaptive`，单个游标按工作区、契约、风险和证据选择完整卡片、已验证正文增量或未变通知。无持久缓存，原有读取方式保留。
- 在常见路径上一次读取代码和任务状态，遇到可能影响重命名判定的变更时仍按原路径分别查询。合并 HEAD 与 Git 目录查询，仅在脏文件需要时查询文件模式。保留每次执行前后的漂移核对。
- 历史修复题增至 20 道，含 8 道暂停后修订要求的接续题。题库和独立断言随实验协议一起冻结，旧版报告使用原版本脚本复核。运行时协议 3 和记录 v2 不变。

## 0.25.0 — 2026-12-20

- `wc resume --card --if-changed` 支持同一工作区的条件读取。连续修改同一文件或仅更换暂存内容也会使摘要失效。原有 `--delta` 在复核材料漂移时恢复验收正文。
- 各接续视图补充契约声明的风险和复杂度。缺失字段的旧记录继续可读，协议 3 和记录格式 v2 不变。
- 历史修复盲测扩展至四题，收卷时要求核对准备阶段的协议摘要。截图参数补测合法零坐标、数值字符串和缺失坐标。新增接续字节与首轮及补验成本实验、六个定向变异。
- 两个离线计时脚本统一用临时目录管理 Git 副本，兼容 Windows 只读对象，实验中途失败也会回收副本。
- Windows 平台 CI 按 Python 版本并行运行回归与变异两组门禁，每组都必须通过。变异进程超时按无效结果拒绝，不计入检出数。默认包检查仍执行两组。

## 0.24.0 — 2026-12-19

- 新增 `wc verify --affected`，按 `input_paths` 和 `affected_by` 选择首轮检查，保留未声明和非自包含检查。未覆盖的变更回退全量。审批绑定工作区、选择和证据，暂缓项不产生通过记录，交付标准不变。
- `wc resume` 各视图可报告过期与冲突证据的已知原因。多条历史只列共同差异，不按墙钟时间猜测先后。
- 增加跨两阶段的同步修复对照，按组封存和传递实际交卷，复核分页、删除冲突、幂等及异常断点恢复。CLI 仍为 `wc`，协议 3、记录格式 v2 不变。
- 离线修复评测通过 Git 本地文件协议传递已提交对象，避免复制正在变化的临时包文件。跨语言评测遇到系统异常时记录用例、阶段和错误编号，保留失败状态。

## 0.23.0 — 2026-12-19

- `wc verify --tier fast --execute` 可加 `--next-pending`。快速检查通过后从末次代码快照和重新读取的任务记录生成补验预览，另行批准后才能执行。完整命令只出现在预览中，不写入共享证据。
- 离线增量执行在证据目录预检和身份读取后统一复核计划。联网查询保留查询前后两次验证。显式锁定的文件使用一次 Git 忽略规则查询，保留已跟踪文件、目录成员与跨平台换行核验。
- `wc resume --card --delta` 可按会话、任务版本与契约识别已读验收项。仅缩短仍然通过的验收项，要求反转、当前证据失效或输入漂移时恢复正文。原有入口、协议 3 与记录格式 v2 保持兼容。
- 增加两次暂停及需求反转回放、固定候选的内联预览对照和跨版本计时实验。新增 5 个定向变异，覆盖联网前审批、失败后的预览、锁定文件以及验收正文恢复。

## 0.22.0 — 2026-12-19

- 新增 `wc verify --pending`。可在快速检查后预览待验命令，执行时核对策略和计划摘要。仅复用代码、任务版本、基线、策略、工具链和命令均匹配的单一自包含通过记录。保留的证据不会计为新执行。
- 修复便携记录工作目录与命令摘要不一致时仍可能被视作通过的问题。计划遇到指纹缺失、目标变化或身份读取期间的工作区变更时拒绝执行。保留证据在运行中变化时标记不完整。
- 新增 `wc resume --card`，相同状态和检查的相邻验收项共享字段，人工复核引用编号。保留全部验收正文、越界、失败与阻塞信息，原有接续视图不变。协议 3 与交换格式 v2 保持兼容。
- 新增乱序事件及预约区间两道[离线交接题](docs/repair-trials.md)。封存前核对初始协议摘要，检查事件格式、时序和文件类型。扩展固定历史修复回放，比较快速检查之后全量重跑和增量补验。

## 0.21.0 — 2026-12-19

- `wc verify --execute --approved-policy <sha> --summary` 在执行后给出单行结果。预览仍列出完整命令和副作用，保留原有审批、退出码和证据。验证与接续可按检查项提示排查依赖、环境、语法、断言或验收差异。
- 连续失败按每项检查的前驱追溯，遇到并行分支、缺失前驱、通过或命令变更就停止。机器时钟偏差不再决定次数。相同失败的额外判断仍要求退出码和非空输出摘要相同。
- 没有暂存代码时少执行一次 Git 差异扫描。保留暂存、重命名和冲突时的原生 Git 判定。协议 3 与记录格式 v2 不变。
- 新增两组变更需求后的双模块[交接盲测](docs/repair-trials.md)，分别记录首轮通过、返工、验收遗漏、操作次数、交接大小和耗时。

## 0.20.0 — 2026-12-19

- **命令入口改为 `wc`**。POSIX 使用项目副本内的 `wc`，各平台都可运行 `scripts/wc.py`。帮助、Skill 引用、接续建议、安装、评测和 CI 同步迁移。保留旧脚本转发、原有项目锁和已配置的凭据名。安装器不覆盖系统命令。协议 3 和记录格式 v2 保持不变。
- **接续时隔离过期指令**。`resume --focus` 保留风险、范围和当前验收，省略空的可选字段与过期交接中的旧待办。完整视图与 `--brief` 仍能追溯历史。
- **识别相同失败**。复用按检查项建立的证据链，确认连续三次相同失败后提示先诊断，保留失败状态与其他检查的待办。旧证据、并发冲突和重复副本不能凑足次数。
- **多文件接续对照**。在真实 Git 合并冲突与五次任务修订后对比两种交接，记录越界修改、对既有工作的再次改动、规则读取次数与遗漏用例。详见[试跑及其限制](docs/repair-trials.md)。

## 0.19.0 — 2026-12-19

- **稳定规模评测**。只在生成快照的临时仓库关闭自动维护，克隆改用 Git 传输，避免后台重打包移除正在复制的临时文件。

- **可复验的修复盲测**。两道新历史缺陷分别覆盖版本镜像检查和等待结果。生成等要求的普通文字交接与跨克隆接续视图，首轮全部封存后才允许评分，一轮返工保留原始分数。CI 只运行已知负例和历史正确修复的对照。详见[评测方法和实测边界](docs/repair-trials.md)。
- **修复重复失败计数**。复制同一验证记录不再提前触发连续失败提醒。同一运行 ID 指向不同内容时，拒绝把冲突记录用于验证和交付。工具链切换后不沿用旧失败次数。
- **接续时识别返工**。按检查展示当前修订下的验证尝试、失败、不完整执行及仍匹配当前代码的次数。有一致失败证据才提供退出码。精简视图缩短交接中重复的验收正文，保留人工备注和过期待办。协议 3 与交换格式 v2 不变。

## 0.18.0 — 2026-12-19

- **修复人工验收漏检**。Workflow Craft 托管项目的交付门禁核验人工验收完成记录和材料。已完成且仍有效的条目接续时显示为 `locally_reviewed`，材料改变后重新提示审阅。Trellis 项目保留原有外部流程。
- **逐条验收**。接续、交接、门禁指出哪些自动验收项缺少独立评测。可选 `check --gate --require-independent` 强制检查两份锁定脚本及当前执行证据。协议 3 和记录格式 v2 保持兼容。
- **对照评测**。四个历史缺陷各派生两个不完整修复，与四份历史修复一起比较单项公开回归与独立边界验收。CI 按候选核对拒绝原因、断言分数与跨克隆交付，记录实际执行次数和耗时。

## 0.17.0 — 2026-12-19

- **防止旧任务记录重新生效**。恢复较早的任务记录时，对照当前提交的可达历史，在接续、验证、交接、任务状态变更和门禁中拒绝修订回退。检查包括合并的所有父分支和旧目录，按项目或平台身份区分任务。浅克隆无法证明任务历史完整，接续时报告阻碍，拒绝任务写入和交付。协议 3 和交换格式 v2 不变。
- **跨语言历史回放**。在独立 Git 仓库中重现 JavaScript 截图参数和 Python 文档结构判断缺陷。按提交和文件摘要固定原始实现，记录失败、暂停、跨克隆接手与验收。Node 仅用于开发评测。
- **接续开销**。复用同一次工作区检查的远端列表和已解析的基线提交。按任务图批量核验历史，跳过已知字节完全相同的任务记录。

## 0.16.0 — 2026-12-19

- **跨会话需求变更**。验证、交接和完成记录按任务修订号与契约内容共同核验。需求改回原文时，早期证据保持过期。旧会话能只读查看变化，复核并显式接手后才能继续记录。旧版缺少修订号的验证记录仅可匹配初始修订。交换格式保留 v2，协议保留 3。
- **Git 冲突与中断**。接续在读取冲突任务文件前报告未合并路径及进行中的 Git 操作。验证执行、交接写入、任务状态变更和交付门禁等待操作结束。冲突暂存后即使工作区干净，合并仍需正式结束。
- **跨阶段回放**。新增两个分支、三个业务模块、四版契约、两次业务失败、暂停接手和独立克隆复验的离线场景。三组定价规则共覆盖 780 个输入，并检查每个进程只读一次配置。

## 0.15.0 — 2026-12-19

- **精简中文输出**。`resume --brief` 和 `--compact` 在 UTF-8 管道中直接输出中文，保留单行 JSON。旧编码管道仍使用 ASCII 转义，解析后的对象一致。
- **接续时核对范围**。完整与精简视图都显示任务范围、排除项、锁定路径、契约来源和上轮记录的约束。工作区干净时仍列出分支上超出当前任务范围的改动，交接提示复核归属。多任务门禁保留合并范围判断。
- **修复范围误判**。修改基线既有文件后，仅将其登记成证明或评审材料无法通过范围门禁。其他参与任务负责的保护文件提示联合复核，门禁根据实际选中的契约检查归属，仍需显式允许保护路径改动。
- **历史修复回放**。新增离线开发评测，固定历史源码和修复版本，在独立仓库重现真实缺陷，跨克隆检验失败证据、修复、越界改动和最终交接。运行时协议和交换格式不变。

## 0.14.0 — 2026-12-19

- **接续**。新增 `resume --brief`，保留自动与人工验收、未解决的阻塞、跨任务改动和下一步建议，省略提交历史与执行者等详情。绑定和分支推断共用一次工作区检查，每次接续都重新读取现场。修复接手建议的参数顺序兼容性、已绑定但尚未开始时缺少提示、跨任务重命名漏报以及错误的提交建议。
- **交接时效**。`resume` 和 `check --gate` 共用交接漂移检查。更换证据、提交脏工作区内容或切换至错误远端后，历史交接不能代替当前交接。保持内容相同的验证证据可复用。协议保持 3，交换 Schema 保持 v2。
- **工程评测**。增加仓库快照上的真实 CLI 计时、Git 调用计数、可选离线分词和临时安装的宿主入口接力评测。新增 6 个定向变异场景。

## 0.13.0 — 2026-12-19

- **按命令核验 CI**。新增只读 `ci-plan` 和可选的 `check --gate --online --require-ci-checks … --approved-ci …`。在既有工作流核验上，要求外部固定的审核指纹、匹配的命令步骤和全部步骤成功，输出可与本地命令摘要、自动验收项对应的记录。协议保持 3，交换 Schema 保持 v2。
- **跨会话恢复**。新增 `resume --compact` 单行 JSON，保持所有字段和值。开发侧离线评测通过三次会话、两轮 clone 复现失败与部分验证，分别检查错误放行、证据过期、恢复交接与两种输出的语义一致性。
- **仓库验证**。根 CI 对四条配置命令分别执行与报告，元数据作业检出实际源提交，保留可信基线 PR 门禁。Linux 包作业新增接续评测。新增 6 个定向变异场景。

## 0.12.0 — 2026-12-19

- **GitHub Actions 核验**。新增可选的 `check --gate --online`，由调用方指定 push 分支或同仓库 PR、必需工作流和可选的匿名访问。对照本地提交、远端引用、最新运行和同一轮的全部作业，复读发现漂移时拒绝通过。默认离线，协议保持 3，交换 Schema 保持 v2。
- **证据边界**。读取共享验证记录时按既有 Schema 校验 `provenance`，拒绝本地记录冒充平台认证。门禁输出增加实际检查的 HEAD、基线与代码树指纹。
- **回归验证**。增加真实 CLI 失败后跨 clone 接续、修复重验与交接测试，覆盖错误仓库、PR 改目标、混合重跑、分页矛盾和检查期间状态变化。新增 7 个定向变异场景。

## 0.11.4 — 2026-12-19

- **PR 门禁**。所有 PR 都检查受保护路径和基线验收锁，包括没有任务记录变化的 L0。统一字面路径比较，补齐目录锁缩窄、已跟踪的忽略文件和审查附件漂移检查。craft67 的 PR 工作流从事件基线提取运行时，先执行门禁，再运行候选分支脚本。
- **执行证据**。每条检查后核对代码、策略、运行时和会话状态，发现漂移即停止。脱敏覆盖短环境值与含空格、分隔符的引号值。缺少可执行文件按实际尝试的检查独立统计，跳过的检查不计入熔断。
- **任务接续**。创建、开始、重开、列表和恢复共用上游完成状态判断。依赖环检测改用迭代深度优先遍历，复用单次列表读取内的完成结论。协议保持 3，交换 Schema 保持 v2。新增 6 个定向变异场景。

## 0.11.3 — 2026-12-19

- **禁止 `protected_paths` 与 `contract.scope` 静默接受 glob 通配符**：`gates.validate_protected_paths_config` 与 `models.validate_contract` 显式拒绝 `*`/`?`/`[`/`]` 通配符（如 `".github/**"`），并提示使用字面文件/目录前缀（如 `".github"`），杜绝 `in_scope` 按字面目录前缀匹配导致受保护目录静默漏保的问题；定向安全变异检查扩充至 30/30 全击杀。协议保持 3，交换 Schema 保持 v2。

## 0.11.2 — 2026-12-19

- **修复 Windows `core.autocrlf=true` 下目录迁移后的历史来源哈希误报**：`gates.canonical_file_digest` 在调用 `git hash-object` 时改用解析后的实际仓内相对路径（`path.relative_to(root)`）而非迁移前的 `.team-workflow/` 旧路径字符串，修复原生 Windows CI（Python 3.11/3.12）下 `.team-workflow/` 迁移至 `.workflow/` 后 `stale_sources` 误报，并在 `test_layout.py` 显式开启 `core.autocrlf=true` 锁定跨平台回归。协议保持 3，交换 Schema 保持 v2。

## 0.11.1 — 2026-12-19

- **封堵 `base_ref` 自指劫持与基线任务锁定移除**：`policy.validate_base_ref` 拒绝 `HEAD`、`HEAD~*`/`^`、`@`、`FETCH_HEAD`/`ORIG_HEAD` 及含 `~`/`^`/`:`/`@{` 的相对引用；`twc check --gate` 新增受信任基线参数 `--base-ref <ref>`（供 CI 传入 `origin/$GITHUB_BASE_REF` 等目标基线，不信任 PR 自身 `config.toml` 的 `base_ref`，且二者解析不一致时直接报错）；同时在 `check --gate` 回查 `merge_base` 上已存在的任务 `task.json` 的 `locked` 清单，未经 `--allow-protected` 拦截 PR 通过 `prepare --update-contract` 删减或弱化基线已锁定验收测试。协议保持 3，交换 Schema 保持 v2，定向安全变异检查扩充至 29/29 全击杀。

## 0.11.0 — 2026-12-19

- **P0 基线权威门禁与自篡改防护**：`protected_paths` 改为取 `merge_base` 基线与当前分支配置并集，阻断 PR 通过删改自身 `.workflow/config.toml` 解除保护；`twc check --gate` 默认将 `merge_base` 上已存在的 `.workflow/config.toml`、`toolchain.lock.json` 与固定项目 Skill 目录纳入受保护门禁且不再由 `BOOTSTRAP_PATHS` 无条件豁免（仅对基线尚不存在的新建引导文件豁免）。同时理顺受保护验收目录（如 `tests/acceptance`）与分支先行新增 `--locked-path` 验收测试的协作：新增已锁定测试在本地 `handoff`/`task complete` 记为 `protected_gate_review_required`，在 CI `check --gate` 仍须显式 `--allow-protected` 审批放行；修改/删除基线已有测试或注入未锁定文件仍全链路硬阻断。
- **P0 跨平台 EOL 锁定、失败脱敏与按检查熔断**：`locked_paths` 与 `sources` 改用与 Git clean filter 一致的规范化 SHA-256 摘要，消除 Windows `core.autocrlf=true` 检出下的假漂移同时保留对实质篡改与 `-text`/二进制文件的精确检测；`verify` 失败尾部脱敏补齐 JSON 引号键值、大写 `*_KEY`、独立 JWT 与跨 16 KiB 缓冲区截断的 PEM 私钥残段；`circuit_breaker` 改为按当前 `contract_sha256`、`policy_sha256` 与具体检查项统计连续失败（避免其他检查通过清零失败计数或跨修订串扰），并输出 `failing_checks`。
- **P1 多会话依赖编排、独立审查记录与只读护栏体检**：`contract.dependencies` 支持仓内任务引用（`local:<slug>`、`issue:<N>`、`pr:<N>`），`task list` 输出 `blocked_by`/`ready_to_start`、`resume` 提示上游依赖等待、`twc check` 检测依赖环；`handoff --draft` 新增可选 `--review-by`（拒绝与当前作者 `--session` 相同）与 `--review-notes <repo-relative-file>`，在 `handoff.json/md` 绑定独立审查记录（`authority="local_review_record_not_merge_approval"`）并在 `check --gate` 纳入允许范围；`doctor` / `doctor --local` 增加纯只读、不改变退出码的 `guardrail_advisories`（提示缺 `protected_paths`、仅 `static/unit` 层、缺 `CODEOWNERS` 或 `REVIEW.md`）。同步补齐 `collaboration.md` / `verification.md` 的 CI `fetch-depth: 0`、`REVIEW.md` Nit 封顶与可选 Stop-Hook 桥接指引，更新 `README.md`、`docs/architecture.md`、`docs/verification-paths.md` 与 `task-contract.json` 模板。协议保持 3，交换 Schema 保持 v2 向后兼容；定向安全变异检查扩充至 26/26 全击杀。

## 0.10.1 — 2026-12-18

- **Complexity debt elimination & instruction hygiene**: decompose all 7 remaining `contracts/guardrails.json` complexity debt functions (`twc.py:run`, `twc_lib/evidence.py:execute`, `twc_lib/modes.py:_change`, `twc_lib/policy.py:validate_config`, `twc_lib/records.py:validate`, `twc_lib/tasks.py:resume`, `twc_lib/tasks.py:check`) into single-responsibility helpers with cyclomatic complexity `<= 20`, clearing `workflow-craft`'s `debtExceptions` to `[]`, and prune duplicated/outdated prose in `packages/workflow-craft/AGENTS.md` while preserving protocol 3, schema v2, all 320 tests, and 22/22 L3 security mutants.

## 0.10.0 — 2026-12-18

- **验收与门禁防篡改锁定（Step 1a）**：任务契约与 `contract init --locked-path` 支持可选 `locked_paths`，在 `prepare` 时对先行提交的验收测试文件或目录（自动跳过 Git 忽略缓存）记录哈希快照并纳入 `contract_sha256`；后续编辑、删除、替换软链或在锁定目录内新增未忽略文件均在 `resume`、`handoff`、`task complete` 与 `check --gate` 触发 `locked_acceptance_modified`。`.workflow/config.toml` 的 `[integration]` 支持可选 `protected_paths`，拦截任务分支（含 `git mv` 重命名及未提交改动）擅改项目门禁文件。
- **PR/CI 交付硬门禁 `twc check --gate`（Step 1b）**：在保持原有 `twc check` 结构校验完全向后兼容的基础上，新增 `--gate`（及严格校验 `--require-task`、`--allow-protected`、`--disallow-scope-overlap`），确定性核验工作区干净、基线已合入、契约/锁定验收未漂移、全部配置检查对当前代码树新鲜通过、交接记录匹配当前代码且非 `not_ready`、分支提交改动未越出任务 `scope` 以及受保护门禁路径未被擅改；未加 `--gate` 误传专属参数时直接拒绝，防止 CI 静默漏检。
- **长周期会话与无状态云端协同（Step 2）**：`twc verify` 失败时在不向本地或已提交证据文件落盘任何日志字节（保持 `output_retention="digest_only"`）的前提下，于内存截取经环境变量与正则双重脱敏的尾部输出（`ephemeral_failure_tails`，上限 80 行 / 8 KiB，`persisted=false`），并在连续失败满 3 次时附加 `circuit_breaker` 熔断提示；`task list`、`task create`、`task start` 与 `resume` 新增非父子活跃生命周期任务的 `scope_overlaps` 静态碰撞检测；全新云端 Clone 等无本地会话绑定环境接手生命周期任务时，`resume.next_actions` 自动前置 `task start --session <id> --task <ref>`。协议保持 3，交换 Schema 保持 v2 向后兼容；定向安全变异检查扩充至 22/22 全击杀。

## 0.9.2 — 2026-12-08

- **Complexity debt reduction**: decompose `twc_lib/handoff.py:draft` (CC 63 → ≤ 20) into single-responsibility helpers (`_resolve_handoff_target`, `_collect_workspace_readiness`, `_collect_verification_readiness`, `_collect_platform_readiness`, `_format_evidence_line`, `_render_handoff_markdown`) and remove its `contracts/guardrails.json` debt exception while preserving `merge_authorized=False` and all 16/16 L3 mutation checks, 304 tests, L4 DST invariants, and Python 3.11 statusline compatibility.

## 0.9.1 — 2026-12-08

- 清理经根仓 L2 静态护栏检出的运行时、开发脚本与测试中的未使用导入，并将 `evidence.select_checks` 化简至复杂度上限内；保持协议 3、Schema v2 与公开 CLI 行为完全兼容。
- 开发验证门禁新增零依赖 **Seeded DST** 状态机模拟（`tests/test_dst_state_machine.py`：4,000 步因果证据 DAG/时钟回拨/独立差值预言机模拟 + 真实 Git 多会话父子生命周期交错模拟）与 **定向 Mutation Testing**（`scripts/mutation_check.py`：隔离临时副本并行执行 16 项安全与不变量变异并校验 `tests_run` 真实断言击杀，同期补齐变异测试暴露出的 4 项安全边界回归 `tests/test_security_invariants.py`）；仅增强开发门禁，不改变 Skill 运行时或本机固定安装副本。

## 0.9.0 — 2026-12-08 (included in 0.9.1 release)

- `.workflow/config.toml` 的 `[checks.<name>]` 新增完全向后兼容的可选字段：`layer`（`static/unit/integration/e2e/runtime/eval`）、`tier`（`fast/full`）、`hermetic`（布尔）与无凭据确定性 `env`（校验变量名并拒绝含 `TOKEN/SECRET/PASSWORD/API_KEY/PRIVATE_KEY/CREDENTIAL/AUTH` 的键）；任何变更继续受 `policy_sha256` 绑定。
- `verify` 新增 `--tier fast|full` 与可重复 `--layer <layer>` 筛选（与 `--check` 互斥），支持高频快循环验证并在检查结果及共享 `VerificationRecord` 中记录已声明的 `layer`/`tier`/`hermetic` 与耗时；`resume` 与 `handoff` 统一输出结构化 `proof_summary`（按层通过率、总耗时、非 hermetic 检查与仅静态/单测通过提示 `unit_only_warning`）。
- `handoff --draft` 升级为 Proof Packet 视图：开头输出 `Proof Summary`，并支持可选 `--guardrail`（记录缺陷沉淀的永久检查，拒绝占位文本）与 `--proof <repo-relative-file>`（哈希绑定仓库内可提交、非软链、非忽略的去敏证明文件）。交换 Schema 保持 v2 向后兼容，协议保持 3。

## 0.8.9 — Unreleased

- 新增 `contract init [--dry-run/--apply]` 契约脚手架命令：在单条 CLI 中校验目标、范围、自动检查映射（`--checked-acceptance "<checks>:<text>"`，核对已配置的检查名）与人工验收（`--acceptance "<text>"`），默认预览，`--apply` 以 UTF-8/LF 原子写入 `.workflow/tasks/` 与 `.workflow/local/` 之外的新 `.json` 文件，拒绝占位文本、软链接、Git 忽略路径和覆盖已有文件；减少 L1 任务登记的手工拼 JSON 与源码摸索成本。协议保持 3。

## 0.8.8 — Unreleased

- 新增只读 `workspace audit [--base-ref …]`：通过 `git worktree list --porcelain -z` 盘点所有工作树，按主工作树、活跃会话绑定（`in_use_session`）、未提交跟踪改动（`wip_uncommitted`）、仅未跟踪文件（`untracked_only`）、未合入基线（`unmerged`）、锁定、缺失与可清理候选（`safe_to_prune_candidate`）确定性分类；永不修改或删除文件。
- 新增 GitHub.com 只读 provider（`--provider github`、`TWC_GITHUB_TOKEN`，固定官方 `https://api.github.com`，支持身份、仓库、Issue/PR、PR 审查与 commit statuses 只读，并在验证子进程移除 `TWC_GITHUB_TOKEN`）；同步更新交换 Schema、`references/github.md` 与本地 HTTP 契约回归。
- 在 `references/handoff.md` 补充中途暂停与上下文收尾的“安全暂停”指引，并精简 `README.md` 开头冗长的历史验收段落（完整记录仍保留在 `docs/compatibility.md`）。协议保持 3。

## 0.8.7 — Unreleased

- 标准 `.workflow/` 项目的日常写入改用工作区内的 `.workflow/local/mutation.lock`，不再要求写入 `.git/` 元数据锁，解决 Codex `:workspace` 默认沙箱下任务创建、验证与交接被拒写阻塞的问题；旧目录 `.team-workflow/` 及 `migrate` 继续保留工作树 Git 互斥锁。
- 将未登记草稿目录报错（`check`）、只读待办说明（`resume.next_actions_note`）、契约模板指引（`validate_contract`）及互斥锁权限恢复提示直接编码进 CLI 输出，保持协议 3 兼容。
- 按 pstack `/no-prose` 方法论对 15 份 Skill 文档执行结构化瘦身：去除代码已强校验的内部算法复述与跨文件重复，保留全部操作、授权与安全护栏；全量体积由 77,325 字节降至 37,749 字节（-51.2%），热路径 6 份核心文档由 41,753 字节降至 19,883 字节（-52.4%）。来源见 [长期设计参考](docs/upstreams.md#长期设计参考)。

## 0.8.6 — Unreleased

- 准备工作流互斥锁遇到权限拒绝时，CLI 报告锁文件名和排查方向，保留原有 JSON 错误代码与退出码。回归验证覆盖写入被拒时无新增任务或会话绑定。
- 为 L1/L2 契约准备补充含混目标的判断示例，用当前任务状态和验收依据确认所需结果。

## 0.8.5 — Unreleased

- 补充 Git 工作树互斥锁写入受限时的接续说明。用只读命令定位锁和任务状态，将尚未登记的契约和接续草稿留在项目计划位置。
- 明确关键验证路径新增或实质变化后，按说明实跑并在清理后回读证据。采用 pstack 的取证和行为评估方法，来源见 [长期设计参考](docs/upstreams.md#长期设计参考)。

## 0.8.4 — Unreleased

- 增加显式手动 Codex 只读验收开发启动器：默认预览，执行时固定当前 Python/实际 Git、非登录 Shell 和进程级 PATH，沿用模型与认证；逐项禁用并复核有效 MCP 配置，保留失败记录和有界执行。仅修改开发验收，不进入 Skill 安装产物或改变运行时版本。
- Windows 原生 CI 作业时限由 20 分钟调整为 30 分钟，Linux/macOS 保持 20 分钟；Python 3.12+ 的包门禁输出最慢 10 项测试耗时，保留完整测试选择、退出码和 Python 3.11 兼容路径。本次仅调整开发门禁，不改变 Skill 运行时或固定安装产物。
- 未绑定任务的新会话可用 `task archive --task …` 直接归档完成依据仍有效的 completed 任务，修复旧会话结束或新 clone 后必须先重开的断点；归档保留原完成记录、历史证据及父任务引用，只追加归档事件并清除本会话指针。
- 保留显式任务选择、已有会话的任务/分支绑定、完成依据保鲜及验证结束前的漂移检查；不自动 start、reopen 或重验，协议保持 3。
- 增加真实 CLI 和 Git clone 回归，覆盖父子完成关系、历史不变、占用绑定、分支切换、过期依据及验证期间的绑定变化；Python 3.11/3.14 均通过，保留修复前失败证据。

## 0.8.3 — Unreleased

- 将 HTTP 分块响应截断等协议异常纳入既有的有限重试；短暂断流可恢复，耗尽重试后返回受控 unavailable，不向 CLI 抛出 IncompleteRead 或回显响应内容。
- Gitea/CNB 的 PR 读取边界校验可选 head/base 对象及可选非空字符串 SHA，异常字段返回 invalid_response；缺失/null 仍为未知，保留原始有效字段、平台专属哈希要求和协议 3。
- 增加真实本地 HTTP 与公开 CLI 回归，覆盖异常 head 的 prepare、异常 base 的 handoff、有限重试、恢复和未知字段；保留修复前失败证据。

## 0.8.2 — Unreleased

- 验证结果改用每个实际尝试检查的前驱证据哈希判断后继，不再以机器时间选择最新结果；时钟回拨后的新失败能阻止完成，后续成功重验仍可恢复。独立分支或旧记录的冲突结果若无法确定先后则为 incomplete，须在看到冲突后实际重验；部分检查和前序失败后的未尝试检查不覆盖其他观察。
- 每项共享检查增加可选 `supersedes` 哈希列表，仍读旧 v2 记录、不重写历史，协议保持 3；时间戳继续保留实际墙钟值，不把本地因果引用解释为可信执行证明。
- 平台 JSON 解码的 ValueError/RecursionError 转为受控 invalid_response，覆盖 Python 3.11 深层响应和超长整数；新增跨 clone 时钟回拨、独立分支/旧证据冲突、成功重验、部分检查及 Gitea/CNB 响应回归。
- 原生 Windows 首轮 CI 发现新增 clone 回归把 Git checkout 的 LF/CRLF 转换误判为历史改写；回归现显式开启转换，先核对 JSON 等价，再验证接手后字节不变，保留首轮失败。运行时与固定安装包内容未因此改变。

## 0.8.1 — Unreleased

- 通用 JSON 读取将解码深度异常转为受控错误，修复 Python 3.11 下异常嵌套的工具链锁导致本机预检失去 JSON 输出的问题；同一边界覆盖契约、任务、验证摘要、交接和本地绑定，不回显文件内容或修改损坏记录。
- 增加公开 CLI 回归，覆盖深层锁的只读诊断及五类 JSON 输入的拒绝；更新 0.8.0 六组平台 CI 记录，并明确旧目录项目先升级固定副本和当前目录内的锁，再选择是否迁移目录。

## 0.8.0 — Unreleased

- 新项目数据目录改为 `.workflow/`，现有 `.team-workflow/` 继续读写；两个目录并存时拒绝选择或覆盖。Skill 入口、用户规则、协议 3 和模式语义保持。
- 增加显式 `migrate` 预览和内容清单批准，原目录整体重命名，保留字节、权限、署名、任务历史和本地忽略状态；旧记录路径仍可解析，原有哈希和过期判断不弱化。外部脚本中的旧路径需按预览提醒更新。
- 工作树写入增加不随数据目录移动的 Git 互斥锁，仍尊重旧版本地锁；迁移拒绝在途写入、漂移清单、链接、未知配置及不可提交的目标，不移动业务目录或改写 Git 历史。

## 0.7.3 — Unreleased

- macOS/Linux 检查超时、取消或发现残留进程时，先向本次进程组发送 SIGTERM，等待最多 20 秒供项目清理资源，再强制结束不合作的进程；等待覆盖整个进程组，主进程先退出不代表清理完成。清理期间的重复 Ctrl-C 不打断这段有界等待。
- 增加真实 POSIX 信号和锁回归，覆盖后代清理临时资源、回收另会话的持锁进程，以及不合作进程的强制结束。取消、超时和残留仍为 incomplete，不因清理成功改为通过；外部服务、主动脱离进程组及不可处理的终止仍需项目另验。
- Windows Job Object 路径、协议 3、授权和证据保鲜要求保持；本版不将 POSIX 回归解释为原生 Windows 或新宿主加载验收。

## 0.7.2 — Unreleased

- 将全局 Skill 收为发现、版本选择和正文定位入口；完整规则从选定项目副本读取一次，避免先读全局完整正文再重复读取项目说明。原正文完整移至 `references/workflow.md`，只调整相对链接，不删除或弱化行为规则。
- 保留旧固定版本兼容：旧项目没有新正文文件时读取它自己的 `SKILL.md`，不套用全局新版流程，不自动升级项目；现有 CLI、协议、模式、身份、授权和证据合同保持。

## 0.7.1 — Unreleased

- 任务记录、验证证据摘要和交接统一以 UTF-8/LF 写入，避免原生 Windows 生成 CRLF 后产生无意义的 Git 空白告警；不重写历史证据，不改变协议、策略哈希或验证完成条件。
- 增加实际文本流换行转换回归，以及读取旧 CRLF 记录、追加新验证时保留历史字节的回归。
- 修正旧格式命令回归对 `python3` 别名的依赖：使用当前解释器的相对命令名与仅测试进程内的 PATH，保留绝对路径拒绝断言，兼容只安装 `python.exe` 的原生 Windows。

## 0.7.0 — Unreleased

- 增加显式 `--global --host` 固定产物安装及只读 `entry` 选择：已有项目优先使用匹配锁的项目副本，不导入或执行该副本，不自动升级或覆盖；漂移、冲突与缺失固定版本时拒绝全局回退。
- 新项目在用户选择模式后，以 `entry --host ... --apply` 固定已核验的运行时，再从项目副本显式初始化。全局升级不改变项目锁、模式、规则与历史；不开启 Hook、不改宿主配置。
- 更新当前验收索引：真实 Windows→Mac 接续与配置字节修复已通过；完整真人 PR 集成、全项目 Trellis 迁移和正式发布仍未完成。
- 补充 Claude/Pi 原生全局入口发现记录与模型执行的证据边界；团队首轮按两位真实成员验收，三宿主兼容另行记录。测试夹具关闭临时仓库自动维护，保留包含 `.git` 的完整只读快照断言，避免 Git 后台维护与快照竞态；安装运行时未变。

## 0.6.3 — Unreleased

- 修复真实 Windows→Mac 接续中 Git 自动换行使策略证据过期的问题：新项目在 `.team-workflow/.gitattributes` 内保护配置原始字节，初始化统一写 UTF-8/LF；不改根属性、用户规则或已有项目。
- 增加 LF/CRLF 配置经两种 Git checkout 设置接续已完成任务的回归，并验证实际策略修改仍令旧证据和批准失效；保留原始字节哈希与协议 3。已有项目按文档显式迁移，保留旧证据。

## 0.6.2 — Unreleased

- 同类排查实际复现纯文本状态栏在 ASCII 管道下的中文输出失败；状态栏明确输出 UTF-8，宿主测试按 UTF-8 解码，并覆盖项目路径及 Claude stdin 两种入口。
- 不变模式预览显式按 UTF-8 读取项目 TOML，与已有配置解析和写入格式保持一致；安装验收按 UTF-8 读取中文交接正文。
- 0.6.1 原生矩阵因上述新增复现主动停止，不记为通过；最终候选重新执行原生矩阵，保留 0.6.0 首次失败。

## 0.6.1 — Unreleased

- 首轮 Windows 原生 CI 揭示中文 JSON 在非 Unicode 输出编码下失败；改用标准 JSON Unicode 转义，解码后的称呼与提示保持原文，加入 ASCII stdout 回归。
- 安装器在逐层拒绝不允许的 symlink 后展开 Windows 8.3 短路径，使目标校验与禁止全局安装使用相同路径身份。
- 修正测试的 Windows 环境保留、原生相对 symlink 和相对路径断言。首轮 Windows 3.12 的 201 项检查出现 19 个失败断言；锁、进程树、超时、取消与 Job 分配失败用例均未失败。保留失败 CI，修正后重新进行原生验收，不以 macOS 或模拟结果代替。

## 0.6.0 — Unreleased

- 增加 Windows 原生工作区字节锁，与 POSIX flock 保持同一串行写入合同；进程退出后由系统释放锁，嵌套命令继续复用本线程锁。
- Windows 验证通过 Job Object 管理测试及普通子进程，启动器在成功分配作业后才执行批准命令。超时、取消、残留子进程、启动失败和作业设置失败均不能通过；不宣称沙箱或服务进程隔离。
- 保留原 argv、工作目录、退出码和纯测试输出摘要；本地记录统一相对路径分隔符。增加原生进程/锁回归及 Windows、Linux、macOS 的 Python 3.11/3.12 CI，跨 clone 验收不再跳过 Windows。
- 协议仍为 3，任务/证据格式不变。固定安装升级和工具链锁需一并更新，旧证据保留并按实际状态过期；CI、Claude 原生加载和真人接手分别验收。

## 0.5.2 — Unreleased

- 修复 Python 3.11 下 Claude 状态栏读取深层 JSON 时异常退出的问题：解码深度异常沿用现有“不可用”分支，不回退到启动目录。新增真实 CLI stdin 回归；配置、任务与宿主设置的读写边界不变。

## 0.5.1 — Unreleased

- 补充 [Codex 正常入口与回退验收](docs/aios-codex-entry.md)：隔离副本归档旧入口并保留历史约束，原生任务完成和子目录新会话只读接手通过，回退保留新增记录；如实记录原生 CLI 的信任副作用与配置恢复。仅更新验收文档，固定安装候选不变，原 AIOS 未迁移。

- 修复 AIOS 隔离试点暴露的跨 clone 接续缺陷：本地没有 `release/current` 这类带斜杠的基线分支时，可解析唯一匹配的远端跟踪分支。多个远端匹配仍拒绝猜测，显式远端引用和 revision 表达式不做分支名回退；已有本地引用继续优先。
- 保留 0.5.0 固定候选及首次失败证据；新候选需要显式升级和更新工具链锁，旧验证不能直接沿用。运行协议仍为 3，记录格式不变。
- 补充 AIOS 隔离回放与 Codex 项目入口验收：项目原规则和跨宿主门禁保留，专用试点门禁核对固定基线/配置、历史文件不变及失败行为；原生配置加载、受控 Skill 禁用、解释器环境和业务验收分别记录。未将这些结果写成 Trellis 已退役，详见 [试点记录](docs/aios-pilot.md)。

## 0.5.0 — Unreleased

- 新增最小本地任务树与 planning/in_progress/paused/completed/archived 生命周期，执行进度保存在已有 task.json，父子关系只保存一份 parent。完成核对契约、必要检查、验收与所有子任务；历史完成与当前依据有效性分开报告。归档保留目录，重开保留历史，finish 只解除当前会话绑定。
- 显式 --session/TWC_SESSION_ID 隔离工作区内不同会话；新会话不继承旧绑定或猜测当前任务。旧 prepare 契约仍可读，显式 start 后加入生命周期；契约变更保留执行历史。按 POSIX 工作区锁串行保护 prepare、任务写入、verify 执行与 handoff，Windows 原生写入明确拒绝。
- 文字验收支持引用真实评审文件显式记录本地声明，绑定当前代码、契约、策略、工具链与材料哈希；不覆盖失败检查，不认证人类或平台审批。Trellis 所有者拒绝新生命周期写入，项目规则、平台负责人/审批和集成门禁继续由原权威维护。
- 运行协议升至 3；TaskRecord 仍为 v2，增加可选 execution v1 字段，旧 v2 契约/证据保持可读。prepare 写入也要求工具链锁匹配；成员升级需同步所有入口及锁，不自动覆盖安装或改宿主配置。未实现 Trellis 导入、全局安装、自动宿主接管或平台写入。

## 0.4.1 — Unreleased

- 增加 Trellis 替代与团队退役验收方案、开发侧只读盘点工具及回归；核对真实 AIOS 任务关系和来源，不写项目、不导入任务、不改变当前运行时或安装产物。完整任务生命周期、全局启用与正式接管仍待实现和验收。
- 持久任务循环按实际接续/交接需求启用，文件数量和风险等级不单独触发建任务；已有项目流程与记录优先复用，新会话不自动重做 prepare。
- next_actions 保持待办语义，证据过期不再要求开工前机械重跑。文档和 CLI 帮助明确按需选择 --check；旧证据仍过期、部分验证不代替全部必要门禁，检查/契约/权限限制不放宽。
- 将人工串行集成说明限定为工具支持的本地检查配置；项目继续使用原有合并队列/CI。初始化注释及不支持配置的错误明确工具边界，不新增模式枚举或自动合并能力。

## 0.4.0 — Unreleased

- 明确复用项目 AGENTS.md、CLAUDE.md、测试与审批约定；将详细命令流程移到按需参考，保留只读/执行、权限、证据与交接合同，不自动写入项目指令文件。
- 增加关键功能验证路径：开工前明确证据、复用既有工具与说明、随入口或行为变化维护受影响的检查；为本包补充可执行验证索引，不新增任务数据库或强制模板。
- 增加只读模式显示脚本，以及 Claude Code stdin 和 Pi 独立状态项适配。显示 solo/team/未配置/配置错误/不可用；Pi 保留原 footer，使用会话事件刷新。适配器可选，不修改宿主设置、不注入模型上下文、不运行项目检查。
- 沿用配置与记录格式、工具链协议 2；安装升级后仍需核对固定产物及工具链锁，旧验证需重验。本版不包含正式 Release、全局安装或自定义 Codex 状态栏。

## 0.3.1 — Unreleased

- 正式包名、Skill 名称、目录、安装产物及根 catalog 改为 workflow-craft。历史版本和宿主验收记录保留原名，不把旧加载结果算作新名称验收。
- 新配置使用 workflow_owner=workflow-craft；继续读取旧 team-workflow-craft 配置，保留 `.team-workflow/` 数据、`TWC_*` 环境变量及 `twc.py` 命令。
- 显式安装升级可把经清单核验、未漂移的旧名 Skill 迁移到新名。默认预览，拒绝未知/漂移/符号链接副本及新旧名称并存，写入失败恢复旧安装；不改项目任务、规则、其他 Skill 或宿主设置。

## 0.3.0 — Unreleased

- 显示名称扩展为 Workflow Craft；保留原包名、Skill 入口和历史目录。首次启用按项目确认个人/团队，已有配置与子目录不重复询问，缺名字时仍只需称呼。
- 新 config schema v2 保存显式开发模式和稳定项目标识；旧 v1 团队配置继续可读。新增 local:<slug> 契约、验证、交接和无本地绑定的 clone 接续，个人无需配置平台或集成人。
- mode 命令只读查看或预览切换，应用须匹配当前策略哈希；保留检查、绑定、历史署名、任务与平台连接。已有任务的集成人/平台要求不因切换消失，旧验证随策略变化失效。
- 工具链协议升至 2，历史 schema v2 平台任务保持兼容；升级需核对固定产物和工具链锁。本版本不包含正式发布、全局安装器或自动宿主注入。

## 0.2.5 — Unreleased

- 首次本机预检读取已有 Git 名字，缺失时明确提示提供名字或团队称呼；无需邮箱，不写 Git 配置。同步接入指引，将完整提交身份和平台账号核对保留在提交、正式交接环节。
- `resume` 各任务状态均提示缺失称呼，保留只读查看能力；任务、验证与交接各自记录当时的自报称呼，离线显示名字及平台未核验标记，旧记录不补写。验证期间改名会使证据不完整；通过安装副本回归覆盖缺名字、填写、换人验证、交接与接续。
- 固定 0.2.5 本地候选通过三种宿主目标参数的全新安装和 0.2.4 升级，验证旧署名/证据保留、新称呼记录、锁失配、重验、幂等和漂移拒绝。升版前一场真实 Codex 会话只询问名字并继续只读接手；候选与该测试包仅 VERSION 不同，不将旧会话改记为 0.2.5 新宿主验收，见 [运维记录](docs/operations.md#本地-025-候选验收2026-10-29)。

## 0.2.4 — Unreleased

- 补充从目标用户、背景和首版结果编写契约的示例，说明范围确认、可观察验收、检查覆盖和缺陷回归；沿用现有字段与 L0 轻流程。
- 排障交接沿用 done/remaining/next_steps，保留复现、尝试结果、证据和下一项取证目标；审查达到约定轮次仍未收敛时交负责人裁决，不自动放行。
- 相比 0.2.3 固定候选，本版更新 Skill 指引与模板，沿用 CLI 和协议；采用独立版本 0.2.4，保留旧候选、安装副本与历史证据。
- 新增 Codex 0.165.0 / `gpt-6-astra` / `xhigh` 的四场景受控验收：首版拆分、排障接续、三轮审查收敛、L0 文案修改均通过。保留两份启动/夹具无效记录；结果限于显式调用、同机合成项目和含全局 AGENTS 的宿主配置，不证明独立成员协作或质量提升，见 [宿主兼容性](docs/compatibility.md#source-guidance-controlled-codex-behavior-acceptance-2026-10-29)。
- 0.2.4 固定本地候选通过六个临时项目的全新安装与 0.2.3 升级验证，覆盖锁失配、旧证据失效、重验、幂等和漂移拒绝；与上述行为测试包相比仅 VERSION 不同。未将旧会话记为 0.2.4 新宿主验收，产物与回退边界见 [运维记录](docs/operations.md#本地-024-候选验收2026-10-29)。

## 0.2.3 — Unreleased

- 明确 `prepare` 默认联网且始终写本地任务记录与绑定；`--offline` 仅关闭平台读取，`--rebind` 不改变该默认值，`prepare` 不接受 `--online`。Skill、身份参考与 CLI 帮助给出一致说明和离线重绑示例。
- 补充各命令的本地写入与平台请求对照；`doctor --online` 不写 packet，验证子进程的网络副作用独立于 TWC 的 `--online`。
- 为修订产物采用独立的 0.2.3 版本；保留 0.2.2 固定包与历史证据，沿用显式升级、同版本异内容拒绝覆盖及漂移保护。
- 补充升级后的工具链锁核对步骤；本地验证 Codex/Claude/Pi 安装路径的 0.2.2 → 0.2.3 升级、幂等重装与漂移拒绝。两份 Pi 会话针对性复验通过，包级 127 项测试通过；模型建议与宿主覆盖限制见 [宿主兼容性](docs/compatibility.md)。

## 0.2.2 — Unreleased

- 补清只读接手中建议命令的副作用：Git 身份查询与本地身份设置分别处理，`prepare` 和 `prepare --rebind` 明确属于任务记录与绑定写入；沿用已有授权判断，不增加重复确认。2026-10-29 的新本地候选在两个 Pi 合成场景中完成针对性复验；建议中仍有联网默认值与参数错误，未计为完整工作流通过，见 [宿主兼容性](docs/compatibility.md)。
- 明确只读接手仅查询已有任务和证据，将重验、准备或重绑列为待办，不因 `next_actions` 自动执行项目检查或在线诊断；已授权接续实现或重验时，仍按顺序先执行已批准检查。
- CLI 在导入运行库前检查 Python 3.11+，低版本返回含当前版本与最低要求的 JSON 错误及退出码 2，避免先暴露 `tomllib` 导入堆栈；不增加低版本兼容依赖。
- 新版本仍为未发布候选。2026-10-26 的 CNB 合成试点已固定 0.2.2，完成显式升级、全新安装、一次 Codex 受控只读接手、负责人评审普通合并和 main 全新 clone 本地复验；源码包级 127 项测试与试点 9 项测试分别记录。旧固定 0.2.1 产物、历史契约和执行证据保留原样，独立真人与跨机器仍待验收，见 [试点记录](docs/operations.md) 与 [宿主兼容性](docs/compatibility.md)。
- 补充 2026-10-28 的 0.2.2 首轮宿主验收：Claude Code 2.1.308 受控只读接手通过，Pi 1.4.0 在模型通道阶段阻塞。保留首个 Claude 无效样本及 Pi 失败回执；未改变运行时、版本或固定产物，具体范围与限制见宿主兼容性记录。
- 同日完成 Pi 排障与复验：本机 Sonnet 5 配置补回 `forceAdaptiveThinking`，真实全局配置下的 `high` 响应流通过；DeepSeek 接手验收沿用已有原生重试，在明确限制当前仓库资料的新样本中完成 Skill 加载和只读 `resume`。保留恢复中的连接错误、首个读取邻居 clone 的样本及建议措辞限制；TWC 运行时和固定产物不变。

## 0.2.1 — Unreleased

- 同一代码上下文的新尝试发生身份漂移等不完整结果、或因程序缺失而未能启动时，`resume`/`handoff` 不再沿用旧通过；因前序失败而未尝试的检查保留历史观察，整次交接仍受失败阻止。
- 本地绑定记录准备时分支；旧绑定从本地 packet 恢复分支信息。分支冲突或任务记录缺失时在验证前拒绝，并提示审阅后 `prepare --rebind`。
- 任务、证据和交接在持久化读取边界统一校验必要结构及状态；损坏输入由 `check` 报错，`resume`/`handoff` 返回受控错误。
- 可提交检查摘要使用 `command_sha256` 绑定规范化 `{argv,cwd}`，完整 argv 只留 ignored local 记录。schema v2 扩展 `CheckSummary`，旧 argv 记录仍可读，`check` 报告旧记录中的绝对命令路径；不自动改写历史证据。
- 通用成员指南不再维护 AIOS 的当前账号、仓库和部署状态；版本能力说明与历史验收日期分开。
- 本轮是源码修复；版本锁与成员安装需另行核对并升级，未宣称新宿主/live/正式 Release 已验收。

## 0.2.0 — Unreleased

交接随分支走：接手者 clone 并切到任务分支后直接 `resume`，不再需要对方的本地文件或手动拷贝证据。设计参考了 Trellis 的任务文件、Anthropic 长时 Agent harness 的开场读状态，以及 BMAD/OpenSpec 的"任务文件即交接载体"；不采用 Hook 注入、子代理编排和个人 journal。

- 新增任务目录 `.team-workflow/tasks/<type>-<N>/`，随任务分支提交：`task.json`（契约、编号的验收条件、来源哈希、修订历史）、`evidence/*.json`（证据摘要，不含本地路径/remote/输出）、`handoff.json/md`（最新交接）。
- 新增 `resume`：只读开场视图，报告每条验收条件和每项检查的状态、证据新鲜度、上次交接、之后的提交和按顺序的 `next_actions`。当前任务由显式 `--task`、本地绑定或"本分支改动过的唯一任务目录"推导。
- 新增 `check`：确定性 lint 已提交的任务目录（绕过 prepare 的契约修改、本地字段混入、占位文本），适合 CI。
- 验收条件可写成 `{"text", "checks"}` 并与检查绑定；同一检查以最新新鲜结果为准。纯文字验收条件为 `needs_review`，永远不会被自动判为通过，交接因此保持 `unknown`。
- 契约或引用文件变化后 `prepare` 拒绝执行，需审阅后 `--update-contract`；旧证据随契约哈希失效。
- **Breaking**：证据的代码身份从"HEAD + dirty 指纹"改为排除任务目录的内容哈希 `tree_sha256`，同一内容无论是否提交都相同；所有产物 `schema_version=2`，不读取 v1 产物。`handoff` 去掉 `--packet/--evidence`，改为读取任务目录；`workspace inspect` 去掉 `fingerprint`，新增 `tree_sha256`、`staged`、`staged_outside_scope` 和 `task_metadata_changes`。迁移：升级后对进行中的任务重新 `prepare` 和 `verify`。
- 交接拒绝 TODO、TBD、待补充等占位文本；未验证的验收条件自动列入 remaining。
- 提交卫生：`resume` 报告暂存区中超出任务范围的文件，文档要求提交一律带 pathspec。
- AIOS 专属的 `aios-adoption.md`、已停用的 `gitea-vps.md` 及其 compose 示例和测试迁到 AIOS 仓库；通用包不再携带平台部署材料。
- 三宿主真实会话验收：Claude Code、Codex、Pi 在只含已提交状态的分支 clone 上新开会话，均先运行 `resume` 并给出正确的下一步，见 [兼容性](docs/compatibility.md)。首轮暴露的缺陷已修复：分支 clone 没有本地 `main` 时 `base_ref` 回退到唯一的远端跟踪分支，`doctor --local` 也检查它；检查状态区分 `stale`（有记录但过期）与 `missing`（从未记录）。
- 成员零安装：推荐负责人安装 Codex/Claude 两个项目入口并提交进仓库，成员 clone 即可用，只需 Python 3.11+ 和 Git；跨 clone 验收改为这种方式。明确 TWC 不依赖 Trellis。

## 0.1.4 — Unreleased

- 收敛定位：TWC 只负责任务契约、验证证据与交接。未发布的 LayerFS-first 试验（Sandbox、文件桥、MCP/Pi 工具适配、WSL/SSH 连接、源码补丁 profile）属于 Agent 基础设施，评估后放弃且未并入；并行尝试继续使用分支、clone 和显式 worktree。
- 新增 `doctor --local`：init 前也可运行的只读本机预检，报告项目配置、版本锁、安装一致性、项目入口和验证平台支持，并给出 `next_steps`；不联网、不执行项目检查、不写文件，与 `--online` 互斥。
- 项目入口检查同时拒绝父目录符号链接，避免把项目内检查变成对外部 profile 的扫描；`doctor` 与 `doctor --local` 共用该逻辑。
- 安装产物测试改用最小化环境并隔离全局/系统 Git 配置；README 开头改为说明解决的问题，验收记录只保留链接。

## 0.1.3 — Unreleased

- 根据 CNB 真实最小权限验收，拆分仓库 Token 与仅账户信息 Token；指定仓库 Token 保存后不含 account-profile 权限，不能靠放开全部私有仓库绕过。
- CNB 配置支持 identity_token_env，分别调用账户与仓库端点；检查子进程移除两套凭据，缺账户 Token 不回退或猜测身份。
- 记录独立账户 Token 无法证明仓库/推送使用同一身份的边界；保持本地身份观察而非认证声明。
- 补充固定 v0.1.3 产物在 macOS 上的 Codex 0.162.1、Claude Code 2.1.296、Pi 1.1.0 原生发现证据；未调用模型，正文调用与完整协作仍待验收。运行时产物未变化。
- 新增安装产物跨三份 clone 的 CLI 验收，覆盖身份交接、主分支/接口漂移、各自通过但组合失败、修复重验及保留原工作区 WIP。仅使用合成代码和本地 Git，包级门禁共 89 项。

## 0.1.2 — Unreleased

- 增加 CNB SaaS 只读适配、显式 `init --provider cnb`、真实端点/分页/字符串身份合同；保留 Gitea 兼容性。
- 共用有界 GET 传输，拒绝重定向和令牌泄漏；CNB API origin 固定，服务器版本未知保持 unsupported。
- PR 快照直接读取 PR，跨 provider 的任务和 actor 不混用；commit statuses 不冒充合并预览或完整服务器门禁。
- 成员和 AIOS 接入说明改为 CNB 主平台，保留 Gitea 方案作为可选历史实现。源码、构建、安装、API live 与多人验收仍分别报告。

## 0.1.1 — Unreleased

- 为 doctor、任务快照、验证和交接增加当前操作者的 Gitea 账号与有效 Git author/committer 观察；保留准备者、各证据执行者和当前交接者，不从任务负责人或分支名冒充身份。
- verify 增加显式 `--online`，离线/缺身份的证据保持未知归属；检查期间 Git 身份变化记 incomplete。缺 actor 的旧 v1 数据仍可读，不自动补名。
- 成员指南明确个人账号与一次性 Git 身份配置；AIOS 使用成员任务分支、sixseven 集成合并。服务端权限、生产来源及个人 Git 配置未因此自动修改。
- 单独构建新的固定候选版本，避免覆盖先前的 0.1.0 产物；未正式发布或安装到真实成员宿主。

## 0.1.0 — Unreleased

- 新增按协作复杂度/风险分别处理的轻量 Skill，支持独立或 Trellis 托管流程。
- 新增 Gitea 只读任务/PR/reviews/commit statuses、权限与失败分类。
- 新增整个 Git 根检查、显式 worktree 创建、任务快照和工作区绑定。
- 新增命令预览/策略绑定执行、内容与基线漂移检测、JSON/Markdown 交接草稿。
- 新增固定 ZIP/清单、项目级三宿主安装入口与离线合同门禁。
- 新增独立 Gitea/ PostgreSQL 的 VPS 伴随配置、固定镜像 digest、资源上限及备份/回滚方案；不进入 Skill 运行时，也不自动部署。
- 伴随配置已通过本机真实 Gitea API 实测及授权的 VPS 空实例 HTTPS 部署验收，证据边界见部署文档。
- 完成 VPS 一致性快照、Mac 加密异机保存和隔离恢复，回读账号、组织、空仓库及分支保护；正式 HTTPS 的 TWC 身份/仓库读取通过，临时 Token 撤销后拒绝访问。
- 增加显式选择的隔离 Gitea 行为探针及环境拒绝测试；17 项合成 Git/REST 场景通过，覆盖 main 拦截、审批、串行集成与只读适配器。补充成员指南及基线同步可保留内容审批的真实语义；测试工具不进入 Skill 运行时。
- 未发布；评论发布、真实宿主/Windows/多人集成和有项目内容的恢复仍未验收；Skill 不提供服务器部署命令。
