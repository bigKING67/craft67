# 成员身份与归属

## 首次称呼与提交身份

- 首次接入只需名字或团队称呼，不索要邮箱。`doctor --local` 和 `resume` 复用已有 Git `user.name`；仅在返回 `configure_member_name` 时询问称呼。只读分析不受缺失称呼阻塞。
- 获准配置称呼后仅写当前 clone 的局部配置，不改全局 Git 配置：

```sh
git config --local user.name "67"
python3 <skill>/scripts/wc.py --project <repo> doctor --local
```

- 本地任务凭称呼即可接续；实际 Git 提交或平台正式交接时再核对完整身份（只读查询用 `git config --get user.name` 与 `git config --get user.email`），不编造邮箱。
- 平台读取获准后跑 `doctor --online`，核对 `actor.platform.data.login` 与有效 `actor.git.author/committer` 符合预期；个人只读 Token 与 Git 推送凭据分属两套凭据，均须个人专用，不可共用负责人账号。

| 事实 | 权威来源与边界 |
| --- | --- |
| 任务负责人 | 平台 Issue 分配；`prepare` 或执行不自动认领任务 |
| 当前执行者 | 本次 `/user` 返回的账号 ID/login 与观察时间 |
| 提交作者 / committer | Git 提交对象；本地配置不替代历史作者 |
| PR 创建者 / 合并者 | 平台 PR 与合并记录，不从分支名或 Git author 推断 |
| 集成负责人 | 任务契约 `integrator` 指定；实际合并权限由服务器控制 |

## 命令副作用与准备示例

| 命令 | 本地写入 | Workflow Craft 平台请求 |
| --- | --- | --- |
| `resume`、`check`、`doctor --local`、`task list` | 无 | 无 |
| `doctor --online` | 无 | 只读平台身份与仓库诊断 |
| `contract init [--apply]` | 预览无写入；`--apply` 在 `.workflow/tasks/` 外写入新契约 JSON | 无 |
| `prepare --task …`（含 `--rebind`） | 任务记录、packet、绑定 | `local:<slug>` 不联网；Issue/PR 默认联网（无 `--online` 参数） |
| `prepare --task … --offline`（含 `--rebind`） | 同上 | 无（平台事实保留未知） |
| `verify` | 无（仅预览） | 无 |
| `verify --execute --approved-policy …` | 本地验证记录与共享摘要（项目命令本身可能有副作用） | 加 `--online` 才读当前平台身份（项目命令自身联网不受此限） |
| `handoff --draft …` | `handoff.json/md` | 加 `--online` 才刷新 PR 与身份 |
| `task create` | 契约、执行记录、会话绑定 | 同 `prepare`（平台任务可 `--offline`） |
| `task start/pause/complete/reopen/archive` | 执行记录与会话绑定 | 无 |
| `task finish` | 仅清除当前会话绑定 | 无 |

离线准备仍是写操作，仅在已获授权时运行：

```sh
# 仅本地重绑，不联网
python3 <skill>/scripts/wc.py --project <repo> prepare --task pr:N --contract <path> --rebind --offline
# 已获平台读取及准备授权（默认联网，不要加 --online）
python3 <skill>/scripts/wc.py --project <repo> prepare --task pr:N --contract <path>
```

## 归属与协作边界

- 每次任务记录、验证与交接各自采集当前人，换人不沿用旧身份；离线或查不到平台账号时保留未核验，不借用缓存、分支前缀或 Git 姓名冒充平台身份。
- 推荐短分支如 `feat/alice/42-material-search` 便于识别（不构成归属证明）。负责人自己的 PR 同样须由另一位合适成员独立审查，不以自批或管理员跳过替代。
