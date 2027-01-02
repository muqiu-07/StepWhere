# StepWhere 复赛材料包 8 份提纲（R19）

> 用途：复赛材料包的写作目录与分工起点；评分项为内部归纳，不引用未经核实的官方分值。数字与边界以仓库已落盘报告为准，**不引用 AI 合成调研稿作证据**。本轮是提纲，不是最终报告。

## ① 设计及创新性分析报告

- **对应评分项**：创新性（题材 / 解决方案 / 体验设计）与应用价值。
- **章节骨架**：1 定位、对象与痛点；2 现有替代方案与差异；3 首错坐标与最小提示契约；4 五拍闭环及锁前重写；5 产品体验、证据与边界。
- **可直接搬的素材**：`docs/materials/positioning.md`、`differentiation.md`、`loop-and-architecture.md`、`docs/CR/CR-0009-feature-supplement.md`、`docs/project-plan.md` §1–3。
- **待补 / 待办**：真人需求访谈未执行；竞品比较只作常见形态差异，需补更规范的来源核验；公开演示、跨模型和真实用户价值验证未做，不写成成效。

## ② 技术研究报告

- **对应评分项**：软件技术（架构、复杂度、技术深度、性能）。
- **章节骨架**：1 问题与数据模型；2 本地规则、模型路径与严格校验；3 架构和状态流；4 评测方法及实际结果；5 降级、安全与局限。
- **可直接搬的素材**：`docs/contracts/data_model.md`、`docs/materials/loop-and-architecture.md`、`server/engine/**`、`server/gateway.py`、`eval/reports/p2-final-local.md`、`eval/reports/p0-model-repeat.md`、`eval/reports/hint-rubric-scores-model.md`、`docs/reviews/codex/r19-residual-fixes-report.md`、`docs/reviews/codex/r19-verify-samples-v131-model.md`（旧 `eval/reports/verify-small-sample.md` 为修复前快照）、`docs/quality/test-report.md`。
- **待补 / 待办**：跨模型/独立数据集、真实用户重写与 4.4/4.5 未测；hint 正式质量、verify 准确率未评；Docker 构建、公网、真机未验证；模型三次结果只属自建 n=20 工程集。

## ③ 开发文档

- **对应评分项**：软件技术（架构、实现）与软件工程质量（过程）。
- **章节骨架**：1 环境与安装；2 目录结构与模块职责；3 数据契约/接口；4 测试、E2E 与 CI；5 构建、发布与回退；6 已知问题。
- **可直接搬的素材**：`README.md`、`AGENTS.md`、`docs/BLUEPRINT.md`、`docs/contracts/data_model.md`、`docs/CR/`、`server/requirements.txt`、`server/requirements-dev.txt`、`app/package.json`、`.github/workflows/ci.yml`、`tests/test_smoke.py`、`scripts/e2e/`、`scripts/export_verify_samples.py`、`docs/reviews/codex/r18-feature-supplement-report.md`、`docs/quality/test-report.md`。
- **待补 / 待办**：GitHub Actions 已实际通过（push run 52090754958 / 52301661692；E2E 未进 CI）；Docker 构建与公网部署未验证；Conda/其他系统、他人电脑、真实 key 场景未测；文档需随最终提交冻结。

## ④ 测试文档

- **对应评分项**：软件技术（性能、数据流量）与软件工程质量（软件质量）。
- **章节骨架**：1 环境与版本；2 测试范围与未验证项；3 功能验证（pytest/E2E/harness）；4 性能与数据流量；5 已知缺陷和局限。
- **可直接搬的素材**：`docs/quality/test-report.md`（本轮草稿）、`docs/reviews/codex/r19-residual-fixes-report.md`、`docs/reviews/codex/r19-verify-samples-v131-model.md`、`docs/reviews/codex/r18-feature-supplement-report.md` §3、§5、§7、§8、§10（历史）、`eval/reports/hint-rubric-scores-model.md`、`eval/reports/p0-model-repeat.md`（旧 `eval/reports/verify-small-sample.md` 为修复前快照）。
- **待补 / 待办**：verify 修复后 12 条构造样本 local/model 均 12/12（单次、非准确率；模型对结构完整但内容错无仲裁，verify 准确率未评）；v1.3.1 APK 真机、其他 Windows、Docker/公网/4G 未测；真实用户与 4.4/4.5 未测；性能为 v1.3.1 四轮本地回环实测（区间/中位见 perf-v1.3.1.md），非 SLA；模型路径未测；test-report 定稿前补环境截图/原始输出归档。

## ⑤ UI 原型 / 截图说明

- **对应评分项**：创新性（体验设计）与应用价值。
- **章节骨架**：1 设计目标与设计原则；2 五页主链与 `/practice` 四步；3 关键状态（首错、提示、概念卡、锁前重写、diff）；4 错因地图、今日复测、匿名档案；5 空态/错误态/360px 响应式。
- **可直接搬的素材**：`docs/demo/demo-script.md`、`docs/materials/loop-and-architecture.md`、`docs/materials/site-copy.md`、`app/src/pages/*.vue`、`app/src/components/*.vue`、`docs/CR/CR-0009-feature-supplement.md`、`docs/reviews/codex/r18-feature-supplement-report.md` §3.2。
- **待补 / 待办**：仓库暂无最终 v1.3.1 截图集，需按验收流程重拍、统一分辨率并做匿名检查；真机画面、录屏尚未产出；不要把设计图/静态页写成真实诊断或用户评价。

## ⑥ 高层设计

- **对应评分项**：软件技术（架构、扩展性）与工程质量。
- **章节骨架**：1 目标、范围与非目标；2 分层架构与部署形态；3 7 个业务对象与状态机；4 接口边界与扩展点；5 安全、隐私与容错；6 风险与演进。
- **可直接搬的素材**：`docs/BLUEPRINT.md`、`docs/contracts/data_model.md`、`docs/materials/loop-and-architecture.md`、`docs/CR/CR-0005-variant-noerror-closure.md`、`docs/CR/CR-0008-online-hardening.md`、`docs/reviews/ds/r17-countersign.md`、`docs/reviews/codex/r17-online-hardening-report.md`。
- **待补 / 待办**：单进程 SQLite/限流的扩展边界、XFF 私网风险、多 worker 限额不共享需写清；真实公网、跨模型和长期稳定性未验证；`/workbench` 真实接口已做（R19，v1.3.1；E2E `case_001` 走通，真机未测）。

## ⑦ 共享数据样例与流转说明

- **对应评分项**：软件技术（数据与复杂度）及工程质量。
- **章节骨架**：1 7 个对象与字段；2 一次作答的数据流转；3 首错/提示/重写的样例；4 练习与匿名档案的本地数据；5 隐私、保留、删除与边界。
- **可直接搬的素材**：`docs/contracts/data_model.md`、`eval/cases/001-limit-01/case.json`、`docs/CR/CR-0009-feature-supplement.md`（匿名档案格式）、`docs/reviews/codex/r18-feature-supplement-report.md` §3.2、`docs/materials/loop-and-architecture.md`。
- **待补 / 待办**：不得使用真实用户数据；共享样例仅用自建夹具/合成构造并标明；档案导入的本地存储已做 E2E，但未在真人/其他浏览器环境验证；4.4/4.5 无数据，不造样例统计。

## ⑧ 答辩 PPT

- **对应评分项**：综合答辩（创新性、应用价值、软件技术、工程质量、真实性与边界）。
- **章节骨架**：1 定位与痛点；2 五拍闭环；3 核心创新；4 技术与评测；5 真实边界与下一步；6 工程证据附录。
- **可直接搬的素材**：`docs/materials/ppt-outline.md`、`docs/demo/demo-script.md`、`docs/materials/site-copy.md`、`docs/materials/engineering-evidence.md`、`docs/quality/test-report.md`、`eval/reports/p0-model-repeat.md`、`eval/reports/hint-rubric-scores-model.md`、`docs/reviews/codex/r19-verify-samples-v131-model.md`（旧 `verify-small-sample.md` 为修复前快照）、`docs/materials/loop-and-architecture.md`。
- **待补 / 待办**：三分钟视频未产出；最终截图、真机演示、公网入口未验收；真人小验证未执行；跨模型/长期稳定性未测。答辩必须保留“真人未执行”“不泄题未证明”“构造样本非准确率”页，不拿构造样本或单次数字当普遍结论。

## 可选附录：AI 辅助开发记录

- 指向 `docs/reviews/ds/ai-assisted-dev-log.md`：AI 做了什么、人审了什么、如何验证、哪些未做；作为附录线索，不替代代码、测试与真实验证。
