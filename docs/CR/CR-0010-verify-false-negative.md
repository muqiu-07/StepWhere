# CR-0010 verify 漏报专项夹具（独立检查集）

| 项目 | 内容 |
|---|---|
| 状态 | 提议（R21-DS 规格；实现待 CODEX R22） |
| 日期 | 2027-01-02 |
| 基线 | main @ 91bae4a（tag r22，224 跟踪文件，clean） |
| 提出 / 后续 owner | DS 负责设计；CODEX 负责 R22 runner 与运行 |

## 1. 目的

补充 verify 的漏报方向证据，回应 `docs/quality/test-report.md` §5“已知缺陷与局限”第 1 项所指出的两个问题：模型对“结构完整但内容错”的链未做仲裁，以及当前缺少漏报方向的专项夹具。本 CR 只定义独立检查集与字段，不把夹具结果写成产品质量或效果结论。

## 2. 范围与边界

只新增独立目录 `eval/verify-fn/` 下的 `cases.json`（本 CR 不改 runner）。**不接入 n=20 主口径**：不改 `eval/harness/`、`eval/cases/`、`eval/reports/`，不改 n=20 分母、指标或既有夹具，也不覆盖既有 12 条 verify 构造样本。该集是专项检查集，不是随机抽样或真人重写，不构成关于准确率的结论；用例数不足的类别不写分母为 0 的指标。

## 3. 字段定义

`cases.json` 为 UTF-8 JSON 对象，顶层含 `schema_version`（固定 `verify-fn-v1`）、`scope`（说明为独立检查集）与 `cases`（用例数组）。每条用例含：`id`（唯一字符串）、`kind`（`complete_but_content_wrong` 或 `other_boundary`）、`student_steps` 与 `reference_steps`（数组；元素为 `seq` 正整数与 `content` 非空字符串，`seq` 从 1 连续）、`expected`（`correct` / `incorrect` / `incomplete`）、`expected_reason_class`（预期理由的细分标签）、`note`（构造意图与边界）。`expected_reason_class` 取值如 `wrong_final_expression`、`wrong_intermediate_expansion`、`wrong_theorem_condition`、`wrong_conclusion_direction`、`missing_reference_step`、`acceptable_equivalent_rewrite`；它是对期望的分类标签，不是实际 reason 文案。

## 4. 用例分层与后续

至少 5 条，其中 `complete_but_content_wrong`（结构完整但内容错）至少 3 条，其余为其他漏报或边界至少 2 条。R22 由 CODEX 实现独立 runner，报告须逐条列 `expected` 与实际结果，不改本 CR 与基准标签；runner 不并入 harness。

`expected` 是设计时依据数学正确性与契约给出的期望，不是当前 verify 的实测结果；本轮未运行 runner，也无 actual 字段。若实际结果与期望不一致，runner 报告须原样保留差异并提交 DS 复核，不得回改期望来凑通过。
