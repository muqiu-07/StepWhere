# StepWhere P0 模型路径验证协议

| 项目 | 内容 |
|---|---|
| 状态 | 预注册协议；尚未运行真实模型，无模型结果数字 |
| 写入者 | DS |
| 日期 | 2026-12-22 |
| 运行方 | WorkBuddy 使用进程环境中的密钥执行；DS 在下一轮写 `eval/reports/p0-model-local.md` |
| 被测模型 | `deepseek-chat`（`gateway.DEFAULT_MODEL`） |
| 数据 | `eval/cases/001`–`020` 全量 20 例 |

本文件先于运行写定，只定义验证口径，不填写未跑出的模型结果，也不把本地基线当作模型预测。

## 1. 目的与待检假设

### 1.1 技术假设

- **T1 可调用且过校验**：在进程环境设置 `DEEPSEEK_API_KEY` 后，生产 gateway 真实调用 `deepseek-chat`，返回结果能通过现有严格 validator 并被引擎采用。
- **T2 路由与回退**：有密钥时走模型路径；无密钥时走本地；有密钥但模型超时、网络错误、非 JSON、顶层键/类型/枚举/范围不符合 validator 时，必须回退本地并把回退如实记账。
- **T3 口径不混淆**：回退后的最终输出属于 model 模式的**生产路径结果**；模型成功数、回退数和跳过数另列，不把回退冒充模型成功，也不把 gateway `ok` 当成引擎接受。

### 1.2 三猜想的操作化

仓库可见材料没有保留“三猜想”的逐字原文；本协议为执行方便，把待复核的三条工作猜想操作化为下述 G1–G3。它们只换标签，不新增评测指标；若负责人保留的原表述不同，以原文为准并逐条映射。

| 编号 | 工作猜想 | 模型路径如何核对（结果待填） |
|---|---|---|
| G1 语义定位 | 模型语义路径比本地字面规则更能定位自然错例的首错 | 016–020 自然错例的 k 命中对比本地 0/5；同时报告 001–008 是否退化 |
| G2 同义容忍 | 模型语义路径不会因同义改写把正确链判错 | 正确但改写的 010、015 的误报对比本地 2/2；同时检查 009/011–014 是否 no_error |
| G3 可校验回退 | 模型输出能用、失败可回退、记账不虚报 | 四环节严格校验、有密钥走模型与失败回退记录；gateway `calls/ok/failures` 与引擎 `model`/`fallback_local` 分开 |

三条都只能由下一轮真实运行填“成立 / 不成立 / 证据不足 / 未测”。尤其不能把 4.4、4.5、提示质量、verify 判定准确率写成由 G1–G3 顺带成立。

## 2. 固定参数与版本绑定

### 2.1 固定参数

| 参数 | 固定值 |
|---|---|
| 模型 | `deepseek-chat` |
| temperature | `0` |
| 单次 HTTP 超时 | `20s` |
| 失败重试 | 失败重试 1 次后回退本地（初次 + 重试共 2 次 HTTP 尝试）；仍失败返回 `None` |
| 密钥 | 只读进程环境 `DEEPSEEK_API_KEY`；不得写入文件、日志、报告或抓图 |
| 端点 | 优先 `DEEPSEEK_BASE_URL`（若设置），否则 `https://api.deepseek.com`；实际端点只记脱敏描述 |
| split | 始终本地按行规则，模型不参与 |
| 主路径 | `force_local=False` 的生产路径；带密钥运行 `--mode model` |
| 对照 | 已知 local 基线是 `eval/reports/p2-final-local.md`（n=20）；无密钥/本地路径只作对照 |

### 2.2 本轮审计后的 prompt 绑定版本

运行前记录下列 sha256（文件字节；prompt_id 均不变：align-v1、localize-v1、hint-v1、verify-v1）。如运行前文件哈希不符，先停跑并更新记录；如运行后改 prompt，必须重跑全部 20 例并更换记录版本。

| 文件 | prompt_id | 审计后 sha256 |
|---|---|---|
| `server/prompts/align.md` | align-v1 | `c42793d83b7bb92deb4deaddd49fca6d036c5070ea677f31b770d27b27461030` |
| `server/prompts/localize.md` | localize-v1 | `80c5e7d9e3ff91847c41f7c0be240bd90e57189d5cad3c5bb0b1d27522c3cd51` |
| `server/prompts/hint.md` | hint-v1 | `c56c782f4263571f9a32e9004f2df64fa5bbd5a3c46320c37af578321d6fb9ad` |
| `server/prompts/verify.md` | verify-v1 | `da483ec9f940534035cb34609698cf82bbc8a0f4f53043d0e5d6cb6c55d9f278` |

### 2.3 严格接受定义

以下以 `server/engine/` 当前 validator 和审计后提示词为准；提示词与 validator 的宽严不一致处采用较严格一方，不放宽 validator。

- **align**：顶层精确 `{mappings, confidence}`；每个 mapping 精确含 `student_seq`、`reference_seqs`、`relation`、`confidence`；`student_seq` 是输入中的整数学生序号且不重复；`reference_seqs` 是非空整数数组，每项都在参考步 `seq` 范围内；`relation` 为 `match`/`partial`；每项与整体 `confidence` 在 `[0,1]`。提示词另要求每个学生步骤出现一次并按学生序号递增；模型校验器允许缺项进入 unmatched，但不视为已完成提示词全部要求。
- **localize**：顶层精确 `{k, error_type, evidence, confidence}`；无错时 `k=null` 且 `error_type=null`，`evidence` 非空（validator 1–500 字，提示词从严为最多 200 字），`confidence` 在 `[0,1]`；有错时 `error_type ∈ {概念,计算,审题,方法}`，`k` 必须是输入 `student_steps` 中某一步的整数 `seq`，`evidence`/`confidence` 同样满足上述范围。无错固定 evidence/confidence 是提示词更严格要求。
- **hint**：顶层精确 `{hint_text}`；`hint_text` 为非空字符串且不超过 300 字，并且不得包含 validator 的禁用片段 `参考解`、`正确答案`、`正确结果`、`下一步`、`后续步骤` 或带实际数字的第 k+1 步字样。
- **verify**：顶层精确 `{result, reason}`；`result ∈ {correct, incorrect, incomplete}`；`reason` 为非空字符串。提示词另要求中文且最多 200 字，是更严格约束。
- **模型成功**只指模型 JSON 通过上述严格接受（main 中即引擎 trace=`model`）；gateway 的 `ok` 只表示收到可解析对象，不等于引擎接受。任何一层拒绝都按回退计。

## 3. 主实验：n=20 生产模型路径

1. 由 WorkBuddy 从仓库根目录、仅在该次进程环境中提供 `DEEPSEEK_API_KEY`，运行一次模型模式：

   ```powershell
   .venv\Scripts\python.exe eval/harness/run.py --mode model
   ```

2. 主实验必须覆盖 **001–020 全量 20 例，每例只跑一次**。不得多次调用后取最好、不得因结果不理想重复抽样、不得只跑 016–020 或只跑某类题；不把 `--mode local` 的已有结果复制成模型结果。
3. `--mode model` 使用生产 `align_steps` / `localize_steps`（`force_local=False`），失败按现有代码自动回退本地。主表取该次运行的最终生产输出（模型成功或回退后的最终状态）。
4. 主指标之外不替换口径：切分准确率仍由本地 split 决定；k 命中率、类型一致率、误报率严格按 `data_model.md` §4.2、§4.2b、§4.3 的分母与排除规则计算。gold 只在全部预测完成后用于评分。
5. 运行后保存脱敏的 stdout 报告与统计；记录日期、模型、参数、prompt 哈希、是否有密钥（只记 true/false）、退出码和是否回退。不得保存密钥、Authorization 或原始 provider 响应。
6. 若运行中断、环境不可用或缺少密钥：结果为“未执行/环境阻断”，不得写成模型 0 命中或回退成功；本次真实数字按 CODEX/WorkBuddy 的最终运行记录为准。

## 4. 指标与结果表

### 4.1 指标口径

- **split**：4.1 步骤切分准确率；模型不参与，仍按本地行规则；分母 20。
- **k_hit**：4.2 k 命中率。分母为 `gold.first_error` 非空的 13 例（001–008、016–020）；`no_error` 或 `manual_review` 且无 k 都进入分母且不命中。
- **type_hit**：4.2b 类型一致率，只在 k 命中的样本中计算；分母不是 20，也不能把无 k 的样本当作类型错误。
- **false_positive**：4.3 误报率，只在 `gold.first_error=null` 的 7 例（009–015，含变式 011/012）上计算；系统输出非空 FirstError 即为误报。
- 4.4 提示后独立重做正确率、4.5 7 日留存：**仍未测**，不写 0，不以模型 k/type 数字替代。

### 4.2 主对照表（本地值已知，模型行待填）

| 口径 | 4.1 split | 4.2 k_hit | 4.2b type_hit | 4.3 false_positive | 说明 |
|---|---|---|---|---|---:|
| local 基线（n=20，已冻结） | 20/20 | 8/13=61.54% | 8/8 | 2/7=28.57% | 001–008 构造、016–020 自然；4.4/4.5 未测 |
| model 生产路径（n=20，单次，含失败回退） | 待填 | 待填 | 待填 | 待填 | 主结果；必须保留所有样本与回退 |

在 model 表下面另放一张“与 local 的逐例差异”表，只列发生变化的 case（pred_k、pred_type、状态、是否回退）；不发生变化也写“0 个差异”。比较只作陈述，不调参。

### 4.3 逐例表字段（001–020 每例一行，模型结果待填）

| 字段 | 取值/来源 |
|---|---|
| `case_id` | 001–020 |
| `gold_k` | 金标首错；正确/变式为 `null` |
| `pred_k` | 最终生产输出的 `FirstError.k`；无则 `null` |
| `k_hit` | `是/否/排除`（金标 `first_error=null` 时排除） |
| `gold_type` | 金标类型；正确/变式为 `null` |
| `pred_type` | 最终 `FirstError.error_type`；无则 `null` |
| `type_hit` | `是/否/排除`（k 未命中也排除） |
| `诊断状态` | 最终 `localize_steps` 状态：`auto`、`no_error`、`manual_review` 等 |
| `是否回退` | 取 CODEX/WorkBuddy 给出的逐例模型 trace；如无逐例记录写“未记录”，不得从汇总倒推。建议同时记 `align_trace`、`localize_trace` |

逐例表至少列齐上述九列；可再加 `align_trace` 与 `localize_trace` 两列。`是否回退` 的口径是 align 或 localize 的 `fallback_local`；`localize` 的 `skipped_align_failed` 单列为“未调用”，不冒充模型成功或模型失败。逐例字段与汇总值不一致时，以可复核的原始统计与逐例 trace 为准并记录差异，不能取更好看的一方。

### 4.4 align / localize 的模型与回退单列表

使用 CODEX/WorkBuddy 的统计输出，不得用 gateway 的 `ok` 代替引擎接受数：

| 环节 | 模型成功并采用（trace=model） | 回退本地（trace=fallback_local） | 未调用/跳过 | 备注 |
|---|---:|---:|---:|---|
| align（n=20） | 待填 | 待填 | local（无密钥时）待填 | gateway 可调用不代表已通过严格 validator |
| localize（align 未 failed 的例） | 待填 | 待填 | skipped_align_failed 待填 | 分子分母按实际 trace 列 |

另抄录 CODEX 输出的 `模型调用统计`：四个环节各 `calls`、`ok`、`failures` 分类。`gateway ok` 只表示收到可解析为对象的 JSON；即使 `ok`，引擎仍可能因严格键/类型/枚举/范围校验拒绝并回退。两项必须并列，不可混为一个“成功率”。

### 4.5 四环节可调用性（与主指标分开）

- 以 CODEX 的脱敏 probe 记录（CODEX 当前提供 `scripts/model_probe.py`，如其运行）为据，记录 align、localize、hint、verify 是否各自真实返回过顶层键匹配的 JSON，以及 `calls/ok/failures`。
- 该 probe 只作“路径可调用性”记录，不进入 n=20 的 k/type/误报主表，不替代严格 validator；若引擎未实际调用 hint 或 verify，不把它写成已通过严格校验。
- hint 的质量、不泄题和 verify 判定准确率仍属未验证；本地 `hint-rubric.md` 是设计稿，不能拿来替代模型评测结果。

## 5. 重点观察与判定边界

1. **016–020 自然错例**：逐例记录预测 k 的类型与状态，重点看是否从本地 0/5 改善；不能只看总 k。若模型把错误定位到别的 k，按 `k_hit=否`。
2. **010、015 同义改写误报**：逐例记录 `no_error` 还是判错及 `pred_k`；009、011、012、013、014 是否仍 `no_error`。保持“逐字一致 0/5 / 同义改写 2/2 / 非变式 2/5 / 变式 0/2”的分层报告。
3. **回退与失败**：任何 timeout、网络错误、非 JSON、顶层键不符、类型/枚举/范围不符都按失败计；回退后的 final output 进入 model 主表，同时计入回退例数。不得把结构失败悄悄重跑成成功，也不得删掉失败例。
4. **对比不调参**：与 local 对比只报告差异和事实，不修改 cases、gold、prompt、规则或评分口径以追求更好数字。prompt 若在运行后修改，旧结果作历史版本，不得混成同一行。
5. **不做显著性/学习效果结论**：n=20 是工程验证集，模型结果不代表真实用户学习效果；4.4、4.5 仍无数据。

## 6. 对照：无密钥与失败回退

- **无密钥对照**：在独立进程不设 `DEEPSEEK_API_KEY`，`gateway.model_enabled()` 应为假，生产路径走 local。`--mode model` 在无密钥时会直接报缺少密钥并退出 2，这是 harness 的守卫，不是本地回退结果；不能把它写成模型 0 命中。需要无密钥对照时，用默认 local 路径复跑并与已冻结的 local 基线比对；该对照不计入 model 主表。
- **失败回退对照**：主运行中每个失败自动进入本地回退；若运行没有产生失败，只能说明失败路径未被本次触发，不能写成已实测回退。CODEX/WorkBuddy 的 stats 若给出失败类别与回退例数，按原始值记录；不得把本地基线当作失败回退结果。
- **重试边界**：一个环节的初次请求失败时允许 gateway 内一次重试；重试仍失败则回退。操作者不得为了得到模型成功而手动作第二次主实验。

## 7. 记录与交付

- 下一轮报告路径：`eval/reports/p0-model-local.md`（本轮不创建、不预填）。该报告须带运行日期、模型、参数、prompt sha256、运行命令、n=20 主表、逐例表、分层表、gateway/engine 统计、与 local 基线的差异和所有未验证项。
- 本协议只写口径与检查清单；本文件中的“待填”不表示 0，也不表示模型失败。没有 WorkBuddy 的实际输出，不得编造任何模型数字。
- 结果报告只写“模型路径生产结果 / 回退记录 / 是否观测到结构失败”，不写真实用户学习效果；4.4、4.5、提示质量/不泄题、verify 判定准确率仍照实标“未测/未验证”。
