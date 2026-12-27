# R19 verify 小样本记录（12 条构造样本）

> 构造样本、非真人重写，仅 12 条；期望标签由构造方式预先决定，未按 verify 输出修改。以下只记原始结果，不构成准确率或质量结论。

| 项目 | 内容 |
|---|---|
| 写入者 / 日期 | DS / 2026-12-27 |
| 输入 | `docs/reviews/codex/r18-verify-samples.md`（12 条：正确 4 / 错误 4 / 删尾或断链 4） |
| 判定口径 | 期望标签 = 构造方式预先设定的类别；local/model 的“实际”取自原导出表 |
| 执行 | local 为本地规则；model 为 WorkBuddy 验收补记的模型口径单次实跑 |

## 1. 原始计数

| 期望组 | 条数 | local 期望=实际 | model 期望=实际 |
|---|---:|---:|---:|
| 正确（参考链原文） | 4 | 4/4 | 4/4 |
| 错误（预置学生链原样） | 4 | 4/4 | 4/4 |
| 删尾/断链（期望 incomplete） | 4 | 0/4 | 3/4 |
| **合计** | **12** | **8/12** | **11/12** |

## 2. 逐条实际结果与不一致项

| 编号 | case_id | 构造方式 | 期望 | local 实际 | model 实际 | 不一致项 |
|---|---|---|---|---|---|---|
| 01 | case_001 | 参考链原文 | correct | correct | correct | 无 |
| 02 | case_001 | 预置学生链原样 | incorrect | incorrect | incorrect | 无 |
| 03 | case_001 | 参考链去掉最后一步 | incomplete | **correct** | incomplete | local 判 correct，非 incomplete |
| 04 | case_005 | 参考链原文 | correct | correct | correct | 无 |
| 05 | case_005 | 预置学生链原样 | incorrect | incorrect | incorrect | 无 |
| 06 | case_005 | 参考链去掉最后一步 | incomplete | **correct** | incomplete | local 判 correct，非 incomplete |
| 07 | case_016 | 参考链原文 | correct | correct | correct | 无 |
| 08 | case_016 | 预置学生链原样 | incorrect | incorrect | incorrect | 无 |
| 09 | case_016 | 参考链去除中间一步 | incomplete | **incorrect** | incomplete | local 判 incorrect，非 incomplete |
| 10 | case_017 | 参考链原文 | correct | correct | correct | 无 |
| 11 | case_017 | 预置学生链原样 | incorrect | incorrect | incorrect | 无 |
| 12 | case_017 | 参考链去除中间一步 | incomplete | **incorrect** | **correct** | local 判 incorrect（非 incomplete）；model 判 correct（非 incomplete） |

- local 的不一致项：03/06 判为 correct；09/12 判为 incorrect。原表 local reason 分别为“重写后的步骤链与参考解一致”“重写后的步骤链与参考解一致”“重写后的第 2 步仍与参考解不一致”“重写后的第 2 步仍与参考解不一致”。
- model 的唯一不一致项：12 判为 correct。model 在 03/06/09 给出 incomplete；其余 8 条与期望一致。
- 因而 12 条 **local 期望=实际 8/12、model 期望=实际 11/12**；这是对预置构造标签的逐条匹配记录，不是 verify 的准确率或质量评价。

## 3. 已观察行为与边界

- 删尾/断链时，local 规则出现 `incomplete` 以外的结果：03/06 为 correct，09/12 为 incorrect。**这是本次已观察行为，未做修复**；不得把它说成规则已修正或模型已跑赢。
- 模型口径只跑 1 次、使用同一 key，没有重复运行、跨模型、跨提示或跨参数对比；这 11/12 只是该次、这 12 条构造输入的记录。
- 12 条样本是团队构造的，不是真人重写，也不是随机抽样；样本量小、期望来自构造约定。不得外推为总体准确率、提示质量、学习收益或生产可用性。
- **verify 准确率 / 真人重写验证仍未做**；4.4/4.5、hint 正式质量、verify 判定质量均不由此记录验证。R18 的 12 条输入及其期望未被本轮改动。
- 本报告未改 `docs/reviews/codex/r18-verify-samples.md`、`eval/cases/**` 或 `eval/reports/p0-model-local.md` 等既有报告；不把本记录并入 `docs/contracts/data_model.md` §4 的正式指标。
