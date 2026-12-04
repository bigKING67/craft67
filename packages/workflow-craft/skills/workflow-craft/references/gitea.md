# 项目配置与 Gitea

```sh
python3 <skill>/scripts/twc.py --project <repo> init --mode team --dry-run \
  --provider gitea --base-url https://git.company.example \
  --repository company/product --base-ref origin/main
# 核对预览后换 --apply；平台读取获准后执行：
python3 <skill>/scripts/twc.py --project <repo> doctor --online
```

- 将示例 URL/仓库替换为已批准的 HTTPS 实例；已有 Trellis 流程加 `--workflow-owner trellis`。
- 个人只读 Token 仅通过 `TWC_GITEA_TOKEN`（或 `coordination.token_env`）环境变量提供，按实例版本申请最小只读身份/仓库/Issue 权限，不写入配置、URL 或日志。
- PR 检查只读取 commit statuses，不等于全部 Actions/check-run，空列表不是通过；正式接入前按公司实例 `/swagger.v1.json` 核对权限与字段语义（参考 [Gitea API Usage](https://docs.gitea.com/development/api-usage/)）。
- `toolchain.lock.json` 仅做本地内容固定，产物真实性由批准渠道的构建 ZIP SHA-256 负责；源码、安装副本与宿主会话加载分别验收。
