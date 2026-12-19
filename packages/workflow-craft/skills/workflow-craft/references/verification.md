# 验证与证据

## 验证时机与范围

- 执行检查前先确认它覆盖哪些验收行为；行为或入口变化时同步维护脚本与 [功能验证路径](feature-verification.md)。证据工具只校验执行结果与新鲜度，不证明测试覆盖充分。
- 开工前仅在诊断或建基线确有需要时运行相关检查，否则完成改动后再验；避免先裸跑同一命令又立刻通过 `twc verify` 重复跑一遍。
- 用 `verify --check <name>` 按需选择检查（可重复），或按层级/快慢环选 `verify --tier fast|full`、`verify --layer static|unit|integration|e2e|runtime|eval`（与 `--check` 互斥）；省略选择会运行全部登记检查。部分检查通过不掩盖其余 `stale`/`missing` 检查；验收前须满足全部必要门禁，不得通过删契约或删检查规避失败。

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
python3 <skill>/scripts/twc.py --project <repo> verify --tier fast
python3 <skill>/scripts/twc.py --project <repo> verify --check unit --execute --approved-policy <preview-policy_sha256> --online
```

先预览核对命令、目录与副作用，在已有授权覆盖时带预览的 `policy_sha256` 执行（策略实质变化需重新核对授权；哈希参数本身不是人的批准证明）。平台任务需要记录执行者身份时加 `--online`。

## 多条检查如何停止

每条命令结束时核对工作区内容、基线、策略、工具链、任务绑定、执行状态和身份。发现漂移时整次结果为 `incomplete`，在 `drift` 查看原因，后续命令记为 `not_run`。检查在单条命令内部改动并恢复文件仍可能无法察觉。需要生成源码时，先完成生成，再对稳定输入运行验证。

缺少可执行文件也按检查名计入连续失败，因前一条检查中断而跳过的项目不计数。失败尾部会尽量遮蔽敏感变量值和常见凭据格式，不能保证识别编码、截断或自定义格式的秘密。执行环境只提供检查需要的权限和变量。

## 证据边界与局限

- 结果状态固定为 `passed / failed / not_run / incomplete`；落盘文件（含 `.workflow/local/` 与可提交记录）仅保留输出摘要哈希与字节数，绝不写入原始日志。当次 `verify` 失败时，CLI 仅在内存截取经正则与环境变量双重脱敏（覆盖 JSON 键值、JWT、私钥截断残段等）的尾部输出（`ephemeral_failure_tails`，最多 80 行 / 8 KiB，`persisted=false`）供现场诊断；同一契约/策略下同一检查项连续失败满 3 次返回 `circuit_breaker` 提示停止盲目循环并汇报阻碍，不得篡改已锁定测试或门禁。
- 共享摘要绑定任务、契约版本、代码内容（排除 `.workflow/tasks/`，提交任务目录不使证据失效）、基线、策略、命令与工具链，任一变化即过期；遇到多分支冲突证据报 `evidence_order_unresolved` 时，按项目门禁实际重验。
- 验证子进程会真实执行项目代码，工具不是沙箱；Git 忽略文件、外部数据库、服务进程与运行环境不在内容哈希覆盖内，涉及外部依赖时须另记环境/数据版本与清理状态。本地证据与哈希不认证执行诚实性，正式合并以受控 CI 与独立复核为准。
- **与可选宿主 Stop Hook 桥接**：本工具不内置也不写入任何宿主 Hook；若项目在云端会话自维护 `.claude/hooks/on-stop.sh`，可显式调用 `twc verify --tier fast --execute --approved-policy <sha>`，将退出码 `1` 映射为 Stop Hook 的 `2` 并在达到 3 次熔断时放行停止，避免无限循环。
