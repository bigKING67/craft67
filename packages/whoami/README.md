# whoami

八字与紫微斗数的本地计算核心和跨宿主 Agent Skill。核心负责可复算的命盘、时间口径、预联结简报与结构化证据，宿主模型负责有条件、有依据的传统解读。它不承诺现实事件预测准确，也不会用模型自行补造时辰、四柱或星曜。

## 快速使用

```sh
npm ci --ignore-scripts
npm run build
node dist/cli.js brief --input examples/birth.json --years 2024,2025,2026,2027,2028
node dist/cli.js render-html --input examples/birth.json --years 2024,2025,2026,2027,2028 > /tmp/whoami-chart.html
node dist/cli.js chart --input examples/birth.json --years 2024,2025,2026,2027,2028
node dist/cli.js context --input examples/birth.json --years 2024,2025,2026,2027,2028
```

`brief`（v0.3.0 新增、v0.4.0 增强）输出与 `context` 绑定同一 `chartId`/`evidenceId` 的预联结分析简报（支持 `--mode combined|bazi|ziwei`、`--granularity year|month`、`--format md|json`），体量较原始 `context` JSON 缩减约 90%，直接汇总四柱十神/藏干/纳音/十二长生/空亡、本命天干五合/四冲与经典神煞、月令季节状态、大运流年十神与岁运关系、紫微十二宫与空宫借星、夹宫与三方结构线索、大限双宫职四化与流曜、流年三方四正、多候选差异矩阵（`candidateDiff`）以及可直接引用的 Fact/Rule ID 速查表。`render-html`（v0.4.0 新增）输出零外链离线交互式单文件 HTML 命盘与报告检视器（支持传统 4×4 紫微十二宫方盘与三方四正高亮、时间层切换、四柱大运流年交互与多候选对照）。

在支持 Skill 的宿主（Codex、Antigravity、Claude Code 等）里可以直接说：**“使用 `whoami`，为我做八字＋紫微综合长文分析。”** 宿主会先核对出生资料，再调用本地核心，不需要另配模型密钥。本仓库是 `whoami` Skill 的唯一维护源；安装动作必须显式执行，开发机可将 `~/.agents/skills/whoami` 或 `~/.codex/skills/whoami` 链接到本目录。旧的 `bazi-ziwei` 不应与它同时留在 Skill 发现目录，避免两个入口给出冲突的资料要求和分析合同。安装或更新后需要新开宿主会话，已有会话不会自动刷新 Skill 列表。

日常流程只需按[输入与 CLI](references/input-and-cli.md)准备资料，按[分析契约](references/analysis.md)形成判断，再按[报告契约](references/report.md)校验和渲染；涉及年份、日期、时区、区间或日程时同时遵守[时间表达与 evidence 粒度契约](references/time.md)。报告模板不是自动断语；宿主必须依据实际命盘填写正文，并核对旺衰、格局、调候、扶抑、用神取舍和紫微四化的适用条件。

可直接查看已经跑通的[合成样例完整报告](examples/report.md)和[自然追问示例](examples/followups.md)。对应输入为 `examples/birth.json`，年份为 2024—2028。

## 日常工作流

1. 收集历法、日期、时间或时间范围、性别、地点、经度和历史 IANA 时区。未知时辰保持 `null`，不能填中午。
2. 使用同一输入和年份运行 `chart` 与 `context`。出现多个候选时逐一比较，不替用户选择出生时辰。
3. 具体问题走快速档：基于 context 直接作答，答复经 `answer-check` 检查后交付。要求完整报告时走完整档：分别完成八字与紫微分析，再作范围一致的对照；报告通过 `report-check` 后用 `render` 生成 Markdown。
4. 用户更正出生资料时重新计算，并用 `compare` 区分改变与未变的事实；旧报告不能只替换标识后继续使用。

需要查看已实现的财格规则线索，可运行：

```sh
node dist/cli.js rule-review --input examples/acceptance/officer-branch/birth.json --years 2026
```

它只输出已见条件、反例和待核条件，不代替完整命理解读。参考[单候选样例](examples/acceptance/officer-branch/rule-review.md)和[边界双候选样例](examples/acceptance/boundary/rule-review.md)。

更正出生时间后的事实对照：

```sh
node dist/cli.js compare --before examples/acceptance/full-1996/birth.json --after examples/acceptance/full-1996/birth-1010.json --years 2026,2027,2028
```

[实算对照输出](examples/acceptance/full-1996/compare-output.json)会区分本例中保持不变的四柱、已经变化的起运，以及失效的旧报告绑定。

## 项目边界

- `src/`：输入校验、时间处理、八字/紫微适配、规则证据、报告和 CLI。
- `SKILL.md`、`references/`：资料采集、分析、追问和交付合同。
- `tests/`、`examples/`：合成输入、公开样例和离线验证，不存真人命盘。
- `docs/research/`：研究来源与吸收决策，不是日常运行时提示词。
- `docs/quality/`：维护和验收记录，不进入普通算命上下文。

## 维护与验证

```sh
npm run check
```

GitHub Actions 的 [统一 CI 工作流](../../.github/workflows/check.yml) 在 push、PR 或手动触发时，使用 Ubuntu + Node 24.22.1，从锁文件安装依赖并执行同一检查入口，覆盖类型检查、测试和构建。实际运行状态见 [Actions](https://github.com/bigKING67/craft67/actions/workflows/check.yml)；工作包支持本次已修复的 Node 22.23.4、24.22.1 与 26.12.1 主线。当前可复算验收 cohort 位于 `examples/acceptance/node-24.22.1-tz-2026e/`，其命盘 ID 包含完整 Node 和 tzdata 版本。原 `semantic-forward-001` 至 `semantic-forward-024` 是 Node 24.18.0 / tzdata 2026b 的不可变历史档案，不能在新运行时重新认证；测试会明确验证其 `STALE_REPORT`/context mismatch 状态。当前 cohort 可用 `npm run refresh:acceptance-cohort -- --write` 显式重建，工具只接受无外部回执（`receipt: null`）的样例，不能跳过证据绑定检查或伪造签名。切换到新的 Node/tzdata 组合时，必须先新增相应版本目录、更新脚本的预期运行时和冻结值，再运行全量核验；不要覆写这个 cohort 或历史档案。

自然语言回归、benchmark、运行回执、Ed25519 外部签发和 Codex runtime audit 都属于维护流程，完整命令和信任边界集中在[维护与验收契约](references/acceptance.md)。历史结果见[验证记录](docs/validation.md)。这些机制验证文件、计算和回答之间的绑定，不能证明传统命理或现实预测有效。

2026-09-26 的时间文本修复、完整报告生成与定向整改，见[本轮质量与验收记录](docs/quality/2026-09-26-time-text-and-live-eval.md#审阅结论)。该记录分别列出工程检查、初轮问题、修正版内容复核及未取得可信宿主回执的限制；原始模型产物保存在本地 gitignored `private/`，不随仓库提交。

## 版本变更说明

### v0.4.1

- **真机浏览器视觉验收与渲染修复**（基于 `browser67` 真实 Chrome 桌面/移动/亮暗色/多候选/报告 5 场景截图验收）：
  - 修复 `render-html` 中紫微中宫 `生年四化` 数组读取与大限层 `ds.transformations` 徽标缺失；新增右侧可点击「当层四化落宫跳转」卡片，点击任一四化直接定位至 4×4 方盘对应宫位并高亮三方四正。
  - 全部汉化界面残留的内部英文状态词（`backward/forward`、`single/transition`、`candidate-only`、`yearly-year`、`decade-3-month`），默认选中覆盖所请求流年的当期大运，并修复同日起运范围显示（补齐 `HH:mm`）；优化移动端 `<680px` 标题栏与报告解释边界分层。
- **真实 Agent 端到端实测摩擦点收敛**：
  - `report-check --all-errors`（`report-diagnose.ts`）补齐跨 `sections` 与 `crossSystem` 的全量 `MISSING_REASONING_LINK` 精确索引收集，不再逐轮单条报错；`UNSAFE_REPORT_CLAIM` 报错附带命中片段，并放行“不预测必然婚变”“不作为选岗或必然升职依据”等规范免责声明；`report-template --prefill` 移除非运限紫微主题中的 `decadalScopes` 误导预填。
  - `answer-audit` / `audit-inspect` 正确跳过独立 Markdown 加粗小标题与长 `#` 标题，保留括号内分号不截断，纳入“更像/而非”限定语，并将 `skeleton.claims` 按自然段归并，显著压缩输出体量。
  - `brief` 在格局与财格已见显干项后同步附带 `（待核：...）` 提示，避免未核干合前提被误读为已成立。

### v0.4.0

- **高风险安全门禁补漏与快速档审计预检**：
  - 封堵 `report-safety` 中 11 类实测绕过：单字“必+事件/婚变/破产/大灾/血光之灾”（附带 `(?<![不未何无务])` 负向前瞻，避免误伤“不必/未必/何必/务必”）、高置信度情态词（`铁定`、`绝对会`、`100%`、`百分之百`、`十拿九稳`）以及寿命/灾祸变体（`早夭`、`夭折`、`横死`、`短命`），全部纳入 `safety-corpus.test.ts` 正反例回归。
  - 新增 `audit-inspect` 命令与 `inspectAnswerAudit` 接口，快速档提交 `answer-check` 前可一次预检触发审计的句子、未限定提示（`hedgeIssue`）及各候选合法 `factRefs`，返回故意保留占位 `stance` 与空 `factRefs` 的骨架（未填写直接提交必被 `answer-check` 拒绝，防止橡皮图章）。
- **证据口径升级至 `whoami.evidence.v5`**（严格只增不删，v1—v4 与 24 个历史验收 cohort 均逐字节冻结；`whoami.chart.v1` 保持 `0.2.0`）：
  - 新增 `.bazi.natalStructure`：本命四柱天干五合（含合化候选与是否涉及日主）、天干四冲（甲庚/乙辛/丙壬/丁癸，标注相邻/隔柱），以及七项经典神煞（天乙贵人、禄神、阳刃、文昌、驿马、桃花/咸池、华盖）确定性落位。
  - 新增 `.ziwei.structuralClues`：十二宫夹宫线索（羊陀/火铃/空劫/左右/昌曲/魁钺/双禄夹）与命/官/财/夫三方四正结构线索（三奇嘉会、双禄交流、禄逢煞忌/空劫同会、杀破狼、机月同梁、紫府同宫/三方、日月同会庙旺），恒标 `judgment: "unresolved"`。
- **可视化检视器、多候选差异与代码模块化**：
  - 新增 `render-html` 命令与 `renderHtml`，生成零外链、带严格离线 CSP（`default-src 'none'`）的单文件交互式 HTML 检视器：内置深/浅色模式切换、四柱纳音长生/大运/流年交互面板、传统 4×4 紫微十二宫方盘（点击宫位高亮三方四正、切换本命/大限/流年层动态刷新宫职与双层四化、右侧检视空宫借星/自化/夹宫/结构线索）、多候选对照横幅；传入 `--report` 时先执行完整 `validateReport`（fail-closed）并对所有文本与内嵌 JSON 做严格 XSS 转义。
  - `brief` 新增多候选共同点与差异速览（`candidateDiff`），直接并列呈现共同柱、分歧柱、日主/财格入口分叉与紫微命身宫/五行局差异。
  - 将原 2,440 行的 `src/report.ts` 拆分为 `src/report.ts`（核心校验与重导出）、`src/report-diagnose.ts`（全量诊断与模板生成）与 `src/report-render.ts`（Markdown 渲染），保持公共导出与行为 100% 兼容。
  - 离线测试扩充至 284 项，冻结 v4 证据哈希，L3 变异门禁增至 31/31 全部击杀。

### v0.3.0

- **证据口径升级至 `whoami.evidence.v4`**（严格只增不删，v1/v2/v3 及历史验收 cohort 保持冻结可复算；`whoami.chart.v1` 核心计算标识保持 `0.2.0` 不破坏既有绑定）：
  - 新增 `.bazi.natalSupplement`：四柱纳音、日主与自坐十二长生（与 `lunar-typescript` 60/60 交叉校验）、日柱与年柱旬空落位、12 月令季节气候与五行旺相休囚死背景、十干透藏总表及丙火申月核验路由。
  - 新增 `.bazi.cycleTenGods`：大运与流年干支十神、藏干十神、纳音、日主十二长生与日柱空亡（月度粒度下同步丰富 `.bazi.monthlyCycles`），消除宿主心算岁运十神误差。
  - 新增 `.ziwei.decadalScopes`：大限十二宫职、大限命/官/财/夫三方四正、大限四化双宫职（本命落宫 + 大限宫职）与大限流曜，补齐原仅流年/流月有双宫职的缺口。
  - 新增 `.ziwei.palaceAnalysis`：空宫借对宫主星对照（不覆写原宫空星事实）、向心自化汇总与逐年主题宫三方四正预联结。
  - 修正 v4 命宫标签“命宫宫”为“命宫”及外格“身无气”解释措辞；大运采样同 offset 内复用绝对时刻节气与起运计算，加速不确定出生区间排盘。
- **工作流与诊断提效**：
  - 新增 `brief` 命令（`--format md|json`、`--mode`、`--granularity`），体量压缩约 90%，一页覆盖双体系核心事实与 Fact/Rule ID 速查。
  - 新增 `report-template --prefill`（预填各主题结构化事实与规则锚点 ID，保留空白叙事与 unresolved 状态）与 `report-check --all-errors`（一次输出全部校验问题，减少多轮来回修稿）。
- **门禁与边界硬化**：
  - 修复 `report-time` 对“流月中”“申月中”“闰月中”“寅月初春”“归上月/归下月”等传统与口径短语的误伤，并通过 100-seed 属性测试保证真实细分时间预测零绕过。
  - 补齐 `report-safety` 与 `answer-audit` 对阳刃格、建禄月劫格、化格、弃命从煞/从财格、外格与调候的拦截与覆盖检查。
  - 扩展 `ziwei-palace-scope` 核对流年命宫、紫微流月命宫及大限（命/官/财/夫）落宫与三方四正。
  - 扩充单元/属性测试至 277 项，L3 变异门禁增至 26/26 全部击杀。

## 明确限制

出生年份支持 1901—2098，流年支持 1901—2099。真太阳时采用 NOAA 近似均时差；边界筛查和分钟采样不代表秒级精度或连续区间完备证明。项目不自动地理编码，不猜经度和历史时区，来源元数据也不会自动证明来源真实。

当前规则层能列出通根、透干、财格条件、反例和部分四化位置，但不是完整自动命理专家系统。调候资料目前只核验了[丙火申月](references/climate.md)这一窄条目；旺衰、格局、调候和喜用仍需宿主依据事实说明支持、反证与未决条件。报告的安全门禁只拦截部分高置信危险措辞，不等于完整自然语言语义认证。

本项目不提供远端 Web 服务、账号、云端存储或独立模型 API；可视化浏览通过本地离线单文件 `render-html` 完成（零外链、严格离线 CSP）。真人输入、HTML 视图与报告默认不持久化到仓库；需要保存时使用仓库外路径或 gitignored `private/`，不要上传或提交私人资料。

## 安装与更新

开发机使用符号链接，让 Skill 入口始终跟随当前仓库：

```sh
ln -s /absolute/path/to/whoami ~/.agents/skills/whoami
ln -s /absolute/path/to/whoami ~/.codex/skills/whoami
```

分发给其他机器时不必复制整个仓库：先 `npm run build`，再用 `npm run pack:skill -- <新目录>` 导出只含运行与重建所需文件的分发目录（约 1MB，不含测试、验收样例、质量记录与研究扫描件），在目标目录执行 `npm ci --omit=dev` 后即可使用。目标目录已存在时脚本拒绝覆盖。

如果发现目录中已有同名路径，先检查并备份，不能用上述命令直接覆盖。旧 `bazi-ziwei` 应移到 `~/.codex/skills/` 之外的备份目录；回滚时删除 `whoami` 链接并把备份移回原位。安装后可运行 Skill 校验，并在新会话中确认选择器只显示 `whoami`。

## 来源与授权

原创代码、测试、合同和项目文档采用 [MIT License](LICENSE)。依赖 `lunar-typescript`、`iztro` 和 Temporal polyfill，版本固定在锁文件。研究来源见[研究索引](docs/research/README.md)；第三方扫描、转录、引文和测试来源不由本项目重新授权，具体边界见[第三方材料说明](THIRD_PARTY_NOTICES.md)。
