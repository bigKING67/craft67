# craft67

## 作用域与边界

- `catalog.json` 是包、Skill 入口、版本来源与检查命令的唯一权威登记；日常实现与测试在 `packages/<name>/` 内，改动前读取目标包更近目录的 `AGENTS.md`，不混用不同 Craft 的工作流。
- `craft67` 是唯一主仓库 Git 根（包目录不是独立仓库）。先查状态，仅 scoped add/commit，保留其他包与并行任务 WIP；保留包边界、Skill 名称、许可证、独立安装能力与测试合同。
- `upstreams/` submodule 为只读参考，普通检查或维护中不修改其内容或更新 pin；包内 `.github/` 仅作历史参考，只有根 `.github/workflows/` 会运行。

## 版本、验证与汇报

- 各包独立语义化版本，不连带升级未变更包；`catalog.json` 只登记版本来源，不复制字面版本号（规则见 `docs/versioning.md`）。升版时同步包内所有版本镜像与变更说明，并跑 `python3 scripts/versions.py --check`；远端标签采用 `<catalog 包名>/v<版本>` 且不可覆盖旧标签。
- **验证路由**：修改 `catalog.json`、根脚本或根 CI 时，运行根校验（`scripts/versions.py --check`、`scripts/verify-layout.py`、`scripts/guardrails.py`、`python3 -m unittest discover -s scripts -p 'test_*.py'`）；修改单包时运行 `python3 scripts/check.py --package <name>`。仅在新增风险、失败或既定门禁需要时扩大范围。
- 源码、离线测试、安装一致性、宿主加载、live/平台验收与远端发布分别报告；静态检查或根离线 CI 不能代替真实宿主、live 或发布验收。

## 安装、数据与授权

- 维护任务涉及 Skill 源码变更时，默认按各包官方入口同步已知本机安装（`~/.agents/skills` 等），先核对差异、保留回退手段并验证一致性；刷新正在运行的宿主需另行授权。不批量复制全局 Skill 或宿主配置；凭据、个人配置、依赖目录、缓存与运行输出不纳入源码，临时产物放忽略目录或系统临时目录。
- 常规维护默认授权范围内实现、必要验证、scoped commit 与向已配置目标普通 push；只读请求与用户明确限制优先。tag/Release、正式发布/部署、破坏性 Git 与旧目录清理须核对相应授权（已有授权覆盖时直接执行）；包内工具自身的只读/不自动提交推送合并合同继续适用。
