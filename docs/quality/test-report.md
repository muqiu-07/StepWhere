# StepWhere 测试文档（R19 窄同步草稿，v1.3.1）

> 状态：测试文档草稿，复赛材料基础；不是最终验收报告。数字取自已落盘报告与本轮已核实事实，缺失处写“未测”。本文不把构造样本、浏览器冒烟、配置检查、CI 运行或计划写成模型效果、学习收益或正式质量结论。

| 项目 | 内容 |
|---|---|
| 产品版本 | v1.3.1 / versionCode 16（`app/android/app/build.gradle`；`docs/reviews/codex/r19-residual-fixes-report.md` §1、§3） |
| 文档日期 | 2026-12-28（R19 窄同步；初版 2026-12-27） |
| 测试环境 | Windows 本机；仓库 `.venv` 的 Python 3.x 虚拟环境；Node（前端构建与本地 E2E）；本地临时 SQLite；`TestClient`/headless 浏览器；GitHub Actions 的 runner 由两次已通过 run 的记录代表 |
| 默认边界 | 本地功能/E2E 关闭模型 key、关闭限流；模型口径复跑仅用于对应报告，不代表整体质量 |
| 相关报告 | `docs/reviews/codex/r18-feature-supplement-report.md`（历史）、`docs/reviews/codex/r19-residual-fixes-report.md`（v1.3.1 修复）、`docs/reviews/codex/r19-verify-samples-v131-model.md`（v1.3.1 verify 模型单次） |

## 1. 环境与版本

- 版本：`v1.3.1` / `versionCode 16`（R19，`cc89bfa86`，tag `r19`）；前一版 `v1.3.0` / versionCode 15（R18，`2fe8693`）。
- v1.3.1 产物（照 `docs/reviews/codex/r19-residual-fixes-report.md` §3）：APK **3,384,660 B**，sha256 `694768ae…33b6`；离线 zip **40,731,254 B**，sha256 `55d1cf87…8d463b`；离线 exe **41,122,287 B**，sha256 `d78f6c07…12b36`。缩写完整哈希见该报告；旧 v1.3.0 产物未覆盖。
- CI 配置声明 Python 3.12 / Node 20（`.github/workflows/ci.yml`）；开发依赖在 `server/requirements-dev.txt`（pytest、httpx）。
- 测试隔离：`tests/conftest.py` 为每个测试固定 `STEPWHERE_MODEL_MODE=off` 并删除 `DEEPSEEK_API_KEY`；含 key 环境与 `MODE=off` 均走本地口径。
- 环境局限：上述为开发机本地环境及已记录的 CI runner；未记录 CPU、内存、公网服务器或 SLA；跨机延迟、并发容量未测。

## 2. 测试范围与未验证项

**已做的验证**：pytest（18 passed，双环境）；两份 headless E2E（含 `/workbench` 真实五步）；local harness；GitHub Actions 两次 push run 的两 job success；verify 结构门禁与 12 条构造样本；local hint 与模型 hint 的 DS 辅助评分（非正式）；报告列出的版本/产物哈希核对。

**明确未验证**：真人小验证未执行，真实用户与学习收益未验证；**verify 准确率**未评，verify 仅有 12 条构造输入；hint 正式质量/不泄题未评，现有 H1/H2/H3 只是 DS 单评、非盲、非正式的辅助评分；4.4/4.5 未测；Docker 构建未验证（本机无 docker）；域名/DNS/防火墙、Caddy TLS、公网 HTTPS、4G 手机验收未验证；v1.3.1 APK 未真机复测；离线 exe 仅当前机器无 Python PATH 冒烟，未在另一台 Windows 验证；模型泛化、跨模型、未见样本与失败回退真实触发未验证。E2E 未进 CI，CI 通过不含 E2E 或真机结论。

## 3. 功能验证

### 3.1 pytest

- `docs/reviews/codex/r19-residual-fixes-report.md` §3：CODEX 双环境为 **18 passed in 7.37s**（`KEY_PRESENT=True`，`MODE_UNSET=True`）与 **18 passed in 7.49s**（`KEY_PRESENT=True`，`MODE=off`）。修复前在含 key 且未设 MODE 的机器上为 `16 passed / 1 failed`；`tests/conftest.py` 已固定本地口径。
- 本次复核观测：双环境复跑均为 **18 passed in 4.54s / 4.47s**（与 CODEX 观测分别记录，不混为一次计时）。
- 覆盖：原 7 个 API/限流/主链冒烟、`tests/test_verify.py` 的 10 项 verify 结构与模型门禁回归、`tests/test_retry_incomplete.py`（缺尾 retry：HTTP 200、`result=incomplete`、`first_error=null`、`hint=null`；诊断后 counts 为 `{"概念":1,"计算":0,"审题":0,"方法":0}`，再次查询 counts 与 1 条 pattern 内容完全相同）。
- 测试使用临时 SQLite、无真实模型 key；R18 的 `7 passed in 3.19s` / 复跑 `6.02s` 为历史记录，不写成当前值。

### 3.2 E2E（本地 headless，360×800）

R19 报告 §2.2、§3 记 `node scripts/e2e/smoke.mjs` 与 `node scripts/e2e/r18-features.mjs` 均退出 0：`/practice`（10 题、猜 k、诊断、重写）、错因地图与今日复测、匿名档案 roundtrip 与异 ID 二次确认、重写 diff、`/workbench` 真实五步链路与变式卡，360px 无溢出、`consoleErrors=[]`。`/workbench` 以 `case_001` 走通：切分 → 定位到第 2 步 → 展示提示 → 参考链重写 correct → 展示变式卡。

R18 报告 §3 的历史界面断言仍保留：`smoke.mjs` 的 `practiceCases=10`、诊断 `["第 2 步","第 2 步"]`、`verdict="猜中"`、`overflow=false`；`r18-features.mjs` 的 `mistakeMap`、`profile`、`practice`、`rewriteDiff` 断言（含 `containsReference=false`、360px 无溢出、`consoleErrors=[]`）。两者都是本地临时 SQLite、关闭限流、关闭模型的浏览器证据，不代表真机、模型效果或正式用户验证。**`/workbench` 真机未测；E2E 未进 CI。**

### 3.3 harness local

- R19 报告 §3 与 R18 报告 §3.1：`python -m eval.harness.run` 退出 0；n=20，步骤切分 **20/20**，k 命中 **8/13 = 61.54%**，类型一致 **8/8**，误报 **2/7 = 28.57%**（与 `eval/reports/p2-final-local.md` 原值一致）。R18 报告记录耗时 `215.9 ms`。
- 这是本地规则在自建 20 例工程集上的回归；切分是本地按行规则，不代表语义切分能力，也不是学习效果。verify 修复未改变这组 n=20 指标。

### 3.4 CI 与模型口径样本

- GitHub Actions 已实际通过两次 push run：**52090754958**（head `bd2435d`）与 **52301661692**（head `cc89bfa` / tag `r19`）；两次的 `backend-and-harness` 与 `frontend-build` 均 success。`E2E 未进 CI`。此前的本地 YAML 解析通过不再是主证据。
- R21 已新增 `ruff==0.17.8` 与 `ruff.toml`，CI 的 `backend-and-harness` 在 pytest 前执行 `python -m ruff check server eval scripts tests`；本轮本地同命令 0 error（All checks passed）。该 R21 工作区尚未提交推送，新 CI 步骤的实际运行待下一次 push；既有两次成功 run 不代表已执行本步骤。
- `docs/reviews/codex/r18-hint-samples-model.md` 的 13 条模型口径 hint 已导出；DS 辅助评分为 H1 13/13、H2 13/13、H3 13/13、三项全过 13/13（非盲、非金标、样本小；与本地 13 条仅并列、不比较优劣、不外推，不写不泄题已证明）。
- verify 修复后：**local 12/12、model 12/12**（12 条构造样本；model 为单次、temperature 0，见 `docs/reviews/codex/r19-verify-samples-v131-model.md` 与 R19 报告 §2.1）。结构门禁使 4 条缺尾/断链直接返回 `incomplete`，模型不能覆盖；模型对“结构完整但内容错”的链仍直接采用模型 `result/reason`，未做交叉仲裁。`eval/reports/verify-small-sample.md` 与 `docs/reviews/codex/r18-verify-samples.md` 的 local 8/12、model 11/12 是**修复前快照**，保留不覆盖；12 条构造样本不构成准确率或质量结论。

## 4. 性能与数据流量（v1.3.1 复测，2027-01-01）

以下来自 `docs/quality/perf-v1.3.1.md`：v1.3.1 在本地回环、单进程、关闭模型、提高基准限流上限后的 5 次 warmup + 30 次正式采样首轮结果，**不是公网 SLA**。四轮复跑（含 WorkBuddy 验收复核）P50 离散明显：轻量读取接口区间 health 1.43–15.72 ms、cases 3.76–11.27 ms、case_001 2.07–16.34 ms，主诊断 `POST diagnose` 40.77–49.70 ms（中位 43.57 ms），响应字节四轮一致（如 cases 4,749、diagnose 1,618）；**下表为第一轮原始值，引用请用区间/中位，不取单轮为稳定值**；四轮明细见 `docs/quality/perf-v1.3.1.md` §4。

| 请求 / 指标 | P50 | P95 | Min | Max | 响应字节 | 请求字节 |
|---|---:|---:|---:|---:|---:|---:|
| `GET /api/health` | 15.72 ms | 32.77 ms | 1.26 ms | 32.94 ms | 11 | 0 |
| `GET /api/cases` | 11.27 ms | 33.86 ms | 1.92 ms | 34.45 ms | 4,749 | 0 |
| `GET /api/cases/case_001` | 16.34 ms | 30.55 ms | 2.12 ms | 31.34 ms | 1,529 | 0 |
| `POST /api/attempts` | 20.13 ms | 38.55 ms | 9.68 ms | 40.63 ms | 1,671 | 218 |
| `PUT /api/attempts/{id}/steps` | 23.41 ms | 39.70 ms | 10.76 ms | 39.97 ms | 1,674 | 247 |
| `POST /api/attempts/{id}/diagnose` | 45.76 ms | 66.53 ms | 29.05 ms | 68.06 ms | 1,618 | 0 |
| `GET /api/attempts/{id}` | 17.71 ms | 38.04 ms | 6.05 ms | 38.74 ms | 3,289 | 0 |
| `GET /api/learners/{id}/mistakes` | 3.62 ms | 31.40 ms | 1.87 ms | 33.07 ms | 438 | 0 |

- 附加项：harness 3 次中位 189.38 ms；pytest 18 passed、4311.78 ms；服务进程常驻 RSS 55.15 MB；默认限流第 31 次 diagnose 开始 429（200=30、429=1，文案匹配）。
- 独立复跑出现 5 条指标 P50 差异超过 30%，已在 `docs/quality/perf-v1.3.1.md` 同时列出两轮原始表与差值；只陈述本地观测，不作归因。
- 口径限制：本地回环、单进程、单机、串行、小样本；未测真实网络 RTT、并发吞吐、长时稳定性、公网 SLA、移动端网络/流量与模型延迟。旧 v1.3.0 数值仅作为历史快照在 perf 报告中对照。
- 数据流量只列 HTTP body 字节数与前端构建产物体积，不包含 TCP/TLS/HTTP 头开销，不推断实际计费或运营商流量。

## 5. 已知缺陷与局限

1. **verify 仲裁与准确率边界**：R19 修复后 local 12/12、model 12/12（构造样本，单次）。模型对“结构完整但内容错”的链仍直接采用模型返回的 `result`/`reason`，未做交叉仲裁；模型没见过的样本、真实用户重写、verify 准确率/质量仍不能据此评价。旧 8/12、11/12 仅为修复前快照。
2. **限流与代理信任状态**：令牌桶、每日诊断上限、每日写请求上限都在单进程内存，当前 Compose 为单 worker，多 worker/多实例不共享。XFF 仅当直连 peer 命中 `STEPWHERE_TRUSTED_PROXIES`（默认仅 `127.0.0.1,::1`；空串表示全部不信任）时采用最后一段；默认不再信任 `10/8`、`172.16/12`、`192.168/16` 等私网 peer。容器经 Caddy 访问时 peer 是容器网络地址，部署者需显式配置实际代理 CIDR，否则不会采用客户端 XFF、按 IP 桶会落在反代地址上。写每日上限 `STEPWHERE_DAILY_WRITE_LIMIT` 默认对 POST/PUT `/api/**` 计 2000 次，与默认 1000 次 diagnose/retry 上限独立叠加，任一超限返回 429；`/api/health` 与 `/health` 豁免。
3. **模型波动**：`temperature 0` 下模型三次类型一致为 11/13→9/13→9/13；真实模型失败回退未触发（仅离线 mock）。13 条模型 hint 的 H1/H2/H3 13/13 只是 DS 非盲单评、自建小样本、非金标，不能外推整体质量；模型 verify 对未见样本未验证。R21 增加单次补全总预算 `STEPWHERE_MODEL_BUDGET_S=25` 秒、连续失败阈值 `STEPWHERE_MODEL_FAIL_THRESHOLD=3`、冷却 `STEPWHERE_MODEL_COOLDOWN_S=300` 秒的进程内熔断，仅在 mock 测试验证；不改变 prompt 或模型选择，真实模型调用及熔断触发后的服务效果未测。
4. **离线包体积**：v1.3.1 exe 41,122,287 B（约 41.1 MB）、zip 40,731,254 B；较 v1.3.0 精简但仍较大，具体压缩构成未做专项分析。当前机器无 Python PATH 冒烟通过，其他 Windows 未测。
5. **`/workbench`**：真实接口已做（R19，`app/src/pages/workbench-page.vue` + `/workbench` 路由，五步链路含变式卡；E2E `case_001` 走通），但**真机未测**；不得写成已真机验证或替换既有五页。
6. **文档/打包小项**：随包 quickstart 已随 v1.3.1 打包替换为 `StepWhere-Offline-win64-v1.3.1.zip` 文件名的说明（仓库内为当前版本名）；仓库 `docs/offline/quickstart.md` 的 L7 同步为该文件名。脱敏已完成（`bd2435d`）：历史 3 份 CODEX 报告已脱敏，全仓扫描 0 命中，提交前复核。
7. **其他未测**：v1.3.1 APK 真机、Docker 构建、域名/TLS/公网 HTTPS/4G、真人小验证、4.4/4.5 均未测。GitHub Actions 已实际通过（见 §3.4），但 E2E 未进 CI；不把本地 E2E 写成 CI 或真机通过。

## 6. 复现入口与出处

- 功能证据：`docs/reviews/codex/r19-residual-fixes-report.md`（§2.1 verify、§2.2 `/workbench`、§2.3 离线包、§3 验证、§4 未完成）、`docs/reviews/codex/r19-verify-samples-v131-model.md`、`docs/reviews/codex/r18-feature-supplement-report.md`（历史）、`docs/reviews/codex/r18-hint-samples-model.md`。
- 评测口径/辅助：`eval/reports/p2-final-local.md`、`eval/reports/p0-model-repeat.md`、`eval/reports/hint-rubric.md`、`eval/reports/hint-rubric-scores.md`、`eval/reports/hint-rubric-scores-model.md`、`eval/reports/verify-small-sample.md`（修复前快照，保留）。
- 复跑入口（只记录已有命令）：`.venv\Scripts\python.exe -m pytest -q`；`node scripts/e2e/smoke.mjs`；`node scripts/e2e/r18-features.mjs`；`.venv\Scripts\python.exe -m eval.harness.run`。本次文档轮未重新执行这些命令，数字按已落盘报告或指定复核事实引用。
- 性能基准：`.venv\Scripts\python.exe scripts\bench.py`（默认临时服务、5 次 warmup + 30 次正式采样；数字与复跑表见 `docs/quality/perf-v1.3.1.md`）。
