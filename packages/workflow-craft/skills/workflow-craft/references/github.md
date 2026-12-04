# GitHub 接入

适用于 `github.com` 仓库（`base_url` 固定 `https://github.com`，仅向官方 `https://api.github.com` 发送只读请求，不支持未验证私有端点）：

```sh
python3 <skill>/scripts/twc.py --project <repo> init --mode team --dry-run \
  --provider github --base-url https://github.com \
  --repository owner/product --base-ref origin/main
# 核对预览后换 --apply；平台读取获准后执行：
python3 <skill>/scripts/twc.py --project <repo> doctor --online
```

- 个人只读 Token 仅通过 `TWC_GITHUB_TOKEN`（或 `coordination.token_env`）环境变量提供，按仓库最小只读权限申请（Fine-grained PAT：`Metadata: Read`、`Issues: Read`、`Pull requests: Read`、`Commit statuses: Read`），不写入配置、URL 或日志；Git push 凭据另配。
- `get_checks` 只读取 commit statuses（空列表非通过），不覆盖 GitHub Actions check-runs、Merge Queue 或分支保护规则；正式合并门禁以 GitHub 服务端检查与分支保护为准。
- GitHub.com 无公开服务器版本端点，`doctor --online` 中 `version` 为 `unsupported` 属正常。TWC 不发评论、不推送、不合并。
