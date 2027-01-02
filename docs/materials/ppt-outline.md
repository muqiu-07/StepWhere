# StepWhere PPT 提纲（R19）

> 12 页正文 + 1 页工程证据附录；评分点名称是内部答辩口径，不引用未核实的官方分值。数字只取自已存报告或 WorkBuddy 实测记录；未定稿的性能数字不在本提纲展开。所有截图先做匿名检查。

| 页 | 标题 | 3–4 条要点 | 配图 / 截图建议 | 对应评分点 |
|---:|---|---|---|---|
| 1 | StepWhere：别只告诉我答案，告诉我从第几步开始错 | ①项目名与一句话定位“大一高数步骤级订正”；②对象是大一高数学习者，场景是作业/复习；③版本 v2，2026-12-27；④不是答案生成器 | 品牌字标或“重写验证通过 / 已修正”页面；不要放真实身份信息 | 选题价值 / 第一印象 |
| 2 | 为什么是“从哪一步开始错” | ①长推导中最难的常是定位第一处错；②完整解答会提前暴露后续步骤，弱化独立修正；③搜题/错题本/通用 AI 家教多按题目或对话组织，StepWhere 以步骤序号 k 为落点；④当前无真人数据，需求判断不作效果证明 | 学生步骤链示意：第 2 步被标出；底部小字“示意，非用户证据” | 应用价值 / 选题 |
| 3 | 差异：把“题目级”反馈变成“步骤级”反馈 | ①搜题 App 常见：题目→答案/解析；②错题本常见：题目/试卷→复习集合；③通用 AI 家教常见：对话/整题讲解；④StepWhere：首错 k + 第 k 步提示 + 锁前重写 + 变式沉淀；只述常见形态差异，不贬低具体产品 | 四行对比表（搜题 App / 错题本 / 通用 AI 家教 / StepWhere），来源 `differentiation.md` | 创新性·题材 |
| 4 | 核心创新 I：首错坐标 | ①`FirstError` 给 k、error_type、evidence、confidence；②k 是学生步骤 seq，不拿参考步号硬配；③页面能看见“从第 2 步开始错”及依据；④由 `localize` 与契约 §2.4 支撑，不等于普遍准确率 | 诊断页截图：首错 k、类型与证据；可补一段 `data_model` 字段图 | 创新性·解决方案 |
| 5 | 核心创新 II：最小提示契约 | ①`Hint` 绑定 `scope=step_only` 与 `target_step_id`；②只给第 k 步检查点/依据，不给完整解答；③概念卡是提示旁的术语解释，最多 4 张；④hint 正式质量/不泄题评分未评，辅助评分非正式 | 提示卡 + 概念卡展开截图；旁边标“结构约束≠质量已证明” | 创新性·解决方案 |
| 6 | 核心创新 III：五拍闭环与锁前重写 | ①五拍：贴题校对→定位首错→最小提示→重写验证→变式沉淀；②七步编号与 7 个对象不变，变式/日志是收尾支线；③改 k 之前由服务端 409 拒绝，重写是新子 Attempt；④R18 三功能 + R19 `/workbench` 真实五步已落盘（v1.3.1，含变式卡；E2E case_001 走通，非真机） | 五拍闭环图（文字或 Mermaid），加一张 `/review` 可编辑步骤与 `/retry` 锁定区截图 | 创新性·体验设计 |
| 7 | 技术方案：五页→API→五环节→网关→SQLite | ①五页 capture/review/diagnose/retry/log，另有 `/practice`；②API 调引擎五环节 split/align/localize/hint/verify；③本地规则默认，模型是可选增强；④引擎不直连数据库，`gateway` 统一校验/回退 | 架构图：五页→api-client→routes→engine→gateway→SQLite；标输入/输出/降级，来源 `loop-and-architecture.md` | 软件技术·架构 |
| 8 | 可解释 · 可降级 · 可评测：不是一次 API 调用 | ①可解释：k/类型/证据/置信度；②可降级：模型严格 JSON 校验，失败回退本地，低置信用户选步，后端不可用只读演示；③可评测：固定夹具/金标、harness 报 n/分母/排除项；④请求层 R17 限流 30/分钟、每日 1000（可 0 关闭）；XFF 私有网段风险已记录 | 三词“可解释 / 可降级 / 可评测”三联图 + guard 限流示意；只画结构，不画未验证 QPS | 软件技术·深度 |
| 9 | 评测 I：工程集实测数字 | ①local n=20：切分 20/20、k 8/13=61.54%、类型 8/8、误报 2/7；②model 三次：k 均 13/13、类型 11/13→9/13→9/13、误报均 0/7；③三次 align/localize 各 20/20、无回退，hint/verify 调用 0；④自建非盲测、同队 prompt/夹具，非普遍能力 | 一张“local vs 三次 model”表；标注 016–020 自然错例与类型波动，来源 `p2-final-local.md`、`p0-model-repeat.md` | 软件技术·验证 / 创新性证据 |
| 10 | 评测 II：hint 辅助评分与性能时点 | ①本地 hint 13 条：H1 8/13、H2 13/13、H3 9/13、三项全过 8/13；模型 hint 13 条 DS 单评：H1/H2/H3 均 13/13，非正式、非金标、样本小，不外推整体；②本地 4 种模板句式；模型 H2 通过不等于整体不泄题已证明，hint 正式质量未评；③性能为 v1.3.1 四轮本地回环实测（区间/中位见 perf-v1.3.1.md；非 SLA）；④TestClient 非真实网络 RTT，单机小样本非 SLA | 辅助评分汇总小表 + “模板化/非正式”标签；性能数字只标时点、不画趋势 | 软件技术·性能 / 质量边界 |
| 11 | 工程过程：每一轮都有可查产物 | ①R1–R19：文档地基→主链/Android→R15 自建题+概念卡→R16 离线→R17 部署→R18 三功能→R19 verify 门禁、工作台、CI 与 v1.3.1；②契约 7 对象、CR-0001–0009、DS/CODEX 会签与 AI 辅助记录；③开源明示（MIT LICENSE）与许可边界；④pytest 18 passed、E2E 两脚本本地通过（非真机）；CI 两 push run 52090754958 / 52301661692 的 backend-and-harness 与 frontend-build 均 success（E2E 未进 CI） | 时间线（R1/R12/R15/R16/R17/R18/R19）+ 文档路径卡片；AI 记录图标 | 软件工程质量·过程 |
| 12 | 真实性与下一步：先把边界说清楚 | ①**真人未执行**：无真实用户数据，4.4/4.5 未测；②verify 修复后 12 条构造样本 local/model 各 12/12（单次、构造样本、非准确率；模型对结构完整但内容错无仲裁），verify 准确率、hint 正式质量未评；③Docker 构建、公网 HTTPS/4G、v1.3.1 APK 真机未验证；④R19 v1.3.1 已落盘 verify 门禁与 `/workbench` 真实接口，不写成已真机通过 | 未验证清单卡片；不要放“用户好评/百分比”图；可放“待真人验证”灰色占位 | 真实性与边界（答辩） |

## 附录页 · 工程证据清单

- 契约与口径：`docs/contracts/data_model.md`；`docs/BLUEPRINT.md`；CR-0001–CR-0009（`docs/CR/`）；`eval/reports/README.md`。
- 评测：`eval/reports/p2-final-local.md`（local n=20）；`eval/reports/p0-model-local.md`（首次单次）；`eval/reports/p0-model-repeat.md`（三次对照）；`eval/reports/hint-rubric.md` 与 `hint-rubric-scores.md`（辅助、非正式）。
- 离线/部署/质量：`docs/reviews/codex/r16-offline-report.md`、`docs/reviews/ds/r16-countersign.md`；`docs/reviews/codex/r17-online-hardening-report.md`、`docs/reviews/ds/r17-countersign.md`；`docs/materials/engineering-evidence.md`；`docs/materials/loop-and-architecture.md`。
- 过程与真实边界：`docs/reviews/ds/ai-assisted-dev-log.md`；`docs/demo/demo-script.md`；`docs/materials/positioning.md`、`differentiation.md`；`eval/reports/p0-user-trial-protocol.md`（手册，无真人结果）。
