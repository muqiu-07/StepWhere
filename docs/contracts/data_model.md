# StepWhere 数据契约（data model）

| 项目 | 内容 |
|---|---|
| 版本 | v1.0 |
| 状态 | 已冻结（2026-12-21）；CR-0005 窄同步 |
| 写入者 | DS |
| 会签 | CODEX（已会签：`docs/reviews/codex/feasibility.md`） |
| 依赖 | `docs/COLLAB.md` v1.0 |
| 最后更新 | 2026-12-22 |

## 1. 约定

- JSON 使用 UTF-8；下列类型采用 `string`、`integer`、`number`、`boolean`、`array<T>`、`object` 写法。
- 所有日期时间均为带时区偏移的 ISO 8601 字符串，例如 `2026-12-20T10:00:00+08:00`。
- 所有 `*_id` 为稳定、不透明的字符串；文档示例使用 `case_001`、`step_001_1` 等便于阅读的格式。
- `k`、`seq`、`attempt_no` 从 1 开始计数；`step_ids`、`reference_step_ids` 的顺序即步骤链顺序。
- `confidence` 取值范围为闭区间 `[0, 1]`；`0` 表示无把握，`1` 表示确定。
- 本契约之外的字段不得擅自添加；需要新增或改枚举时必须走 CR。
- `learner_id` 为匿名标识（如 `anon_7f3a2c91`），不得存放姓名、学号、手机号、个人邮箱或设备账号。
- 标为“可选”的字段可以省略或置 `null`，但条件必填仍须满足。

## 2. 七个业务对象

### 2.1 Case

| 字段 | 类型 | 必填 | 约束 | 说明 |
|---|---|---|---|---|
| `case_id` | string | 是 | 唯一；`^case_[0-9]{3,}$` | 题目 ID |
| `title` | string | 是 | 1–120 字符 | 题目标题 |
| `subject` | string | 是 | `calculus` / `linear_algebra` / `probability` / `other` | 学科 |
| `stem` | string | 是 | 1–4000 字符 | 题干；可含 `$...$` LaTeX |
| `case_type` | string | 是 | `main` / `variant` | 主题或变式 |
| `variant_of_case_id` | string \| null | 否 | 指向 `Case.case_id`；`case_type=variant` 时必填 | 变式对应的主题 |
| `reference_step_ids` | array<string> | 是 | 至少 1 项；必须按参考解顺序指向 `owner_type=reference` 的 `Step` | 参考解步骤链 |
| `difficulty` | string | 是 | `easy` / `medium` / `hard` | 难度 |
| `tags` | array<string> | 否 | 每项 1–40 字符；去重 | 知识点/检索标签 |
| `source` | string | 是 | `seed` / `textbook` / `user_input` / `generated` | 题目来源 |
| `created_at` | string | 是 | ISO 8601 | 创建时间 |
| `active` | boolean | 是 | 仅 `true` 可进入默认出题池 | 是否启用 |

完整示例：

```json
{
  "case_id": "case_001",
  "title": "极限题：等价无穷小替换",
  "subject": "calculus",
  "stem": "求极限：当 x 趋于 0 时，sin x / x 的值。",
  "case_type": "main",
  "variant_of_case_id": null,
  "reference_step_ids": [
    "step_ref_001_1",
    "step_ref_001_2",
    "step_ref_001_3"
  ],
  "difficulty": "easy",
  "tags": [
    "limit",
    "equivalent-infinitesimal"
  ],
  "source": "seed",
  "created_at": "2026-12-20T10:00:00+08:00",
  "active": true
}
```

### 2.2 Step

| 字段 | 类型 | 必填 | 约束 | 说明 |
|---|---|---|---|---|
| `step_id` | string | 是 | 唯一 | 步骤 ID |
| `case_id` | string | 是 | 指向 `Case.case_id` | 所属题目 |
| `attempt_id` | string \| null | 否 | `owner_type=student` 时必填；参考步骤为 `null` | 所属作答 |
| `owner_type` | string | 是 | `reference` / `student` | 参考步骤或学生步骤 |
| `seq` | integer | 是 | ≥ 1；同一链内连续且唯一 | 链内顺序 |
| `content` | string | 是 | 1–2000 字符 | 步骤文本，用于切分/校对 |
| `latex` | string \| null | 否 | 合法 KaTeX 字符串 | 公式渲染形式 |
| `source` | string | 是 | `reference` / `ocr` / `manual` / `split` | 步骤来源 |
| `ocr_confidence` | number \| null | 否 | `[0, 1]`；`source=ocr` 时必填 | OCR 置信度 |
| `status` | string | 是 | `active` / `deleted` | 仅 `active` 进入当前链 |
| `created_at` | string | 是 | ISO 8601 | 创建时间 |

完整示例：

```json
{
  "step_id": "step_001_1",
  "case_id": "case_001",
  "attempt_id": "attempt_001",
  "owner_type": "student",
  "seq": 1,
  "content": "当 x 趋于 0 时，sin x 与 x 是等价无穷小。",
  "latex": "\\lim_{x\\to 0}\\frac{\\sin x}{x}=1",
  "source": "ocr",
  "ocr_confidence": 0.94,
  "status": "active",
  "created_at": "2026-12-20T10:03:00+08:00"
}
```

### 2.3 Align

| 字段 | 类型 | 必填 | 约束 | 说明 |
|---|---|---|---|---|
| `align_id` | string | 是 | 唯一 | 对齐记录 ID |
| `attempt_id` | string | 是 | 指向 `Attempt.attempt_id` | 被对齐的作答 |
| `case_id` | string | 是 | 指向 `Case.case_id` | 所属题目 |
| `mappings` | array<object> | 是 | 可空数组；每项含下列子字段 | 学生步骤到参考步骤的映射 |
| `mappings[].student_step_id` | string | 是 | 必须属于该作答的 `step_ids` | 学生步骤 |
| `mappings[].reference_step_ids` | array<string> | 是 | 至少 1 项；必须指向该题的参考步骤 | 对应参考步骤 |
| `mappings[].relation` | string | 是 | `match` / `partial` | 匹配程度 |
| `mappings[].confidence` | number | 是 | `[0, 1]` | 该映射置信度 |
| `unmatched_student_step_ids` | array<string> | 是 | 与该作答的有效步骤不重复；且不在 `mappings` 中 | 多出的学生步骤 |
| `unmatched_reference_step_ids` | array<string> | 是 | 与该题的参考步骤不重复；且不在 `mappings` 中 | 缺失的参考步骤 |
| `strategy` | string | 是 | `exact` / `latex` / `semantic` / `manual` | 对齐策略 |
| `confidence` | number | 是 | `[0, 1]` | 整体置信度 |
| `status` | string | 是 | `draft` / `confirmed` / `failed` | 对齐状态 |
| `created_at` | string | 是 | ISO 8601 | 创建时间 |

完整示例：

```json
{
  "align_id": "align_001",
  "attempt_id": "attempt_001",
  "case_id": "case_001",
  "mappings": [
    {
      "student_step_id": "step_001_1",
      "reference_step_ids": ["step_ref_001_1"],
      "relation": "match",
      "confidence": 0.99
    },
    {
      "student_step_id": "step_001_2",
      "reference_step_ids": ["step_ref_001_2"],
      "relation": "partial",
      "confidence": 0.82
    },
    {
      "student_step_id": "step_001_3",
      "reference_step_ids": ["step_ref_001_3"],
      "relation": "match",
      "confidence": 0.95
    }
  ],
  "unmatched_student_step_ids": [],
  "unmatched_reference_step_ids": [],
  "strategy": "semantic",
  "confidence": 0.88,
  "status": "confirmed",
  "created_at": "2026-12-20T10:05:00+08:00"
}
```

### 2.4 FirstError

| 字段 | 类型 | 必填 | 约束 | 说明 |
|---|---|---|---|---|
| `first_error_id` | string | 是 | 唯一 | 首错记录 ID |
| `attempt_id` | string | 是 | 指向 `Attempt.attempt_id` | 所属作答 |
| `case_id` | string | 是 | 指向 `Case.case_id` | 所属题目 |
| `k` | integer | 是 | `1 ≤ k ≤ len(Attempt.step_ids)` | 第一个不成立步骤的序号 |
| `step_id` | string | 是 | 等于 `Attempt.step_ids[k-1]` | 对应步骤 |
| `error_type` | string | 是 | `概念` / `计算` / `审题` / `方法` | 错误类型 |
| `evidence` | string | 是 | 1–500 字符 | 指出该步不成立的具体证据 |
| `confidence` | number | 是 | `[0, 1]` | 定位置信度 |
| `fallback` | string | 是 | `none` / `ask_user_select_step` / `manual_review` / `demo_mode` | 降级动作 |
| `source` | string | 是 | `auto` / `user_selected` / `fallback_demo` | 首错来源 |
| `created_at` | string | 是 | ISO 8601 | 创建时间 |

完整示例：

```json
{
  "first_error_id": "ferr_001",
  "attempt_id": "attempt_001",
  "case_id": "case_001",
  "k": 2,
  "step_id": "step_001_2",
  "error_type": "计算",
  "evidence": "该步把 sin x 展开到 x 后，遗漏了分母 x 的符号处理，导致下一步符号相反。",
  "confidence": 0.86,
  "fallback": "none",
  "source": "auto",
  "created_at": "2026-12-20T10:06:00+08:00"
}
```

### 2.5 Hint

| 字段 | 类型 | 必填 | 约束 | 说明 |
|---|---|---|---|---|
| `hint_id` | string | 是 | 唯一 | 提示 ID |
| `attempt_id` | string | 是 | 指向收到提示的作答 | 所属作答 |
| `case_id` | string | 是 | 指向 `Case.case_id` | 所属题目 |
| `first_error_id` | string | 是 | 指向 `FirstError.first_error_id` | 对应首错 |
| `k` | integer | 是 | 等于对应 `FirstError.k` | 目标步骤序号 |
| `target_step_id` | string | 是 | 等于对应 `FirstError.step_id` | 目标步骤 |
| `hint_text` | string | 是 | 1–300 字符 | 只针对第 k 步的提示 |
| `scope` | string | 是 | 固定为 `step_only` | 禁止给后续步骤或完整解答 |
| `source` | string | 是 | `template` / `model` / `demo` | 提示来源 |
| `model` | string \| null | 否 | 模型标识，不含密钥 | 便于复现 |
| `prompt_version` | string \| null | 否 | 例如 `hint-v0` | 便于复现 |
| `created_at` | string | 是 | ISO 8601 | 创建时间 |

完整示例：

```json
{
  "hint_id": "hint_001",
  "attempt_id": "attempt_001",
  "case_id": "case_001",
  "first_error_id": "ferr_001",
  "k": 2,
  "target_step_id": "step_001_2",
  "hint_text": "检查第 2 步：把 sin x 替换成 x 后，分母和后续符号是否仍然一致？",
  "scope": "step_only",
  "source": "model",
  "model": "vlm-demo",
  "prompt_version": "hint-v0",
  "created_at": "2026-12-20T10:07:00+08:00"
}
```

### 2.6 Attempt

| 字段 | 类型 | 必填 | 约束 | 说明 |
|---|---|---|---|---|
| `attempt_id` | string | 是 | 唯一 | 作答 ID |
| `case_id` | string | 是 | 指向 `Case.case_id` | 所属题目 |
| `learner_id` | string | 是 | 匿名；`^anon_[a-z0-9]+$` | 学习者匿名标识 |
| `attempt_no` | integer | 是 | ≥ 1；同一 `learner_id` + `case_id` 内递增 | 第几次作答 |
| `parent_attempt_id` | string \| null | 否 | 指向同 `learner_id`、同 `case_id` 的较早作答 | 提示后的重写作答 |
| `status` | string | 是 | `capturing` / `submitted` / `reviewed` / `diagnosed` / `hinted` / `verified` / `abandoned` | 当前状态 |
| `step_ids` | array<string> | 是 | `capturing` 时可为空；其他状态至少 1 项；按链序 | 当前步骤链 |
| `raw_input` | string \| null | 否 | 1–8000 字符；`image_ref` 为空且该作答没有父作答时必填；不含密钥 | 手动输入或 OCR 转写后的原始文本 |
| `image_ref` | string \| null | 否 | 不透明图片引用，不含密钥 | 原始图像位置 |
| `started_at` | string | 是 | ISO 8601 | 开始时间 |
| `submitted_at` | string \| null | 否 | ISO 8601；状态离开 `capturing` 后必填 | 提交链路时间 |
| `result` | string | 是 | `pending` / `correct` / `incorrect` / `incomplete` | 链路结论 |

完整示例：

```json
{
  "attempt_id": "attempt_001",
  "case_id": "case_001",
  "learner_id": "anon_7f3a2c91",
  "attempt_no": 1,
  "parent_attempt_id": null,
  "status": "diagnosed",
  "step_ids": [
    "step_001_1",
    "step_001_2",
    "step_001_3"
  ],
  "raw_input": "当 x 趋于 0 时，sin x 与 x 是等价无穷小。",
  "image_ref": "blob://local/attempt_001/page-1",
  "started_at": "2026-12-20T10:02:00+08:00",
  "submitted_at": "2026-12-20T10:04:00+08:00",
  "result": "pending"
}
```

### 2.7 MistakePattern

| 字段 | 类型 | 必填 | 约束 | 说明 |
|---|---|---|---|---|
| `pattern_id` | string | 是 | 唯一 | 失误模式 ID |
| `learner_id` | string | 是 | 匿名标识 | 学习者 |
| `error_type` | string | 是 | `概念` / `计算` / `审题` / `方法` | 错误类型 |
| `concept_tag` | string | 是 | 1–40 字符 | 失误关联的知识点 |
| `occurrence_count` | integer | 是 | ≥ 1 | 同一模式的出现次数 |
| `case_ids` | array<string> | 是 | 至少 1 项；去重 | 出现该模式的题目 |
| `variant_case_id` | string \| null | 否 | 指向 `case_type=variant` 的题目 | 待做/已做变式 |
| `variant_status` | string | 是 | `not_assigned` / `assigned` / `passed` / `failed` | 变式状态 |
| `variant_attempt_id` | string \| null | 否 | `passed` 或 `failed` 时必填 | 变式作答 |
| `first_seen_at` | string | 是 | ISO 8601 | 首次出现 |
| `last_seen_at` | string | 是 | ISO 8601；不得早于 `first_seen_at` | 最近出现 |

完整示例：

```json
{
  "pattern_id": "mp_001",
  "learner_id": "anon_7f3a2c91",
  "error_type": "计算",
  "concept_tag": "等价无穷小替换",
  "occurrence_count": 2,
  "case_ids": [
    "case_001",
    "case_004"
  ],
  "variant_case_id": "case_011",
  "variant_status": "assigned",
  "variant_attempt_id": null,
  "first_seen_at": "2026-12-20T10:06:00+08:00",
  "last_seen_at": "2026-12-20T10:20:00+08:00"
}
```

## 3. 跨对象不变量

- `Case.reference_step_ids` 必须全部指向 `owner_type=reference`、`status=active` 且 `case_id` 相同的 `Step`。
- 任一 `Attempt.step_ids` 必须全部指向 `owner_type=student`、`status=active`、`attempt_id` 与该作答一致的 `Step`；`seq` 连续递增。
- 没有父作答的 `Attempt` 在状态离开 `capturing` 时，`image_ref` 与 `raw_input` 至少一个非空；没有图片时必须有 `raw_input`。
- `Align.mappings` 中的学生步骤与 `unmatched_student_step_ids` 合起来恰好等于该作答当前链；其参考步骤与 `unmatched_reference_step_ids` 合起来恰好等于该题参考链。`status=failed` 时允许不满足，但不得继续自动定位。
- 同一 `attempt_id` 至多一个 `FirstError`；`FirstError.k` 必须落在当前链内，且 `step_id` 必须等于 `Attempt.step_ids[k-1]`。
- `Hint.k` 与 `Hint.target_step_id` 必须分别等于对应 `FirstError.k` 与 `FirstError.step_id`；`Hint` 不得指向其他步骤。
- 重写作答必须有 `parent_attempt_id`，且与该父作答的 `learner_id`、`case_id` 相同；父子之间至少存在一条指向父作答的 `Hint`。
- 一个作答至多有一个父子关系；同一题目、同一学习者一次只允许一条活动重写链（`attempt_no` 更大者为新作答）。
- `MistakePattern.variant_status=not_assigned` 时 `variant_case_id` 与 `variant_attempt_id` 必须为空；`assigned` 时必须有 `variant_case_id`；`passed` 或 `failed` 时还必须有 `variant_attempt_id`。
- 变式题（`Case.case_type=variant`）的作答在 diagnose 阶段得到 `no_error`（无 `FirstError`）时，该 `Attempt.status=verified`、`Attempt.result=correct`；匹配到 `MistakePattern` 时，`MistakePattern.variant_status=passed` 且 `variant_attempt_id` 指向该 `Attempt`。该路径不触发 verify 引擎，也不需要 retry。
- 非变式题的 `no_error` 保持 `Attempt.status=diagnosed`、`Attempt.result=pending`，且不产生 `MistakePattern`；变式作答有错时仍走 diagnose→retry→verify 原路径。
- 任何对象都不得出现真实身份信息、API 密钥或完整个人联系方式。

## 4. 五个评测指标

当前状态：**均未验证**。仓库尚无实现和评测运行结果；以下只规定可测口径。指标一至三由 `eval/harness` 在固定评测集上计算；指标四、五从实际运行数据计算。

### 4.1 步骤切分准确率

- **分子**：自动切分得到的边界集合与金标步骤边界集合完全相同的评测样本数。
- **分母**：具备金标切分边界、进入切分评测的全部样本数；系统未产出也计入分母，分子不命中。
- **口径**：边界取相邻步骤之间的切分位置；比较前只做空白和重复标点归一化。以自动输出为准，即使随后被用户校对也不改写评测结果。整链精确匹配（严格指标），不按步骤给部分分。
- **数据来源**：`eval/cases/*/case.json` 的金标学生步骤，与 `server/engine/split` 的自动输出；由 `eval/harness` 汇总。

### 4.2 首错定位准确率（k 命中率）

**主指标：k 命中率。**

- **分子**：金标首错非空，且系统给出的 `FirstError.k` 等于金标 `k` 的样本数。
- **分母**：金标首错非空的全部评测样本数；系统未产出 `FirstError` 也计入分母，分子不命中。
- **口径**：比较诊断阶段候选结果，不比较用户手动改选后的值；`k` 为 1-based。本指标只比较 `k`，不并入 `error_type`；`error_type` 的一致情况单独见 §4.2b。人工兜底样本仍按系统候选计分，同时保留其 `fallback` 以供诊断。
- **数据来源**：`eval/cases/*/case.json` 的 `gold.first_error`，与 `server/engine/localize` 的输出；由 `eval/harness` 汇总。

### 4.2b 类型一致率

**从指标：仅在 k 命中的样本中计算，单独报告，不并入 §4.2 主指标。**

- **分子**：在 §4.2 判定为 k 命中的样本中，系统 `FirstError.error_type` 也等于金标 `error_type` 的样本数。
- **分母**：§4.2 判定为 k 命中的样本数。
- **口径**：先按 §4.2 判定 `k` 命中，再在该子集中比较 `error_type`；只接受 `概念` / `计算` / `审题` / `方法` 四类之一。人工改选不计入。若分母为 0，记为“不可计算”，不得写成 0。
- **数据来源**：`eval/cases/*/case.json` 的 `gold.first_error`，与 `server/engine/localize` 的输出；由 `eval/harness` 汇总。

### 4.3 误报率

- **分子**：金标首错为空，但系统仍输出非空 `FirstError` 的样本数。
- **分母**：金标首错为空的全部评测样本数。
- **口径**：这是“把正确解答判成有错”的假阳性率；只有系统给出 `FirstError`（无论其 `fallback` 为何）才算误报，明确不输出或返回空不算。人工改选不计入。若分母为 0，指标记为“不可计算”，不得写成 0。
- **数据来源**：`eval/cases/*/case.json` 的 `gold.first_error=null` 样本，与 `server/engine/localize` 的输出；由 `eval/harness` 汇总。

### 4.4 提示后独立重做正确率

- **分子**：首次收到提示后，提交了重写作答，且该重写作答 `result=correct` 的初始作答数。
- **分母**：首次收到提示后至少提交了一次重写作答的初始作答数。
- **口径**：“首次”指该初始作答收到的第一条 `Hint`；“独立”指重写作答由学习者提交，期间没有第二条提示，也没有展示完整解答或演示答案。仅统计父子链完整、`parent_attempt_id` 可追溯的重写作答；未提交重写的作答不计入分母。同一初始作答多次重写时，只取时间最早的一条重写计入。
- **数据来源**：SQLite 中的 `Attempt` 与 `Hint` 记录：以 `Hint.attempt_id` 找到父作答，以 `Attempt.parent_attempt_id` 找到重写作答，读取其 `result`。

### 4.5 7 日留存

- **分子**：分母中的学习者在 D0+7 个自然日（Asia/Shanghai）内至少开始一次任一题目 `Attempt` 的人数。
- **分母**：完成首个主题（`Case.case_type=main`）作答、且 D0+7 观察日已经完整结束的匿名学习者人数；按 `learner_id` 去重。
- **口径**：“完成”指该主题作答进入 `verified` 且 `result` 为 `correct` 或 `incorrect`；D0 为完成该首个主题作答的本地自然日。只看 D0+7 当天，不把 D0+7 之前的回访算入。观察日尚未结束的学习者暂不进入分母，避免截断偏差。
- **数据来源**：`Attempt` 的 `learner_id`、`started_at`、`submitted_at`、`status`、`result` 与 `Case.case_type`；按 Asia/Shanghai 日历日聚合。

## 5. 字段消费映射

下表覆盖第 2 节所有字段；“消费”指读取该字段用于显示、计算或判定，不代表可以修改。`server/routes` 与 `server/storage` 对所有字段做路由和持久化，未逐行列出。

| 字段 | 消费模块 | 用途 |
|---|---|---|
| `Case.case_id` | app/capture、app/review、server/engine/split、server/engine/align、server/engine/localize、server/engine/hint、server/engine/verify、eval/harness | 选择、串联、评测索引 |
| `Case.title`、`Case.subject`、`Case.stem`、`Case.difficulty`、`Case.tags` | app/capture、app/review、eval/harness | 展示题目与筛选 |
| `Case.case_type`、`Case.variant_of_case_id` | app/capture、app/retry、eval/harness | 主题/变式路径 |
| `Case.reference_step_ids` | server/engine/align、server/engine/localize、eval/harness | 参考解对齐与首错定位 |
| `Case.source`、`Case.created_at`、`Case.active` | app/capture、eval/harness | 题目来源、时间与启用状态 |
| `Step.step_id`、`Step.case_id`、`Step.attempt_id`、`Step.owner_type`、`Step.seq`、`Step.status` | app/review、server/engine/split、server/engine/align、server/engine/localize、server/engine/hint、server/engine/verify、eval/harness | 身份、归属、顺序与生效状态 |
| `Step.content`、`Step.latex` | app/review、server/engine/split、server/engine/align、server/engine/localize、server/engine/hint、server/engine/verify、eval/harness | 展示、切分、对齐、定位与验证 |
| `Step.source`、`Step.ocr_confidence`、`Step.created_at` | app/capture、app/review、eval/harness | OCR 降级、来源审计与评测 |
| `Align.align_id`、`Align.attempt_id`、`Align.case_id`、`Align.created_at` | server/engine/localize、eval/harness | 对齐记录定位 |
| `Align.mappings`（含 `student_step_id`、`reference_step_ids`、`relation`、`confidence`） | server/engine/localize、eval/harness | 逐步映射、关系与置信度 |
| `Align.unmatched_student_step_ids`、`Align.unmatched_reference_step_ids` | server/engine/localize、eval/harness | 多余/缺失步骤判定 |
| `Align.strategy`、`Align.confidence`、`Align.status` | server/engine/localize、eval/harness | 定位门槛与失败降级 |
| `FirstError.first_error_id`、`FirstError.attempt_id`、`FirstError.case_id`、`FirstError.created_at` | server/engine/localize、server/engine/hint、eval/harness | 首错记录关联 |
| `FirstError.k`、`FirstError.step_id`、`FirstError.error_type` | app/diagnose、app/log、server/engine/hint、server/engine/verify、eval/harness | 首错展示、提示请求、统计与评测 |
| `FirstError.evidence`、`FirstError.confidence`、`FirstError.fallback`、`FirstError.source` | app/diagnose、server/engine/localize、server/engine/hint、eval/harness | 解释、置信度降级与审计 |
| `Hint.hint_id`、`Hint.attempt_id`、`Hint.case_id`、`Hint.first_error_id`、`Hint.k`、`Hint.target_step_id` | app/retry、server/engine/hint、eval/harness | 提示绑定与重写路径 |
| `Hint.hint_text`、`Hint.scope` | app/diagnose、app/retry、eval/harness | 展示第 k 步提示、检查作用域 |
| `Hint.source`、`Hint.model`、`Hint.prompt_version`、`Hint.created_at` | app/log、eval/harness | 提示来源、复现与审计 |
| `Attempt.attempt_id`、`Attempt.case_id`、`Attempt.learner_id`、`Attempt.attempt_no`、`Attempt.parent_attempt_id` | app/capture、app/retry、app/log、server/engine/split、eval/harness | 作答归属、重试链与统计 |
| `Attempt.status`、`Attempt.result` | app/review、app/retry、app/log、server/engine/verify、eval/harness | 当前阶段、结束判定与指标 |
| `Attempt.step_ids` | app/review、server/engine/align、server/engine/localize、server/engine/verify、eval/harness | 当前学生步骤链 |
| `Attempt.raw_input`、`Attempt.image_ref` | app/capture、server/engine/split、eval/harness | 手动/图像输入、OCR 兜底与评测 |
| `Attempt.started_at`、`Attempt.submitted_at` | app/log、eval/harness | 时长、留存与时间口径 |
| `MistakePattern.pattern_id`、`MistakePattern.learner_id`、`MistakePattern.error_type`、`MistakePattern.concept_tag` | app/log、app/retry、eval/harness | 失误聚合、变式选择与统计展示 |
| `MistakePattern.occurrence_count`、`MistakePattern.case_ids`、`MistakePattern.first_seen_at`、`MistakePattern.last_seen_at` | app/log、eval/harness | 频次、关联题目与时间范围 |
| `MistakePattern.variant_case_id`、`MistakePattern.variant_status`、`MistakePattern.variant_attempt_id` | app/retry、app/log、eval/harness | 一题变式的发放、完成与统计 |
