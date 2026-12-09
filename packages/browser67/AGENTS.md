# browser67 项目规范

`browser67` 是 canonical project/package/CLI/runtime umbrella；`tmwd-browser-mcp` 仅保留历史迁移与卸载兼容。源码在 `src/`、扩展在 `extension/`、契约在 `contracts/`、测试在 `test/`、文档在 `docs/`、Skill 在 `skills/`，验证脚本见 `package.json`。

## 不可变边界

- **运行态与隐私**：扩展默认安装至 `~/.browser67/browser/tmwd_cdp_bridge/`，`extension/config.js` 为安装态生成文件不得提交；运行态与日志放 `~/.browser67/runtime/`，不写源码目录、不存真实凭据、不读取无关 cookies/账号数据。
- **真实浏览器与登录态**：登录态与真实 Chrome/Edge 操作走 `tmwd_browser`（默认 `tmwd_mode=tmwd`，禁止静默 fallback 到 `remote_cdp`）；`remote_cdp` 仅用于 CI、受控 debug Chrome 或 JS 逆向调试（`js-reverse` MCP）。
- **托管标签页与多实例**：主动操作走 `browser_tab_lifecycle action=select_or_create`（默认专用非聚焦后台窗口）；用户自开 unmanaged tab 默认只读，仅在明确要求操作该页时走 `inspect_adoption -> adopt_existing`，且 `finalize_task` 仅释放不关闭。目标身份为 `(browser_instance_id, tab_id)`，多实例须先 `browser_instance_ops action=list` 并显式传 `browser_instance_id`，遇 `AMBIGUOUS_TARGET` 或 `BROWSER_INSTANCE_UNAVAILABLE` 必须 fail closed；`finalize_task` 默认只清理当前实例（scoped），跨实例清理须显式 `confirm_all_browser_instances: true`。

## 验证与证据分级

- 按改动范围运行 `package.json` 对应脚本（核心改动至少 `npm run check`，提交前优先 `npm run verify`；扩展/技能同步与 live 门禁脚本同见 `package.json`）。
- 严格区分离线测试、安装态/扩展身份与 live 浏览器证据；任一必需层未执行时如实标注未验证，不以 mock 替代默认后台路径。
