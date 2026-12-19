# 交接

```sh
python3 <skill>/scripts/twc.py --project <repo> handoff --draft --online \
  --done "完成接口和错误分支" --next "负责人核对组合测试和审批" \
  --guardrail "tests/test_refund_idempotency.py 覆盖重试幂等" \
  --proof docs/proofs/pr-8-summary.md \
  --review-by fresh-reviewer-1 --review-notes docs/reviews/pr-8.md
git add -- .workflow/tasks/pr-8
git commit -m "twc: hand off pr-8" -- .workflow/tasks/pr-8
```

`handoff --draft` 将最新交接写入任务目录的 `handoff.json/md`（历史由 Git 保存），并在开头生成 `Proof Summary`（按 `layer` 汇总通过率、总耗时、非 hermetic 检查与“仅静态/单测通过”提示）；平台任务刷新 PR 与身份时加 `--online`，本地任务无需平台。缺陷修复或多轮审查后可用 `--guardrail` 记录本次沉淀的永久检查，用 `--proof` 绑定仓库内可提交的去敏证明文件哈希，用 `--review-by` / `--review-notes` 记录独立审查者（不得与当前作者 `--session` 相同）与可提交审查记录哈希（均拒绝软链接、Git 忽略文件及交接自身，且本地审查记录不等同于合并审批）。

接手时检查 `resume.stale_proofs`。交接证明、独立审查笔记或完成记录引用的文件缺失、变更或不再可用时，`check --gate` 会指出具体路径，包括任务目录下不计入代码指纹的文件。核对原始材料和变更原因，按实际结果补证或重新评审，再更新交接。

已存在于共同基线的文件，即使列为交接证明、审查笔记或人工验收材料，修改它仍须有契约依据。新增证明文件可随交付携带。多任务共同交付时，若其他参与任务的范围覆盖了保护文件，交接会提示 `protected_peer_scope_review_required`。联合门禁逐项验证任务，复核所选契约对保护路径的覆盖，并要求显式 `--allow-protected`。单任务 `task complete` 保留自身保护范围检查，联合交付不会替其他任务写入完成声明。

## 安全暂停

用户明确要求中途暂停或临近上下文上限时：在当前原子步骤边界停下，不发起推送、PR 或合并等不可逆动作；用 `handoff --draft` 写清磁盘已落盘状态、已验证项、尚未落盘的判断与下次恢复的第一步，再执行 `task pause` 解除本会话绑定，如实保留 `not_ready`。

## 排障中的接续

连续修复未产出新证据时，停止沿用同一假设，先复核复现条件，再在授权内补取能区分剩余假设的最小观察，沿用既有交接字段记录（不另建尝试日志）：

- `done`：观察到的现象、复现条件、已执行尝试（明确写出失败或无效尝试）及去敏证据引用；区分观察与推断。
- `remaining`：未满足的验收、未排除的假设、受影响范围与待裁决项；有证据支持才称某假设已排除。
- `next_steps`（`--next`）：下一项取证动作，以及何种结果能区分剩余假设。

示例：
```text
done: 在测试数据上复现重复导出（仅连点时触发）；前端禁用按钮后仍复现，尚未排除请求或服务端重复处理。
remaining: 未定位重复发生在发送端还是服务端；防重复验收未满足。
next_steps: 在测试环境记录去敏请求 ID 与处理次数，区分多次请求与单次重复处理后再改代码。
```

共享交接不放原始日志、凭据或本地绝对路径。发现同类位置时先核对是否同一根因；超出当前范围的改动先列影响并确认范围。新会话先 `resume` 核对代码与证据，不重走已证伪路径。

## 状态含义

| readiness | 含义 |
| --- | --- |
| `not_ready` | 缺契约/契约漂移、验证失败、证据全过期、AC 未验证、有未提交改动、基线未集成或仍有剩余项 |
| `unknown` | 缺必要证据或有人工 AC；本地团队任务待 integrator 评审；平台任务未刷新或无交付 PR |
| `advisory_ready` | 按 `readiness_scope` 材料齐全可供接续或人工审查；永远不是审批或合并授权 |

## 交给下一个人

同一工作区跨会话直接 `resume`；跨机器/跨人交接须带 pathspec 提交任务目录并推送分支（必要时由授权人把 `handoff.md` 贴到 PR），切勿把未推送提交或 `.workflow/local/` 当作可用交付。向人汇报接手或交接状态时，简短交代实质变化，并把**需要人拍板的决策、审批或权限项**单独列出，让对方凭回复即可做决定。
