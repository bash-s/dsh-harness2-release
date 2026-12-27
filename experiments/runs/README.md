# runs/：每一轮的原始证据

每个子目录对应实验日志（[`../../docs/harness2-goal-progress.md`](../../docs/harness2-goal-progress.md)）里的一轮或一步。
通行的文件：`results/*.json` 或 `results.jsonl` 是逐次 rollout 的判定；`summary-*.json` 是一次评估的汇总；
`executions/` 是每次 rollout 的记录（工作区答案、事件流、`done.json`）；`jobs/` 是喂给闭环的 job JSON。
路径里的本机用户名已替换为 `<user>`。

| 目录 / 文件 | 轮次 | 内容 | 是否有效 |
|---|---|---|---|
| `screening/` | 1–2 | `csv-normalizer`、`jsonl-rollup` 的 base 筛选 | 有效 |
| `eval-csv-agg1/`、`eval-csv-agg1.log` | 1 | `csv-normalizer-agg1` 的新鲜重跑（grader v1） | 有效，但 v1 不区分 |
| `eval-transfer-rollup/`、`eval-transfer-rollup.log` | 2 | 把 csv 的 harness 拿到 `jsonl-rollup` 上跑 | 有效 |
| `analysis-csv-normalizer-k2.json` | 2 | k=2 各候选交付物的 4 项边界探针（事后按 SPEC 推出） | 仅作线索 |
| `v2-summary.json` | 3 | 用 grader v2 重打 k=1/k=2 pilot 的 rollout | 有效 |
| `eval-v2-base/`、`eval-v2-agg2/` | 3 | v2 口径下全新采样：base 0/3，agg2 3/3 | 有效 |
| `v2-more-base-record/`、`v2-more-agg2-record/`、`v2-fresh-expanded-summary.json` | 5 | 再各加 3 次：合计 base 0/6，agg2 6/6 | 有效 |
| `release-audit-base/` | 4 | 第一次 `release-audit` 基线 | **无效**：cache fixture 被适配器的忽略规则吃掉 |
| `release-audit-base2/` | 4 | 第二次 | **无效**：fixture 缺，且 staging 离任务目录太近，模型读到了 grader |
| `release-audit-base-isolated2-record/` | 4 | 隔离 staging 下重跑：3/3 | 有效 |
| `clarified-record/` | 7 | 把 4 条边界写进 SPEC 后：base 3/3，agg2 3/3 | 有效 |
| `tokenstats-base-record/` | 6 | `tokenstats` 基线 1/1 | 有效 |
| `ifeval-base-record/` | 6 | 30 个 IFEval prompt 的基线：29/29（`ifeval-1122` 为官方检查器缺陷，记 INVALID） | 有效 |
| `ifeval-hard-record/`、`ifeval-hard2-record/` | 8 | 58 个难 prompt 的筛选（18/20、36/38），定位 `ifeval-181`、`ifeval-1954` | 有效 |
| `ifeval181-eval-record/`、`ifeval181-more-base-record/` | 8 | `ifeval-181` 的闭环与补样 | 有效 |
| `round9-ifeval181-more2-base-record/`、`round9-ifeval181-eval2-record/` | 9 | `ifeval-181` 扩样：base 12/13，agg1 9/9 | 有效 |
| `round9-verify1954-record/`、`round9-verify181-record/` | 9 | 手写 verify-base harness 在 1954 / 181 上 | 有效 |
| `round9-strict1954-record/` | 9 | 加了「段首词后不得紧跟标点」的 strict harness：1954 上 3/3 | 有效 |
| `round9-ifeval1954-more-base-record/`、`round9-ifeval1954-eval-181harness-record/` | 9 | 1954 的 base 0/4；181 的 harness 迁移到 1954 仍 0/3 | 有效 |
| `round9-postpatch-base-record/` | 9–10 | 新默认 base harness 写进适配层之后：1954、181 各 PASS | 有效 |
| `round10-postpatch-regression-record/` | 10 | 新默认 base 回归 4 个旧任务：4/4 | 有效 |
| `closedloop-verifier-record/` | 11 | 判定接进闭环后的 a1/a2/a3/c181 四次运行、全新重跑、held-out，脚本在 `scripts/` | 有效 |
| [`ifevalx-round12/`](README.md) | 12 | ifeval-x 任务族：两轮校准、可满足性验证、训练、held-out 对照 | 有效 |

`ifevalx-round12/` 里的会话原始流（`stream.jsonl`）和工作区副本没有带出来，只留答案、判定、摘要与 harness；
其余各轮的记录是整体拷贝。
