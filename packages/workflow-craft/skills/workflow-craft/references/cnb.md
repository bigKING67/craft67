# CNB 接入

适用于 CNB SaaS（`base_url` 固定 `https://cnb.cool`，仅只读请求官方 `https://api.cnb.cool`，不支持未验证私有化端点）：

```sh
python3 <skill>/scripts/wc.py --project <repo> init --mode team --dry-run \
  --provider cnb --base-url https://cnb.cool \
  --repository organization/product --base-ref origin/main
```

切换已有平台配置时须手动核对并更新配置与工具链锁，旧平台的 packet/evidence 不可沿用；Trellis 托管项目加 `--workflow-owner trellis`。

## 最小权限双 Token（仅环境变量，禁入 TOML/Git/日志）

- `TWC_CNB_TOKEN`：资源限定为目标私有仓库，只授下表五项仓库只读权限。
- `TWC_CNB_IDENTITY_TOKEN`：仅授 `account-profile:r`，不授任何 repo/group/registry 权限。实测单仓 Token 无法保留 `account-profile:r`，切勿为绕过 403 而把仓库 Token 放大到全资源。两枚 Token 均须本人专用，Git push 凭据另配。

| 读取 | 官方端点 | 所需权限 |
| --- | --- | --- |
| 当前账号 | `/user` | `account-profile:r` |
| 仓库信息 | `/{repo}` | `repo-basic-info:r` |
| Issue | `/{repo}/-/issues/{number}` | `repo-issue:r` |
| PR | `/{repo}/-/pulls/{number}` | `repo-pr:r` |
| PR 审查 | `/{repo}/-/pulls/{number}/reviews` | `repo-notes:r` |
| 提交状态 | `/{repo}/-/git/commit-statuses/{sha}` | `repo-code:r` |

## 平台语义边界

- `get_checks` 只读取 head SHA 的 commit statuses（空列表非通过），不覆盖合并预览构建或分支保护；验收 CNB `pull_request` 构建须另核对构建 SHA 与当前 base/head（见 [构建触发规则](https://docs.cnb.cool/zh/build/trigger-rule.html)）。
- **开发者角色默认具备合并权限**：契约填 `integrator` 不能限制合并。必须在仓库实配分支保护并用不同账号验证直推/强推/自批/普通成员合并，未经实测记 `unverified`（见 [角色权限](https://docs.cnb.cool/zh/guide/role-permissions.html)）。
- CNB 无公开服务器版本端点，`doctor --online` 中 `version` 为 `unsupported` 属正常。Workflow Craft 不创建 Token、不发评论、不推送或合并。
