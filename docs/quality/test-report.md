# StepWhere 测试文档（R19 草稿，v1.3.0）

> 状态：测试文档草稿，复赛材料基础；不是最终验收报告。数字取自已落盘报告或本轮任务书明确给出的验收口径，缺失处写“未测”。本文不把构造样本、浏览器冒烟、配置检查或计划写成正式质量结论。

| 项目 | 内容 |
|---|---|
| 产品版本 | v1.3.0 / versionCode 15（`app/android/app/build.gradle`；`docs/reviews/codex/r18-feature-supplement-report.md` §1、§5） |
| 测试日期 | 2026-12-27 |
| 测试环境 | Windows 本机；仓库 `.venv` 的 Python 3.x 虚拟环境；Node（前端构建与本地 E2E）；本地临时 SQLite；`TestClient`/headless 浏览器 |
| 默认边界 | 关闭模型 key、关闭限流进行本地功能/E2E；模型口径复跑仅用于对应报告，不代表整体质量 |

## 1. 环境与版本

- 版本：`v1.3.0` / `versionCode 15`（R18，`2fe8693`；验收补记 `34ab044`）。
- 产物（照 `docs/reviews/codex/r18-feature-supplement-report.md` §5.2–5.3）：APK **3,380,446 B**，sha256 `2cda005e…c16`；离线 zip **45,987,735 B**，sha256 `896ed74c…370`；离线 exe **46,405,078 B**，sha256 `f40e6aad…9c3`。缩写的完整哈希见该报告；旧 v1.2.0 产物未覆盖。
- CI 配置声明 Python 3.12 / Node 20（`.github/workflows/ci.yml`）；开发依赖在 `server/requirements-dev.txt`（pytest、httpx）。
- 环境局限：上述为开发机本地环境；未记录 CPU、内存、网络条件或公网服务器；公网 SLA、跨机延迟、并发容量未测。

## 2. 测试范围与未验证项

**已做的本地验证**：pytest 冒烟；两份 headless E2E；local harness；源码级/配置级结构检查（CI YAML、部署件静态核对）；R18 报告列出的版本/产物哈希核对。

**明确未验证**：真人小验证未执行，真实用户与学习收益未验证；verify 准确率未评，verify 样本仅 12 条构造输入；hint 正式质量/不泄题未评，现有 H1/H2/H3 仅是 DS 单评、非盲、非正式的辅助评分；4.4/4.5 未测；Docker 构建未验证（本机无 docker）；域名/DNS/防火墙、Caddy TLS、公网 HTTPS、4G 手机验收未验证；v1.3.0 APK 未真机复测；离线 exe 仅当前机器无 Python PATH 冒烟，未在另一台 Windows 验证；GitHub Actions 未实际运行；模型泛化、跨模型、重复稳定性和失败回退真实触发未验证。

## 3. 功能验证

### 3.1 pytest

- `docs/reviews/codex/r18-feature-supplement-report.md` §3.4：`.venv` 下 pytest 得到 **7 passed in 3.19s**（CODEX 报告）。
- WorkBuddy 验收复跑：**7 passed in 6.02s**（本轮任务书给出的验收口径；仓库当前报告未单列该耗时，不能据此另造统计）。
- 覆盖（同报告）：health、20 例、练习 seed 幂等、自建题 201/422、attempt→steps→diagnose→正确 retry、锁前 409、限流 429、health 豁免、限额 0 关闭、每日上限与非返还。测试使用临时 SQLite、无真实模型 key。

### 3.2 E2E（本地 headless，360×800）

`node scripts/e2e/smoke.mjs` 退出 0；报告 §3.3 记：

```json
{"viewport":"360x800","practiceCases":10,"diagnosis":{"values":["第 2 步","第 2 步"],"verdict":"猜中"},"retryResult":"仍有错误：第 2 步与参考解不一致","overflow":false,"consoleErrors":[]}
```

`node scripts/e2e/r18-features.mjs` 退出 0；报告 §3.2 记录的主要结果：

- `mistakeMap`：四类计数概念 1 / 计算 0 / 审题 0 / 方法 0，`empty=false`，`retestIds` 为 `case_901`、`case_903`–`case_910`，`variantText="case_901 未改对 变式：变式进行中"`，`scrollWidth=360`、`innerWidth=360`。
- `profile`：导出键 `["format","exported_at","learner_id","practice"]`；`roundtripRecordCount=2`；`confirmationShown=true`；取消后 learner 不变、确认后切换；空态 `暂无错因地图数据`。自动化走粘贴导入分支，**文件选择分支未单独自动化**。
- `practice`：`active=case_904`；`verifyLabel=true`（顶部“验证通过”）；保留 `case_901`、`case_902` 记录；360px 无溢出。
- `rewriteDiff`：`labels=["未改","已改","未改","未改"]`、`changedCount=1`、`containsReference=false`；360px 无溢出；`consoleErrors=[]`（两个 E2E 均无 console error）。

两份 E2E 都是本地临时 SQLite、关闭限流、关闭模型后的浏览器证据，不代表真机、模型效果或正式用户验证。报告 §3.2 还说明：`variant_status=assigned` 仅临时夹具预置以验证已有状态显示，不新增生产流程；无数据态来自切换无 pattern 的临时 learner。

### 3.3 harness local

- `docs/reviews/codex/r18-feature-supplement-report.md` §3.1：`python -m eval.harness.run` 退出 0，耗时 `215.9 ms`。
- 指标：n=20，步骤切分 **20/20**，k 命中 **8/13 = 61.54%**，类型一致 **8/8**，误报 **2/7 = 28.57%**（与 `eval/reports/p2-final-local.md` 原值一致）。
- 这是本地规则在自建 20 例工程集上的回归；切分是本地按行规则，不代表语义切分能力，也不是学习效果。

### 3.4 CI 与模型口径样本

- `.github/workflows/ci.yml` 经本地 PyYAML 解析成功，结构断言包括 `backend_job`、`frontend_job`、`python_312`、`node_20`、`no_secret_use`、`model_off` 为真（报告 §3.5）。**GitHub Actions 未实际运行**；没有可引用的远端运行结果。配置包含 pytest、local harness 数值断言与前端构建；E2E 脚本为本地脚本，未纳入该 CI 配置。
- `docs/reviews/codex/r18-hint-samples-model.md` 已导出 **13 条**模型口径原始 hint（001–008、016–020）；DS 辅助评分见 `eval/reports/hint-rubric-scores-model.md`，H1 13/13、H2 13/13、H3 13/13、三项全过 13/13（DS 单评、非盲、非金标、样本小，**不外推**；不写不泄题已证明）。
- `eval/reports/verify-small-sample.md`：12 条构造样本中 local 期望=实际 **8/12**、model 期望=实际 **11/12**（正确 4、错误 4、删尾/断链 4；构造样本，非真人，不作准确率结论）。详见该报告。

## 4. 性能与数据流量

以下来自 `docs/reviews/codex/r18-feature-supplement-report.md` §7：当前开发机**本地回环、关闭模型与限流**的实测；不是公网 SLA。

| 请求 / 指标 | 耗时 | 响应字节 |
|---|---:|---:|
| `GET /api/health` | 0.98 ms（5 次中位） | 11 |
| `GET /api/cases` | 3.52 ms（5 次中位） | 4,749 |
| `GET /api/cases/case_001` | 15.35 ms（5 次中位） | 1,529 |
| `POST /api/attempts` | 35.36 ms | 1,670 |
| `PUT /api/attempts/{id}/steps` | 27.14 ms | 1,673 |
| `POST /api/attempts/{id}/diagnose` | 50.77 ms | 1,618 |

- 同报告：local harness 总耗时 215.9 ms；前端最终构建 5.04 s；pytest 3.19 s；APK / 离线 zip / exe 体积见 §1。
- 口径限制：本地回环、单进程、单机、小样本；未测真实网络 RTT、并发吞吐、内存占用、长时稳定性、公网 SLA，也未测移动端网络/流量。早期 WorkBuddy 2026-12-27“性能与流量实测”草稿（如 health 9.0 ms 等初测）不是本表主依据，正式引用以 R18 报告为准。
- 数据流量只列响应体字节数与前端构建产物体积，不推断实际计费或运营商流量。

## 5. 已知缺陷与局限

1. **verify 构造样本**：local 期望=实际 8/12；删尾/断链（03/06 判 correct、09/12 判 incorrect）未命中期望 `incomplete`，是已观察行为，未做修复。model 期望=实际 11/12（12 号判 correct）。12 条构造样本不构成准确率或质量结论；verify 准确率与真人重写验证仍未做。
2. **限流状态**：令牌桶与每日计数在单进程内存，当前 Compose 为单 worker，多 worker/多实例不共享；`X-Forwarded-For` 在直连对端为私有/环回时被信任，私网直连可伪造最后一段绕过按 IP 桶（每日全局上限仍有效）；部署手册已补风险说明，未做代码收紧。
3. **模型提示与类型波动**：`temperature 0` 下模型三次类型一致为 11/13→9/13→9/13；真实模型失败回退未触发（仅离线 mock）。13 条模型 hint 的 H1/H2/H3 13/13 只是 DS 非盲单评、自建小样本、非金标，不能外推整体质量。
4. **离线包体积**：v1.3.0 exe 46,405,078 B（约 46 MB）；zip 45,987,735 B，具体原因与压缩构成未做专项分析。当前机器无 Python PATH 冒烟通过，其他 Windows 未测。
5. **`/workbench`**：真实接口未做（按 CR-0009 允许砍掉）；静态演示页在工作区 `site/workbench.html`，不在仓库，不能当真实诊断入口。
6. **文档/打包小项**：随包 `quickstart.md` 正文仍用无版本文件名示例，实际 zip 为版本化文件名；需由文档 owner 后续窄同步。匿名终检待提交前由 WorkBuddy 执行；历史 CODEX 报告有 3 处本机用户名路径待脱敏，新文件 0 命中（任务书口径，最终以匿名扫描回执为准）。
7. **其他未测**：v1.3.0 APK 真机、GitHub Actions 实际运行、Docker 构建、域名/TLS/公网 HTTPS/4G、真人小验证、4.4/4.5 均未测；未将“未测”写成 0 或通过。

## 6. 复现入口与出处

- 功能证据：`docs/reviews/codex/r18-feature-supplement-report.md`（§3 实跑、§5 产物、§7 性能、§8 未验证、§10 验收补记）、`docs/reviews/codex/r18-hint-samples-model.md`、`docs/reviews/codex/r18-verify-samples.md`。
- 评测口径/辅助：`eval/reports/p2-final-local.md`、`eval/reports/p0-model-repeat.md`、`eval/reports/hint-rubric.md`、`eval/reports/hint-rubric-scores.md`、`eval/reports/hint-rubric-scores-model.md`、`eval/reports/verify-small-sample.md`。
- 复跑入口（只记录已有命令）：`.venv\Scripts\python.exe -m pytest -q`；`node scripts/e2e/smoke.mjs`；`node scripts/e2e/r18-features.mjs`；`.venv\Scripts\python.exe -m eval.harness.run`。本次文档轮未重新执行这些命令，数字按报告原文引用。

