# StepWhere 评测报告约定

| 项目 | 内容 |
|---|---|
| 归属 | `eval/reports/**` 归 DS；harness 代码归 CODEX |
| 生成者 | DS 编排，数据来自 `eval/harness/run.py` 的实际输出 |
| 版本 | v0.1（P1 收尾） |

## 命名

报告文件使用 `p<阶段>-<口径>.md`，例如 `p1-baseline-local.md`：
`p1` 表示 P1 阶段，`baseline` 表示基线，`local` 表示本地确定性规则口径。
文件名只使用小写字母、数字、连字符和 `.md`，不含个人或机构信息。

`p2-baseline-local.md` 为 P2-A 阶段基线（n=15，非 P2 终版；016–020 补齐后另跑另报告，不覆盖本报告数字）。

`p2-final-local.md` 为 P2 终版本地报告（n=20）；P2-A 的 n=15 阶段基线保留不改，引用终版结论时以本报告为准。

`hint-rubric.md` 为提示质量小评测口径设计稿，不出正式分数，不并入 data_model §4 指标。

`p0-model-protocol.md` 为 P0 模型路径预注册协议；`p0-model-local.md` 为按该协议执行的 WorkBuddy 单次真实模型结果（deepseek-chat，n=20，单次工程集，不代表普遍能力）。

`p0-user-trial-protocol.md` 为 P0 第 3 项（4.4 定性小验证）操作手册，不含结果；执行回填后另写 `p0-user-trial-results.md`。

`p0-user-trial-simulated.md` 为 AI 机械生成的合成占位数据（非真人、非证据、不计入任何指标与 4.4/4.5），仅演示记录结构，待真人执行后以 p0-user-trial-results.md 为准。

- `hint-rubric-scores-model.md` 为 R19 对 13 条模型口径 hint 的 DS 单评记录（非盲、非金标、非正式）；与本地 `hint-rubric-scores.md` 仅并列呈现，不作优劣比较。
- `verify-small-sample.md` 为 R19 的 12 条构造 verify 小样本记录（**修复前快照**：期望=实际 local 8/12、model 11/12）；非真人重写，不构成准确率或质量结论，不再作为修复后口径。
- `docs/quality/test-report.md` 为 R19 的测试文档草稿（复赛材料基础），不是最终验收报告；未验证项以该文为准。
- `docs/reviews/codex/r19-verify-samples-v131-model.md` 为 v1.3.1 模型口径 12 条原始输出（local/model 均 12/12；单次、temperature 0；非金标）。
- verify 修复后口径以 `docs/reviews/codex/r19-residual-fixes-report.md` §2.1（local 12/12）与 `docs/reviews/codex/r19-verify-samples-v131-model.md`（model 12/12）为准；模型对“结构完整但内容错”的链仍直接采用模型 result/reason，未做交叉仲裁，verify 准确率仍未评。
- `docs/reviews/codex/r18-verify-samples.md` 的 8/12 与 `verify-small-sample.md` 的 8/12/11/12 为修复前快照，保留不覆盖，不再作为修复后口径。

## 生成与复现

DS 从仓库根目录运行 harness，把实际输出整段保留在报告开头：

```powershell
.venv\Scripts\python.exe eval/harness/run.py
```

报告随后可按需要追加口径、选择偏差声明、逐例分析、局限和门槛建议；追加内容不得改动已贴入的 harness 数字。
harness 代码归 CODEX；DS 负责报告编排与落盘。协调者、CODEX 或其他读者可按同一命令复核。

## 数字与复核

- 所有指标、n、分子、分母、排除项和逐例结果以 harness 实际输出为准，不得手改数字、补造样本或改变分母。
- 分母为 0 的指标必须写“不可计算”并说明原因，不得写 0 或 0%。
- 引擎模式为 `local` 时，报告必须说明模型路径未验证，且本地结果不代表真实用户能力。
- 已知夹具选择偏差、正确类不足或运行限制，应在报告的偏差与局限节明说。
- 协调者复核时重跑 harness；若代码或夹具变化导致数字变化，应重出报告并保留旧报告，不静默覆盖数字。
- 本目录存放报告，不存放密钥、真实用户数据或未经核验的结论。
