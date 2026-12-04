# 可选宿主状态栏

只读读取当前 Git 根的 `.workflow/config.toml`，显示 `Workflow: solo`（对应 `personal`）/ `Workflow: team` / 未配置 / 配置错误 / 不可用。仅显示模式，不执行检查、不注入上下文、不证明 Skill 已加载或审批通过。

适配器随固定产物分发，不自动启用或覆盖现有状态栏；`<skill>` 必须指向**实际安装副本**。先独立验证输出：

```sh
python3 -B <skill>/scripts/workflow_status.py --project <repo>
```

## Claude Code

仅在用户要求启用且无现有 `statusLine` 时，将以下片段合入目标设置（Windows 按对应 shell 调整引号）：

```json
{
  "statusLine": {
    "type": "command",
    "command": "python3 -B '/absolute/path/to/skill/scripts/workflow_status.py' --claude"
  }
}
```

已有状态栏时，在原脚本内把同一份 stdin JSON 传给该命令并追加输出，不要覆盖原配置或重复消费 stdin；最终显示须在目标宿主会话核对。

## Pi（1.4+）

通过 `ctx.ui.setStatus` 增加独立状态项，不替换原 footer。临时试用：

```sh
pi -e <skill>/assets/adapters/pi-status.ts
```

长期启用时将绝对路径追加到目标项目 `.pi/settings.json` 的 `extensions` 数组（不要单独复制该文件，它按自身位置定位同副本 Python 脚本）。若 `python3` 低于 3.11，用 `WORKFLOW_CRAFT_PYTHON` 指定解释器可执行文件路径。

## Codex

当前不提供自定义状态栏脚本适配，直接用 `mode`/`resume` 结果在接续开场简短说明模式即可。
