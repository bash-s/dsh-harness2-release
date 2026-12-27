# 第 12 轮：ifeval-x 任务族，训练 + held-out

设计、公平性规则与协议见 [`../../README.md`](../../README.md#第-12-轮ifeval-x训练--held-out)，逐轮结论见
[`../../../docs/harness2-goal-progress.md`](../../../docs/harness2-goal-progress.md)。这里是材料索引和
实际执行的命令。

## 目录

| 路径 | 内容 |
|---|---|
| `cal-mixed/` | 第一轮校准（mixed 档，k=2–6，`tasks/xcal-*`）：逐次判定与屏幕输出 |
| `cal-hard/` | 第二轮校准（hard 档，k=7/9/11）：结果与输出。这批任务由修正公平性规则之前的生成器产出，其中 5 道不公平，任务本身没有保留，无法原样复现 |
| `oracle/` | 可满足性验证：`solvable.jsonl` 逐次记录，`oracle-*.out` 输出，`witnesses/` 是每道题第一次就通过的答案 |
| `train-screen/` | train 划分的 base 筛选（每题 1 次） |
| `heldout-base/` | held-out 上 base 的两轮测量（`base-r*`、`base2-r*`，各 3 次） |
| `heldout-first/` | 只学了第 1 个训练任务的 harness（`xtr-02-agg1`）在 held-out 上的 3 次重复 |
| `heldout-final/` | 训练结束后最后采用的 harness 在 held-out 上的 3 次重复 |
| `train/` | 训练：`ledger.json`（账本：anchor、每个任务的结果）、`anchors.json`、`jobs/`、`adopted/`（采用的 harness）、`recheck/`（anchor 复测）、`runs/`（每次运行的摘要、选优记录、proposer 读到的轨迹与任务说明、harness 库）、闸门与闭环各 rollout 的 `verification.json` 和答案、`loop*.out` |
| `gate-v1-aborted/` | 闸门第一版下的第一次训练：第一个任务被随机失败拦下，据此中止并加固闸门 |

`results.jsonl` 每行是一次 rollout：`task_id`、`label`、`run_id`、`passed`、`failed`（没通过的约束，写作
`约束 id: 题面原文`）、`wall_s`。路径里的本机用户名已替换为 `<user>`。

## 实际执行的命令

按时间顺序。`$PY` 是插件 `.venv` 里的 Python，`$X` 是放在 `%TEMP%` 下的 staging 目录（远离 `tasks/`）。
命令在 `experiments/` 的上一级目录执行。

```bash
# 1. 第一轮校准：mixed 档
$PY ifevalx/generate.py --set xcal --count 40 --seed 100 --k 2,3,4,5,6 --questions 0-15
$PY ifevalx/run.py screen --tasks "xcal-*" --repeats 1 --harness base --label base --out $X/cal --workers 3

# 2. 第二轮校准：hard 档（据此修正了生成器的三条公平性规则）
$PY ifevalx/generate.py --set xhc --count 39 --seed 110 --k 7,9,11 --questions 0-15 --profile hard
$PY ifevalx/run.py screen --tasks "xhc-*" --repeats 1 --harness base --label base --out $X/hcal --workers 3 --shuffle 7

# 3. 正式划分（train 两批、held-out 一批），可满足性验证，base 筛选
#    （--questions a-b 是 Python 切片语义：QUESTIONS[a:b]，不含 b；三组题面下标分别为 0–14、16–30、32–46）
$PY ifevalx/generate.py --set xtr --count 20 --seed 200 --k 10 --questions 16-31 --profile hard
$PY ifevalx/generate.py --set xte --count 30 --seed 300 --k 10 --questions 32-47 --profile hard
$PY ifevalx/solvable.py --tasks "xtr-*" --work $X/oracle --attempts 3 --workers 3
$PY ifevalx/solvable.py --tasks "xte-*" --work $X/oracle --attempts 3 --workers 3
$PY ifevalx/run.py screen --tasks "xtr-*" --repeats 1 --harness base --label base --out $X/tr-screen --workers 3 --shuffle 11
$PY ifevalx/run.py screen --tasks "xte-*" --repeats 3 --harness base --label base  --out $X/te-base  --workers 3 --shuffle 12
$PY ifevalx/generate.py --set xtr --count 20 --seed 240 --k 10 --questions 16-30 --profile hard --start 21
$PY ifevalx/solvable.py --tasks "xtr-[234]*" --work $X/oracle --attempts 3 --workers 3
$PY ifevalx/run.py screen --tasks "xtr-[234]*" --repeats 1 --harness base --label base --out $X/tr-screen --workers 3 --shuffle 13
$PY ifevalx/run.py screen --tasks "xte-*" --repeats 3 --harness base --label base2 --out $X/te-base --workers 3 --shuffle 22

# 4. 训练（第一次用闸门第一版，在第一个任务后被中止；加固闸门后清空重来；中途会话中断过一次，同一命令续跑）
$PY ifevalx/run.py train --tasks "xtr-*" --work $X/train --screen-results $X/tr-screen/results.jsonl \
    --solvable $X/oracle/solvable.jsonl --recheck 2 --workers 3

# 5. held-out
$PY ifevalx/run.py screen --tasks "xte-*" --repeats 3 --harness $X/train/adopted/xtr-02-agg1 --label first --out $X/te-first --workers 3 --shuffle 23
$PY ifevalx/run.py screen --tasks "xte-*" --repeats 3 --harness $X/train/adopted/xtr-40-agg1 --label final --out $X/te-final --workers 3 --shuffle 21

# 6. 对比
$PY ifevalx/compare.py --results $X/te-base/results.jsonl --results $X/te-first/results.jsonl \
    --results $X/te-final/results.jsonl --pool base,base2=base --labels base,first,final
$PY ifevalx/compare.py --results $X/te-base/results.jsonl --results $X/te-final/results.jsonl \
    --pool base,base2=base --labels base,final --per-task
```

`compare.py` 一次只比较字母序在前两个 arm，所以三臂的逐任务表要跑两遍（`base,first` 与 `base,final`）。
