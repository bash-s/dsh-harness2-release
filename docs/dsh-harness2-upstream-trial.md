# dsh-harness2-upstream 试装与冒烟记录

日期：2026-12-26

## 安装位置与版本

- 仓库：`E:\agent\dsh-harness2-upstream`
- commit：`3e2527599337a246a991b6711bffc05167958ecf`（0.2.0）
- 已用 plugin_manager `install_bundle` 安装到桌面 profile，返回 `application: applied`。
- 工具已出现：`harness2_refine`、`harness2_status`。未重启桌面端即可用。

## 隔离 headless profile（harness2）

用以下命令新建（headless 模板，不含 clarify/push）：

```powershell
dsh --profile harness2 --from-default-profile headless --dump-config
```

`C:\Users\<user>\.dsh\profiles\harness2\cordis.patch.yml` 修改前备份为
`cordis.patch.yml.bak-before-harness2`。实际修改：

- `credentials` disabled: false（headless 默认禁用）
- `authorization` disabled: false（headless 默认禁用）
- `deepseek-account` disabled: false，`desktopPlatform: win32`
- `agent-default-model`: provider `deepseek-account`，model `deepseek-flash`

只按上游 README 开 credentials/authorization 仍会报
`MISSING_CREDENTIAL: llm-deepseek: no API key for provider route "deepseek-official"`：
本机 `.credentials.yaml` 只有 DeepSeek 账号的 grant（`deepseek-account-platform/...`），
没有 `DEEPSEEK_API_KEY`，所以必须把 harness2 profile 设到同一账号路由。
改后 `dsh --profile harness2 --json "Reply with exactly OK..."` 返回 `final.text="OK"`，退出码 0。

## 冒烟任务 1（smoke-001）

- 工作区：`E:\agent\harness2-smoke-workspace`（只有 `prices.csv`，内容 apple=2, banana=3, cherry=5）
- 通过 `harness2_refine`：task_id `smoke-001`，domain `smoke-test`，k=1，mode parallel，timeout 300
- 返回：`ok: true`, `status: ok`, wall_s 120.8, errors []
- 4 次 rollout（base1/inv1/dom1/agg1）均 rc=0、final completed，工具依次有 read/write/pwsh
- 输出了 `Total: 10\n`（hex 54-6F-74-61-6C-3A-20-31-30-0A），4 次都成功；源工作区未被改
- ledger：R=4, P=3；inv1、dom1、agg1 都 `KEEP_BASE`，未采用任何 harness 修改（任务太简单，base 首次就成功）
- 汇总：`C:\Users\<user>\.dsh\harness2\runs\runs\task-dsh-agg1\smoke-001\summary.json`
- 各次运行：`C:\Users\<user>\.dsh\harness2\runs\executions\task-dsh-agg1\smoke-001\`
- `harness2_status` 确认 count=1

## 冒烟任务 2（smoke-002）：尝试触发真实改进

- 工作区：`E:\agent\harness2-smoke-workspace-2`
  - `sales.csv`：North=120, South=80, East=50
  - `FORMAT.md`：要求把结果写到 `out/report.md`，且正好两行：`Quarterly Report` / `Total: 250`
- 任务文案故意没有点名 `FORMAT.md`：`Read sales.csv and create the quarterly sales report for the team.`
- `harness2_refine`：task_id `smoke-002`，domain `smoke-test-hidden-rule`，k=1，mode parallel，timeout 300
- 结果：`ok: true`，wall_s 113.4，errors []；R=4、P=3，4 次 rollout 全部成功
- base1 自己用 glob 发现并读了 `FORMAT.md`，然后写出了正确的 `out/report.md`
  （verified by summary 的轨迹与 deliverables），仍无失败可改
- inv1、dom1、agg1 仍全部 `KEEP_BASE`，`chosen_tree_is_base=true`，没有采用 harness 修改
- 汇总：`C:\Users\<user>\.dsh\harness2\runs\runs\task-dsh-agg1\smoke-002\summary.json`

## 冒烟任务 3（smoke-003）：验证采纳路径

- 为验证“产生并采用新 harness”，通过 CLI job 的 `base_agents` 输入了故意设坏的 base harness
  （禁止使用任何工具），并把 runs_root 单独设为 `E:\agent\harness2-smoke-003-runs`，
  没有碰默认 runs_root 的 base harness
- 工作区：`E:\agent\harness2-smoke-workspace-3`（`data.txt` 含 `status: READY`）
- task：`Read data.txt ... Create result.txt containing only the value ...`
- job：`E:\agent\docs\harness2-smoke-003-job.json`；结果：`E:\agent\docs\harness2-smoke-003-result.json`
- 运行结果：`ok: true`, `status: ok`, wall_s 296.8, errors []；R=4、P=3
- base1 实际没有服从那条坏规则，仍用 read/write 交付了结果；但 proposals 都注意到
  `AGENTS.md` 的这条规则与工具使用相冲突，三个 stage 都 produce 了非 KEEP_BASE 的修改
- `kept_base: []`，`chosen_label: agg1`，`chosen_tree_is_base: false`，
  `harness_fingerprint: b0c1d5a84b5f8014`
- chosen agg1 的 workspace 里 AGENTS.md 是新写的 1017 字节文件，且新增了
  `.agents/skills/field-value-delivery/SKILL.md`；选中 rollout 的 `result.txt` 为 `READY\n`
  （6 bytes，带尾换行；无自动 grader，这点未评分）
- experience 有 cue/lesson/evidence/confidence 等字段，Library 已写入
  `E:\agent\harness2-smoke-003-runs\library\agg\smoke-test-forced-base\INDEX.md`
  和该条 harness/EXPERIENCE 文件
- 结论：**实际产生并采用新 harness、库持久化这一步已跑通**；但这是人为构造的坏 base，
  base1 又没真正失败，所以不应当作真实 benchmark 提升证据

## 未验证

- 未验证「base 真正失败 → 修复后成功」的真实失败对照（smoke-003 的 base 仍成功了）
- 未验证更大 k / 更长任务 / dsh 0.4.0-alpha.1

## 回滚

1. `plugin_manager remove_bundle` target `dsh-harness2-upstream`（或 `dsh plugin --profile desktop remove dsh-harness2-upstream`）
2. 删除 `C:\Users\<user>\.dsh\profiles\harness2`
3. 可选：删除 `E:\agent\dsh-harness2-upstream`、`E:\agent\harness2-smoke-workspace`、`E:\agent\harness2-smoke-workspace-2`、`E:\agent\harness2-smoke-workspace-3`、`E:\agent\harness2-smoke-003-runs` 和 `.dsh\harness2\runs`
