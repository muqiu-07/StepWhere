# CR-0002 修订蓝图：四页骨架、夹具规模与首错指标

| 项目 | 内容 |
|---|---|
| 状态 | 已批准 |
| 提出者 | DS（内容） |
| 裁决者 | 负责人（WorkBuddy 代记） |
| 执行 owner | DS |
| 关联提交 | 待协调者统一提交（本轮不执行 Git） |
| 日期 | 2026-12-21 |
| 依据 | 负责人批准的 R1 裁决；本 CR 原文见下方“负责人裁决” |

## 背景与证据

- 已落盘基线：COLLAB v0、BLUEPRINT v0、data_model v0、DS 自审 v0；引导提交 `4d93a45`、文档提交 `af4acae`、分支 `main`。
- 当前 BLUEPRINT §5 的 P1 产出/验收写“Web 五页骨架”，但 §6 顺序 46 的 `app/src/pages/log-page.vue` 放在 P2；两处不一致。
- 当前夹具 P1 只有 8 例、P2 规划为 12 例，且误报率的分母样本不足以支撑最终门槛；质量门槛 80%/60%/25% 被提前写死。
- 当前首错定位主指标把 `k` 与 `error_type` 一起算命中，无法分辨“位置找对”和“类型也说对”；需要拆分主指标与从指标。
- 当前 `eval/reports/**` 在 COLLAB 与 BLUEPRINT 中都没有 owner，批量评测报告无处归属。
- 当前 `app/src/fixtures/**` 归 DS 已写入 COLLAB，但 BLUEPRINT §7 的待会签项 8 仍显示待确认。
- 当前 `docs/project-plan.md` 计划在 P3 才出现，与竞赛项目计划书需要提前成稿、P3 只修订的安排不一致。

## 允许的改动

1. 新增 `docs/CR/CR-0002-amend-blueprint.md`（本文件）。
2. 修订 `docs/BLUEPRINT.md`：版本 v0 → v0.1；状态仍为待冻结；只落实下方六条裁决。
3. 修订 `docs/contracts/data_model.md`：版本 v0 → v0.1；§4.2 主指标改为 k 命中率，新增 §4.2b 类型一致率；其余指标、§2、§3 不动；不新增字段。
4. 新增 `eval/cases/README.md`：夹具约定、金标规则、四类 error_type 判定、指标取数与规模。
5. 按裁决 5 同步 `docs/COLLAB.md` 的最小必要部分：版本与“当前版本”文字、归属表追加 `eval/reports/**`、变更记录补 v0.1 行；其他内容不动。此项为 D3 末尾给出的窄权限同步，不扩大 DS 的长期 Git 权限。

## 明确不做

- 不新增业务对象，不改七个对象的字段或 §3 的不变量。
- 不改七步编号、七步顺序或七步之后的收尾支线定位。
- 不改匿名约束、P0–P3 的日期节点、2027-01-15 18:00 截止、1/12 提交、1/13 高数期末。
- 不改四个既有指标（步骤切分准确率、误报率、提示后独立重做正确率、7 日留存）的分子、分母、口径和数据来源。
- 不改 `eval/harness/**` 归 CODEX 的归属；不把 harness 改成 DS 代码。
- 不写业务代码、Prompt 实现、脚本或测试；本轮不执行任何 Git 写操作。
- 不把文档改为“已冻结”；冻结权仍在负责人。
- 不预先把质量门槛改成新的数字，不编造指标或运行结果。

## 影响的契约与验收

- BLUEPRINT v0.1 的 §5 P1 只写“Web 四页骨架（capture/review/diagnose/retry，日志页在 P2）”；全文搜索“五页”只允许出现在 §2.1 的“app 五页”模块总称中。
- P1 保留 8 个诊断夹具，并在验收中要求 harness 报告给出 `n` 与分母；P2 的夹具补到 ≥20 例，其中“正确解答”类 ≥5 例；质量门槛待 P1 出基线后确定。
- data_model §4.2 的分子只比较 `FirstError.k` 与金标 `k`；§4.2b 只在 `k` 命中的样本中计算 `error_type` 一致比例，单独报告，不并入主指标。
- BLUEPRINT §6 追加 013–020 共 8 个夹具、`eval/reports/README.md`，并把 `docs/project-plan.md` 的阶段改为“P1 初稿 / P3 定稿”。
- BLUEPRINT §7 第 8 项标记“已确认（负责人批准）”；第 6 项标记“已裁决：≥20 例、门槛后置”；其余待会签项保持待会签。
- COLLAB v0.1 的归属表新增 `eval/reports/**` 归 DS；`eval/harness/**` 仍归 CODEX；变更记录写明 `v0.1：CR-0002 追加 eval/reports/** 归 DS`。
- 新增的 `eval/cases/README.md` 必须写清目录命名、夹具 JSON 包装、金标修改权限、四类 error_type 判定、指标 1–3 取数口径、计划规模与禁止事项。
- 以上均为文档与计划层面的验收；实现、真实模型、评测指标和 Android 构建仍为**未验证**。

## 风险与回滚

- 指标拆分后，未来 harness 报告必须同时列出 k 命中率与类型一致率；若只报一个，报告不合格。当前尚无实现，不涉及历史数据重算。
- 夹具规模在 P2 才补到 ≥20，P1 的 8 例只能出基线，不能据此承诺最终质量；质量门槛待基线后另行裁决。
- 提前的 `docs/project-plan.md` 只是计划文件，本轮不创建；若 P1 末无法成稿，应在 P1 交接中如实说明，不得用 P3 时间伪造完成。
- 本 CR 只改文档和归属；若发现越界，按 COLLAB H4 用后续提交撤回，不改写历史。
- 回滚基线为文档提交 `af4acae`；回滚作为新提交或新 CR 处理，不重写已有提交。

## 负责人裁决

负责人于 2026-12-21 批准以下六条（WorkBuddy 代记）。以下引用为裁决原文：

1. > 偏差1：BLUEPRINT §5 的 P1 产出/验收“Web 五页骨架”与 §6 第 46 行 log-page.vue（P2）矛盾 → 统一为“四页骨架（capture/review/diagnose/retry），日志页在 P2”。

   **影响范围**：BLUEPRINT §5 的 P1 产出/验收；§6 顺序 46 的 `app/src/pages/log-page.vue` 继续留在 P2；§2.1 的“app 五页”模块总称保留。此处“第 46 行”按文件清单的顺序 46 理解。

2. > 夹具规模：P1 8 例出基线；P2 补到 ≥20 例，其中“正确解答”类 ≥5 例；质量门槛 80%/60%/25% 改为“P1 出基线后再定，不预先写死”。

   **影响范围**：BLUEPRINT §5 P1/P2/P3 的夹具及门槛描述；§6 追加 013–020；移除对 80%/60%/25% 的预设承诺；`eval/cases/README.md` 的规模说明。

3. > 指标口径：首错定位主指标 = k 命中率；error_type 单列“类型一致率”；四类判定标准写进 eval/cases/README.md。

   **影响范围**：data_model §4.2 与新增 §4.2b；其余四项指标不变；BLUEPRINT 的 P1/P2 验收引用；`eval/cases/README.md` 的四类 error_type 判定。

4. > app/src/fixtures/** 归 DS：接受，BLUEPRINT §7 待会签项 8 标记为“已确认”。

   **影响范围**：BLUEPRINT §7 第 8 项；COLLAB 已有的 `app/src/fixtures/**` 归 DS 行保持有效；不改变其他归属。

5. > eval/reports/** 当前无 owner（COLLAB 与 BLUEPRINT 均漏）→ 新增归 DS：放批量评测产出与报告；eval/harness/** 代码仍归 CODEX；在 COLLAB 归属表与 BLUEPRINT §6 各加一行。

   **影响范围**：COLLAB 归属表与变更记录、BLUEPRINT §6 新增 `eval/reports/README.md` 行；`eval/reports/**` 归 DS，`eval/harness/**` 仍归 CODEX；不新增其他 owner。

6. > docs/project-plan.md v0.1 提前到 2026-12-29（P1 末），P3 只修订。

   **影响范围**：BLUEPRINT §6 的 `docs/project-plan.md` 阶段改为“P1 初稿 / P3 定稿”；§5 P1 产出加入项目计划 v0.1 初稿，P3 只保留定稿；本轮不创建该计划文件。
