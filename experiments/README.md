# experiments/：实验台

围绕根目录那套 Harness² × DSH 适配层做的全部实验材料：任务、评分器、运行脚本、产出的 harness，
以及 12 轮实验的原始证据。结论先行：

- **原版 Harness² 在这些任务上没有带来提升。** 它的方法刻意不接触评分器，proposer 看到的是一条 agent
  自认为完成的 rollout，于是只会回答 `KEEP_BASE`；凡是出现过的「提升」，要么来自对模糊 SPEC 的不同解读
  （第 7 轮澄清后消失），要么任务本身 base 就全过。
- **把评分器的判定接进循环之后**（适配层可选的 `verifier`），闭环能自动修掉模型自己察觉不到的稳定失败
  （第 11 轮），学到的规则也能迁移到没见过的任务上：第 12 轮里，训练 1 个任务后采用的 harness 在 30 道
  held-out 题上是 92%，base 是 69%。
- **但闭环也会过度泛化，回归闸门只能拦住 anchor 覆盖到的部分**：继续训练到 8 个采用之后，一条把分节标记
  拼写写死的规则让 held-out 退到 84%，而 3 个 anchor 恰好都没覆盖到那种拼写。
- 这不是「benchmark 普遍提升」的证明：IFEval 整体 base 本就约 97–98%，没有空间；第 12 轮用的是本项目
  自己生成的多约束任务族。逐轮的限定条件写在 [`../docs/harness2-goal-progress.md`](../docs/harness2-goal-progress.md)。

## 目录

| 路径 | 内容 |
|---|---|
| `tasks/` | 204 个任务目录。约定：`task.md`（题面）、`workspace/`（每次 rollout 复制的工作区）、`grader.py`（定义 `grade(workspace) -> dict`，至少含 `passed`；在 workspace 之外，模型看不到） |
| `instruction_following_eval/` | 官方 IFEval 检查器，未改动（来源见 `../NOTICE`） |
| `ifeval-input.jsonl`、`ifeval-screen*-selection.json` | 官方 541 题与各次抽样的结果 |
| `bench.py` | 第 1–11 轮用的脚本：`grade` / `baseline` / `evaluate` |
| `ifevalx/` | 第 12 轮的 ifeval-x 任务族：`generate.py`（生成）、`run.py`（筛选 / 训练）、`solvable.py`（可满足性验证）、`compare.py`（对比分析） |
| `harnesses/` | 各轮闭环采用或手写的 harness（`AGENTS.md` + `.agents/skills/` + `scripts/`） |
| `runs/` | 每一轮的原始证据，索引见 [`runs/README.md`](runs/README.md) |

## 任务

**自写任务**（确定性 grader，隐藏用例）

| 任务 | 要求 | base 通过率 | 用途 |
|---|---|---|---|
| `inventory-audit` | 按 POLICY.md 处理库存调整，产出严格 JSON 与两个文本 | 1/1 | 第 1 轮热身 |
| `csv-normalizer`、`csv-normalizer-clarified` | 按 SPEC 实现 `normalize.py`；grader v1 6 个用例，v2 11 个（含表头前空行、全空字段行、科学计数法、29 位小数） | v2：0/6；澄清 SPEC 后 3/3 | 第 1–3、5、7 轮 |
| `jsonl-rollup` | 解析 JSONL 事件、时区归一化、Decimal 半进、tags 合并 | 3/3 | 第 2 轮 held-out |
| `release-audit` | 写可复用的 `audit.py` 并产出 `out/` 下四个文件 | 3/3（两次无效运行见日志） | 第 4 轮 |
| `tokenstats` | Unicode 规范化后的词频统计 | 1/1 | 第 6 轮 |

**IFEval 子集**：88 个 `ifeval-*` 任务（目录名里的数字是官方数据集的行号），答案写到 `answer.md`，grader
直接调用官方 strict / loose checker。其中 `ifeval-181`、`ifeval-1954` 是稳定复现的 base 失败，也是第 8–11
轮的主角。`ifeval-1122`、`ifeval-2180`、`ifeval-3369` 是官方检查器缺陷或自相矛盾的题，记为无效。

**ifeval-x**（第 12 轮）：一道题 = 一个开放式写作提示 + 同时成立的 k 条约束，约束取自官方 IFEval 的指令类，
由官方 strict checker 判分。

| 划分 | 题数 | 生成参数 | 用途 |
|---|---|---|---|
| `xcal-*` | 40 | `--profile mixed --k 2,3,4,5,6`，seed 100，题面下标 0–14 | 第一轮校准（生成器早期版本，早于下文的槽位重构，现版本无法复现；任务以数据形式保留） |
| `xtr-*` | 40 | `--profile hard --k 10`；01–20 用 seed 200、题面下标 16–30，21–40 用 seed 240（`--start 21`）、题面下标 16–29 | 训练 |
| `xte-*` | 30 | `--profile hard --k 10`，seed 300，题面下标 32–46 | held-out |

三组的题面互不重叠。`--questions a-b` 是 Python 切片语义（`QUESTIONS[a:b]`，不含 b）。

## 怎么跑

前置条件与插件相同（根目录 README 的「安装」：插件的 `.venv`、DSH 的隔离 headless profile `harness2`），
另外装检查器依赖和分词数据：

```powershell
.venv\Scripts\pip install -r experiments\instruction_following_eval\requirements.txt   # absl 即 PyPI 的 absl-py
.venv\Scripts\python -c "import nltk; nltk.download('punkt')"
```

在本仓库里 `experiments/` 的上一级就是插件，脚本会自己找到 `harness2_dsh/`；放在别处时用环境变量
`HARNESS2_DSH_ROOT` 指过去。DSH CLI 不在 `D:\dsh\...` 时用 `HARNESS2_DSH_CLI`，或留给适配器自己找。

```powershell
# 第 1–11 轮的脚本
python experiments\bench.py baseline  experiments\tasks\ifeval-1954 --label base
python experiments\bench.py evaluate  experiments\tasks\ifeval-1954 --harness-dir experiments\harnesses\ifeval-1954-closedloop-a3-agg1 --repeats 4

# ifeval-x
python experiments\ifevalx\generate.py --set te --count 30 --seed 300 --k 10 --questions 32-47 --profile hard
python experiments\ifevalx\run.py screen --tasks "xte-*" --repeats 3 --harness base --label base --out <工作目录> --workers 3
python experiments\ifevalx\solvable.py --tasks "xte-*" --work <工作目录>
python experiments\ifevalx\run.py train --tasks "xtr-*" --work <工作目录> --screen-results <筛选结果>\results.jsonl --solvable <oracle 目录>\solvable.jsonl --recheck 2
python experiments\ifevalx\compare.py --results <结果>\results.jsonl --pool base,base2=base --labels base,final
```

工作目录、`runs_root` 和 verifier 都应放在 `%TEMP%` 这类远离 `tasks/` 的地方：第 4 轮出过一次 staging 离任务
目录太近、模型顺着路径读到 grader 的事故。`bench.py`、`run.py`、`solvable.py` 的输出目录都这么用。
第 12 轮实际执行的命令逐条记在 [`runs/ifevalx-round12/README.md`](runs/ifevalx-round12/README.md)。

## 各轮一句话

| 轮次 | 做了什么 | 结论 |
|---|---|---|
| 1 | 搭 `bench.py`；`csv-normalizer` base 筛选；第一次闭环 | base 3/4；样本太小 |
| 2 | held-out `jsonl-rollup`；k=2 | 两个任务 base 都过；发现 4 个 v1 grader 没覆盖的边界 |
| 3 | grader v2 + 全新复验 | base 0/3，agg2 3/3；边界是事后加的 |
| 4 | 更长的 `release-audit` | 两次无效运行（fixture、grader 泄漏）；修好后 base 3/3 |
| 5 | 扩 v2 样本 | base 0/6，agg2 6/6 |
| 6 | `tokenstats` + IFEval 30 题 | 都太容易；`ifeval-1122` 是官方检查器缺陷 |
| 7 | 把 4 条边界写进 SPEC | base 3/3，agg2 3/3：**提升来自措辞歧义** |
| 8 | IFEval 难子集 58 题 | 定位 `ifeval-181`、`ifeval-1954` |
| 9 | 扩样 181；1954 上闭环全是 `KEEP_BASE`；手写规则写进默认 base | 只有「低层格式核对」这一处修复是明确的 |
| 10 | 新默认 base 的回归 | 4/4 |
| 11 | 适配层加 `verifier`，判定进循环 | `ifeval-1954` 从 0/6 到 6/6；a1 在 `ifeval-3434` 上出过回归，改任务说明后的 a3 未再出现 |
| 12 | ifeval-x 任务族、回归闸门、训练 + held-out | 见下文 |

## 第 12 轮：ifeval-x，训练 + held-out

### 为什么要一个新任务族

第 11 轮的结论只覆盖一个任务：IFEval 整体 base 约 97–98%，没有提升空间；每个任务各用各的 domain，
harness 库不积累；也没有 held-out。这一轮要三样东西：base 通过率落在 40–70% 的同族任务、训练 / held-out
划分、以及采用新 harness 之前的回归闸门。

### 任务族怎么设计，怎么保证有解

`generate.py` 从 14 个「槽位」里抽 k 个，每个槽位放一类约束（词数、句数、禁用词、字母频次、段首词、
结尾短语、附言、项目符号、高亮、分节、标题或引号、大小写、占位符、逗号）。规则：

- **互斥的指令共用一个槽位**（官方冲突表禁止同时出现的：分节 × 高亮、标题 × 引号、段落数 × 句子数等），
  所以按槽位抽取天然无冲突，k=10 也抽得出来。
- **数值约束留在一段这样长的文字能容纳的范围内**：词数上限要够其它约束用，字母下限不低于自然频率，
  禁用词不得是别的约束要求的词或题面里的词。
- **两条取舍**，都是从校准集的失败里学到的：
  - 不用「全部大写」这条约束。它的检查器还让 langdetect 判语言，而全大写文本有时被判成德语之类——
    写作者无法预见也无法修正。
  - 不让「全小写」和分节标记同时出现（`Section` 首字母必须大写，是真矛盾）；「全大写单词数有上限」时
    标记改写成 `Section`；项目符号和高亮不同时出现（`*` 会让两者的计数互相干扰）。
- `--profile hard` 把计数取值拉向自然值（例如 250–400 词的下限、4–8 次的关键词下限、"全大写单词少于 1 个"），
  并让大小写规则和必带的标记（结尾短语、`P.S.`、分节标记）撞在一起——失败几乎都出在这里。

两轮校准（`runs/ifevalx-round12/cal-*`）：mixed 档 k=2–6 时 base 37/40（92%），没有空间；hard 档 k=7/9/11 时
26/39（67%），其中 3 道是生成器当时的矛盾组合、1 道是 langdetect 误判、2 道是符号 × 高亮，修正规则后进入
正式划分。

**可满足性**：`solvable.py` 给一个 solver agent 配上官方检查器脚本（`scripts/check.py`，逐条打印 PASS/FAIL 和
测得的数值），让它在 25 轮内改到全部通过。70 道题（train 40 + held-out 30）**都在第一次尝试就解出**，见证答案在
`runs/ifevalx-round12/oracle/witnesses/`。solver 只用于这一步预筛，训练和评测用的任何 harness 都没见过检查器。

### 协议

1. **base 筛选**：train 每题 1 次，held-out 每题 3 次 × 2 轮。
2. **anchor**：base 通过的 train 任务。先让 base 在每个 anchor 上再跑 2 次，只有三次全过的才拿来做闸门
   （31 个里 27 个）。
3. **训练**：base 失败的 train 任务按顺序进闭环（k=1、parallel、`verifier` = 任务的 grader、同一 domain
   `ifevalx-train`，harness 库逐任务积累）。
4. **采用前过回归闸门**：final 被接受后，候选 harness 在最近 3 个可靠 anchor 上各跑一次；候选在某个 anchor
   上失败后要**再失败一次**，并且 base 在同一 anchor 上**连续通过两次**，才算回归并保留 base。
5. **held-out**：训练结束后，拿最后采用的 harness 在 `xte` 上跑 3 次，与 base 的 6 次比较；差值的置信区间
   按任务做聚类自助法（同一题的重复 rollout 不独立）。

第 4 步的第一版是「候选在 anchor 上失败一次、且 base 在同一 anchor 上通过一次就算回归」。它在第一个任务上就
把一个合格的 harness 拦下了：这类任务本身有 15–30% 的随机失败率，单次 rollout 分不清回归和运气。上面的
「失败重复确认 + 可靠 anchor」是据此改的；被拦下的那次运行留在 `runs/ifevalx-round12/gate-v1-aborted/`。

### 结果

**训练**（9 个闭环任务，共 110 分钟）

| 任务 | base1 | inv1 / dom1 / agg1 | 闸门 | 结果 |
|---|---|---|---|---|
| xtr-02 | REJECTED | 3/3 ACCEPTED | 通过 | 采用 |
| xtr-09 | REJECTED | 3/3 ACCEPTED | 通过 | 采用 |
| xtr-10 | ACCEPTED（筛选时是失败） | dom1 REJECTED（结尾短语），其余 ACCEPTED | 通过 | 采用 |
| xtr-16 | REJECTED | 3/3 ACCEPTED | 通过 | 采用 |
| xtr-19 | REJECTED | 3/3 ACCEPTED | 通过 | 采用 |
| xtr-34 | REJECTED | 3/3 ACCEPTED | 通过 | 采用 |
| xtr-37 | REJECTED | 3/3 ACCEPTED | **回归**：候选在 anchor xtr-27 上两次失败，base 两次通过 | 保留 base |
| xtr-38 | REJECTED | 3/3 ACCEPTED | 通过 | 采用 |
| xtr-40 | REJECTED | 3/3 ACCEPTED | 通过 | 采用 |

采用的 harness 都是同一个样子：`AGENTS.md` 加一段「文本受约束时先读 `constrained-writing` skill、交付前跑它的
自检脚本」，加一个 skill（把每条约束变成一条机械检查，并写明互相抵触时怎么同时满足），加一个自检脚本。
xtr-37 被拦下的那一个是把本题的事实（标记是 `SECTION 1`、`SECTION 2`，正好两个）写成了规则。

**held-out**（`xte` 30 题；训练和闸门都没见过）

| 臂 | 重复 | 通过 rollout | 通过率 | 相对 base（逐任务平均） | 95% 区间 | 变好 / 变差 / 不变 |
|---|---|---|---|---|---|---|
| base | 6 | 124/180 | 68.9% | — | — | — |
| 只学 1 个训练任务 | 3 | 83/90 | 92.2% | +23.3 | +10.6 ～ +36.7 | 13 / 1 / 16 |
| 最终 harness（8 个采用之后） | 3 | 76/90 | 84.4% | +15.6 | −3.3 ～ +34.4 | 12 / 5 / 13 |

区间是按任务聚类的自助法。base 的两轮分别是 71.1% 和 66.7%（相差 −4.4，区间 −14.4 ～ +4.4），是噪声的标尺。

三点读法：

1. **判定进循环学到的规则能迁移。** 第一个训练任务之后采用的 harness，把 9 道没见过的题从不到满分修到 3/3，
   另外 4 道部分改善。它学到的其实只有两条：全小写时结尾短语也要小写（`thanks for reading.`），结尾短语只留
   一个句点；外加一个把每条约束变成机械检查的 skill。held-out 上 base 的失败有三分之一出在这里。
2. **过度泛化会在 held-out 上暴露，也会被后续任务修正。** 第一个 harness 把规则写成了「结尾短语后面不能再有
   任何东西」，于是在「引号包裹 + 结尾短语」的题上把短语写到了闭引号外面（xte-10 从 3/3 到 1/3）。第 3 个训练
   任务正好是这个组合，同一轮里 dom1 被拒、agg1 改成「短语在引号内，闭引号跟在短语之后」；最终 harness 在这
   两道题上是 3/3。
3. **继续积累反而丢分，丢在一个盲区上。** 最终 harness 的 14 次失败里 12 次是分节检查，全部出在要求把标记写成
   `SECTION` 的 5 道题上：

   | 题目要求的分节标记 | 题数 | base | 只学 1 个任务 | 最终 harness |
   |---|---|---|---|---|
   | 无分节 | 11 | 49/78 = 63% | 38/39 = 97% | 39/39 = 100% |
   | `Section` | 14 | 48/72 = 67% | 30/36 = 83% | 34/36 = 94% |
   | `SECTION` | 5 | 27/30 = 90% | 15/15 = 100% | 3/15 = 20% |

   skill 从第 2 个训练任务起就把 `Section 1` 这种拼写照抄进了规则，而检查器对标记大小写敏感。闸门没拦住，
   因为 3 个 anchor 全是 `Section` 拼写：闸门只保护 anchor 覆盖到的特征。

### 之后改了什么（2026-12-27，只过了单元测试，没有重跑训练）

- **闸门的 anchor 改为按稀有特征选取**：anchor 带 `tags`（考察的约束与取值，如 `multiple_sections:SECTION`），
  优先覆盖稀有的 tag。用本轮真实的 anchor 回放，最后一次采用会选到 xtr-04、xtr-20、xtr-21，其中 xtr-20 正是
  `SECTION` 拼写。
- **任务说明加了一条**：规则写的是这一类任务该怎么做，不是本题的取值；拼写、标记、数量照任务自己的题面。

这两处能否真的拦住那类回归，要再跑一次训练才知道。

### 局限

- **回归闸门不够（实验时）。** 它挡住了一个方向的过度泛化（把 `SECTION` 写死），漏掉了另一个方向。anchor 应按约束类型和
  取值分层选取，而不是取「最近的几个 base 通过的任务」；这是下一步最该改的地方。
- **harness 不该把单题事实写成规则（实验时）。** 当时的任务说明只要求「一条规则不得压倒任务的其它约束」，没有要求
  「照题面给的拼写和数量写，不要照抄本题的值」。
- 样本：30 道 held-out 题一次训练、一个任务族；+23 个点的区间下沿是 +10.6。训练只按一个顺序跑过一遍；
  第二版闸门的误拦率没有实测（8 个采用里 0 个被误拦，1 个是真回归）。
- 任务族是合成的：k=10 条约束的写作题，失败几乎全在大小写与必带标记的作用域上。它说明的是闭环能学到并迁移
  一类程序性规则，不是在公开 benchmark 上涨了多少分。
