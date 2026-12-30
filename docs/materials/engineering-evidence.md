# StepWhere 工程证据清单（R17）

> 只列仓库里能打开核对的契约、记录与报告；已有记录不等于质量或效果结论。§1–4 为历史时点记录（其中“待 R17 落盘”等旧状态已被 §5–6 覆盖）；当前状态以 §6（R19 v1.3.1）为准。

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

- R17 报告、hint 样例与会签已落盘；上文的“待 R17 落盘/待生成”不再代表当前状态。R18 v1.3.0（`2fe8693`，验收补记 `34ab044`）已落盘错因地图+今日复测、重写 diff、匿名档案码、pytest/E2E、CI 配置、MIT LICENSE、v1.3.0 离线包与 APK；当时 `/workbench` 真实接口未做（R19 已实现，见 §6）。
- R18 报告：`docs/reviews/codex/r18-feature-supplement-report.md`（含 §10 验收补记）；pytest **7 passed in 3.19s**（WorkBuddy 复跑 **7 passed in 6.02s**，任务书口径）；E2E `smoke.mjs` 与 `r18-features.mjs` 本地 360×800 通过（非真机）；当时 CI 配置仅本地解析（R19 已实际运行，见 §6）；APK 3,380,446B、离线 zip 45,987,735B、exe 46,405,078B。
- R19 报告：`eval/reports/hint-rubric-scores-model.md`（模型 13 条 DS 单评、非盲、非金标：H1 13/13、H2 13/13、H3 13/13、三项全过 13/13，不外推整体）；`eval/reports/verify-small-sample.md`（**修复前快照**：12 条构造样本 local 8/12、model 11/12；R19 修复后 12/12、见 §6；非真人、不作准确率结论）；`docs/quality/test-report.md`（测试文档草稿）；`docs/materials/final-pack-outline.md`（复赛材料包 8 份提纲）。
- 仍未验证：真人小验证未执行；verify 准确率、hint 正式质量、4.4/4.5 未评；Docker 构建未验证、公网 HTTPS/4G、v1.3.0/v1.3.1 APK 真机未测；模型仍为自建 n=20 工程集结果且类型有波动。辅助评分、构造样本、E2E、pytest 与 CI 配置均不等同于模型效果、学习收益或真实用户验证。

## 6. R19 事实补记（v1.3.1，覆盖 §5 的 CI / verify 旧句）

- R19 已落盘 v1.3.1 / versionCode 16（`cc89bfa86`，tag `r19`）：verify 结构门禁先于模型结果执行，空 mapping/`unmatched_reference_step_ids` 等结构缺失统一 `incomplete`；4 条缺尾/断链不触发模型调用。`docs/reviews/codex/r19-residual-fixes-report.md` §2.1、§3：12 条构造样本 local **12/12**、model **12/12**（单次、temperature 0，`r19-verify-samples-v131-model.md`，sha `ea889582…`）；旧 8/12、11/12 是修复前快照，保留不覆盖；模型对“结构完整但内容错”仍直接采用模型 result/reason，未做交叉仲裁；verify 准确率仍未评。
- R19 回归：pytest **18 passed**（CODEX 双环境 7.37s/7.49s；本次复核 4.54s/4.47s）；`tests/conftest.py` 固定 `STEPWHERE_MODEL_MODE=off` 并删除 key；`tests/test_verify.py` 10 项、`tests/test_retry_incomplete.py` 1 项。真实 `/workbench` 五步接口已实现（E2E `case_001` 走通，非真机）；E2E 两脚本本地 360×800 通过。
- R19 CI 已实际通过：push run `52090754958`（head `bd2435d`）与 `52301661692`（head `cc89bfa` / tag `r19`）的 backend-and-harness、frontend-build 均 success；E2E 未进 CI。
- R19 产物：APK 3,384,660B（sha `694768ae…33b6`）、离线 zip 40,731,254B（sha `55d1cf87…8d463b`）、exe 41,122,287B（sha `d78f6c07…12b36`）；离线包内 quickstart 指向 v1.3.1 zip；旧 v1.3.0 未覆盖。脱敏：历史 3 份 CODEX 报告已脱敏（`bd2435d`），全仓扫描 0 命中，提交前复核。
- 仍未验证：真人、4.4/4.5、verify 准确率、hint 正式质量、Docker 构建、公网 TLS/4G、v1.3.1 真机，以及模型 verify 对未见样本；结构门禁通过不等于模型 verify 正确性已证明。
