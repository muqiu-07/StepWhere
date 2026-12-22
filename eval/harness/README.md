# StepWhere 离线评测 Harness

## 用法

从仓库根目录运行：

```powershell
.venv/Scripts/python.exe eval/harness/run.py
.venv/Scripts/python.exe eval/harness/run.py --mode local
```

脚本把仓库根加入 `sys.path`，使用 PEP 420 命名空间包直接导入引擎。默认 `--mode local` 固定走本地路径，即使环境存在模型密钥也不会联网或调用模型。

模型路径需要进程环境中的 `DEEPSEEK_API_KEY`：

```powershell
.venv/Scripts/python.exe eval/harness/run.py --mode model
```

- 缺少 key 时只输出一行错误说明并返回退出码 2。
- `model` 模式走生产 `align_steps` / `localize_steps`，模型失败时沿用生产本地回退。
- 报告末尾追加脱敏的 `模型调用统计`，包括各 Prompt 的 `calls`、`ok`、失败类别计数，以及 align/localize 的模型与本地回退例数；其后 `逐例路径` 表按 case 列出 align/localize 各自是 `model`、`fallback_local` 还是 `skipped_align_failed`。
- 模型模式不保证得到与 local 相同的样本数、命中率或误报率。
- `model` 与 `local` 都不写报告文件、不写业务 SQLite，也不修改夹具。

## 输入与输出

- 输入：只读扫描 `eval/cases/*/case.json`。
- 预测阶段只读取 `case`、`reference_steps`、`student_raw_input`。
- 全部预测结束后，打分阶段才读取 `gold.student_steps` 与 `gold.first_error`。
- 输出：stdout 上的 Markdown 报告；不写报告文件，不写业务 SQLite，不修改夹具。
- 报告含逐例结果、评估总数、各指标分子/分母、命中数、排除项、引擎 mode、生成时间和基线局限。
- 任一指标分母为 0 时显示“不可计算（分母 0）”，不写成 0 或 0%。

## 指标口径

- `split_exact`：`docs/contracts/data_model.md` §4.1，整链步骤边界集合完全一致才算命中。
- `k_hit`：§4.2，只比较 `FirstError.k`；系统未给出首错仍进入分母。
- `type_hit`：§4.2b，只在 `k` 命中的样本中比较 `error_type`。
- `false_positive`：§4.3，只在金标 `first_error=null` 的样本中计算非空预测比例。

## 不做什么

- `local` 模式不调用 HTTP 或真实模型；`model` 模式只通过生产 gateway 调用已配置的模型端点。
- 两种模式都不调用 FastAPI、不写报告文件或业务数据库。
- 不修改 `eval/cases/**`，不读取 gold 参与预测，不按题目编号或题干分支。
- 不生成、重写或提交 `eval/reports/**`；落盘报告由 DS 在获批流程中负责。
- 不把工程集结果外推成真实用户效果。

## 本地基线局限

切分在 P1 为按行确定性规则，指标 1 不体现语义切分能力；本地对齐仅识别与参考文本不一致的步骤，无法识别同义改写中的错误。

## 真实运行输出

以下为当前 20 例本地基线实测输出（生成时间 `2026-12-22T13:46:58+08:00`）；历史正式报告仍以 `eval/reports/**` 中 DS/负责人冻结版本为准。

```text
# StepWhere 离线评测报告

- 引擎模式：local
- 生成时间：2026-12-22T13:46:58+08:00
- 评估总数 n：20
- 步骤切分评测数 n：20；命中数：20
- 首错 localize 评测数 n：13；k 命中数：8
- k 命中率：8/13 = 61.54%
- 类型一致率：分母 n_k_hit=8，分子=8；8/8 = 100.00%
- 误报率：2/7 = 28.57%
- 步骤切分指标：20/20 = 100.00%

## 逐例结果

| case_id | split_ok | gold_k | pred_k | k_hit | gold_type | pred_type | type_hit | 诊断状态 |
|---|---|---:|---:|---|---|---|---|---|
| case_001 | 是 | 2 | 2 | 是 | 概念 | 概念 | 是 | auto |
| case_002 | 是 | 3 | 3 | 是 | 计算 | 计算 | 是 | auto |
| case_003 | 是 | 2 | 2 | 是 | 计算 | 计算 | 是 | auto |
| case_004 | 是 | 3 | 3 | 是 | 审题 | 审题 | 是 | auto |
| case_005 | 是 | 4 | 4 | 是 | 概念 | 概念 | 是 | auto |
| case_006 | 是 | 2 | 2 | 是 | 方法 | 方法 | 是 | auto |
| case_007 | 是 | 3 | 3 | 是 | 审题 | 审题 | 是 | auto |
| case_008 | 是 | 4 | 4 | 是 | 方法 | 方法 | 是 | auto |
| case_009 | 是 | null | null | 排除 | null | null | 排除 | no_error |
| case_010 | 是 | null | 1 | 排除 | null | 计算 | 排除 | auto |
| case_011 | 是 | null | null | 排除 | null | null | 排除 | no_error |
| case_012 | 是 | null | null | 排除 | null | null | 排除 | no_error |
| case_013 | 是 | null | null | 排除 | null | null | 排除 | no_error |
| case_014 | 是 | null | null | 排除 | null | null | 排除 | no_error |
| case_015 | 是 | null | 1 | 排除 | null | 计算 | 排除 | auto |
| case_016 | 是 | 2 | 1 | 否 | 概念 | 计算 | 排除 | auto |
| case_017 | 是 | 3 | 1 | 否 | 计算 | 计算 | 排除 | auto |
| case_018 | 是 | 2 | null | 否 | 方法 | null | 排除 | manual_review |
| case_019 | 是 | 3 | 1 | 否 | 概念 | 计算 | 排除 | auto |
| case_020 | 是 | 2 | null | 否 | 概念 | null | 排除 | manual_review |

## 排除项列表

- 切分评测排除：无
- 首错定位排除（金标 first_error=null）：case_009, case_010, case_011, case_012, case_013, case_014, case_015
- 类型一致率排除（k 未命中或金标无首错）：case_009, case_010, case_011, case_012, case_013, case_014, case_015, case_016, case_017, case_018, case_019, case_020
- 误报率排除（金标存在首错）：case_001, case_002, case_003, case_004, case_005, case_006, case_007, case_008, case_016, case_017, case_018, case_019, case_020

## 基线口径说明

切分在 P1 为按行确定性规则，指标 1 不体现语义切分能力；本地对齐仅识别与参考文本不一致的步骤，无法识别同义改写中的错误

本报告是离线工程基线，不代表真实用户效果；全文只读，未写入任何文件。
```

1. 001–008 是按本地可判性构造的错例（首错前步骤与参考逐字一致、错步与参考差异大），所以切分 15/15、k 命中 8/8、类型一致 8/8 均存在选择偏差，不代表真实能力。
2. 误报率分母为 `gold.first_error=null` 的 7 例（009–015）：009/011/012/013/014 判为 `no_error`（0 误报）；010（同义改写）与 015（同义改写）被判出 k=1，误报 2 例 → `2/7 = 28.57%`。这是本地字面比对的局限实证，不是学生错误；分母为 0 时必须写“不可计算（分母 0）”，不得写成 0 或 0%。
3. 本地 `error_type` 启发式顺序为“审题→概念→计算→方法”，与 `eval/cases/README.md` §4 及 localize Prompt 的“审题→概念→方法→计算”不同；本地结果只是工程基线，类型一致率不可跨路径直接比较。
4. 真实 DeepSeek 路径仍未用真实密钥验证；本地 mock 验证见 `docs/reviews/codex/p0-model-run-report.md`。4.4 提示后独立重做正确率与 4.5 7 日留存本轮不产出，不写成 0。
