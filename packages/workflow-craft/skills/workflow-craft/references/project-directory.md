# 项目数据目录

新项目使用 `.workflow/`（配置、版本锁、任务、证据摘要与交接随分支提交；`local/` 仅存忽略的会话绑定、快照与完整输出）。已有 `.team-workflow/` 的项目按原目录继续工作，不因全局升级自动迁移。

## 显式迁移 `.team-workflow/` → `.workflow/`

1. 先升级该项目各宿主的固定 Skill 副本并核对/更新当前目录的 `toolchain.lock.json`，停止旧版会话写入。
2. 从项目新副本预览清单，记录 `inventory_sha256` 并核对需同步的外部脚本、规则引用与检查 `argv`：
   ```sh
   python3 <skill>/scripts/twc.py --project . migrate
   ```
3. 授权覆盖后执行原子目录重命名（保留原字节、权限、署名与历史证据，不提交也不改宿主规则）：
   ```sh
   python3 <skill>/scripts/twc.py --project . migrate --apply --approved-inventory <inventory_sha256>
   ```
4. 同步外部入口、路径保护、忽略规则与检查命令（旧记录内的 `.team-workflow/` 逻辑引用仍可解析，不要批量重写历史证据哈希）。
5. 运行 `doctor --local`、`check` 与相关任务的 `resume`，按需重验受路径变化影响的检查。

回退须先停止写入、核对迁移后新增内容，再将整个目录显式改回旧名并恢复对应的固定版本与规则，不丢失新旧证据。
