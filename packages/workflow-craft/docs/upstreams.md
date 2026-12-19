# 依据与许可

本包首版按用户给出的 Workflow Craft 设计 v0.2 落地为源码 v0.1.0；当前版本见包根 VERSION。未取得其 sandbox 附件，实施以本次消息中的完整方案为依据，不声称已读取 ZIP。未复制 Trellis/OpenSpec/Superpowers 代码或模板；本包新增内容 MIT，包根 LICENSE 随安装产物分发。

实现核对的权威资料（2026-10-15；不等于公司实例已验收）：

- [Gitea API Usage](https://docs.gitea.com/development/api-usage/)：认证、分页、实例 OpenAPI。
- [Gitea Actions FAQ](https://docs.gitea.com/usage/actions/faq/)：PR head 检查及默认 Actions 来源。
- [Git worktree](https://git-scm.com/docs/git-worktree)：独立工作目录和分支边界。
- [Claude Code Skills](https://code.claude.com/docs/en/skills)：项目 Skill 与显式调用。
- [Pi Skills](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/skills.md)：项目发现和 `/skill:`。
- Codex 路径依据与验证路径见 [verification-paths.md](verification-paths.md)。

这些来源说明能力合同，不能替代目标版本和目标主机行为证据。Gitea 的早期 VPS/隔离实测属于历史证据，该 VPS 实例已停用；CNB 的离线合同、真实登录页面与 Token API 实测分别记录，不能相互替代。

- [CNB OpenAPI](https://docs.cnb.cool/zh/develops/openapi.html) 与 [Swagger](https://api.cnb.cool/swagger.json)：只读端点、权限、字符串 ID 和分页。
- [CNB 角色权限](https://docs.cnb.cool/zh/guide/role-permissions.html)、[构建触发规则](https://docs.cnb.cool/zh/build/trigger-rule.html)：开发者合并权限与合并预览语义。

## 长期设计参考

- Cursor pstack 的首次审阅基线为 `9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc`，该目录采用 MIT 许可。[项目目录](https://github.com/cursor/plugins/tree/main/pstack) · [固定快照](https://github.com/cursor/plugins/tree/9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc/pstack) · [许可文件](https://github.com/cursor/plugins/blob/9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc/pstack/LICENSE)
- 参考 Skill 行为盲评、真实路径取证和验证路径维护，采用项目既有的任务、检查和证据格式。[盲评流程](https://github.com/cursor/plugins/blob/9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc/pstack/skills/poteto-mode/playbooks/eval.md) · [真实路径取证](https://github.com/cursor/plugins/blob/9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc/pstack/skills/create-verification-skill/SKILL.md) · [验证路径维护](https://github.com/cursor/plugins/blob/9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc/pstack/skills/maintain-verification-skill/SKILL.md)
- 遇到具体改进需求时查看上游对应文件，采用时在变更说明中记录审阅的 commit 和本地验收证据。运行时由本包的固定产物提供。
- 0.8.6 在互斥锁失败的位置提供可定位的权限提示，为含混的任务目标补充现场判别例子，并用真实进程复核锁的互斥行为。[权限提示思路](https://github.com/cursor/plugins/blob/9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc/pstack/skills/correct/SKILL.md) · [目标澄清](https://github.com/cursor/plugins/blob/9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc/pstack/skills/reframe/SKILL.md) · [关键约束验证](https://github.com/cursor/plugins/blob/9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc/pstack/skills/blast-radius/SKILL.md)
- 0.8.7 审阅基线更新至 `aa9d1dfec8`（2026-12-04）：采用 `/no-prose` 删去代码已强校验的散文复述与跨文件重复，按 `/correct` 的架构优先原则将标准 `.workflow/` 互斥锁收敛到工作区内并把常见纠偏编码进 CLI 输出，在交接摘要参考 `/ketchup` 区分实质变化与待人拍板项，并按更新后的 `eval.md` 控制执行 0.8.6 vs 0.8.7 盲评对照。[结构化瘦身](https://github.com/cursor/plugins/blob/aa9d1dfec8/pstack/skills/no-prose/SKILL.md) · [更新版盲评控制](https://github.com/cursor/plugins/blob/aa9d1dfec8/pstack/skills/poteto-mode/playbooks/eval.md) · [接手汇报](https://github.com/cursor/plugins/blob/aa9d1dfec8/pstack/skills/ketchup/SKILL.md)
- 0.8.8 参考 `worktree-cleanup` 增加只读 `workspace audit`（按 `git worktree list` 分类合并/WIP/活跃会话状态，绝不自动删除），并在 `handoff.md` 补充 `pause-safely` 安全暂停边界。[工作树清理审计](https://github.com/cursor/plugins/blob/aa9d1dfec8/pstack/skills/poteto-mode/playbooks/worktree-cleanup.md) · [安全暂停](https://github.com/cursor/plugins/blob/aa9d1dfec8/pstack/skills/poteto-mode/playbooks/pause-safely.md)
- 0.10.0 审阅 Anthropic [Rethinking Claude Code best practices](https://claude.dev/blog/rethinking-claude-code-best-practices/)（2026-12-16）：保持跨宿主、不内置宿主 Hook 的架构边界，补齐长周期自主会话与无状态云端 Clone 场景下的验收测试防篡改锁定（`locked_paths` / `protected_paths`）、PR CI 交付硬门禁（`twc check --gate`）、失败检查零落盘内存去敏尾部输出与 3 次连续失败熔断提示、并行活跃任务 `scope_overlaps` 检测及新 Clone 会话接手引导。
- 0.11.0 复审上述实践并收口安全与协作缺口：将 `protected_paths` 与基线门禁文件（`.workflow/config.toml`、`toolchain.lock.json`、固定项目 Skill）改为以 `merge_base` 为权威防 PR 自篡改；为 `locked_paths`/`sources` 引入 Git clean-filter 规范化 SHA-256 消除 Windows `core.autocrlf=true` 假漂移；加固失败输出脱敏（JSON 引号键值、JWT、截断 PEM 残段）与按契约/策略/检查项统计的熔断；补齐仓内任务依赖（`blocked_by`/`ready_to_start`/环检）、`handoff` 独立审查记录（拒绝自审）、`doctor` 只读护栏建议及 `REVIEW.md`/CI `fetch-depth: 0`/可选 Stop-Hook 桥接指引。
