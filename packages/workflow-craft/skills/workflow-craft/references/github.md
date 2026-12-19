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

## 在 CI 完成后核对 Actions

从可信基线或固定安装包运行 CLI，由调用者指定仓库、事件和每个必需工作流。先确认当前配置、Git remote 和凭据来源。公开仓库可显式加 `--public`，即使设置了 Token 也只发匿名 GET。私有仓库去掉该参数，按需提供 Actions、Contents 和 Pull requests 的只读权限。认证失败时不会切到匿名模式。

```sh
# 主分支推送后，在干净的目标提交上运行
python3 "$TWC" --project "$REPO" check --gate --online --public \
  --github-push owner/product@main \
  --require-workflow check.yml --require-workflow platform.yml

# 同仓库 PR，检出实际源提交，BASE_SHA 取自可信事件的目标提交
python3 "$TWC" --project "$REPO" check --gate --online \
  --github-pr 'owner/product#27' --base-ref "$BASE_SHA" \
  --require-workflow check.yml
```

1. 默认 `check --gate` 仍然离线。本地检查通过后才访问 GitHub。只在独立的后续步骤核验已经结束的工作流，避免工作流等待自己完成。主分支推送后如果基线已经指向 HEAD，`evaluated_tasks` 可能为空。要求核验具体任务时，用相应的 PR 基线配合 `--require-task`。
2. 按准确的 HEAD、事件、源分支和工作流文件名选取最新运行。每个请求可指定 1 至 10 个不同文件。PR 还要求关联编号、两端仓库、分支与 SHA 对应，PR 保持打开，且相对基线未改变 `.github/workflows/`。缺少 PR 关联、跨仓库 PR 或仅有合并预览提交时无法确认。
3. 运行和全部返回作业都须完成且成功。空结果、跳过、跨重跑混用作业、分页不完整、获取结果期间分支或运行变化都会阻断。响应仅返回选定的运行标识、重跑次数、作业数与观测时间等摘要。失败时查看 `gate.github_actions.reason` 和可用的 `failed_workflow`，修复后重新检查。

成功退出码为 0，门禁未通过为 1，参数或输入错误为 2。结果反映查询当时 GitHub 报告的状态。它无法证明某条命令确实执行、测试覆盖充分、工作流定义本身可信或审批已完成。仍须保护工作流、依赖脚本和调用参数。不会改写本地验证记录，也不会授予合并权限。
