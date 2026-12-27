# StepWhere 工程证据清单（R17）

> 只列仓库里能打开核对的契约、记录与报告；已有记录不等于质量或效果结论。R17 的 CODEX 实现尚未落盘，标“待 R17 落盘”的路径不是已有证据，验收通过前不引用其结果。

## 1. 契约、变更与口径

| 证据项 | 路径 | 可支持什么 / 不可越过什么 |
|---|---|---|
| 数据契约（7 个对象） | `docs/contracts/data_model.md` | `Case`、`Step`、`Align`、`FirstError`、`Hint`、`Attempt`、`MistakePattern` 的字段与状态；不改字段 |
| CR-0001–CR-0008 | `docs/CR/CR-0001-ds-bootstrap.md`<br>`docs/CR/CR-0002-amend-blueprint.md`<br>`docs/CR/CR-0003-p1-correct-cases.md`<br>`docs/CR/CR-0004-p2-a-scope.md`<br>`docs/CR/CR-0005-variant-noerror-closure.md`<br>`docs/CR/CR-0006-custom-case-glossary.md`<br>`docs/CR/CR-0007-offline-practice.md`<br>`docs/CR/CR-0008-online-hardening.md` | 范围、口径和窄同步来源；CR-0008 是 R17 预批准规格，不等于已实现 |
| 指标口径 | `docs/contracts/data_model.md` §4；`eval/harness/metrics.py` | 4.1 切分、4.2 k 命中、4.2b 类型一致、4.3 误报、4.4 重做、4.5 留存；分母与排除项固定，不得另造简称 |
| P2 终版本地报告 | `eval/reports/p2-final-local.md`；`eval/reports/p1-baseline-local.md`（历史保留） | local n=20：切分 20/20、k 8/13=61.54%、类型 8/8（仅 k 命中 8 例）、误报 2/7=28.57%；自然错例 k 0/5；4.4/4.5 未测；不是真实用户效果 |
| P0 模型路径单次报告 | `eval/reports/p0-model-local.md`；`eval/reports/p0-model-protocol.md` | `deepseek-chat` 单次 n=20 工程集：切分 20/20、k 13/13、类型 11/13、误报 0/7；非盲测/留出、无重复稳定性，失败回退真跑未触发；hint/verify 质量未评 |
| R15 自建题 / 概念小卡 | `docs/reviews/codex/r15-custom-case-glossary-report.md`；`docs/materials/custom-case-and-glossary.md` | v1.1.0 实现记录：`POST /api/cases`、术语卡最多 4 张、headless/build/release 记录；APK 未真机复测，模型质量未评 |

## 2. 交付、真机与离线记录

| 证据项 | 路径 | 可支持什么 / 不可越过什么 |
|---|---|---|
| 真机记录（历史版本） | `docs/reviews/codex/r11-release-lan-report.md` §10；`docs/reviews/ds/r11-release-lan-countersign.md`；`docs/project-plan.md` §7 | v1.0.10 的 release 包在局域网真机以 local 规则完成主链，v1.0.12 经真机复测；只属当时版本/路径，不证明 v1.2.0 APK 或手机模型密钥路径 |
| R16 离线演练报告 | `docs/reviews/codex/r16-offline-report.md`；`docs/reviews/ds/r16-countersign.md`；`docs/offline/quickstart.md` | v1.2.0 本机 exe 冒烟、headless、seed 幂等与产物哈希；会签有条件通过、仅交付体验、不计评测；朋友电脑、`--lan` 手机、v1.2.0 APK 真机、真实 key 与公网未验 |
| R17 部署/加固报告 | `docs/reviews/codex/r17-online-hardening-report.md`（**待 R17 落盘**）；`docs/reviews/codex/r17-hint-samples.md`（待生成，非金标） | 计划记录 Docker/限流/默认地址/4G 验收；目前不存在，不得当已有证据；无 Docker 时报告须写「Docker 构建未验证及原因」 |
| AI 辅助记录 | `docs/reviews/ds/ai-assisted-dev-log.md` | AI 的规格、实现、验证、人审与未做清单；不是“AI 全自动”证明 |

## 3. 开源明示与未实现清单

| 证据项 | 路径 | 可支持什么 / 不可越过什么 |
|---|---|---|
| 开源与第三方声明 | `docs/project-plan.md` §5.1；`server/requirements.txt`；`app/package.json`；`README.md` | 自研与开源/第三方依赖及模型声明；具体许可以上游为准；不把依赖称作自研 |
| 未实现与边界 | `docs/project-plan.md` §3、§8；`README.md`；`docs/materials/feature-roadmap.md`（R16 时点稿） | OCR/拍照识别未接入（仅本机预览）；4.4/4.5 未测；hint 质量评分（`eval/reports/hint-rubric.md` 仅设计）与 verify 判定准确率未评；真人小验证只有 `eval/reports/p0-user-trial-protocol.md`，尚无结果；公网在线未验证 |

## 4. 引用纪律

- 数字只引用上述报告的实际运行值；local 为切分 20/20、k 8/13、类型 8/8、误报 2/7，model 为单次切分 20/20、k 13/13、类型 11/13、误报 0/7。不得写成普遍能力、学习收益或零误报保证。
- 没有 4.4/4.5、hint 评分、verify 判定、真人小验证、公网/4G 手机验收的已保存结果；没有的结论留空为“未验证”，不用计划、演示、headless 或构建记录替代。
- R17 完成后只新增实际生成的报告与导出文件；未实际执行的 Docker/TLS/4G/真实 key 检查继续标未验证。R16 会签的未验证项不因 R17 文档落盘而关闭。

## 5. R18 / R19 事实补记（2026-12-27，覆盖上文旧状态）

- R17 报告、hint 样例与会签已落盘；上文的“待 R17 落盘/待生成”不再代表当前状态。R18 v1.3.0（`2fe8693`，验收补记 `34ab044`）已落盘错因地图+今日复测、重写 diff、匿名档案码、pytest/E2E、CI 配置、MIT LICENSE、v1.3.0 离线包与 APK；`/workbench` 真实接口未做。
- R18 报告：`docs/reviews/codex/r18-feature-supplement-report.md`（含 §10 验收补记）；pytest **7 passed in 3.19s**（WorkBuddy 复跑 **7 passed in 6.02s**，任务书口径）；E2E `smoke.mjs` 与 `r18-features.mjs` 本地 360×800 通过（非真机）；CI 配置本地解析通过、**未在 GitHub Actions 实际运行**；APK 3,380,446B、离线 zip 45,987,735B、exe 46,405,078B。
- R19 报告：`eval/reports/hint-rubric-scores-model.md`（模型 13 条 DS 单评、非盲、非金标：H1 13/13、H2 13/13、H3 13/13、三项全过 13/13，不外推整体）；`eval/reports/verify-small-sample.md`（12 条构造样本 local 8/12、model 11/12，非真人、不作准确率结论）；`docs/quality/test-report.md`（测试文档草稿）；`docs/materials/final-pack-outline.md`（复赛材料包 8 份提纲）。
- 仍未验证：真人小验证未执行；verify 准确率、hint 正式质量、4.4/4.5 未评；Docker 构建未验证、公网 HTTPS/4G、v1.3.0 APK 真机未测；模型仍为自建 n=20 工程集结果且类型有波动。辅助评分、构造样本、E2E、pytest 与 CI 配置均不等同于模型效果、学习收益或真实用户验证。
