# StepWhere 项目计划书（v2）

| 项目 | 内容 |
|---|---|
| 项目名称 | StepWhere（第几步） |
| 版本 | v2（2026-12-27），按初赛评分关注点重排 |
| 定位 | 面向大一高数的步骤级首错诊断与最小提示 |
| 团队 | 单人负责，DS/CODEX 按角色协作；AI 为工具，不列为成员 |

## 1. 项目概述

StepWhere 是一个面向大一高等数学推导学习的过程性诊断工具。它不只回答最后的对错，而是让学生看清自己的推导从哪一步开始不成立，并在不直接给出完整解答的前提下获得一次可执行的修正机会。学习者是刚入学、正在做高数作业与复习的学生；不替代教师，也不采集具体校名、班级和个人信息。

常见情形是：推导写了很长，却不知道第一处错在哪里；找到完整解答后又容易直接抄下后续步骤。StepWhere 把一次判断细化为“第几步开始错”并绑定学生自己的步骤，先校对，再对齐参考步骤、定位首个不成立处 k，给第 k 步最小提示，最后验证重写。

与搜题 App 的答案/解析和错题本的题目集合不同，StepWhere 的落点是学生步骤链中的 k：把“这题对不对”变成“从哪一步修”。（详细差异见 `docs/materials/differentiation.md`。）

## 2. 用户需求与应用价值

### 2.1 目标用户画像

- **主要用户**：刚入学、正在学习大一高等数学的学生，作业与复习时愿意回看自己的步骤；具体校名、班级和个人信息不采集。核心需求是知道先修哪一步，而不是只看到整题答案；完整解答常把后续步骤提前暴露，弱化独立修正。
- **相邻用户**：重修或备考高数的学习者，需要按题回看、针对首错重试。**助教批改**仅是需求假设，用于说明教师反馈场景，不代表已有教师端、账号或班级管理。
- **依据边界**：画像与场景来自团队需求分析，不是访谈或问卷结果；真人小验证未执行，以下不构成用户证据。

### 2.2 典型使用场景

- **作业订正**：学生贴题、手动录入推导，先校对切分，再猜首错并看 k、证据与第 k 步提示，最后锁前重写，把下一次修改落到具体步骤。
- **考前错题复盘**：回到日志页看错因计数与已有变式状态（R18 另有错因地图与今日复测）；只展示当前匿名 learner 的既有记录，不做排名、不补造数据。
- **自建题练手**：学生有可信参考解时，提供题干与 1–30 条有序参考步骤，复用诊断链；自建题只存本机、不进入 n=20 或指标。

### 2.3 成本与可及性

- 默认本地规则无需模型 key、可离线/局域网使用；无账号、无登录、无服务器硬依赖，运行成本低。有 key 且启用时才可走可选模型路径，会产生上游 API 成本；模型质量按既有单次/三次自建工程集边界读。
- 交付形态包括 Windows 离线演练包、网页、Android 壳、同源静态托管和只读演示模式；OCR/VLM 未接入，图片仅本机对照预览；不能据此承诺所有设备或系统可用。
- 上述成本判断来自架构与交付形态，不含精确价格、账单或套餐测算；替代方案的实际成本也未经收费对比，推广之前仍需真人验证。

### 2.4 推广路径（仅设想）

- 先面向**班级/学习小组**试用，再争取**助教**在作业反馈场景试用，收集问题后迭代；这是路径设想，未落地、未试点、无合作方，不写成已有渠道或已验证事实。
- **边界**：目前没有真人小验证结果或真实用户数据；4.4/4.5 未测。以上是需求与价值分析，不是效果证明。

## 3. 核心创新

> 以下是项目自述的创新点，均须用仓库证据支持；不写成已被普遍验证的结论。

### 3.1 题材创新：从“搜题”到步骤级订正

面向大一高数，把“过程性纠错”当作主场景：不接入 OCR/拍照识图，图片只在客户端本机对照预览（不上传、不识别、不持久化、不参与诊断）；校对页可改文、增删、排序，合并/拆步未实现。证据：`docs/materials/positioning.md`、`docs/materials/differentiation.md`、`docs/BLUEPRINT.md` §1。

### 3.2 解决方案创新：首错坐标与最小提示契约

`FirstError` 以学生步骤序号 k、`error_type`、`evidence`、`confidence` 表达首个不成立处；`Hint` 绑定 `scope=step_only` 与 `target_step_id=FirstError.step_id`，只提示第 k 步的检查点/依据；重写由新子 `Attempt` 验证，改 k 前步骤被服务端 409 拒绝。证据：`docs/contracts/data_model.md` §2.4–2.6、`server/engine/localize.py`、`server/engine/hint.py`、`server/routes.py`。

### 3.3 体验设计创新：五拍闭环与低门槛兜底

把七步主链压成“贴题校对 → 定位首错 → 最小提示 → 重写验证 → 变式沉淀”五拍：学生能改机器切分的步骤、先猜首错再看证据、对照提示后锁前重写，最后把失误模式接到一道变式与匿名统计。离线演练、模型开关、同源静态托管、只读演示模式降低体验门槛；自建题=提供题干与有序参考步骤后复用诊断链，概念卡=提示旁术语解释（最多 4 张、不改 `Hint`）；自建题、概念卡、离线演练均为产品能力、不计指标；R18 三项为产品体验、不计证据（CR-0006/0007/0009）；R18 的错因地图+今日复测、重写 diff、匿名档案码已落盘（v1.3.0，R18，`2fe8693`）；R19（`cc89bfa86`，v1.3.1）已实现真实 `/workbench` 五步接口并修复 verify 结构门禁。证据：`docs/materials/loop-and-architecture.md`、`server/engine/**`、`app/src/pages/practice-page.vue`、`docs/CR/CR-0009-feature-supplement.md`。

### 3.4 替代方案对比（常见形态，不针对具体产品）

| 方案 | 组织单位 | 反馈落点 | 是否给完整解答 | 是否定位到步骤 k | 是否要求锁前重写 |
|---|---|---|---|---|---|
| 搜题 App | 题目 | 答案 / 解析 | 常见给答案或解析 | 常见不按步骤 | 否 |
| 错题本 | 题目 / 试卷 | 复习记录 | 视已收录内容 | 否（按题整理） | 否 |
| 通用 AI 家教 | 题目 / 对话轮次 | 整题 / 对话讲解 | 常见整题讲解 | 不保证按步骤 | 否 |
| StepWhere | 学生步骤链 | 学生步骤序号 k（首错） | 不提供整题完整解答、只给第 k 步提示 | 是（以 k 定位） | 是（服务端 409） |

上表只述常见形态差异，不评价具体产品；来源 `docs/materials/differentiation.md`。StepWhere 的“是”指当前文本主链与契约，不代表对任意题、任意表达式的准确判断。

## 4. 技术方案

### 4.1 七步主链与五拍闭环

七步：采集 → 切分 → 校对 → 对齐 → 首错定位 → 第 k 步提示 → 重写验证；之后是 1 道变式与失误统计两条收尾支线，不是第 8 步或第 8 个对象。

```text
贴题校对 → 定位首错 → 最小提示 → 重写验证 → 变式沉淀
 （采集/切分/校对）（对齐/定位）（第k步提示）（子Attempt）（变式/日志）
```

### 4.2 架构、双引擎与降级

架构为“五页（采集/校对/定位/重写/日志）→ api-client.js → FastAPI routes → 引擎五环节（split/align/localize/hint/verify）→ gateway → SQLite”；`/practice` 是独立演练体验，不替代五页。所有模型访问经 `server/gateway.py`，引擎模块不直连数据库。

- **默认本地规则**：按行切分、归一化文本对齐、最早不一致定位与模板提示；可离线、可复现，但词法规则有局限（同义改写可能误判，自然错例 0/5）。
- **可选模型路径**：有 key 且启用时走 `deepseek-chat`；严格 JSON 键/类型/枚举/范围校验，不合格/超时回退本地并保留 trace。`--mode local` 与 harness 不经请求中间件。
- **降级**：手写/切分低置信→手动输入；低置信→用户选步/`manual_review`；模型超时→模板或本地；后端不可用→前端只读演示模式（不写库、不发 POST、不计指标）。

### 4.3 数据与契约、限流与安全

- 7 个业务对象：`Case`、`Step`、`Align`、`FirstError`、`Hint`、`Attempt`、`MistakePattern`；字段、状态机、指标与冻结 Prompt 固定，见 `docs/contracts/data_model.md`。R18 只读复用现有 API/localStorage，不新增接口或字段，不改状态机。
- 状态主链 `capturing → submitted → reviewed → diagnosed → hinted → verified`；重写是子 `Attempt`（`parent_attempt_id`），失败不回填父作答。变式题在 diagnose 得 `no_error` 时 `Attempt=verified/correct`，匹配的 `MistakePattern.variant_status=passed` 并写 `variant_attempt_id`，不触发 verify/retry；非变式 `no_error` 仍 `diagnosed/pending`；变式有错走原 diagnose→retry→verify 路径（CR-0005）。
- R17 请求守卫（`server/guard.py`）：按来源 IP 令牌桶默认 30 次/分钟；全局每日诊断上限默认 1000 次（仅 POST diagnose/retry，按本地日期归零）；`/api/health` 与 `/health` 豁免，`0` 关闭。HMAC 键不落 IP 明文；429 返回固定中文 JSON 并带 CORS 头；状态为单进程内存。
- 已知限制：直连对端为私有/环回时信任 `X-Forwarded-For` 最后一段；局域网 `--host 0.0.0.0` 直连时私有网段客户端可能伪造该头绕过按 IP 桶，但每日全局上限仍有效（见 R17 会签）。
- 无登录、无真实姓名；`learner_id` 为本地匿名标识；密钥只在进程环境，运行库不入库。R18 匿名档案导入只写两个 localStorage 键，不上传、不含姓名，不叫账号。

### 4.4 三档部署形态

- **公网**：R17 已落盘 Dockerfile/docker-compose.yml/Caddyfile、80/443 反代、内部 8000、SQLite 卷、限流与部署手册；**Docker 构建未验证（本机无 docker）、域名/TLS/公网 HTTPS/4G 未验证**，仅交付与运维能力，不计证据。
- **离线/局域网**：R16 v1.2.0 离线演练包（10 题、本地规则、同源 `/practice`）作为交付体验，不计评测；R17 流程见 `docs/offline/quickstart.md`。朋友电脑、`--lan` 手机、v1.2.0 APK 真机未验证；2026-12-27 手机浏览器本机演练记录仅说明当次本地规则流程可走，不外推。
- **演示模式 + 录屏**：后端不可用自动进只读演示模式；`docs/demo/demo-script.md` 有三分钟五拍稿，三分钟视频成品未产出；任何备份必须标明备份/演示模式。

## 5. 评测与验证

### 5.1 口径与 local 基线

口径按 `docs/contracts/data_model.md` §4：切分（整链精确一致，n=20）；k 命中（金标有首错的 13 例）；类型一致只在 k 命中样本计；误报只在 gold 无首错的 7 例计；4.4 提示后独立重做与 4.5 七日留存未测，不写 0。

`eval/reports/p2-final-local.md`：local n=20 切分 20/20、k 8/13=61.54%、类型 8/8（分母仅旧的 8 例 k 命中）、误报 2/7=28.57%。001–008 按本地可判性构造 k 8/8，自然错例 016–020 k 0/5，总 8/13 不是普遍能力；误报逐字 0/5、同义改写 2/2、非变式 2/5、变式 0/2，2/7 被逐字送分样本稀释，不能称为误报下降。规则冻结，不设能力达标线；保留 20 例回归与 `p1`/`p2-baseline-local` 历史报告（P2-A n=15 的 8/8 同为构造夹具产物，旧报告保留、不覆盖）。

### 5.2 model 三次运行（自建 n=20，非盲测）

`deepseek-chat`、temperature 0、20s 超时、重试 1 次。原 `eval/reports/p0-model-local.md` 单次记录不覆盖；新增 `eval/reports/p0-model-repeat.md`。

| 运行 | 日期 | 切分 | k 命中 | 类型 | 误报 | align/localize | 墙钟 |
|---|---|---:|---:|---:|---:|---|---:|
| 第 1 次 | 12-22 | 20/20 | 13/13 | 11/13 | 0/7 | 各 20/20、无回退 | ~20s |
| 第 2 次 | 12-27 16:04 | 20/20 | 13/13 | 9/13 | 0/7 | 各 20/20，failures={} | 35.1s |
| 第 3 次 | 12-27 16:05 | 20/20 | 13/13 | 9/13 | 0/7 | 各 20/20，failures={} | 34.5s |

三次一致：切分 20/20（本地规则）、k 13/13、误报 0/7、align/localize 各 20/20 无回退、hint/verify 调用 0。有波动：类型 11/13→9/13→9/13；首次单次类型不符为 003/018，后两次为 001/003/008/018（016–020 k 5/5；010/015 由本地误报变为 no_error）；temperature 0 下仍有非确定性，不写成固定准确率或普遍能力。0/7 只说明该 7 例，不代表真实误报率为 0。三次均自建、非盲测/留出、无跨模型；fallback 真跑未触发（仅离线 mock）；hint/verify 质量未评，首次 harness 未落盘模型 evidence，不能解释 003/018 的类型理由。类型分母不同：local 只有 8 例 k 命中，model 分母为 13，两个分数不能直接比较。

### 5.3 hint 辅助评分（非正式）

`eval/reports/hint-rubric-scores.md` 仅用本地规则 13 条非金标样本，按 H1/H2/H3 记 0/1：H1 8/13、H2 13/13、H3 9/13、三项全过 8/13。13 条只有 4 种模板句式；不泄题主要是因为模板不含具体表达式，不能据此宣称模型 hint 不泄题。模型口径 13 条（`docs/reviews/codex/r18-hint-samples-model.md`）已导出；DS 单评、非盲、非金标的 `eval/reports/hint-rubric-scores-model.md` 为 H1 13/13、H2 13/13、H3 13/13、三项全过 13/13（模型 `error_type` 有 4 条与 gold 不一致，H3 仍按 gold；两组仅并列、样本集合不同，不作优劣结论，不外推模型整体；H2 通过不等于不泄题已证明）。正式 hint 质量仍未评；辅助评分不并入 §4 指标，`hint-rubric.md` 设计稿不改。

### 5.4 性能、流量与离线演练

早期 WorkBuddy 2026-12-27 初测（非正式；本报告主表见下）：health 9.0ms/11B、`/api/cases` 7.9ms/4,749B、case_001 6.2ms/1,529B、本地整链 115.7ms、模型单次诊断 2,732.6ms、harness local 0.70–0.86s、model 34.5–35.1s；dist 613,574B、APK 3,370,274B、exe 41,910,851B、zip 41,516,721B。`TestClient` 为进程内调用，不代表真实网络 RTT；单机单进程、小样本，非 SLA。

v1.3.1 性能复测（`docs/quality/perf-v1.3.1.md` §4“验收复核”四轮 P50 汇总；本地回环、单机、单进程、单请求串行、30 次采样、关闭模型）：`POST /api/attempts/{id}/diagnose` 区间 40.77–49.70 ms、中位 43.57 ms、1,618B；`GET /api/health` 区间 1.43–15.72 ms、中位 2.26 ms、11B（15.72 ms 只是区间端点，不得当作稳定值）；`GET /api/cases` 区间 3.76–11.27 ms、中位 4.92 ms、4,749B；`GET /api/cases/case_001` 区间 2.07–16.34 ms、中位 3.38 ms、1,529B；`POST /api/attempts` 区间 12.89–23.67 ms、中位 18.88 ms、1,671B；`PUT /api/attempts/{id}/steps` 区间 10.90–26.08 ms、中位 22.38 ms、1,674B；`GET /api/attempts/{id}` 区间 7.19–23.30 ms、中位 19.78 ms、3,289B；`GET /api/learners/{id}/mistakes` 区间 2.14–4.75 ms、中位 3.53 ms、438B。响应字节四轮一致；harness 中位 168.48–348.91 ms，pytest 18 passed、4.30–5.22 s，RSS 55.15–58.88 MB，默认限流第 31 次 diagnose 起 429。R18 产物（旧值保留作历史）：APK 3,380,446B、离线 exe 46,405,078B、zip 45,987,735B；R19 v1.3.1 产物：APK 3,384,660B、离线 exe 41,122,287B、zip 40,731,254B（r19 报告 §3）。单机本地回环，不是公网 SLA；未测并发、长时、RTT、移动流量、模型延迟、模型路径。R19 verify 修复不改变现有 n=20 指标。

离线与浏览器：R16 v1.2.0 离线包当前机器 exe 冒烟/headless 并重算过产物哈希；正式演示仍用在线版。2026-12-27 在本机局域网用手机浏览器走通 `/practice` 四步（本地规则、限流关），不等于 APK 真机或模型效果。R19 已落盘 v1.3.1 离线包（exe 41,122,287B / zip 40,731,254B；sha d78f6c07…12b36 / 55d1cf87…8d463b），当前机器无 Python PATH 冒烟通过，随包 quickstart 指向 v1.3.1 zip；v1.3.1 APK 3,384,660B、sha 694768ae…33b6；E2E `smoke.mjs`、`r18-features.mjs` 本地 360×800 通过（含 `/workbench`，非真机）；朋友电脑、`--lan` 手机真机、v1.2.0/v1.3.0/v1.3.1 APK 真机未验证。

### 5.5 未验证清单

- 真人小验证未执行（只有 `eval/reports/p0-user-trial-protocol.md` 手册，无结果）；真实用户、学习收益、4.4/4.5 均未验证。
- verify 判定准确率未评；`eval/reports/verify-small-sample.md` 的 local 8/12、model 11/12 是修复前快照（保留不覆盖）；R19 修复后按 `docs/reviews/codex/r19-residual-fixes-report.md` §2.1 与 `r19-verify-samples-v131-model.md`：local 12/12、model 12/12（单次、temperature 0，构造样本、非准确率）；模型对“结构完整但内容错”仍直接采用模型 result/reason，未做交叉仲裁；模型 verify 对未见样本仍未验证。hint 正式质量/不泄题未评；模型只有同队自建工程集 3 次，非盲测、无跨模型；自然语言泛化未验证。
- OCR/VLM 未接入，图片只做本机对照预览；手机在线模型 key 路径、在线图片入口真机点击未测。
- Docker 构建未验证（本机无 docker）；域名/DNS/防火墙、Caddy TLS 签发/续期、公网 HTTPS、4G 手机验收、带 `VITE_DEFAULT_API_BASE` 的 APK 未验证。
- 历史真机记录仅属 v1.0.10/v1.0.12 等当时版本（如 v1.0.10 release 3,336,944B 局域网本地规则链路）；不代表 v1.2.0/v1.3.0 APK。R19 已落盘（v1.3.1，`cc89bfa86`）verify 结构门禁与真实 `/workbench` 五步接口；v1.3.1 于 2026-12-30 完成两段录屏片段（n=1 单机，共 46 秒：重写/变式/diff/日志页），其余真机项未测（见 docs/materials/device-test-log.md）。

旧版证据保留：P0 第 1 项模型单次、第 2 项 v1.0.8 在线/v1.0.9 演示的拍照/相册本机预览（v1.0.9 真机 file chooser 复测通过），第 4 项 v1.0.10（`7c8cdd7`）release 包 3,336,944B、`CN=StepWhere` 的手机局域网真机全链（本地规则；请求全 200，恢复默认回演示）；v1.0.11 上标/窄屏面板经用户确认，v1.0.12（release 3,338,026B）经独立复验与真机复测正常。v1.1.0、v1.2.0 APK 真机未复测；release 仅自签名，手机在线模型 key 路径、在线图片入口真机点击、其他机型/长时稳定、HTTPS 正式部署仍未验证。

## 6. 软件工程质量

- **迭代**：R1–R12 完成文档地基、P1 文本主链/四页/SQLite/10 例基线、P2-A 变式/日志/演示、P2-B Android 壳、真机与 release 签名/局域网（P1/P2-A/P2-B 均有报告与会签，见 `eval/reports/p1-baseline-local.md`、`docs/reviews/ds/p2a-countersign.md`、`docs/reviews/ds/p2b-countersign.md`）；R13/R14 未形成独立产品产物；R15（5a3064a，v1.1.0）自建题+概念卡；R16（0e9c2ae，v1.2.0）离线演练；R17（18dbed5 + d577648）部署件/限流/默认地址、R17 会签与 hint 辅助评分；R18（2fe8693，v1.3.0 / versionCode 15；补记 34ab044）错因地图+今日复测、重写 diff、匿名档案码、pytest/E2E/CI 配置、MIT LICENSE 与 v1.3.0 离线包/APK 重建已落盘；R19（cc89bfa86，v1.3.1 / versionCode 16）verify 结构门禁（构造样本 local 12/12、model 单次 12/12）、真实 `/workbench` 五步接口、pytest 18 passed、CI 实际通过及 v1.3.1 离线包/APK 重建已落盘。
- **契约/会签**：`docs/contracts/data_model.md`、`docs/BLUEPRINT.md`、CR-0001–CR-0009、DS 会签（如 `docs/reviews/ds/r16-countersign.md`、`r17-countersign.md`）与 CODEX 报告；`docs/materials/engineering-evidence.md` 列证据及路径。冻结契约、Prompt、夹具不改，改动走 CR。
- **AI 辅助与可复现**：`docs/reviews/ds/ai-assisted-dev-log.md` 记录 AI 做、人审、验证和未做；“AI 不全自动”，负责人保留方向与责任。harness 命令与报告可复跑，`eval/reports/README.md` 记录命名和口径。
- **工程质量与开源**：R19 v1.3.1 已落盘：pytest **18 passed**（CODEX 7.37s/7.49s，双环境；本次复核 4.54s/4.47s；R18 的 7 passed 旧记录保留）；E2E `smoke.mjs`、`r18-features.mjs` 本地 360×800 通过（含 `/workbench`，非真机）；`.github/workflows/ci.yml` 已**实际通过**：push run 52090754958（head bd2435d）与 52301661692（head cc89bfa / tag r19）的 backend-and-harness、frontend-build 均 success；**E2E 未进 CI**；`tests/conftest.py` 固定 `STEPWHERE_MODEL_MODE=off` 并删除 key，`tests/test_verify.py` 10 项、`tests/test_retry_incomplete.py` 1 项验证缺尾 retry 不改 counts/pattern。MIT LICENSE 已加入（Copyright (c) 2026 StepWhere contributors）；`/workbench` 真实接口已实现。第三方版本以 `server/requirements.txt`、`app/package.json` 为准：Vue ^3.0.0、vue-router ^4.0.0、Vite ^7.0.0、@vitejs/plugin-vue ^6.0.0、@vitejs/plugin-legacy 7.2.1、Terser 5.51.4、@capacitor/core/cli/android 7.0.0；FastAPI 0.162.5、uvicorn 0.54.0、pydantic 2.14.2；SQLite 经 `sqlite3`。`deepseek-chat` 为闭源商业 API，未用开源权重；评测夹具自建、无第三方数据集，许可以上游为准。
- **文档与匿名**：全部材料只用项目名 StepWhere，不写校名/姓名/学号/联系方式，无真实密钥；运行时数据库不入库。历史 CODEX 报告 3 处本机用户名路径已脱敏（`bd2435d`），提交前复核；全仓扫描 0 命中。
- **R19 证据落盘**：`eval/reports/hint-rubric-scores-model.md`、`eval/reports/verify-small-sample.md`（修复前快照）、`docs/quality/test-report.md`、`docs/materials/final-pack-outline.md`；R19 修复与模型复测见 `docs/reviews/codex/r19-residual-fixes-report.md` 与 `r19-verify-samples-v131-model.md`，device-test-log 模板已建。`docs/quality/test-report.md` 是测试文档草稿，不是最终验收报告。

## 7. 项目计划与风险

- **里程碑**：P0–P2 与 R15–R17 已收口（各阶段产物、报告、会签按仓库路径可查）；R18（v1.3.0，`2fe8693`；补记 `34ab044`）功能与工程项已落盘；R19 已落盘 v1.3.1（`cc89bfa86`）verify 结构门禁、真实 `/workbench`、pytest 18 passed 与 CI 实际通过，并补测试文档、hint 模型辅助评分、verify 样本与复赛材料包提纲。计划 1/12 提交，截止 1/15 18:00；1/11 后只做验证、修复、匿名检查与彩排；1/13 考试。初赛以计划书为必交，PPT/视频为后续或可选材料，未产出不能写成已有。
- **模型风险**：自建工程集 3 次，类型一致 11/13→9/13→9/13，temperature 0 仍有波动；非盲测、无跨模型，fallback 真实失败未触发。应对：保留本地回退与严格校验，报告原始分母，不做普遍能力承诺。
- **本地规则风险**：自然错例 k 0/5、同义改写误报 2/2；规则已冻结，继续作为回归下限，禁止为提分回改夹具/gold。
- **需求/验证风险**：真人未执行，4.4/4.5 无数据；hint 辅助评分非正式、模板化，不能代表模型或学习效果。应对：只写未验证，不用演示、headless 或单次数字替代真人证据。
- **交付风险**：Docker 构建、公网 HTTPS、域名/TLS/4G、APK 默认地址、朋友电脑/手机真机未验证；离线与浏览器演练不写模型效果。限流 XFF 私有网段直连可伪造、单进程单 worker；后续按会签建议收紧或记入手册。
- **隐私与数据风险**：无登录、不采集姓名；`learner_id` 为匿名标识，练习与匿名档案只在 localStorage 与本地库，导入覆盖前有二次确认。但匿名数据不是用户调研证据；本地数据可丢失，需用户主动导出备份，不得上传或写进评测。
- **范围与进度**：单人、AI 按角色协作；R19（`cc89bfa86`，v1.3.1）已实现 `/workbench` 真实接口与 verify 结构门禁，并保留 R18 三项体验与工程项；不得改 7 个对象字段/状态机/指标/冻结 Prompt/金标，演练与练习记录不并入 n=20/4.4/4.5。
