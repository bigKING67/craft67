# 来源映射

本文件面向维护者记录 Write Craft 的方法来源、本地独立演进与拒绝项；安装包运行时不依赖任何上游仓库检出。

| 上游来源 | 评审能力 | 本地决策 | 本地落点 |
| --- | --- | --- | --- |
| Anthropic `doc-coauthoring` | 上下文收集、迭代结构、独立读者测试 | 部分思想独立重述 | `SKILL.md`、`reader-testing.md` |
| Anthropic Skill authoring / eval guidance | 渐进披露、代表性示例、能力与回归分离 | 选择性吸收（评测仅开发期） | `SKILL.md`、仓库评测工具 |
| Anthropic `internal-comms` | 内部沟通格式词表 | 仅作参考，未入触发面 | 未纳入 |
| `writing-clearly-and-concisely` | 一段一主题、具体动词、删冗余 | 仅吸语言无关原则 | `clear-chinese.md` |
| Composio `content-research-writer` | 公开文章研究与写作流程 | 仅作参考，未入触发面 | 未纳入 |
| Arjun `plain-language`（MIT） | 保留精度与不确定性的通俗化改写 | 选择性吸收 | `decision-documents.md`、`clear-chinese.md` |
| tommy0103 `better-readme`（MIT） | 读者漏斗、维护内容迁出、仓库前检查、双语对齐 | 独立重述 | `readme.md`、`SKILL.md` |
| `qu-ai-wei` & `Humanizer-zh`（MIT） | 保护优先级、关系保真、去空洞对举/拔高/三连、引用绑定 | 独立重述并扩展为八类结构与语感病症 | `clear-chinese.md`、`source-integrity.md` |
| lijigang `ljg-writes` & 精选 `ljg-paper`（MIT） | 连续通读改中文、按信息贡献删改、对象贯穿解释 | 独立重述 | `SKILL.md`、`clear-chinese.md`、`decision-examples.md` |
| Fenng `Tech-Doc-Style-Chinese`（MIT） | 四模式分离（含校对）、受控中文（STE 思路）、中文术语/排版/数量逻辑、项目覆盖模板、零依赖确定性检查与自动检查边界 | 选择性吸收并独立实现；不强制直角引号 `「」`，不纳入 UI 微文案，不把黑话词表设成硬阻断 | `SKILL.md`、`technical-docs.md`、`terminology-and-typography.md`、`project-overrides-template.md`、`scripts/` |
| DeepSeek `deepseek-harness` prose trio（MIT） | 完整命题五要素守恒、三档标尺（过度压缩/平衡/过度注水）、会话视角泄漏与单句检验法、反身份旁白、边界选项不放陪跑项、仓库命令实跑核验 | 选择性吸收并独立重述；不吸收代码注释/JSDoc、UI 文案 i18n、仓库 CI 预算或固定模板 | `source-integrity.md`、`clear-chinese.md`、`readme.md`、`technical-docs.md`、`scripts/doc_check.py` |
| 本地原创工艺演进（Craft 2.0 架构） | 双轨事实契约（严谨保真轨 vs 洞察创作轨）、反 AI 八股结构、长短句音乐性与重心后置、四档声音校准、四层视觉显影与防疲劳排版、深度长文认知弧线、确定性文风节奏体检（`--check-style`） | 本地核心设计 | `SKILL.md`、`clear-chinese.md`、`document-presentation.md`、`essays-and-longform.md`、`tech-blog.md`、`scripts/doc_check.py` |

金字塔分组原则依据 Barbara Minto 公开概念说明（https://www.barbaraminto.com/concept）独立编写；另参考微软可扫读内容指南、谷歌开发者文档可访问性指南、Diátaxis 文档分型理念及 ASD-STE100 公开原则，均未复制原文。完整固定提交哈希与许可边界见仓库 `upstreams.lock.json`、`THIRD_PARTY_NOTICES.md` 与 `docs/upstream-absorption.md`。

## 经评审未纳入上游的候选

| 候选来源 | 评审版本 | 决策 | 理由 |
| --- | --- | --- | --- |
| `aAAaqwq/AGI-Super-Team` `feishu-doc-optimizer`（MIT） | `b996aacc2987904c584316f91591f892ffdf5afd` | 不纳入 | 有用的层级建议与本地重叠，其租户绑定假设与破坏性浏览器整篇重写超出 Write Craft 边界。 |
