# Harness² × DeepSeek-V4.1-Flash 本地实验进度

目标：验证 Harness² 能否把 DeepSeek-V4.1-Flash（DSH 的 `deepseek-account/deepseek-flash` 路由）的
benchmark 表现真正提高。实验代码和记录都在 `E:\agent\harness2-bench`。

## Round 1（2026-12-26）：搭基础设施 + 找到真 base 失败

### 基础设施

- `E:\agent\harness2-bench\bench.py`
  - `grade <task_dir> <workspace>`：运行任务的确定性 grader。
  - `baseline <task_dir> --label ...`：用默认 base harness 跑一次并打分。
  - `evaluate <task_dir> --harness-dir ... --repeats N`：用指定 harness 重复跑并打分。
- 任务目录格式：`task.md`、`workspace/`、`grader.py`（grader 位于 workspace 外，模型看不到）。
- 所有 run 的输出在 `E:\agent\harness2-bench\runs\`。使用 `harness2` headless profile，
  也就是隔离的 `harness2` profile（无 clarify/push），模型 `deepseek-account/deepseek-flash`。

### 任务 1：inventory-audit（简单基线任务）

- `E:\agent\harness2-bench\tasks\inventory-audit`
- 要求按 POLICY.md 处理库存调整、重复 adjustment、停用 SKU、阈值状态、严格 JSON + 两个文本产物。
- base 1/1 通过（20.7s）。太简单，未用于 Harness2。

### 任务 2：csv-normalizer（隐藏测试编码任务）

- `E:\agent\harness2-bench\tasks\csv-normalizer`
- 任务：按 SPEC.md 实现 `normalize.py`；grader 有 6 个隐藏 CSV 用例。
- Base 筛选（默认 base harness）：
  - r1 **FAIL**：normalize.py 用 `.format` 修 JSON 字符串时未转义 `{}`，运行就 `KeyError: '"id"'`；
    grader 8 项里 5 个用例全挂。
  - r2 PASS（47.3s） r3 PASS（55.2s） r4 PASS（47.0s） -> 3/4 = 75%。
  - 记录：`E:\agent\harness2-bench\runs\screening\results\csv-normalizer-base-r*.json`
  - r1 的旧记录已按修正后的 grader（忽略 adapter 注入的 AGENTS.md/TASK.md 等 harness 文件）重打分。

### Harness2：csv-normalizer，k=1，parallel（默认 base）

- 调用 `harness2_refine`，workspace 指向 `...\tasks\csv-normalizer\workspace`，
  domain `local-bench-normalizer`，task_id `csv-normalizer`，timeout 300。
- 用时 699.1s；`ok: true`, `errors: []`，R=4 P=3。
- 结果（用本地 grader 打分）：
  - base1 PASS（注意：这次抽样的 base 是成功的，r1 的失败是另一次抽样）
  - inv1 PASS，dom1 PASS，agg1 PASS
  - chosen_label=agg1，chosen_tree_is_base=false，harness fingerprint `140727207534e1e8`
  - summary: `C:\Users\<user>\.dsh\harness2\runs\runs\task-dsh-agg1\csv-normalizer\summary.json`
- 采用的 harness 已复制到 `E:\agent\harness2-bench\harnesses\csv-normalizer-agg1`：
  - AGENTS.md（454B）加 `.agents/skills/spec-implementation/SKILL.md`
    （7306B，含 CSV-normalizer 的具体规则）+ `scripts/selftest.py`（11135B）
  - 这个 skill 包含不少本任务专属的 SPEC 事实，属于任务级 harness，不能直接当作跨任务泛化结论。

### 新鲜评估（用采用的 agg1 harness 再跑 4 次）

- `bench.py evaluate ... --repeats 4` -> **4/4 PASS**，每次 73.0 / 80.8 / 76.3 / 50.5s
- summary：`E:\agent\harness2-bench\runs\eval-csv-agg1\summary-eval-agg1.json`
- 合并样本：base（4/5 = 80%） vs refined（7/7 = 100%，3 次初始 rollout + 4 次重跑）。
  样本太小，Fisher exact p≈1.0，**还不能称为统计显著的 benchmark 提升**。
  但已经出现“真实 base 失败（r1 KeyError）→ Harness2 产生并采用新 harness → 通过的对照”的完整素材。

## 下一步

1. 为同一 spec-family 做 1–2 个 **held-out** 任务，用新任务上 base 与 adopted harness 的通过率比较，
   检验是否只是过拟合 csv-normalizer 的 SPEC（很可能技能里写死了 task 事实）。
2. 做一个更长的多交付物任务，跑 base 与 Harness2（可能需要 k=2），看是否会出现可复现的 base 失败。
3. 若 adopted harness 只对同任务有效，考虑改项目代码：让 Harness2 生成的 skill/经验更通用、
   去掉 task-specific 事实，或在更硬的 hidden tests 上反复验证。
4. 记录每次运行的 wall time、通过率、grader failed、chosen tree 和 harness 指纹。

## Round 2（2026-12-26）：held-out 任务 + k=2

### 新 held-out 任务：jsonl-rollup

- 目录 `E:\agent\harness2-bench\tasks\jsonl-rollup`，与 csv-normalizer 同属“隐藏测试的 SPEC 实现”族：
  解析 JSONL 事件、时区归一化、重复 id、Decimal half-up、tags 合并等；grader 有 5 个隐藏 case
  （cases.json）。
- **base**：3/3 PASS（53.4s / 48.0s / 67.5s），记录在
  `...\runs\screening\results\jsonl-rollup-base-rollup-r*.json`。
- **迁移测试**：把 csv-normalizer 的 adopted harness `csv-normalizer-agg1` 直接拿来跑
  jsonl-rollup，2/2 PASS（64.1s / 65.3s）。结论：未导致退化，但没看出迁移增益；
  两个任务 base 本来都成功。summary `...\runs\eval-transfer-rollup\summary-transfer-rollup.json`。

### csv-normalizer，k=2（parallel）

- `harness2_refine` task_id `csv-normalizer-k2`，domain `local-bench-normalizer-k2`，timeout 300，
  **wall 1094.7s（约 18 分钟）**，`ok: true`, `errors: []`；R=8、P=6。
- 9 个阶段/候选：base1 base2 inv1 dom1 inv2 dom2 agg1 agg2；chosen agg2（匿名 B），
  harness fingerprint `61e9ae87f0346ca1`，summary：
  `C:\Users\<user>\.dsh\harness2\runs\runs\task-dsh-agg2\csv-normalizer-k2\summary.json`
- chosen agg2 含 `.agents/skills/spec-conformance-check/SKILL.md` (7390B) +
  `scripts/spec_check.py` (11087B)；已复制到
  `E:\agent\harness2-bench\harnesses\csv-normalizer-k2-agg2`。
- **原来的 grader v1：8/8 全部 PASS**（2 base + 6 candidates）。所以原 grader 区分不出来，
  不能拿这轮说提升。
- 读轨迹后发现 4 个 spec 边界没被 v1 grader 覆盖，做了 edge probe（只是直接运行交付的
  normalize.py，不是新 rollout）：
  | 边界 | base1 | base2 | inv1 | dom1 | inv2 | dom2 | agg1 | agg2 |
  |---|---|---|---|---|---|---|---|---|
  | 表头前有空行 | FAIL | OK | FAIL | FAIL | OK | OK | OK | OK |
  | `,,,,` 行应算 invalid | FAIL | OK | OK | OK | OK | OK | OK | OK |
  | 29 位大数 Decimal 不崩 | FAIL | FAIL | OK | OK | OK | OK | OK | OK |
  | exponent `1e3` | FAIL | OK | OK | OK | OK | OK | OK | OK |
  - 全部 4 项都通过：base 0/2；候选 3/6（inv2、agg1、agg2）；chosen finals agg1+agg2 都 4/4。 
  - 数据保存在 `E:\agent\harness2-bench\runs\analysis-csv-normalizer-k2.json`。这些边界是
    post-hoc 按 SPEC 推出来的，需要变成正式 grader v2 并重新抽样验证，不能遮掩这一点。
- 观察：k=2 让模型自己写出了更细的 checker（leading blank、大 Decimal 等），agg2 的 4 个边界都过；
  base 两次都有至少一个大数问题。

### Round 2 下一步（Round 3 开始）

1. 把 `leadblank`、`commarow`、`huge`、`exponent` 变成正式 `grader_v2.py`（保留 v1 结果），
   再跑几组 **fresh** 的 base vs agg2 对比。
2. 写清 SPEC 的歧义（空白行、指数、有限十进制范围），避免“事后挪门柱”。
3. 做“更长任务”：多交付物或更多步骤（当前 csv-normalizer/jsonl-rollup 只有 1 个 .py 产物）。
4. 仍没改项目代码；若后续需要，再改 `harness2_dsh` 让经验/skill 定义更通用。

## Round 3（2026-12-26）：正式 grader v2 + fresh 复验

- 保留原 grader：`tasks\csv-normalizer\grader_v1.py`
- 现在 `tasks\csv-normalizer\grader.py` 是 **grader v2**：在 v1 的 6 个 case 上增加
  `RAW_CASES`（表头前空行、`,,,,` 空字段行、`1e3` 指数）+ 1 个 29 位大数 Decimal 用例
  （用 `parse_float=Decimal` 精确比较）。共 11 个 checks（含文件存在/无多余文件）。
- 用 v2 重打已有 rollout：
  - k=1 pilot：base1 FAIL（leading blank），inv1 FAIL（leading blank + huge），dom1 PASS，agg1 PASS
  - k=2 pilot：base1 FAIL（4 项挂），base2 FAIL（huge），inv1 FAIL（blank），dom1 FAIL（blank），
    inv2 PASS，dom2 FAIL（huge），agg1 PASS，agg2 PASS
  - 汇总 `E:\agent\harness2-bench\runs\v2-summary.json`
- **Fresh v2 复验**（全新的 rollout，不是重打分）：
  - base（3 次）：**0/3 PASS**。失败点：
    - r1：comma-only + exponent
    - r2：leading blank + exponent + huge
    - r3：comma-only + exponent
    用时 76.2 / 39.1 / 47.0s
  - k=2 adopted harness `csv-normalizer-k2-agg2`（3 次）：**3/3 PASS**（39.7 / 77.4 / 61.8s）
  - 记录：`...\runs\eval-v2-base\results\*.json`、`...\runs\eval-v2-agg2\results\*.json`
    和 `...\runs\eval-v2-agg2\summary-v2-agg2.json`
- 合并 v2 口径：base 0/5（k2 pilot 2 次 + fresh 3 次），agg2 4/4（pilot 1 次 + fresh 3 次）。
  小样本仍然不能大吹；且 v2 的 4 个边界是 **pilot 之后 post-hoc 加的**，虽然后来 fresh 复验
  独立于新增测试，但需要在报告里明确标注，不能叫预注册 benchmark。
- 意义：这是第一次出现“同一 grader、全新采样下 base 0/3 vs adopted harness 3/3”的方向性证据，
  值得继续做更大样本和更长任务。

### Round 3 下一步（Round 4 开始）

1. 可选：再做 2–3 次 fresh base / agg2 增大样本（v2 口径）。
2. 做真正的更长任务（多交付物、多步骤）；看 base 失败与 Harness2 修复是否可复现。
3. 把 v2 的边界写回 spec 澄清版，做一个“无歧义”的 held-out benchmark；避免用模糊措辞。
4. 检查是否需要在项目代码里改经验生成（例如阻止 task-specific 规则过拟合到 skill）。

## Round 4（2026-12-26）：更长的多交付物任务 release-audit

### 新任务

`E:\agent\harness2-bench\tasks\release-audit`：读 RELEASE_POLICY.md，写可复用的 `audit.py`，
并产出 `out/manifest.json`、`out/checksums.sha256`、`out/exclusions.txt`、`out/report.md`。
grader 有 14 个 checks（包括用 audit.py 在另一 root 重跑、源文件未被修改、无多余文件）。

### 踩到的两个坑（旧结果全部作废）

1. **上游 adapter 会忽略 `__pycache__`**：DshTaskAdapter 的 `_IGNORE` 包含 `__pycache__`，
   所以最初放在 `src/__pycache__/engine.cpython-312.pyc` 的 cache fixture 在 rollout 工作区
   根本不存在，导致所有 rollout (包括 Harness2 k=1) 都少一个 exclusion、report 数字也不对。
   改成 `src/legacy_build/engine.pyc` 后才保住 cache 规则。
2. **DSH 的 fs sandbox 只限写不限读**：一次把 runs_root 放在 `E:\agent\harness2-bench\runs\...`
   的 baseline 运行中，模型顺着路径找到了 `tasks\release-audit\grader.py` 和旧的结果 JSON
   （还用了 hashify.net 算 sha），所以该次结果完全无效。之后把 runs_root 改到
   `%TEMP%\h2eval\...`（路径不暴露 harness2-bench），并扫描 stream.jsonl 确认没有
   grader/expected/docs 的访问。**以后 benchmark run 不要把 staging 路径放在 task 目录附近。**
   我已扫描之前的 csv-normalizer/jsonl-rollup 日志：没有读到 grader/expected/docs，
   只有它们自己写的 `cases.json`，那些结果仍可用。
3. 另一个小修：RELEASE_POLICY 的 “consider these three top-level files” 有歧义，
   baseline 把三个 top-level 文件当成 “只考虑不纳入”。改为 “include ... are always included”。
   改前那次 22.7s 的失败是措辞问题，不算数。
4. 先前 H2 k=1（release-audit）的 summary 以及所有以旧 fixture 跑的 release-audit-base 结果
   都是 INVALID；不要计入通过率。旧 attempt 在：
   - `E:\agent\harness2-bench\runs\release-audit-base`（fixture cached 缺）
   - `E:\agent\harness2-bench\runs\release-audit-base2`（fixture 缺 + grader 泄漏）
   - `C:\Users\<user>\.dsh\harness2\runs\runs\task-dsh-agg1\release-audit`（fixture 缺）

### 修复后有效结果：base 太强

在 `%TEMP%\h2eval\release-audit-base-isolated2`（隔离 staging）重跑 base：
- `base-iso2` 25.0s PASS
- `base-iso3` 16.3s PASS
- `base-iso4` 20.8s PASS
- 有效 base 是 **3/3 PASS**。另对一个合成 alternate root（嵌套 hidden、cache、`.draft.md`、
  `.tmp`、原因优先级）用 base 的 audit.py 重跑，也全部通过。
- 结论：这个“更长多交付物”任务对 DeepSeek Flash 太简单，不能用来显示 Harness2 改进。
  这一轮没有新的有效 Harness2 结果（base 都过了，未跑新 harness）。

### Round 4 下一步（Round 5 开始）

1. 让长任务真正有区分度：增加更多的交叉约束/隐藏 root 变体，或换成多模块代码任务。
2. 继续扩 v2 csv-normalizer 的 fresh 样本（目前 base 0/5 vs agg2 4/4）。
3. 记录并坚持隔离 staging；以后任何新 benchmark run 都先检查 stream 是否读了 grader。
4. 目前还没改项目代码；可以考虑让 Harness2 的经验/skill 更通用、或阻止过拟合。

## Round 5（2026-12-26）：扩 v2 fresh 样本

- 在 `%TEMP%\h2eval\v2-more-base` 与 `%TEMP%\h2eval\v2-more-agg2` 做隔离 staging（不暴露 benchmark 目录），
  各新增 3 次 fresh v2：
  - base: **0/3 PASS**（31.1s / 26.8s / 47.5s）
    - more1: blank-before-header + comma-only
    - more2: scientific notation + large decimal
    - more3: blank-before-header + scientific notation
  - agg2 (k=2 adopted harness): **3/3 PASS**（81.8s / 49.4s / 81.1s）
- 扫描 6 个新 stream.jsonl，`grader.py` / `expected.json` / `goal-progress` / `E:\agent\docs` 泄漏命中 0。
- 汇总合并 Round 3+5 的 fresh（每边 6 次）：
  - base **0/6** PASS（平均 44.6s）
  - agg2 **6/6** PASS（平均 65.2s）
  - 对固定组大小、总成功数 6 的完全随机假设，全部成功落在 agg2 组的概率 = 1/C(12,6) = **0.00108**
  - 这比之前 strong；但任务/判定是 pilot 之后补的，仍应视为“本任务上的强方向性证据”，不是正式公开 benchmark 结论。
  - 结果：`E:\agent\harness2-bench\runs\v2-fresh-expanded-summary.json`，新记录已复制到
    `...\runs\v2-more-base-record` / `...\runs\v2-more-agg2-record`。
- 其它：对 jsonl-rollup 的 3 个 baseline `rollup.py` 做了 10 个额外 edge probe
  （leading blanks、extra keys、坏 tags、duplicate later、id/team whitespace、bool minutes 等），
  全部 PASS；这个任务同样不够区分度。

### Round 5 下一步（Round 6 开始）

1. 设计第二个有区分度的任务/域（可能需要更隐蔽的 spec 细节或多模块耦合）。
2. 如果继续扩样：在 same v2 口径下再取几组；注意避免把 pilot 算作 confirmatory。
3. 继续记录并拒绝任何泄漏 grader 的 run。
4. 考虑把 v2 边界写回一个 spec-clarified 版本，确认提升不是只靠歧义。

## Round 6（2026-12-26）：尝试第二个区分任务（tokenstats + IFEval）

### tokenstats（Unicode 词频）

- 任务 `E:\agent\harness2-bench\tasks\tokenstats`，SPEC 明确要求 NFKC → casefold → str.isalnum
  的 token、4 个输出键、stdout? 无; grader 7 个 case（重音分解、全角、ﬃ、ß、BOM+CRLF、
  punctuation/下划线/apostrophe、Arabic 数字等）。
- 隔离 temp 下 baseline **1/1 PASS**（13.4s）。太简单，无 H2。

### IFEval（公开 benchmark 的 30 个 prompt 子集）

- 用 GitHub API 下载了官方 IFEval checker 代码到 `harness2-bench\instruction_following_eval\`
  和 541 prompt 数据集 `harness2-bench\ifeval-input.jsonl`。
- 在 `.venv` 安装了 absl-py/langdetect/nltk/immutabledict，并在 proxy 信任下下载了 NLTK punkt/punkt_tab。
- 每个任务要求把最终回答写到 `workspace/answer.md`，grader 直接调用官方
  `evaluation_lib.test_instruction_following_strict` / `loose`。
- 手动选了 10 个 + 用 seed=20261226 随机抽了 20 个短 prompt，在 `%TEMP%\h2eval\ifeval-base`
  隔离跑 baseline：**29 valid PASS / 29 valid**，baseline 非常强。
- 唯一 FAIL 的 `ifeval-1122` 是 **official checker bug**：prompt 要求至少 4 个 `#` hashtag，
  但 `LetterFrequencyChecker` 只接受 alpha letter，会静默换成随机字母。answer 里实际有
  5 个 `#`，lowercase 也通过了；所以标记 invalid，不能算模型失败。
  记录：`harness2-bench\runs\ifeval-base-record\INVALID-ifeval-1122.md`。
- 这 30 个题没有触发 Harness2 对照（base 都过），未计为提升证据。

### Round 6 下一步（Round 7 开始）

1. 做 **pre-registered clarified-spec** 版本：把 v2 的 4 个边界（leading blank、comma-only、exponent、
   huge decimal）明确写进 csv-normalizer 的 SPEC，再用同一 grader 固定好，重新测 base vs agg2。
   这能检验提升是否只是措辞歧义。
2. 试更有挑战性的 IFEval 子集（more constraints / longer requirements）或另一个真实 benchmark。
3. 若澄清版 base 仍显著差于 agg2，可把目的聚焦到“如何 harness2 自动生成验证 skill”的有效性。
4. 仍无项目源码改动（除 bench helper），仍保持隔离 staging。

## Round 7（2026-12-26）：clarified-spec 复核——提升消失

- 新任务目录 `E:\agent\harness2-bench\tasks\csv-normalizer-clarified`（复制自 csv-normalizer；
  grader v2 原样不动，仅改 SPEC 措辞）。
- SPEC 补充了 4 条原来有歧义的边界：
  - blank line 是只有空白无 comma 的行；可出现在 header 前；第一个非 blank record 是 header
  - 全空字段的逗号行（`,,,,`）是数据行，不是 blank line，因 id 空而 invalid
  - score 允许科学计数法、任意大有限十进制；要求精确 Decimal 舍入、不得因 float 丢精度
  - `score` 输出的 JSON number 必须等于精确的舍入值
- 在 `%TEMP%\h2eval\clarified-base` / `clarified-agg2` 隔离 staging 中，用同一 v2 grader 跑：
  - base: **3/3 PASS**（87.9s / 98.3s / 102.5s）
  - k=2 agg2 harness: **3/3 PASS**（120.6s / 83.7s / 121.9s）
- 和未澄清 v2（base 0/6 vs agg2 6/6）对照：**把 SPEC 写清楚后 base 3/3 全过，提升消失**。
  说明之前的“改善”主要来自对模糊措辞的不同解释，不能当作可靠的通用能力提升。
  这是一个重要的负面结果；上面所有“提升”说法都要带上这个限定。
- 结果保存在 `...\runs\clarified-record\`（base-results / agg2-results / summary）。
- 结论：在这个单文件 CSD 任务上，Harness2 的 harness 只是补上了对模糊 SPEC 的某种解读；
  没有证明它在无歧义任务上让 DeepSeek V4.1 Flash 更好。

### Round 7 下一步（Round 8 开始）

1. 如果继续：需要找到在 **明确 SPEC / 无歧义** 下 base 会真实失败的任务（例如更长多步、
   多文件或真实公开 benchmark 的困难子集），再测 Harness2 是否真正修复。
2. 或者接受当前结论：本地证据不足以证明 Harness2 对 deepseek-v4.1-flash 有稳健提升，
   把结果交给用户决定下一步。
3. 需要注意所有先前 v2 结果被本轮限定为“歧义解读优势”，不应再作为主证据引用。

## Round 8（2026-12-26）：IFEval 难子集与两个失败

- 用 difficulty categories 抽了 58 个 IFEval prompt（均为 `repeat_prompt` / `capital_word_frequency` /
  `nth_paragraph_first_word` / `constrained_response`）：
  - 20 个（seed 20261227）：18/20 PASS
    - ifeval-1954：回答最后一段写 `Summary:`，官方 checker 只把 `.,!?'"` 当标点，`:` 被算进
      首词所以 fail。语义上可接受，属于 borderline checker strictness。
    - ifeval-2180：prompt 说 “at least 5 sections”，官方 `ParagraphChecker` 实际要求 exactly 5，
      模型给了 6 个 → prompt 与 checker 不一致，**invalid**。
  - 38 个剩余 hard：36/38 PASS
    - **ifeval-181：真正可用失败**。prompt 要求恰好 6 段、第二段以 President 开头，答案
      插了独立标题行导致 7 段，第二段也不是 President 开头。
    - ifeval-3369：**contradictory prompt**。要求逐字重复整段 prompt，其中 "right" 出现两次，
      又说 response 中 "right" 以少于 2 次 → 无解，**invalid**。
- 在 ifeval-3369 上跑 H2 k=1（wall 500.1s）：base1/inv1/dom1/agg1 全部仍 FAIL（都只重复第一句），
  因为题本身无解。不能算模型或 H2 的失败。
- 在 ifeval-181 上跑 H2 k=1（wall 316.8s）：base1、inv1、dom1、agg1 这次 **4/4 都 PASS**
  （base1 自己通过 7→6 段修正；H2 的 candidates 用了 `format-check` skill/checker）。
  随后 fresh 补测：base 加跑 3 次 3/3 PASS；adopted agg1 harness 加跑 3 次 3/3 PASS。
  合并：base 5 次里只有最初 screen 那 1 次 FAIL（4/5），agg1 4/4（H2 那 1 + fresh 3）。
  方向和 csv v2 类似，但差距不显著，仍不能称为稳健提升。
- 所有搜索/结果存档在 `harness2-bench\runs\ifeval-hard-record`、`ifeval-hard2-record`、
  `ifeval181-*`，selection 在 `ifeval-screen2/3-selection.json`。
- 结论仍然没变：没有「无歧义 + 可复现 base 失败 + H2 稳定修复」的强证据。
  目前只剩 ifeval-181 一次 screening 失败+4/5 的弱信号，或需要新任务。

### Round 8 下一步（Round 9 开始）

1. 是否值得继续再试 1-2 个新任务/更多样本？目前所有明显提升都消失或弱。
2. 若不再继续，应如实总结：本地实验没有证明 Harness2 对 deepseek-v4.1-flash 的稳健提升；
   之前的 v2 提升被证实是歧义解读优势。
3. 若要继续，建议换更难的真实任务（长多步、多文件代码）或扩大 IFEval-181 样本。

## Round 9（2026-12-26）：扩大 ifeval-181、定位 ifeval-1954、并落地修复

用户催办：“测试中出现的问题你要记得解决，让模型能力得到提升”。

### 扩样 ifeval-181

- 隔离 temp 加跑 base 8 次 → 全 PASS；合并：base **12/13** PASS，agg1 **9/9** PASS。
- 差距只有 92.3% vs 100%，样本不够，**不能算稳定提升**；不再追这一个任务。

### ifeval-1954：稳定 base 失败

- 原 screen fail 1 次；再补 base 3 次 → **全 FAIL（0/4 PASS）**，原因一致：
  答案最后一段写成 `Summary: ...`，官方 IFEval checker 的 `ParagraphFirstWordCheck`
  只把 `.,!?'"` 当标点，colon 被算入首词 → fail。
- 用 `ifeval-181-agg1` 的 H2 harness 迁移跑 1954：3/3 仍 FAIL（它允许 colon 的 whole-word check）。
- 跑 H2 k=1 于 1954（136.2s）：base/inv1/dom1/agg1 **全部 KEEP_BASE**，H2 没识别这个
  checker 严格性，无法修复。
- 我写的通用 verify-base harness 在 1954 上 0/2（模型仍认为 `Summary:` 合格），在 181 上 3/3。
- 新 `deepseek-flash-verify-strict` harness（在 verify-base 后加一条：如果要求某段以指定词开头，
  该词必须是第一个空白分隔 token，后面不能紧跟冒号/逗号/句号/引号/星号）：
  - 在 1954 上 **3/3 PASS**；
  - 在 181 上曾用 verify-base 3/3 PASS；strict 只是多了约束。
- 这是“我根据测试失败改 harness”的直接修复，不是 H2 自动发现。

### 项目代码落地

- 已把与 `deepseek-flash-verify-strict` **完全相同**的 instructions 写进
  `E:\agent\dsh-harness2-upstream\harness2_dsh\adapter.py` 的 `DEFAULT_BASE_AGENTS`
  （+10 行），即以后 DSH adapter 的默认 base harness 自带验收规则。
- commit: `8bd5b18 Add verification-first base harness for DeepSeek Flash`
- 验证：模块 import、`py_compile` 通过；DEFAULT_BASE_AGENTS 与测试过的 strict harness 完全相同；
  改后用默认 base 重跑 `ifeval-1954` PASS（15.2s），`ifeval-181` PASS（17.8s）.
- 本轮前的旧 baseline 结果仍是 old-base；新 base 已包含验证规则，后续对比需另设旧基线。
- 归档：`%TEMP%\h2eval\verify1954` / `strict1954` / `verify181` / `postpatch-base`，
  `ifeval1954-more-base` / `ifeval1954-eval-181harness` / `ifeval181-more2-base` / `ifeval181-eval2`。

### Round 9 结束时的状态

- 有明确证据的只是 **低层格式约束核对** 对 `ifeval-1954`（官方 strict）和 `ifeval-181` 的修复；
  不是广泛 benchmark 提升。之前 v2 的增益仍归因于歧义。
- 已把问题“固化”到项目默认 harness 中，后续 session 都会用到；
  如果这反而伤害正常任务，可按 commit `8bd5b18` 回滚。

## Round 10（2026-12-26）：默认 harness 修复的回归验证

- 用包含新验收规则的默认 base 再跑 4 个之前通过的任务（隔离 temp）：
  - tokenstats PASS (14.4s)
  - jsonl-rollup PASS (57.6s)
  - release-audit PASS (31.5s)
  - csv-normalizer-clarified PASS (70.4s)
  - 回归 **4/4 PASS**
- Round 9 已确认：带新规则的 base 在 ifeval-181、ifeval-1954 各 PASS（post-patch）；
  strict harness 在 1954 上 3/3 PASS（old base 0/4），ify 181 上 3/3 PASS。
- 可交付结论：已经找到了一个具体测试失败，并把通用验收规则加入 adapter 默认 base harness；
  小范围复测显示提升且无已知回归。较大 benchmark 的普遍提升仍未证明。
- 归档：`E:\agent\harness2-bench\runs\round10-postpatch-regression-record`。
- **Goal 收束：** 调查、验证、修复、回归都已完成。未声称普适提升。

## Round 11（2026-12-26）：把 grader 判定接进循环（由 ZCode 实现并验证）

前 10 轮的结论是 Harness² 看不到失败：`ifeval-1954` 上三个阶段全部 `KEEP_BASE`，proposer 在笔记里
写明它认为 `Summary:` 合格。本轮在适配层（`harness2_dsh/`，`upstream/` 未改）加了可选的 `verifier`，
然后用同样的设置重做这个对照。

### 改动

- `harness2_dsh/verifier.py`（新）：rollout 结束后在子进程里运行 `grader.py`（`python -I`，带超时），
  结果存为 run 目录下的 `verification.json`；`[VERIFICATION]` 块写在 proposer 读到的轨迹开头；
  任务说明里的 `# WHAT YOU DO NOT HAVE` 换成 `# VERIFICATION RESULTS`；选优守卫：只有自身 rollout
  被接受的 final 才会被采用，否则保留 base。
- `adapter.py`：`score()` 返回判定；`validate_tree` 拒绝把 verifier 的路径或文件名写进 harness。
- `channel.py`：`DshProposer.call` 在原版计算缓存指纹之前改写任务说明。
- `cli.py` / `index.js`：job 和 `harness2_refine` 工具新增 `verifier`、`verify_timeout`、`verifier_hint`。
- `tests/test_verifier.py`：28 项，不调模型。不带 `verifier` 时行为与改动前一致。

### 闭环运行

设置：旧 base harness（`8bd5b18` 之前的默认值）、k=1、parallel、verifier 为官方 IFEval checker 的
独立副本，runs_root 与 verifier 都放在 `%TEMP%`，远离 `harness2-bench`。

| 运行 | base1 | inv1 / dom1 / agg1 | 三个阶段 | 最终采用 |
|---|---|---|---|---|
| a1 | REJECTED | 3/3 ACCEPTED | 全部提出修改 | agg1 |
| a2 | REJECTED | 3/3 ACCEPTED | 全部提出修改 | agg1 |
| a3（任务说明加了“约束不得互相压倒”） | REJECTED | 3/3 ACCEPTED | 全部提出修改 | agg1 |
| c181（阴性对照，`ifeval-181`） | ACCEPTED | 3/3 ACCEPTED | 全部 `KEEP_BASE` | base |

每次约 6 分钟（4 次 rollout、3 次 proposer 会话、1 次反思会话）。四次运行所有会话的日志里都没有
对 `harness2-bench`、`E:\agent\docs`、grader 或其它运行目录的访问，proposer 只在自己的
`harness2-prop-*` 临时目录内读写。

### 全新重跑（`bench.py`，独立于闭环）

| harness | `ifeval-1954` | 其它任务（8 个同族 + 3 个无关，含 3434 加样） |
|---|---|---|
| 旧 base | 0/6（与 a1-agg1 交替进行） | 16/16 |
| a1-agg1 | 6/6 | 14/16 |
| a2-agg1 | 未单独重跑 | 10/10 |
| a3-agg1 | 4/4 | 8/8 |

- a1-agg1 的两次失败都在 `ifeval-3434`（“全文小写”加“第 2 段以 Jasper 开头”），全文唯一的大写字母
  就是段首的 `Jasper`。它的 skill 里写着 "Quote required words exactly, in the case the task gives"
  和 "case-sensitive"，把 1954 的教训推广成了一条压倒其它约束的规则；旧 base 在该任务上 6/6。
- 据此在 `# VERIFICATION RESULTS` 里加了一条“一条规则不得压倒任务的其它显式要求”，重跑得到 a3。
  a3 生成的 skill 写明 "If the task also requires all lowercase, the required word itself is
  lowercased"，在 3434 上 5/5。
- 样本都很小。0/6 对 6/6 的 Fisher 精确检验 p≈0.002，但只覆盖一个任务。

### 归档

- harness：`E:\agent\harness2-bench\harnesses\ifeval-1954-closedloop-{a1,a2,a3}-agg1`，
  对照 `ifeval-1954-closedloop-old-base`
- 运行、评估、job、脚本、日志：`E:\agent\harness2-bench\runs\closedloop-verifier-record\`
- 代码改动在 `E:\agent\dsh-harness2-upstream` 工作区，尚未提交

### 未验证

- k≥2 的 selector 过滤、sequential 模式、`verifier_hint`、同 domain 多任务的 library 积累：只有单元
  测试覆盖或没有跑过。
- IFEval 上 base 本就约 97–98%，这一处修复对整体分数的影响很小。本轮结论是“闭环能自动修掉模型
  自己看不见的稳定失败，且未观察到回归”，不是“benchmark 普遍提升”。
- a3 的结果来自一次生成；“约束不得互相压倒”这条指引是否稳定有效，需要更多运行。


## Round 12（2026-12-26 ～ 12-27）：ifeval-x 任务族、回归闸门、训练 + held-out（由 ZCode 实现并验证）

Round 11 的结论只覆盖一个任务：IFEval 整体 base 约 97–98%，没有提升空间；每个任务各用各的 domain，harness 库
不积累；也没有 held-out。本轮补齐三样东西：base 通过率落在 40–70% 的同族任务、train / held-out 划分、采用前的
回归闸门。

### 任务族 ifeval-x

- `harness2-bench\ifevalx\generate.py`：一道题 = 开放式写作提示 + 同时成立的 k 条约束，约束取自官方 IFEval 的
  指令类，grader 直接调用官方 strict checker。互斥的指令共用一个槽位；数值约束留在一段这样长的文字能容纳的
  范围内。生成对 seed 是确定的（`xtr`、`xte` 用同样的命令可逐字节复现）。
- 两轮校准（`runs\ifevalx-round12\cal-*`）：

  | 校准集 | 设置 | base 通过率 |
  |---|---|---|
  | `xcal`（40 题） | mixed 档，k=2–6 | 37/40 = 92% |
  | 第二轮（39 题） | hard 档，k=7/9/11 | 26/39 = 67% |

  第二轮的 13 道失败题里有 6 道不是模型的问题：3 道是生成器的矛盾组合（全小写 × `Section` 分节标记、`SECTION`
  标记 × 全大写单词上限），1 道是 langdetect 把全大写英文判成了德语，2 道是项目符号和高亮的 `*` 互相干扰。
  据此改了生成器：去掉「全部大写」约束，禁止全小写 × 分节，标记按大小写规则改写，禁止项目符号 × 高亮。
  第二轮的任务没有保留（生成器已改，无法原样复现）。
- 正式划分：`xtr-01..40`（train，两批：seed 200 / 240）、`xte-01..30`（held-out，seed 300），都是 hard 档
  k=10，题面下标互不重叠（16–30 / 32–46）。
- 可满足性（`ifevalx\solvable.py`）：给一个 solver agent 配上官方检查器脚本，让它在 25 轮内改到全部通过。
  70 道题全部第一次尝试就解出，见证答案在 `runs\ifevalx-round12\oracle\witnesses\`。solver 只用于这一步预筛，
  训练和评测用的 harness 都没见过检查器。
- 计数类约束（词数、句数、字母频次、关键词、禁用词……）在所有校准和筛选里**一次都没失败**——base 指令里的
  「机械核对」已经让模型会用脚本数数。失败几乎全在作用域上：题目要求加的结尾短语、附言标记、分节标记要一并
  套用大小写规则；结尾短语只保留一个句点。held-out 上 base 的 180 次 rollout 有 57 次失败：结尾短语 29、全小写 15、
  全大写单词上限 12、段首词 1。

### 适配层的改动（`harness2_dsh/`，`upstream/` 仍未改）

- **回归闸门**（`DshTaskAdapter.regression_gate`，job 字段 `anchors` / `anchor_limit` / `anchor_min_passes`）：
  final 被接受后，候选 harness 在最近的 anchor 上复验，通过了才采用。
- **base harness 的存储**：`runs_root/base/<文本摘要>/`，按内容寻址、原子写入。原来的 `runs_root/base/AGENTS.md`
  是「先删再写」，多个适配器共用一个 runs_root 时（多线程筛选、并发的闸门）会互相截断——第一轮校准里 40 个
  base rollout 有 1 个实际没带 base 指令。
- `execute(..., harness_dir=None)` 现在真的带上 base `AGENTS.md`（之前 base rollout 不带任何指令，而候选和
  bench 基线都带）。
- 测试 34 项（不调模型）：`python -m unittest discover -s tests -t .`。原版测试在 Windows 上仍是 44 失败 / 45 通过，
  与改动前一致。

### 闸门的两版

第一版：候选在 anchor 上失败一次、且 base 在同一 anchor 上通过一次，就算回归。它在第一个训练任务上就拦下了一个
合格的 harness（候选在 xtr-25 上一次结尾短语失败，base 一次通过）。这类任务本身有 15–30% 的随机失败率，按这个
规则，大约四成的正常采用会被拦掉。那次运行留在 `runs\ifevalx-round12\gate-v1-aborted\`。

第二版（之后的所有结果都用它）：

1. anchor 要可靠：先让 base 在每个 anchor 上再跑 2 次，31 个里 27 个三次全过，只用这 27 个做闸门；
2. 回归要确认：候选在某个 anchor 上失败后要**再失败一次**，并且 base 在同一 anchor 上**连续通过两次**，才算回归。

### 训练

train 划分 40 题：base 筛选通过 31 题（做 anchor），失败 9 题进闭环。设置：k=1、parallel、`verifier` = 任务的
grader、同一 domain `ifevalx-train`、harness 库逐任务积累。9 次运行共 110 分钟，平均 12 分钟一次。

| 任务 | base1 | inv1 / dom1 / agg1 | 闸门 | 结果 |
|---|---|---|---|---|
| xtr-02 | REJECTED | 3/3 ACCEPTED | 通过 | 采用 |
| xtr-09 | REJECTED | 3/3 ACCEPTED | 通过 | 采用 |
| xtr-10 | ACCEPTED（筛选时是失败） | inv1 ACC，dom1 REJECTED（结尾短语），agg1 ACC | 通过 | 采用 |
| xtr-16 | REJECTED | 3/3 ACCEPTED | 通过 | 采用 |
| xtr-19 | REJECTED | 3/3 ACCEPTED | 通过 | 采用 |
| xtr-34 | REJECTED | 3/3 ACCEPTED | 通过 | 采用 |
| xtr-37 | REJECTED | 3/3 ACCEPTED | **回归**：xtr-27 上候选两次失败、base 两次通过 | 保留 base |
| xtr-38 | REJECTED | 3/3 ACCEPTED | 通过 | 采用 |
| xtr-40 | REJECTED | 3/3 ACCEPTED | 通过 | 采用 |

- 第一个 harness（xtr-02）学到的就是要点：必填字符串要套用全局的样式规则（全小写时写 `thanks for reading.`），
  结尾短语只保留一个句点；外加一个带自检脚本的 `constrained-writing` skill。
- **过度泛化会在 held-out 上暴露**：只学了 1 个任务的 harness 把规则写成了「结尾短语后面不能再有任何东西」，
  于是在「引号包裹 + 结尾短语」的题上把短语写到了闭引号外面。第 3 个训练任务（xtr-10）正好是这个组合，同一轮里
  dom1 因结尾短语被拒，agg1 写明「短语在引号内，闭引号跟在短语之后」。
- **把单题事实写死也会发生**：xtr-37 的分节标记恰好是 `SECTION`，它的候选 skill 把「标记是 `SECTION 1`、
  `SECTION 2`，正好两个」写成了规则，到 anchor xtr-27（4 个 `Section` 分节）上两次失败。闸门把它拦下了。

### held-out（`xte` 30 题，训练和闸门都没见过）

三个臂：base 测了两轮各 3 次（第一轮在训练之前，第二轮在训练期间）；「只学 1 个任务」是 xtr-02 之后采用的
harness；「最终」是最后一个被采用的 harness（xtr-40-agg1），各 3 次重复。差值的区间是按任务聚类的自助法
（同一题的重复 rollout 不独立）。

| 臂 | 通过 rollout | 通过率 | 相对 base（逐任务平均） | 95% 区间 | 变好 / 变差 / 不变的题数 |
|---|---|---|---|---|---|
| base（6 次） | 124/180 | 68.9% | — | — | — |
| 只学 1 个任务（3 次） | 83/90 | 92.2% | +23.3 | +10.6 ～ +36.7 | 13 / 1 / 16 |
| 最终 harness（3 次） | 76/90 | 84.4% | +15.6 | −3.3 ～ +34.4 | 12 / 5 / 13 |

base 两轮之间是 71.1% 对 66.7%，差 −4.4（区间 −14.4 ～ +4.4），可作为噪声的标尺。

**只学 1 个任务的 harness 已经拿到了大部分收益**：9 道题从不到满分修到 3/3，另外 4 道部分改善。它学到的其实
只有两条规则（全小写时结尾短语也要小写；结尾短语只留一个句点）加一个自检 skill。它唯一的毛病是上面那条过度泛化的
规则（结尾短语写到了闭引号外面），在「引号包裹 + 结尾短语」的题上丢了分：xte-10 从 3/3 掉到 1/3，xte-01 掉到 2/3。

**继续积累反而变差，原因只有一个**。最终 harness 的 14 次失败里 12 次是分节检查，全部出在要求把标记写成
`SECTION`（全大写）的 5 道题上：

| 题目要求的分节标记 | 题数 | base | 只学 1 个任务 | 最终 harness |
|---|---|---|---|---|
| 无分节 | 11 | 49/78 = 63% | 38/39 = 97% | 39/39 = 100% |
| `Section` | 14 | 48/72 = 67% | 30/36 = 83% | 34/36 = 94% |
| `SECTION` | 5 | 27/30 = 90% | 15/15 = 100% | 3/15 = 20% |

- harness 的 skill 从第 2 个训练任务（xtr-09）起就把 `Section 1`、`Section 2` 这种拼写照抄进了规则；官方检查器对
  标记大小写敏感，于是遇到 `SECTION` 的题就写错。除此之外，最终 harness 在另外两类题上都是三者里最好的。
- **闸门没拦住，因为 3 个 anchor（xtr-27、25、28）全是 `Section` 拼写。** 闸门只保护 anchor 覆盖到的特征。它前面
  拦下的 xtr-37 恰好是镜像错误（把 `SECTION` 写死、弄坏了 `Section` 的 anchor），这次是反方向，没有 anchor 能看见。

### 归档

- 任务：`E:\agent\harness2-bench\tasks\{xcal,xtr,xte}-*`；脚本：`E:\agent\harness2-bench\ifevalx\`
  （`generate.py`、`run.py`、`solvable.py`、`compare.py`）
- 证据：`E:\agent\harness2-bench\runs\ifevalx-round12\`（两轮校准、oracle 及见证答案、筛选、训练账本与采用的
  harness、闸门第一版的中止记录、held-out 三个臂）；原始 staging 在 `%TEMP%\h2x-20261226`，可以删除
- 采用的 8 个 harness：`E:\agent\harness2-bench\harnesses\ifevalx-<任务>-agg1`
- 代码改动在 `E:\agent\dsh-harness2-upstream` 工作区，仍未提交；本轮之后另外打了一个自包含的发布包
  `E:\agent\dsh-harness2-release`（不涉及原有远程库）

### 未验证

- 「只学 1 个任务 +23 个点」是本轮最硬的结论，但也只是 30 道题、一次训练、一个任务族；区间的下沿是 +10.6。
- **回归闸门不够**：它挡住了一个方向的过度泛化，漏掉了另一个方向。anchor 应该按约束类型和取值分层选取
  （两种标记拼写、有无结尾短语、有无引号包裹、大小写规则都要有），而不是「最近的几个 base 通过的任务」。
  这是下一步最该改的地方。
- **harness 不该把单题事实写成规则**。任务说明里应明确要求「照题面给出的拼写和数量写，不要照抄本题的值」。
  现在的 `# VERIFICATION RESULTS` 只说了「一条规则不得压倒其它约束」。
- 训练是单次顺序运行，没有换训练顺序或种子重跑；8 个采用里只有 1 个被闸门拦下，闸门本身的误拦率（第二版）
  没有实测。
- 任务族是合成的：k=10 条约束的写作题，失败几乎全在大小写与必带标记的作用域上。它说明的是「闭环能学到并迁移
  一类程序性规则」，不是在公开 benchmark 上涨了多少分。

### Round 12 续（2026-12-27）：针对上面两个未验证项的修复（只过了单元测试，没有重跑训练）

- **anchor 按稀有特征选**（`adapter._pick_anchors`）：anchor 可带 `tags`（`run.py` 从任务的 `meta.json` 生成，
  如 `multiple_sections:SECTION`、`capital_word_frequency:less than`），闸门每一步取「新增 tag 最多」的 anchor，
  tag 越稀有权重越高，平局取最新。用真实 anchor 回放：最后一次采用会选到 xtr-04、xtr-20、xtr-21，其中 xtr-20
  正是 `SECTION` 拼写，也就是原来那个盲区。
- **任务说明加一条**：「规则写的是这一类任务该怎么做，不是本题的取值；拼写、标记、数量一律照任务自己的题面」。
- 测试 35 项。这两处修复能否真的拦住那类回归，需要再跑一次训练才能确认；这次没有跑（节省额度）。
