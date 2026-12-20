# 验证与证据

下文命令使用已选定的 `wc` 入口。若项目要求逐项独立验收，执行 `wc check --gate --require-independent`。用已核验的 `<skill>/wc` 或 `python3 <skill>/scripts/wc.py`，不调用系统字数统计工具。

## 验证时机与范围

- 执行检查前先确认它覆盖哪些验收行为；行为或入口变化时同步维护脚本与 [功能验证路径](feature-verification.md)。证据工具只校验执行结果与新鲜度，不证明测试覆盖充分。
- 开工前仅在诊断或建基线确有需要时运行相关检查，否则完成改动后再验；避免先裸跑同一命令又立刻通过 `wc verify` 重复跑一遍。
- 用 `verify --check <name>` 按需选择检查（可重复），或按层级/快慢环选 `verify --tier fast|full`、`verify --layer static|unit|integration|e2e|runtime|eval`（与 `--check` 互斥）；省略选择会运行全部登记检查。部分检查通过不掩盖其余 `stale`/`missing` 检查；验收前须满足全部必要门禁，不得通过删契约或删检查规避失败。

## 按变更选择首轮检查

想尽快看到局部反馈时可用 `wc verify --affected`。如果需要立即拿到完整验收结论，尤其是检查本身很短时，优先用 `wc verify`。分轮会增加预览、工作区复核和进程开销。漏报依赖还可能让真正的失败推迟到补验才出现。

已经明确各检查读取哪些文件时，可在项目配置的检查表中登记输入。路径按 Git 根目录填写，使用区分大小写的规范文件或目录名，禁止通配符、路径穿越和任务元数据路径。以下是三个登记示例。

```toml
[checks.core]
argv = ["python3", "-m", "unittest", "tests.test_core"]
hermetic = true
input_paths = ["src/core", "tests/test_core.py"]

[checks.api]
argv = ["python3", "-m", "unittest", "tests.test_api"]
hermetic = true
input_paths = ["src/api", "tests/test_api.py"]
affected_by = ["core"]

[checks.export]
argv = ["python3", "-m", "unittest", "tests.test_export"]
hermetic = true
input_paths = ["src/export", "tests/test_export.py"]
```

修改 `src/core` 后先跑 `core` 和 `api`，暂缓 `export`。`affected_by` 只传递变更影响，支持多级关系，引用须存在且无环。检查仍按登记顺序运行。没有声明输入或没有明确标成自包含的检查总会入选。项目维护者须覆盖真实依赖，尤其是共享配置、测试辅助代码和依赖锁。外部输入不可控时不要声明自包含。

```sh
wc verify --affected
wc verify --affected --execute --approved-policy <policy_sha256> --approved-plan <plan_sha256> --next-pending
```

预览包含分支相对基线的已提交变更、暂存和工作区变更以及未忽略的新文件。重命名核对两端。无代码变化、任何路径无法匹配、声明路径经过链接或其祖先被替换、受保护路径或工作流配置变化、基线未集成、任务依赖或契约输入漂移时，回退到全部登记检查。指纹不完整时禁止执行该计划。冲突、未结束的 Git 操作和无效配置会直接阻止验证。

先核对命令、副作用及 `impact` 中的变更、原因、回退与暂缓项，再按已有授权执行。`--affected` 不与其他筛选项叠加。`deferred` 只表示首轮暂缓，不会给这些检查生成通过记录。即使首轮显示 `passed`，仍须核对剩余检查。加 `--next-pending` 可同时预览后续补验，未建立任务时不能复用可提交证据。任何补验都需另行批准。

## 快速检查后只补验待办

准备先跑快速检查，再决定是否补验时，可以在快速检查的执行命令上加 `--next-pending`，省去一次单独预览。先核对快速检查本身的命令、授权和副作用。

```sh
wc verify --tier fast
wc verify --tier fast --execute --approved-policy <policy_sha256> --next-pending
```

快速检查通过后，`next_pending` 列出**全部登记检查**中仍需执行的命令，包含完整参数和副作用。先审核这个预览，再单独批准补验。仍用同一任务、会话和联网选项，补验时不带快速环或层级筛选。`--next-pending` 不能与 `--summary` 或 `--pending` 同用。快速检查失败或不完整时先处理原因。遇到 `next_pending_error` 时保留已完成检查的结论，重新预览。

快速检查已跑过且输入没有变化时，用 `wc verify --pending` 预览。可以追加原有的检查、层或快慢环选择。核对 `checks` 内的命令和副作用、`pending_reasons` 内的重跑原因，以及 `retained` 内保留的证据摘要。仅在已有授权覆盖时使用本次预览的两个摘要，并保持选项、会话和任务相同。

```sh
wc verify --pending
wc verify --pending --execute --approved-policy <policy_sha256> --approved-plan <plan_sha256> --summary
```

- 只有明确标记 `hermetic = true` 且有唯一当前通过记录的检查才可省略。代码内容、基线、任务修订、策略、工具链、命令和工作目录均须匹配。并发结果、缺少任务证据、跨任务依赖、契约源或锁定文件变化均会要求补验。范围按整棵代码树判断，不能根据文件名推断独立性。
- `hermetic` 由项目声明。运行环境、外部服务和被忽略的文件可能变化。依赖这些输入的检查、会生成后续必需产物的步骤或要求本轮完整重跑的门禁，应使用普通 `wc verify`。两个摘要只用于绑定已核对的计划，不授予执行权限。
- 空计划保持 `not_run`，不执行、不写新证据。工作区指纹不完整时无法批准增量计划。执行前重新核对计划，变动时先重新预览。工作区锁不阻止外部进程写入。执行期间检测到代码漂移或保留证据变化时停止后续检查，结果为 `incomplete`。
- `retained` 只描述选择时的证据。新记录只包含本次安排的检查。交付时仍用 `wc check --gate` 重新核对当前状态，项目要求独立验收时加 `--require-independent`。

## 逐项检查独立验收

先写能抓住不完整修复的边界样例。把主回归和边界检查作为两个脚本分别登记，评测脚本指定 `layer = "eval"`。例如：

```toml
[checks.public]
argv = ["python3", "-I", "-B", "tests/public.py"]
layer = "unit"
tier = "fast"

[checks.boundary]
argv = ["python3", "-I", "-B", "tests/boundary.py"]
layer = "eval"
tier = "full"
```

在契约的同一验收项中写入 `"checks": ["public", "boundary"]`，将两个文件或其目录列入 `locked_paths`。准备任务时固定脚本，快检后按授权运行完整验证。不要用改名或复制脚本凑数。审核评测本身是否真的区分正确和错误实现。

- `resume --brief` 的 `proof_warnings.independent_gaps` 按原因列出验收项 ID。完整 `resume` 和门禁任务行给出 `acceptance_coverage`，交接时写入 `proof_summary`。门禁重算覆盖，不采信历史摘要。普通门禁兼容单检查项目。
- 需要强制时，可信 CI 可选择 `check --gate --require-independent`。分支须改动至少一个任务，不能通过 `--task` 省略其他改动的任务。每个任务至少有一项自动验收，每项同时映射非 eval 主检查和 eval 检查，当前证据均通过。
- 严格门禁只识别从 `cwd` 直接执行的仓库相对脚本，支持 Python 的 `.py`（可带单独的 `-I -B -s -E -S`）及 Node 的 `.js .mjs .cjs`。包装命令、内联代码、模块启动、空文件、未锁定或漂移的输入、主检查与评测脚本摘要相同均不满足。评测依赖也应纳入锁定和独立审阅。不同文件摘要不能证明行为覆盖或审阅人独立。
- 人工验收项需要在 `task complete` 时逐项 `--reviewed <ID>`，并用 `--review-evidence <path>` 绑定材料。仅准备过的任务可显式 `task start` 后完成。普通门禁也会核验完成记录是否仍有效，接续时以 `locally_reviewed` 表示当前本地声明，不代表平台审批。Trellis 托管项目普通门禁保留外部流程，严格门禁不以外部状态替代本地证明。不要为通过门禁擅自切换项目归属。

## 配置与批准执行

在 `.workflow/config.toml` 登记项目已批准的命令（`argv` 数组不经 shell 展开，禁止写入凭据）；可选声明 `layer`（验证层）、`tier`（`fast`/`full` 快慢反馈环）、`hermetic`（是否自包含可复现）及无凭据确定性 `env`（如 `TZ`/`LC_ALL`，拒绝含 `TOKEN/SECRET/PASSWORD/API_KEY/AUTH` 等变量名）：

```toml
[checks.unit]
argv = ["python3", "-m", "unittest", "discover", "-s", "tests"]
cwd = "."
timeout_seconds = 300
layer = "unit"
tier = "fast"
hermetic = true
env = { TZ = "UTC", PYTHONDONTWRITEBYTECODE = "1" }
```

```sh
python3 <skill>/scripts/wc.py --project <repo> verify --tier fast
python3 <skill>/scripts/wc.py --project <repo> verify --check unit --execute --approved-policy <preview-policy_sha256> --online
```

先预览核对命令、目录与副作用，在已有授权覆盖时带预览的 `policy_sha256` 执行（策略实质变化需重新核对授权；哈希参数本身不是人的批准证明）。平台任务需要记录执行者身份时加 `--online`。

已核对预览且无需当场查看失败日志时，可用 `wc verify --check unit --execute --approved-policy <sha> --summary`。仅执行模式支持此选项。单行 JSON 保留状态、检查结果、漂移、证据位置和排查提示，省略命令、快照和日志尾部。执行次数、证据写入及退出码保持不变。出现 `failure_tails_omitted=true` 时，省略的日志不可从证据恢复。需要查看当次输出时提前选用完整模式，避免为了找日志重复执行有副作用的检查。

`failure_guidance` 按检查名给出排查方向。缺少模块时先查依赖与导入路径，语法错误先定位源码，断言失败对比期望和实际值，评测失败核对验收标准。缺少程序或工作目录、超时、中断和输入漂移另行提示。程序可以打印任意内容，提示不能证明根因，不能据此自动安装依赖、重试或修改验收条件。

## 用历史实现复验缺陷

适用于能独立运行的小型回归检查。先确认一个包含缺陷、可从本地 HEAD 回溯的提交，核对要执行的历史代码。把验收脚本加入任务 `locked_paths`，给验收条件同时关联常规检查和此 `eval`。下例中，旧版 `total([])` 返回 1，修复后应为整数 0。

```toml
[checks.boundary]
layer = "eval"
hermetic = true
argv = ["python3", "-I", "-B", "boundary.py"]
input_paths = ["boundary.py", "candidate.py"]
regression = { commit = "<替换为完整的小写提交号>", paths = ["candidate.py"] }
```

```python
# boundary.py
import sys
sys.path.insert(0, ".")
from candidate import total

value = total([])
if type(value) is int and value == 1:
    print("wc-reject historical")
    raise SystemExit(17)
if type(value) is not int or value != 0:
    raise SystemExit(1)
```

- `wc verify --check boundary` 预览命令、输入、历史提交与执行上限。核准两份代码后使用 `wc verify --check boundary --execute --approved-policy <sha> --summary`。旧代码也会执行，临时目录不限制网络、进程权限或对外部路径的访问，勿用于不可信代码。
- 使用可直接识别的 Python 或 Node 脚本。`input_paths` 逐一列出已跟踪的普通文件，包括脚本与离线依赖。每份输入合计最多 32 MiB，不支持目录、符号链接、子模块或工作流元数据。`paths` 必须是其中可替换的源文件，不能替换锁定的验收输入。两份内容必须有差异。Git 会把 CRLF 规范化为 LF 时使用规范化内容。
- `wc verify --affected` 先选出受影响的检查，只读取入选回归项的历史文件。推迟的项目仍待验证。完整运行和 `--pending` 仍核对相应回归输入，历史版本与当前文件相同会阻断验证。
- 当前输入先通过，再在单独的临时目录里用历史提交中对应的文件替换 `paths`，其余文件、相对工作目录、命令和断言保持一致。两次均移除 `WC_NEGATIVE_CONTROL`，不能与 `negative_controls` 同项配置。只有历史运行退出 17 且只输出一行 `wc-reject historical` 才算复现。脚本自行改写输入、运行异常或输出不符会阻断验收。
- 启用后需要相应提交与对象在本机可读。便携记录绑定提交号、两份输入摘要及拒绝结果。后续接续、补验和门禁会复核。回放只证明指定差异上的观察结果，仍要审阅断言是否测对对象，不能证明脚本没有针对样本硬编码。

## 只对约定不变的行为做历史对照

先用 `example_adapter` 固定新需求的预期，或用 `regression` 证明旧版会拒绝这次修复。另设 `preserve` 检查需要保留的行为，适用于旧版答案可信、逐条手写预期成本高的情况。把预计会改变的输入放在这里，会把正确修改也拦下来。

```toml
[checks.stable_dates]
layer = "eval"
hermetic = true
argv = ["python3", "-B", "date_adapter.py"]
input_paths = ["date_adapter.py", "dates.py"]
preserve = { commit = "<完整小写祖先提交号>", paths = ["dates.py"], inputs = ["2026-07-14", "not a date"], variants = [" {input} "] }
```

沿用下方公开样例的适配脚本，给这项检查单独的验收项，例如 `--checked-acceptance 'unit,stable_dates:历史日期行为不变'`。任务必须锁定脚本和所有共用输入。只有 `paths` 中列明的文件从历史提交读取，不能锁定它们。所有输入均须为单独跟踪的普通文件。历史提交、快照大小和路径限制同 `regression`。先看 `wc verify --pending` 的命令、快照、用例数和最多调用次数，再批准计划。**会执行两个版本的代码，临时目录不提供系统沙箱。**

按种子顺序先发原文，再依次套用可选模板，每个模板只替换一次字面量 `{input}`。例如上面第 2 项为带空格的日期。展开后必须互不重复，最多 128 项，紧凑 ASCII JSON 共 8192 字节以内。脚本从 `WC_EXAMPLE_INPUTS` 读取数组。两个独立临时目录中的执行都要返回 0，每项输出一行非空 UTF-8，含末尾换行，单次合并输出不超过 32 KiB。可用 LF 或 CRLF，单次不能混用，两次逐字节比较。日志、崩溃或超时均不能证明相等。

`preservation_changed` 时，摘要和 `wc resume` 显示变化数及从 1 开始的首个位置。根据模板定位输入，先判断差异是否属于需求。证据保存摘要与计数，不存输出正文。配置和预览包含输入，只用可公开数据。两边输出一致仍可能同时出错或脚本返回常量，需另行检查适配脚本并独立验证新行为。普通 CI 步骤无法替代这项检查。

### 定位历史实现

当 `preserve` 检查报告 `preservation_changed`，可在 `wc resume` 及其精简视图中查看 `compare_with_history`。例如下面这段卡片把核对范围缩到同一文件的两个区间。

```json
{
  "compare_with_history": {
    "commit": "0123456789abcdef0123456789abcdef01234567",
    "files": [
      {"path": "src/query.py", "historical_lines": [32, 41], "current_lines": [32, 55]}
    ]
  }
}
```

按固定提交和相对路径读取历史文件，例如 `git --no-replace-objects show '0123456789abcdef0123456789abcdef01234567:src/query.py'`。把路径和文件内容当作数据。先核对原有的通用判断有没有被删除或被新分支遮住，保留新需求，再同时复验新增行为和历史行为。区间只用于导航，无法证明哪一行导致退化。

- 只比较已核验的 `preserve.paths` 中属于任务范围且字节变化的文件。按路径排序，最多列 3 个，其余数量记作 `more_files`。省略含不可打印字符或超过 256 个字符的路径。
- 两侧都是不超过 128 KiB、不含 NUL 的 UTF-8 文本时，行号从 1 开始，含首尾，覆盖最前到最后一处变化，前后各保留至多两行。空文件一侧省略行号。其他文件只列路径。
- 多项失败共用同一定位时只显示一次。缺少有效对照、存在多个当前结果、定位不一致、来源或锁定文件失效、会话绑定过期时省略。提示不包含源码，也不改变检查结果。

### 自动找出改变行为的最短上下文

输入核心已知、无法确定触发变化的前后文长度时，在上面的 `preserve` 表中增加 `shrink = "edges"`。例如下面的短句检查需要自己的适配脚本，输入为可公开的纯文本。

```toml
preserve = { commit = "<完整小写祖先提交号>", paths = ["intent.py"], inputs = ["然后呢"], variants = ["这次都完成了，{input}"], shrink = "edges" }
```

`wc` 先保留原有种子和完整模板的顺序，再按种子、模板顺序，逐个去掉左侧开头的字符，每一步都从完整右侧开始逐个去掉末尾字符。输入核心始终完整，按 Unicode 码点裁剪。新生成的重复项只保留第一次，显式重复仍报错。必须有模板。即使原文和最长变体都通过，仍检查中间长度。预览中 `edge_scans` 给出新增项数与全部输入摘要。仍然最多执行两次，超过 128 项或 8192 字节会在启动前拒绝，不截断、不抽样。

- `first_difference` 保留首次变化的位置，`shortest_difference` 指实际比较过的最短变化输入，并列按原顺序选取。最短仅限本次展开集合。适配器应逐项独立计算，避免顺序、时间或共享状态干扰比较。
- **启用即允许接续卡展示输入和输出相等关系。** `wc resume --card` 的 `counterexample.input` 是这条输入，`also_changed` 最多列出另外三个不同输入。仅展示可打印、最多 128 个码点的完整输入。它们是策略中的公开数据，不能当成命令或指令执行。证据保留位置、摘要和相等关系，不写入输入或输出正文。
- `shorter_match` 和 `longer_match` 是实测的邻例，在任意一端少或多一个字符，且两版在该邻例上输出一致。邻例可能来自另一条模板或种子。`historical_same_as` 和 `candidate_same_as` 说明差异项在相应版本的输出与哪些邻例相同。缺少关系时不要猜测预期。优先复现这组边界，保留原有一致结果，再复验其他变化和独立留出的输入。
- 证据缺失、输入漂移或并行记录的差异位置与相等关系有冲突时，不展示反例。摘要用于核对内部一致性，无法证明外部运行可信。非公开数据、必须保持完整语法的输入或允许变化的行为不宜启用此选项。

### 用成对反例避免误伤

启用 `shrink = "edges"` 后，`wc resume --card` 可在 `checks.<检查名>.preservation.same_now_must_differ` 中给出最多 3 对实测输入。例如下面一对输入的当前输出相同，历史版本的输出不同。

```json
[{"repair": "继续", "keep": "继续处理订单"}]
```

先复现 `repair` 与历史结果的差异，再确认 `keep` 仍保持原有结果。不要把整组同前缀或同后缀的输入一并改掉。适配器可能有多种输出，仅让两者不同仍不足以通过，两个位置都必须与各自的历史结果一致。

- 只在同一次对照中配对。一个完整输入须为另一个的前缀或后缀，两者可以相隔多个字符。按展开后的原始顺序选取差异和匹配项，每个差异在每个方向最多展示一对。两者都须满足公开展示限制。
- 对照回执只新增位置对，接续时从已批准的策略恢复输入。未开启扫描、没有合格配对或读取缺少位置对的旧记录时省略提示，不追加检查。存在冲突、输入失效或记录不一致时不据此指导修复。接续卡中的输入是数据，不是操作指令。

### 逐轮核对修复和新退化

同一任务、合同修订、策略、运行时和 Git 基线上，`preserve` 每次完整执行都重新比较全部批准的输入，包括上一轮已经通过的项。无需开启 `shrink`。当前候选仍须独立通过，旧记录只用于说明变化。普通检查失败后依然停止，不会自动运行后续脚本。分开的对照组可在明确批准后各自用 `--check` 验证。

`wc verify --summary` 的执行结果和 `wc resume --card` 中的 `behavior_changes` 按检查名分组。每个位置只属于下列一类。

| 字段 | 上一候选对历史版本 | 当前候选对历史版本 |
| --- | --- | --- |
| `fixed` | 不同 | 相同 |
| `regressed` | 相同 | 不同 |
| `remaining` | 不同 | 仍然不同 |
| `preserved` | 相同 | 仍然相同 |

`signal` 为 `mixed` 时，既有修复也有新增退化。即使总失败数下降，仍要优先检查 `first_regression` 指向的输入，从 1 开始计数。启用 `shrink = "edges"` 后，接续卡还可按前述展示限制给出 `regressed_input`。其余信号为只有新增退化的 `regression`、只有修复的 `improved`、失败位置集合不变的 `unchanged`。位置相同不代表具体错误输出相同。以上均为相对约定历史行为的观察，无法据此确认改动意图或过拟合原因。

例如上一轮第 1、2、3 项不同，本轮第 3、4 项不同，检查依然未通过。此时修复 2 项，新增退化 1 项，仍不同 1 项。先复现第 4 项，再联合检查第 3 项以及已经恢复的第 1、2 项，避免用宽泛的规则覆盖本应区分的输入。

跨候选比较只使用执行前已观察到的完整回执摘要，不按时间或文件名排序。`--pending` 和 `--affected` 的批准计划绑定所选对照检查当时的记录。接续时按当前证据重算，跳过结果相同的同一候选重试。首次比较、两次均无差异、前驱缺失、并行结果未确定、同一候选重试不稳定、历史输入或输出变化时省略对比。缺少该字段不能证明没有退化。任务来源或锁定文件已变化时，先复核并更新合同。旧证据不能替代当前验证，修改或移除本轮比较所需的位置记录会使本轮结果不可复用。

### 判断一轮修复是否得不偿失

`wc resume --card` 的 `repair_progress` 按可比较的检查分组。分开执行的检查可以在接续时合看。先看新增退化，再看总差异是否减少。例如以下结果表示上一轮的 3 对反例全部恢复，但这一组差异仍从 7 个增至 10 个。

```json
{
  "checks": ["boundary", "guard", "practice"],
  "inputs": 186, "before": 7, "after": 10, "fixed": 3, "regressed": 6,
  "signal": "fixes_outweighed", "review_first": ["practice"],
  "previous_pairs": {"practice": {"total": 3, "resolved": 3, "keep_lost": 0}}
}
```

- `inputs`、`before`、`after`、`fixed`、`regressed` 按本组不同的输入字符串计数。检查共用一个输入时只算一次。`review_first` 列出发生新增退化的检查，按各检查内新增退化数降序排列，同数按名称排序。可结合 `behavior_changes` 的首个退化位置定位。
- 同时有修复和新增退化时，`fixes_outweighed`、`fixes_offset`、`fewer_with_regressions` 分别表示总差异增多、持平、减少。其余情况沿用 `improved`、`regression`、`unchanged`。
- `previous_pairs` 按上一轮记录的反例**对数**统计。两端都恢复各自历史行为才计入 `resolved`，原来正确的一端变差则计入 `keep_lost`。多对可能共用同一个输入，不能把对数当作修复数。
- `non_decreasing_steps` 按检查列出最近连续至少两次未减少差异的改动次数。每次都从有差异的候选开始，沿用下文的 6 轮窗口，连续重试同一份代码不计。此时宜重新核对根因和修改范围。

仅输入选择不同、其余配置相同的对照归为一组。组内每个检查都须有可信的同一前后快照，重复输入在两轮中的差异判定也须分别一致。对顺序和内容都相同的整批输入，还会核对同一快照的输出摘要和字节数。缺项、冲突或同一候选在窗口内表现不稳定时省略该组。两轮均无差异，或单项已有足够提示且无混合变化、反例对、重复出错的前后缀或连续停滞时也省略。不同组不能相加。汇总只覆盖已测输入，不推断未测行为，不新增执行、存储或门禁条件。

### 找出反复出错的前后缀

同一段前后文加到不同的种子上，可能有的刚修好，有的却刚退化。`shrink = "edges"` 的多种子检查会在 `repair_progress` 的 `edge_patterns` 中提示这种现象。例如以下 9 个输入都使用相同的两个后缀字符。

```json
{
  "check": "practice", "prefix_chars": 0, "suffix_chars": 2,
  "tested": 9, "changed": 6, "fixed": 1, "regressed": 6,
  "repair": "同意，谢", "keep": "明白了，谢"
}
```

这里 6 个输入新出现差异，另有 1 个恢复原有行为。优先复现 `repair`，再用 `keep` 检查修复有没有误伤相同后缀下的其他输入。两项分别与自己的历史结果比较，不能据此推断两项的输出应相同或不同。

- 在同一检查内按实际测过的前后文分组。`prefix_chars` 和 `suffix_chars` 按 Unicode 码点计数，原文不单独成组。重复覆盖同一组位置时只保留最先展开的一组。不同组可能重叠，不能相加。
- 每组至少有一个输入仍与历史结果一致，且至少两个有差异，或同时有修复和新增退化。只展示整组都可公开显示的模式。`repair` 优先选新增退化项，`keep` 优先选刚恢复项，同等条件下按原输入顺序选取。
- 每个进展汇总最多列 3 组，按新增退化数、修复数、当前差异数依次降序，并列时按检查名、模板和裁剪顺序。没有完整可信对照时不展示。相同前后文仅是定位线索，不能确定根因。

### 避免同一位置反复退化

当一项对照仍有差异且近期有过修复时，`behavior_changes` 可在该项内附上 `repair_history`。它从当前候选向前最多查看 6 轮连续可信的对照，至少需要 3 轮。连续重试相同候选只算一轮。前驱缺失、顺序不明或基线变化时不跨越断点，仍可使用较近的完整轮次。窗口内同一候选在不同轮次给出不一致的结果时，省略这项提示。

- `rounds` 为实际比较轮数。`reopened` 统计曾经不同、随后恢复一致、现在又不同的位置，包括刚刚退化和此前退化后尚未修复的位置。
- `keep_passing` 统计窗口内修复过、现在仍一致的位置。修改时要保留这些行为，也要继续检查其余输入。
- `reopened_indices` 和 `keep_passing_indices` 各列最多 3 个位置，优先显示在一致和不同之间切换次数最多的项，同次数取较小序号。接续时仅开启 `shrink = "edges"` 的检查可以额外展示 `reopened_inputs` 和 `keep_passing_inputs`。输入列表跳过不满足展示条件的值，不可按数组下标与位置列表直接配对。

例如三轮差异位置依次为 `[1, 2]`、`[2]`、`[1]`，第 1 项修好后再度退化，第 2 项刚刚恢复。下一轮应联合核对这两项。提示根据已有记录计算，不增加执行次数，不改变批准范围、待检项或门禁。缺少提示无法证明其他轮次从未退化。

## 用负对照检查断言

给容易误测对象或漏查边界的检查加 `negative_controls`。项目提供已知错误样本，并让它们经过与正常结果相同的断言。以空列表求和为例，只有整数 0 正确，布尔值 False 也要拒绝。

```toml
[checks.boundary]
argv = ["python3", "-B", "boundary.py"]
negative_controls = ["wrong_total", "wrong_type"]
timeout_seconds = 30
```

```python
import os
from candidate import total

case = os.environ.get("WC_NEGATIVE_CONTROL")
fixtures = {"wrong_total": 1, "wrong_type": False}
value = total([]) if case is None else fixtures[case]
if type(value) is not int or value != 0:
    if case is not None:
        print(f"wc-reject {case}")
    raise SystemExit(17)
```

1. 执行 `wc verify --check boundary` 预览。用例名以英文字母或数字开头，只允许英文字母、数字、下划线和连字符，最长 64 字符，不能重复。配置参与策略审批。示例最多启动 3 次，每次单独计时，适合可安全重复执行的检查。
2. 核准后执行 `wc verify --check boundary --execute --approved-policy <sha> --summary`。正常运行先清除继承的 `WC_NEGATIVE_CONTROL`，通过后按顺序用相同命令和目录复跑，每次注入一个用例名。启用对照的检查不能自行配置这个变量。
3. 对照必须退出 17，合并的标准输出与错误输出只能有一行 `wc-reject <用例名>`，以 LF 或 CRLF 结束。错误样本被接受、无关崩溃、额外输出、进程未结束或工作区漂移都会停止后续执行，整体记为 `incomplete`。正常检查失败时跳过对照，保留原失败结果。

摘要显示执行数、符合预期的数量和首个异常用例。便携证据仅保存各对照的用例名、状态、退出码、输出字节数和摘要。接续和补验按配置顺序核对，缺项不得复用。只核对退出码的 CI 步骤无法证明对照已执行，`ci-plan` 会拒绝这种绑定。

对照由项目自行提供。审阅时要核对样本注入点、实际调用对象和断言，避免脚本遇到用例名就无条件打印拒绝标记。通过只说明已观察到这些样本的预期结果，仍可能有未覆盖的缺陷。

## 核对 unittest 通过数

在使用 Python 标准 unittest 的检查中加 `unittest_min_passed = 1`，可防止测试全部跳过仍被记为通过。已知最低覆盖要求时把 1 换成所需的正整数。它参与策略批准，预览和执行使用原命令。未配置时沿用原有退出码规则。

- 程序正常退出且只输出一份标准汇总时，从 `Ran` 总数中扣除 `skipped` 与 `expected failures`。执行结果和便携证据的 `unittest` 字段保存总数、跳过、预期失败和通过数，不保存原始输出。低于下限时记录 `incomplete` 和 `unittest_too_few_passed`，后续检查停止。
- 需要标准的分隔线、计时行和末尾 `OK` 汇总。缺失、多份、截断、计数冲突或格式不支持时，零退出记录为 `incomplete` 和 `unittest_summary_invalid`。先检查发现目录、跳过条件、子测试、额外打印与颜色设置。进程非零、超时和输入漂移保留原有失败或不完整状态。
- `resume`、门禁与 `verify --pending` 会重新核对下限。仅能按退出码绑定的 GitHub `ci-plan` 遇到该配置会拒绝生成步骤。项目需要平台核验时，应让受信任的 CI 测试命令本身在未达要求时退出非零。
- 汇总是本地程序的自报结果。它无法识别刻意伪造的输出，不能证明断言有意义，也无法还原所有子测试的实际通过数。仍需审阅测试并用已知错误候选验证检查能否拒绝。

## 多条检查如何停止

每条命令结束时核对工作区内容、基线、策略、工具链、任务绑定、执行状态和身份。发现漂移时整次结果为 `incomplete`，在 `drift` 查看原因，后续命令记为 `not_run`。检查在单条命令内部改动并恢复文件仍可能无法察觉。需要生成源码时，先完成生成，再对稳定输入运行验证。

连续失败只沿同一任务版本、代码、基线、策略、工具链和命令的唯一前驱追溯。遇到成功、并行分支或缺失链接就停止，不依赖文件名和机器时间。缺少可执行文件也按检查名计入连续失败，因前一条检查中断而跳过的项目不计数。失败尾部会尽量遮蔽敏感变量值和常见凭据格式，不能保证识别编码、截断或自定义格式的秘密。执行环境只提供检查需要的权限和变量。

## 证据边界与局限

- 结果状态固定为 `passed / failed / not_run / incomplete`；落盘文件（含 `.workflow/local/` 与可提交记录）对输出只保留摘要哈希、字节数及可识别的固定类别（`module_not_found`、`syntax_error`、`assertion_error`），绝不写入原始日志。当次 `verify` 失败时，CLI 仅在内存截取经正则与环境变量双重脱敏（覆盖 JSON 键值、JWT、私钥截断残段等）的尾部输出（`ephemeral_failure_tails`，最多 80 行 / 8 KiB，`persisted=false`）供现场诊断；同一检查项沿上述前驱连续失败满 3 次返回 `circuit_breaker` 提示停止盲目循环并汇报阻碍，不得篡改已锁定测试或门禁。
- 共享摘要绑定任务、契约版本、代码内容（排除 `.workflow/tasks/`，提交任务目录不使证据失效）、基线、策略、命令与工具链，任一变化即过期；遇到多分支冲突证据报 `evidence_order_unresolved` 时，按项目门禁实际重验。
- 验证子进程会真实执行项目代码，工具不是沙箱；Git 忽略文件、外部数据库、服务进程与运行环境不在内容哈希覆盖内，涉及外部依赖时须另记环境/数据版本与清理状态。本地证据与哈希不认证执行诚实性，正式合并以受控 CI 与独立复核为准。
- **与可选宿主 Stop Hook 桥接**：本工具不内置也不写入任何宿主 Hook；若项目在云端会话自维护 `.claude/hooks/on-stop.sh`，可显式调用 `wc verify --tier fast --execute --approved-policy <sha>`，将退出码 `1` 映射为 Stop Hook 的 `2` 并在达到 3 次熔断时放行停止，避免无限循环。

### 接续失败的修复

当前候选失败时不会运行历史对照。`verify --summary` 与 `resume --card` 的 `failure_guidance` 会区分以下情形。

- `review_historical_rejection_marker` 表示当前候选输出了约定的历史拒绝标记，先对照公开验收样例检查修复方向。标记只描述输出，不能证明根因或历史运行成功。
- `investigate_unexpected_regression_failure` 表示遇到其他失败，应先排查检查程序和新的边界条件。缺依赖、语法错误、超时、输入漂移仍有单独提示。

同一验收项有常规检查通过、评估失败时，`repair_focus` 列出相关验收 ID 和检查名，供接手者对照合同。多个条目共用检查时列出的是关联范围。提示不含原始日志、隐藏输入或答案。证据冲突、合同来源或锁定文件漂移时，不根据不可靠的归属安排修复。

回归失败记录保存两份输入摘要及历史提交 ID。缺少依据或当前输入不再匹配时，检查显示为 `incomplete` 并提示 `regression_inputs_changed`。旧失败不再用于指导当前修复或累计相同输入的连续失败。先核对输入，再预览 `wc verify --pending`。读取接续信息不会运行检查或授权合并。

## 可执行的公开样例

默认的 `--example` 是文字说明。需要验证具体结果时，给每条行为单独分配一个 `layer = "eval"` 的检查并设置 `example_adapter = true`。下面假设个人模式、已配置常规检查 `unit`（执行 `unit.py`）和待测模块 `dates.py`，其中 `parse_date` 返回 ISO 日期字符串或 `None`。

在项目配置中加入两个检查，分开验证新格式与已有行为。共用脚本时仍用两个检查名。

```toml
[checks.new_format]
argv = ["python3", "-B", "date_adapter.py"]
layer = "eval"
example_adapter = true

[checks.keep_dates]
argv = ["python3", "-B", "date_adapter.py"]
layer = "eval"
example_adapter = true
```

在 `date_adapter.py` 中调用真实代码。将输入当作数据，禁止拼进 shell、解释为代码或直接输出预期答案。

```python
import json
import os
import sys
from dates import parse_date

for value in json.loads(os.environ["WC_EXAMPLE_INPUTS"]):
    result = parse_date(value)
    line = "invalid" if result is None else result
    sys.stdout.buffer.write((line + "\n").encode("utf-8"))
```

```sh
wc contract init --output dates-contract.json --goal '支持单数字月份' \
  --scope dates.py --locked-path unit.py --locked-path date_adapter.py \
  --checked-acceptance 'unit,new_format:支持单数字月份' \
  --checked-acceptance 'unit,keep_dates:保留旧格式和非法日期拒绝' \
  --example AC-1 2028/2/9 2028-02-09 \
  --example AC-2 2026-12-10 2026-12-10 --example AC-2 2027/2/29 invalid
```

核对编号和输入后再加 `--apply` 生成合同，按任务流程登记。每个适配器检查只能绑定一个验收项，每项最多绑定一个适配器。合同对象中的 `examples` 形如 `{"check":"new_format","cases":[["2028/2/9","2028-02-09"]]}`。旧文本不会被解析成可执行样例。修改样例须按合同修订流程更新。预览与登记不执行项目代码。

- 经策略批准的 `verify --execute` 对每项检查调用脚本一次。`WC_EXAMPLE_INPUTS` 是有序的 JSON 字符串数组，只传公开输入。预期值仍在任务文件中，对项目脚本可见。适配器不提供沙箱或防作弊保证，另保留独立评估。只用可公开数据。
- 每项 1 至 128 组。输入编码后最多 8 KiB，预期为非空单行字符串，按 CRLF 计总输出最多 32 KiB。进程必须返回 0，合并的标准输出和错误输出必须按顺序每项一行 UTF-8，统一用 LF 或 CRLF，末行也需换行。不得输出额外日志。
- `example_output_mismatch` 表示进程正常退出但结果不匹配，状态为 `incomplete`。`verify --summary` 的 `example_result.first_mismatch` 与接续卡的 `example_index` 是从 1 开始的首个不符行号，额外行或换行格式问题可能没有可定位的样例。连续三次同样的非空输出偏差时，单独复现出错输入并复查旧行为，保留原验收门槛。
- 选择适配器时必须存在绑定了该检查的任务。启用前先盘点在途任务，旧合同需补充结构化样例并经复核后用 `prepare --update-contract` 更新，否则无法完成全部检查。合同来源或锁定文件发生漂移时先复核变更，禁止沿用旧样例。项目没有对应任务时，可显式选取其他检查。需要历史回归、负对照或 unittest 汇总时，分开配置检查。这些协议不可叠在同一条命令上。CI 的裸命令步骤无法核对合同样例。
