# CR-0003 P1 正确类夹具与基线口径窄同步

| 项目 | 内容 |
|---|---|
| 状态 | 已批准（预批准，R3 直接执行） |
| 提出者 | DS（内容） |
| 裁决者 | 负责人 |
| 执行 owner | DS |
| 关联提交 | 待协调者统一提交（本轮不执行 Git 写操作） |
| 日期 | 2026-12-21 |
| 开始前实测基线 | `main`（`85a50ff`），工作区 clean，55 个跟踪文件 |

> 说明：任务背景写 HEAD 为 `72a9922`；R3 开始前实际只读检查得到 `85a50ff`（比 `72a9922` 多一次 CODEX 修复提交），两者均为本轮之前的提交。本 CR 及窄同步以实际基线 `85a50ff` 的文件行号为准。

## 1. 背景与证据

- R2 本地基线为 n=8，001–008 全是有错样本；`gold.first_error=null` 的样本数为 0，因此误报率分母为 0，报告只能写“不可计算”。
- 没有正确类样本，就无法观察“把正确解答判成有错”的本地基线行为，也不能给出误报率的实测分子/分母。
- 现有冻结的 `eval/cases/README.md` v1.0 只把 P1 记为 001–008 的诊断夹具，并把 009/010 正确类排在 P2；需要窄同步 P1 规模与目录 `topic` 取值。
- `docs/BLUEPRINT.md` 的 P1 行和文件清单阶段同样仍按 8 例/009、010 在 P2 记录；只做指定行窄同步。
- `server/prompts/localize.md` 第 38 行的 schema 示例仍把 `evidence` 写成空串，与“无错时不得为空”的文字规则冲突；只修这一行占位符。
- 本轮不改变任何既有八个错例或冻结的数据契约。

## 2. 变更内容（四项）

### (a) 新增 `eval/cases/009-correct-01/case.json`

- `case_id=case_009`；极限题；`case_type=main`。
- 学生步骤与参考步骤逐字一致。
- `gold.first_error=null`。
- 预期本地基线 0 误报，用于验证完全一致的正确链不会被判出 k。

### (b) 新增 `eval/cases/010-correct-02/case.json`

- `case_id=case_010`；导数题；`case_type=main`。
- 学生步骤语义正确，但逐步使用同义改写，与参考不是逐字相同。
- `gold.first_error=null`。
- 预期本地基线误报 1 例，用于显式暴露本地字面比对的局限；若本地判出 k，按误报记录并分析原因，不修改标签。

### (c) `eval/cases/README.md` 窄同步

- 表头状态行（L6）注明 CR-0003。
- L11 把“当前所有评测指标与运行结果均为未验证”改为“本地基线已跑，见 `eval/reports/`；模型路径未验证”。
- L17 的 `topic` 取值补 `correct`；正确类目录使用 `correct`，使 `009-correct-01`/`010-correct-02` 不违反 §1。
- L175–177 的规模改为：P1 为 001–010 共 10 例（正确类 009/010）；P2 仍补到 020 共 20 例，正确类共 5 例，009/010 已提前到 P1，P2 补 013/014/015；变式与 016–020 主题覆盖保持原意。

### (d) `docs/BLUEPRINT.md` 四处窄同步

- L145：P1 行“8 个诊断夹具”→“10 个诊断夹具（含 2 例正确类 009/010）”；“报告 001–008”→“报告 001–010”。
- L222–223：009/010 两行的阶段列 `P2`→`P1`。
- L235：`eval/reports/README.md` 的阶段列 `P2`→`P1`。
- 在 L235 之后追加新 L236：`| 77 | eval/reports/p1-baseline-local.md | DS | P1 | 否 | 否 |`。

## 3. 窄同步清单（行号）

| 文件 | 行号 | 改动 |
|---|---|---|
| `eval/cases/README.md` | L6 | 状态行注明 CR-0003 |
| `eval/cases/README.md` | L11 | 改为“本地基线已跑，见 `eval/reports/`；模型路径未验证” |
| `eval/cases/README.md` | L17 | `topic` 增加 `correct`，正确类目录用 `correct` |
| `eval/cases/README.md` | L175–177 | 改为 P1 001–010、P2 补到 020、正确类提前到 P1 的说明 |
| `docs/BLUEPRINT.md` | L145 | 夹具数改 10、报告范围改 001–010 |
| `docs/BLUEPRINT.md` | L222–223 | 009/010 计划阶段 P2→P1 |
| `docs/BLUEPRINT.md` | L235 | `eval/reports/README.md` 计划阶段 P2→P1 |
| `docs/BLUEPRINT.md` | 新 L236（追加） | 追加顺序 77 的 `eval/reports/p1-baseline-local.md` |
| `server/prompts/localize.md` | L38 | 输出 schema 的 `evidence` 占位符改为“<1–2句依据；无错时写固定句>” |

## 4. 同批 R3 产物（由 R3 任务授权，不改变本 CR 的四项范围）

- 新增 `eval/reports/p1-baseline-local.md`：harness 原文 + 口径、选择偏差、逐例分析、P2 局限与门槛建议。
- 新增 `eval/reports/README.md`：报告命名、生成者、复现命令与复核约定。
- 新增 `docs/project-plan.md` v0.1：项目计划书初稿。
- `server/prompts/localize.md` 只改第 38 行，其余行不动。
- 以上属于本轮任务 2–5 的交付，不改写既有契约；实际数字以 harness 输出为准。

## 5. 明确不做与边界

- 不修改 001–008 已有夹具的任何内容，不改写它们的标签。
- 不修改 `docs/contracts/data_model.md`、`docs/COLLAB.md`、`docs/reviews/**`、`eval/harness/**`、`app/**`、`server/` 其余文件、`CODEOWNERS`、`.env*`、根 `README.md`、`AGENTS.md`。
- 不改变七步编号、评价口径、匿名约束或里程碑日期。
- 不把文档状态从“已冻结”改为其他状态；窄同步只按上表行号。
- 不执行 Git 写操作，不提交密钥或个人/机构信息，不伪造 harness 输出或门槛。

## 6. 影响范围与验收

- 夹具总量：P1 从 8 个诊断夹具变为 001–010 共 10 例，其中 009/010 为正确类。
- 预期影响：误报率分母从 0 变为 2；009 预期本地 0 误报，010 预期本地误报 1 例；实际结果必须运行只读 harness，以 `eval/reports/p1-baseline-local.md` 的原文为准。
- 对 k 命中率与类型一致率：正确类没有金标首错，不进入这两个指标的误差样本分母；报告仍按 `data_model.md` §4 的分子/分母口径写明排除项。
- 对模型路径：本轮没有真实模型冒烟，四个 Prompt 仍为未验证；本地基线 8/8 的选择偏差会写入报告。
- 验收：两例 top-level 仅 4 键、`gold` 仅 2 键、`gold.first_error=null`、逐行与 `gold.student_steps` 一致、序号和引用顺序一致；harness 实跑 n=10；报告完整保留原文，窄改之外的文件无差异。

## 7. 回退方式

- 本轮只有内容与文档资产，不涉及数据库迁移或运行时代码。
- 如需回退，以 R3 开始前实际基线 `85a50ff` 为参照，对协调者提交 R3 的提交使用新的 revert 提交，或用具体路径恢复到该提交；不重写历史。
- 新增的 009/010、两个报告文件与项目计划 v0.1 可直接移除或按 CR 恢复；窄同步文件按上表行号回滚。
- 回退后需重跑 harness 并核对报告是否与样本集一致；不得只改文档数字留着旧报告。
