# Harness² on DeepSeek Harness（DSH）：适配层、判定闭环与实验记录

把 Google 原版 **Harness²**（[`google-research/harness2`](https://github.com/google-research/harness2)，commit `68688175`）接进 **DeepSeek Harness（DSH）** 的插件：
**原版 Python 代码一字不改，外面加一层 DSH 适配层**；本仓库还带上围绕它做的全部实验（任务、脚本、逐轮证据与日志）。

An unofficial DeepSeek Harness (DSH) port of Google's Harness²: the original Python
package is kept unmodified under `upstream/`, and a thin adapter layer (`harness2_dsh/` +
`index.js`) makes DSH its substrate (rollouts + proposer/selector sessions all run through
`dsh --profile <name> --json`) and exposes it as DSH tools. `experiments/` and `docs/` hold
the benchmarks, the scripts, the per-round evidence and the experiment log.

这个仓库有三部分：

| 目录 | 是什么 |
|---|---|
| 根目录 + `harness2_dsh/` + `upstream/` + `tests/` | DSH 插件本体（包名 `dsh-harness2-upstream`，见 `package.json`），安装与用法见下文 |
| `experiments/` | 实验台：任务、评分器、运行脚本、产出的 harness、每一轮的原始证据；入口是 [`experiments/README.md`](experiments/README.md) |
| `docs/` | 实验日志 [`harness2-goal-progress.md`](docs/harness2-goal-progress.md)（第 1–12 轮，逐轮写了结论和未验证之处）与试装、兼容性记录 |

一句话结论（细节与限定条件见实验日志）：原版 Harness² 在这些任务上**看不到失败**，所以没有产生提升；
把评分器的判定接进循环（可选的 `verifier`）之后，闭环能自动修掉模型自己察觉不到的稳定失败。
在一个 base 通过率约 69% 的多约束指令遵循任务族上，训练 1 个任务后采用的 harness 在 30 道没见过的题上是
92%（base 69%，按任务 +23 个点，95% 区间 +11～+37）；继续训练到 8 个采用之后是 84%，退步来自一条写死了
`Section` 拼写的规则，而回归闸门的 anchor 恰好没覆盖到 `SECTION`。见
[`experiments/README.md`](experiments/README.md#第-12-轮ifeval-x训练--held-out)。

## 为什么有这个仓库

- Google 官方的 `google-research/harness2` 是一个独立的 Python 框架：它自带核心方法（harness 树、
  recursive refinement、proposer / selection、harness library），但只带了 `opencode` / `codex`
  两个 substrate 和三套 benchmark，**本身不是 DSH 插件**，默认也只支持 OpenCode / Claude CLI 通道和 GCP 凭据。
- DSH 插件市场里的 `dsh-harness2`（社区作者 Asiu-x）不是 Google 官方代码，且针对 DSH 0.1.x 写的，
  在 DSH 0.3.0-rc.4 上存在 API 漂移，已卸载。
- 本仓库因此改为**直接用原版**：`upstream/` 是原版仓库的原样拷贝（Apache-2.0，未改动），
  `harness2_dsh/` + `index.js` 是新增的适配层，把 substrate、模型通道和入口都接到 DSH 上。

## 目录

```
.
├── upstream/           # google-research/harness2 原版（未修改，Apache-2.0）
├── harness2_dsh/       # DSH 适配层（本仓库新增）
│   ├── win_compat.py   #   Windows 垫片：fcntl.flock → msvcrt.locking；read_tree/write_tree 路径统一为 /
│   ├── surface.py      #   DSH 可编辑面：AGENTS.md + .agents/skills + scripts，及对应提示词块
│   ├── channel.py      #   DshProposer：用 `dsh --profile harness2 --json` 跑 proposer/selector 会话
│   ├── adapter.py      #   DshTaskAdapter：通用单任务 adapter + 轨迹渲染 + 交付物收集 + 采用前回归闸门
│   ├── verifier.py     #   可选：rollout 结束后自动判定，并把判定结果送进 proposer / 选优
│   └── cli.py          #   doctor / run --job / status 三个子命令
├── tests/              # 适配层测试（不调模型）
├── index.js            # DSH 插件外壳：注册工具 harness2_refine / harness2_status 和 /harness2 命令
├── cordis.patch.yml    # 插件行与默认配置
├── package.json
├── LICENSE             # Apache-2.0（与原版一致）
├── NOTICE              # 来源与改动声明
├── experiments/        # 实验台（不随插件打包）：任务、官方 IFEval 检查器、脚本、harness、逐轮证据
│   ├── bench.py        #   第 1–11 轮用的脚本：baseline / evaluate / grade
│   ├── tasks/          #   204 个任务目录：task.md + workspace/ + grader.py
│   ├── ifevalx/        #   ifeval-x 任务族：生成 / 运行 / 可满足性验证 / 对比分析
│   ├── harnesses/      #   各轮采用或手写的 harness
│   └── runs/           #   每一轮的原始记录（结果、job、日志、摘要）
└── docs/               # 实验日志与试装记录
```

## 它是怎么工作的

1. 工具 `harness2_refine` 收到任务后，把参数写成 job JSON，调用 `python -m harness2_dsh.cli run`。
2. `DshTaskAdapter` 把 `workspace` 复制到隔离的运行目录（原目录不动），物化当前 harness
   （`AGENTS.md`、`.agents/skills/…`、`scripts/…`）并写 `TASK.md`，然后起一次
   `dsh --profile harness2 --json` 会话作为 rollout。
3. 原版 `schedule.run_task` 照常调度：k 次 base rollout → 每个 mode（`parallel` / `sequential`）里
   proposer 读轨迹、改 `context/harness/` → 用新 harness 再 rollout → 选优（k≥2 时有 selector 会话）→
   写入按 domain 沉淀的 harness 库。
4. 所有模型会话都是 DSH headless 会话（`dsh --profile harness2 --json`），用的是 **DSH 当前模型**
   （dsh-base 默认 provider `deepseek-official` / 模型 `deepseek-flash`），不经过 OpenCode / Claude CLI，也不需要 GCP 凭据。
5. 若 job 带了 `verifier`（见下文「把判定接进循环」），每次 rollout 结束后自动判定一次；判定结果写在
   proposer 读到的轨迹开头，并且只有自身 rollout 被接受的 final 才会被采用。

## 安装

前置：DeepSeek Harness 0.3.0-rc.1 及以上（`engines.dsh` 为 `>=0.3.0-rc.1 <0.5.0-0`，含 0.4.0-alpha.1 等 0.4 预发布版）、Python 3.12（用于 `.venv`）、DSH 桌面端已存好 DeepSeek API Key。

```powershell
# 1. 把本仓库克隆到 DSH 的插件目录（或任意位置）
git clone <this-repo-url> "$HOME\.dsh\plugins\dsh-harness2-upstream"
cd "$HOME\.dsh\plugins\dsh-harness2-upstream"

# 2. 建 Python 3.12 虚拟环境（原版零第三方依赖，pytest 仅测试用）
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe pytest

# 3. 建一个 headless profile 给 harness2 子会话用（从官方 headless 模板复制）
dsh --profile harness2 --from-default-profile headless --dump-config

# 4. 编辑 %USERPROFILE%\.dsh\profiles\harness2\cordis.patch.yml，打开凭据存储
#    （headless 默认禁用，不打开会报 MISSING_CREDENTIAL）：
#      - id: credentials
#        disabled: false
#      - id: authorization
#        disabled: false

# 5. 把插件 link 进 desktop profile
dsh plugin --profile desktop add "link:$HOME/.dsh/plugins/dsh-harness2-upstream"
```

重启 DeepSeek Harness 后新工具才会出现在会话里（desktop profile 由桌面端独占）。
卸载：`dsh plugin --profile desktop remove dsh-harness2-upstream`。

## 用法

在 DSH 会话里让模型调用工具，或在终端直接跑 CLI：

```powershell
$py = ".venv\Scripts\python.exe"
$env:PYTHONPATH = (Get-Location).Path
& $py -m harness2_dsh.cli doctor            # 环境自检
& $py -m harness2_dsh.cli status            # 查看历史运行
& $py -m harness2_dsh.cli run --job job.json
```

`job.json` 字段：`task`（必填）、`workspace`、`task_id`、`domain`、`mode`（`parallel|sequential|both`）、
`k`（每条链路的 rollout 数，1–4）、`timeout`（单次 rollout 秒数）、`dsh_profile`（默认 `harness2`）、
`runs_root`（默认 `~/.dsh/harness2/runs`）、`work_desc`、`base_agents`，以及可选的 `verifier`、
`verify_timeout`、`verifier_hint`、`anchors`、`anchor_limit`、`anchor_min_passes`（见下文）。

工具参数（`harness2_refine`）：`task`（必填）、`workspace`（默认当前会话工作目录）、`domain`、`task_id`、
`mode`、`k`、`timeout`、`verifier`、`verifier_hint`。`harness2_status` 接受可选 `runs_root`。

运行结果在 `runs_root/` 下：

```
runs/
├── base/<文本摘要>/AGENTS.md             base harness（按 AGENTS.md 的内容寻址，共用 runs_root 的 job 不会互相覆盖）
├── executions/task-dsh-agg1/<task>/<label>/  每次 rollout 的工作区副本、stream.jsonl、answer.md、deliverables.json、done.json
├── runs/task-dsh-agg1/<task>/summary.json    汇总（modes / selections / errors）
│                        └── harnesses/<label>/  各步产出的 harness 树
└── library/<mode>/                      按 domain 沉淀的 harness 库
```

## 把判定接进循环（可选，`verifier`）

原版方法**刻意不接触 ground truth**：`core.judge` 只在选优提交之后才运行，`core.context` 会拒绝任何
带有评分输出的证据树，proposer 的任务说明里明写「There is no rubric … do not try to work out "what the
grader wants"」。这在论文的场景里是对的，但对「模型自己看不出自己做错了」的失败无能为力：proposer 看到
一条 agent 自认为已经完成的 rollout，只会回答 KEEP_BASE。

job 里给出 `verifier` 后，适配层在该 job 上偏离这一点（`upstream/` 仍然一个文件都不改）：

| 字段 | 作用 |
|---|---|
| `verifier` | 一个 grader `.py` 文件的绝对路径，约定同 harness2-bench：定义 `grade(workspace: Path) -> dict`，至少含 `passed`（布尔），可含 `failed`（字符串列表）、`notes`（字符串列表） |
| `verify_timeout` | 每次 rollout 后判定的最长秒数，默认 180 |
| `verifier_hint` | `true` 时在任务说明里告诉 proposer verifier 源码的位置，允许它**只读不运行**，用来弄懂一条拒绝 |
| `anchors` | 同 domain 更早的任务里 base rollout 已被接受的那一些：一个列表，或一个 JSON 文件（列表，或 `{"anchors": [...]}`）的路径；每项含 `task_id`、`task`（题面），可含 `workspace`、`verifier`、`base_accepted`、`base_passes`（base 通过过几次）、`tags`（它考察的约束与取值，闸门优先覆盖稀有的） |
| `anchor_limit` | 采用前在最近的几个 anchor 上复验，默认 3，0 表示全部 |
| `anchor_min_passes` | 优先用 base 至少通过过这么多次的 anchor 做闸门，默认 3；没有这样的 anchor 时才用全部 |

它做了五件事：

1. **每次 rollout 结束后判定一次**，在子进程里运行（`python -I`，带超时），结果存为 run 目录下的
   `verification.json`。grader 崩溃或超时记为 UNKNOWN，绝不会算成通过或失败，也不会让 rollout 作废。
2. **proposer 看得到判定**：`[VERIFICATION]` 块写在每条轨迹的开头（base 与候选 rollout 都有）；
   任务说明里的 `# WHAT YOU DO NOT HAVE` 被换成 `# VERIFICATION RESULTS`（含逐条汇总）。改写发生在
   原版 `Proposer.call` 计算缓存指纹之前，所以有无判定的调用不会共用缓存。
3. **采用以接受为前提**：k=1 时 final 的 rollout 被拒绝就保留 base harness；k≥2 时 selector 只在
   被接受的 final 之间选，一个都没被接受则保留 base（`chosen_label="base"`）。
4. **采用前过回归闸门**：一条在本题上学到的规则不能悄悄弄坏更早的任务。final 被接受后，候选 harness
   会在 `anchor_limit` 个 anchor 上各跑一次。选哪些 anchor：anchor 可以带 `tags`（它考察的约束，以及规则可能
   被写死的取值，如 `multiple_sections:SECTION`），闸门优先覆盖**稀有**的 tag（把标记拼写写死成 `Section` 的
   harness，在三个都用 `Section` 的 anchor 上是看不出来的），平局取最新的；不带 `tags` 时取最近的几个。这类任务本身有随机性（同一个 harness 一次过、一次
   不过），所以单次失败不算回归：候选在某个 anchor 上失败后要**再失败一次**，并且 base harness 在同一
   anchor 上**连续通过两次**，才判定为回归并保留 base（过程写进 `why`）。anchor 优先取 base 每次
   都通过的（`anchor_min_passes`）——第一版单次复验的闸门，在第一个任务上就被随机失败拦下了一个
   合格的 harness。
5. **`score()` 有返回值**：原版 `core.judge` 的格式，可直接用于运行后的统计。

不设 `verifier` 时，以上都不发生：轨迹没有判定块，任务说明逐字节保持原样，`score()` 仍返回 `None`。

两条防线：verifier 不会进入任何执行工作区；harness 里一旦出现 verifier 的路径或文件名，
`validate_tree` 就拒绝该提案并把原因作为重试反馈交还 proposer。**Proposer 仍然没有参考答案**，
它只知道交付物是否被接受。

运行结果里多一张 `verification` 表（每个 rollout 的 `passed` / `failed`）。注意任务自身的难度：base
本来就全过的任务，闭环里同样没有东西可修。

适配层测试（35 项，不调模型）：`.venv\Scripts\python.exe -m unittest discover -s tests -t .`

## 配置（`cordis.patch.yml` 的 `config`）

| 键 | 默认 | 说明 |
|---|---|---|
| `python` | 插件内 `.venv\Scripts\python.exe` | 跑 `harness2_dsh.cli` 的解释器（需 Python 3.12） |
| `dshCli` | 空（自动探测：DSH 可执行文件同级的 `resources\runtime\cli\bin\dsh.cmd`、`DSH_CLI` 环境变量、`PATH`） | DSH CLI 路径 |
| `dshProfile` | `harness2` | harness2 会话用的 DSH profile |
| `runsRoot` | `~/.dsh/harness2/runs` | 运行与 harness 库根目录 |
| `defaultMode` | `parallel` | 默认调度模式 |
| `defaultK` | `1` | 默认 rollout 数 |
| `defaultTimeout` | `1800` | 默认单次 rollout 超时（秒） |

## 已知边界

- **没有改原版代码**。Windows 兼容全部在 `harness2_dsh/win_compat.py` 的猴子补丁里：
  `fcntl.flock` 垫片 + `read_tree` / `write_tree` 的路径分隔符统一（原版用 `str(relative_to)`，
  在 Windows 上是 `\`，会与 `SurfaceSpec` 里的 `/` 模式失配）。带 `verifier` 的 job 另有两处运行时钩子，
  同样不改上游文件：`DshProposer.call` 在交给原版 `Proposer.call` 之前改写任务说明；
  `verifier.install_selection_guard` 包装 `core.selection.run_selection` / `trivial_selection`
  （只在该 job 所在的进程内有效）。用原版自带测试在 Windows 上跑：
  44 passed / 44 failed / 1 skipped，失败项全部属于 `jobbench` / `lab` / `runner_seed` 三个 benchmark
  测试（不在本次移植范围，核心方法相关测试全部通过）。
- DSH 工作区级可编辑面只有 `AGENTS.md`、`.agents/skills` 与 `scripts`；原版的 `sub_agents/`、hooks 在此 surface 上被拒绝/不存在。
- 没有自动 judge：不带 `verifier` 时 `DshTaskAdapter.score()` 返回 `None`，选优靠原版 selection prompt（由模型盲评）。带 `verifier` 时判定会进入 proposer 与选优，见上文「把判定接进循环」。
- 每次模型会话都是完整 DSH 会话，会把基础系统提示一起带进去，因此 token 消耗按"会话数 × 基础上下文"估算。
- 兼容性：在 Windows 11 + DSH 0.3.0-rc.4 与 DSH 0.4.0-alpha.1 上实测（0.4.0-alpha.1 验证了 `dsh plugin add` 安装、bundle patch 生效和 `harness2_status` 工具调用）；POSIX 上 `win_compat` 自动跳过（no-op），但未实测。

## 致谢与许可

- 原版 Harness²：[`google-research/harness2`](https://github.com/google-research/harness2)，Copyright Google LLC，**Apache License 2.0**（`upstream/` 为 commit `68688175` 的原样拷贝，含原版 `LICENSE`）。原版不是 MIT 协议，所以本仓库同样沿用 Apache-2.0。
- 官方 IFEval 检查器：[`google-research/google-research`](https://github.com/google-research/google-research/tree/master/instruction_following_eval) 的 `instruction_following_eval/`，Copyright Google Research Authors，**Apache License 2.0**；原样放在 `experiments/instruction_following_eval/`，只用来给任务判分。
- 本仓库新增的适配层（`harness2_dsh/`、`index.js` 等）、`ifevalx/` 脚本与生成的任务同样以 Apache-2.0 发布，详见 `LICENSE` 与 `NOTICE`。`experiments/` 与 `docs/` 不在插件包的 `files` 列表里，装插件时不会被带上。
- 欢迎提 Issue 和 PR，见 `CONTRIBUTING.md`。