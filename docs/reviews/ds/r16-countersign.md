# R16 离线演练包 CODEX 报告 DS 会签

| 项目 | 内容 |
|---|---|
| 会签对象 | `docs/reviews/codex/r16-offline-report.md`（R16 离线演练包实施报告） |
| 对应实现 | `0e9c2ae`，tag `r14`；`versionCode 14` / `v1.2.0` |
| 会签结论 | **有条件通过（无阻塞；离线包为交付体验、不计证据）** |
| 日期 | 2026-12-26 |
| 会签人 | DS / 2026-12-26 |

## 1. 基线、范围与核对方法

- 落笔前只读核对：`main` @ `0e9c2ae`、tag `r14`、工作区 clean；`app/android/app/build.gradle` 为 `versionCode 14` / `versionName "1.2.0"`。
- 阅读 `0e9c2ae` 的改动、`docs/CR/CR-0007-offline-practice.md`、`docs/reviews/codex/r16-offline-report.md`，并核对 `server/gateway.py`、`server/main.py`、`server/storage.py`、`scripts/offline/launcher.py`、`scripts/offline/build_offline.ps1`、`app/src/pages/practice-page.vue`、`app/src/router.js` 等实际落点。
- 本会签只核对 R16 的离线演练包、CR-0007 一致性与边界；不重评既有七步主链、n=20 指标定义或模型质量。未修改代码、评测、契约、冻结 Prompt、CODEOWNERS 或 README。
- DS 独立复跑 local harness、模型开关真值表和 seed 幂等性；另重算了离线 zip、exe、v1.2.0 APK 的 SHA-256。外部构建细节引用 CODEX 报告；未将报告里的测试改写成真机结论。

## 2. CR-0007 一致性核对

### 2.1 `STEPWHERE_MODEL_MODE=off|auto|on`（默认 `auto`）

- `server/gateway.py` L26、L39–56：默认 `auto`；`off` 在读取 key 前即返回未启用；`auto`/`on` 仍需 `DEEPSEEK_API_KEY`，`on` 没有绕过 key 检查。模型入口使用同一 `model_enabled()` 判定（`server/gateway.py` L155）。
- DS 独立真值表（不发起网络/模型请求）：`off + 假 key → False`；`auto + 假 key → True`；`on + 无 key → False`；`auto + 无 key → False`；非法值回落 `auto`。报告的 mock 端点另显示 `off` 时 outbound calls 为 0。
- 结论：符合 CR-0007 的默认 `auto`、`off` 本地强制与 `on` 仍需 key 的约定；未把 `on` 写成可无 key 调用。

### 2.2 `STEPWHERE_STATIC_DIR` 同源托管

- `server/main.py` L52–59：先 `include_router(router)`，再按环境变量在 `/` 挂载 `StaticFiles(..., html=True)`；`/api/**` 和 `/health` 在静态兜底之前，符合同源与 API 优先。
- 报告 §3.2 的实际响应为静态根 `/` 200 且为 HTML、`/api/health` 仍为 200 JSON；DS 只读核对了路由顺序，未改服务端代码。
- 结论：符合 CR-0007；未设置该变量时保持原行为。

### 2.3 `STEPWHERE_PRACTICE_FILE` 与 seed 幂等

- `server/main.py` L50 在启动时调用 `storage.seed_practice_cases()`；`server/storage.py` L281 起仅在 `STEPWHERE_PRACTICE_FILE` 显式配置时读取，按 CR-0007 校验顶层键、`notice`、六键题目和 case 号段；`_practice_record_from_item` L212 起生成 `source="seed"`、`case_type="main"`、`tags=["practice", topic]`、参考步骤 `step_ref_<数字后缀>_<seq>`。
- DS 在**独立临时 SQLite** 上实跑：`seed1=10`、`seed2=0`，仅 `case_901`–`case_910` 十题，`case_901` 的 tags 为 `["practice","limit"]`，reference_step_ids 为 `step_ref_901_1..4`。未触碰默认开发库或 `eval/cases`。
- 报告 §3.2 另记录：未设置 `STEPWHERE_PRACTICE_FILE` 时演练题为 0；重复启动后题库总数保持 30；非法项被 warning 并跳过、不覆盖既有题。
- 结论：seed 来源、号段、标签、参考步骤 ID 与幂等性符合 CR-0007。

### 2.4 `/practice` 四步与 v1.2.0 版本

- `app/src/router.js` L7、L18 注册 `/practice`；`app/src/pages/practice-page.vue` 提供“按四步练习首错诊断”（L743–744）：看题/填入示例错例与可编辑切分链、猜首错 k（L856 起）、诊断 k/证据/提示（L894–901）、重写（L917–944）、折叠参考步骤与三档自评（L985–1015）；带猜中/自评计数、清空重练（L803）和本地记录下载（L1037–1040）。
- 报告 §3.3 的 360×800 headless 实跑记录了 10 个 case 按钮、步骤数 4、猜中/证据/折叠参考/自评后进入 `case_902`、刷新后进度保留、无 console error；普通后端无演练题库时显示“当前后端未加载离线演练题库，请用离线启动器启动”（页面 L703 也可核对）。
- `app/android/app/build.gradle` L32–33 为 `versionCode 14` / `versionName "1.2.0"`；报告列 Web 构建、Capacitor sync、Gradle release、exe、zip 与 APK 产物。
- DS 重算产物：`StepWhere-Offline-win64.zip` 41,516,721 字节，SHA-256 `e8312dfad6e52f850dead6020f141a2188a6428b737966688b24ec4f8c0a14c5`；`StepWhere-Offline.exe` 41,910,851 字节，SHA-256 `1cebf2137a8161455beec7e36f2c2297067a4e4f63d0fd6668b4dd9f912f285f`；`StepWhere-release-v1.2.0.apk` 3,370,274 字节，SHA-256 `5bb70187b86f7f11a32e7401e1ed104b441f112e6886c1f24595fe0da1c38352`；均与报告一致。
- 结论：四步入口、静态同源演练、版本号和主要产物与 CR-0007 一致。

### 2.5 范围未漂移

- `0e9c2ae` 的改动限于 R16 的 server/gateway、server/main、server/storage、离线启动器/打包脚本、演练页与配套前端/样式、Android 版本号、README、CODEOWNERS、.gitignore 及 R16 报告；未见对 `eval/**`、`server/prompts/**`、`docs/contracts/**` 或既有 fixtures 的修改。
- 未改七步主链、7 个业务对象字段、状态机、n=20 指标口径或冻结 Prompt；自建题 `case_1001+` 的实现保留，演练题不进入评测报告。`app/src/fixtures/practice-cases.json` 仍是 CR-0007 的 10 题数据。

## 3. DS 独立复跑（local n=20）

在 `main` @ `0e9c2ae`、工作区 clean 下执行：

```powershell
.venv\Scripts\python.exe eval/harness/run.py --mode local
```

退出码 0；报告生成时间 `2026-12-26T19:45:49+08:00`。关键输出：

```text
- 引擎模式：local
- 评估总数 n：20
- 步骤切分评测数 n：20；命中数：20
- 首错 localize 评测数 n：13；k 命中数：8
- k 命中率：8/13 = 61.54%
- 类型一致率：分母 n_k_hit=8，分子=8；8/8 = 100.00%
- 误报率：2/7 = 28.57%
- 步骤切分指标：20/20 = 100.00%
```

核对结论：切分 **20/20**、k **8/13=61.54%**、类型 **8/8**、误报 **2/7**，与 CODEX R16 报告及既有本地基线一致。这是 local 规则在自建 n=20 工程集上的回归数字，不是 R16 新增指标或学习效果证据；本轮未运行模型、未改 harness、未产生评测报告文件。

## 4. 会签结论、条件与未验证边界

**会签结论：有条件通过（无阻塞；离线包为交付体验、不计证据）。**

条件（不满足即不得扩大解释本会签）：

- 离线演练仅作为本地交付体验和练习；练习记录只存本机，不进 n=20、p0-user-trial、任何评测报告或学习收益结论；其中前导文案、题库提示和本会签均按此口径读取。
- 本地规则判断仅供练习，对错以参考步骤为准；不能将演练结果写成通用准确率或诊断质量。正式演示仍用在线模型版 APK；离线包不替代在线模型路径、hint/verify 质量或真人证据。
- 所有未验证项和既有 4.4/4.5、hint 评分、verify 证据边界保持不变；不因本轮构建、headless 或 exe 冒烟扩展为普遍能力。

未验证（不得写成已经确认）：

1. **朋友电脑**：未在另一台无 Python/Node 的 Windows 上解压、双击；只在当前机器以精简 PATH、临时 LOCALAPPDATA 做了 exe 冒烟。
2. **`--lan` 手机**：只验证启动和局域网地址打印；未用手机真机访问，防火墙、访客隔离、不同路由器未测。
3. **APK 真机**：v1.2.0 APK 未做真机复测，留给负责人/WorkBuddy。
4. **`--with-model` 真实 key**：未用真实 key 跑模型，只验证默认关闭路径与 model mode 判定；真实模型请求、成本和效果不在此会签范围。
5. **公网**：未做公网 HTTPS、公网域名或正式发布；离线包只为本地/同一可信 Wi-Fi 使用，不能当公网安全方案。
6. 其他未覆盖：交互式 Ctrl+C 自动注入未测；先删演练库后的异常恢复未逐一清空验证；OCR、登录、在线模型配置与既有五页未扩展。

## 5. 本次会签后的窄同步（实际行号）

- `docs/BLUEPRINT.md`：L6 状态 `CR-0007 窄同步` → `CR-0007 已落盘`；§2.4 L73 自建订正题、L75 概念小卡从“预批准待实现”改为 `已实现（v1.1.0）`；L77 离线演练包从“预批准待实现”改为 `已实现（v1.2.0，R16）`（任务书写“L73 概念小卡”，实际 L73 是自建题、L75 才是概念卡，按实际行号同时修正）；§6 第 83 行报告改为 `已落盘（R15）`，第 88–91 行（实际文件 L257–260）launcher、build_offline.ps1、practice-page.vue、r16-offline-report.md 改为 `已落盘（R16，0e9c2ae）`。
- `docs/project-plan.md` L14：`离线演练包（v1.2.0）纳入交付范围，仅作本机体验` → `离线演练包（v1.2.0，R16）已交付，仅作本机体验`；其余字句不动，计划书汉字 **4995**（≤5000）。
- 未改其他 docs、代码、CODEOWNERS、README、契约或评测；未做 Git 写操作。匿名检查：本会签与窄同步行无个人或机构标识。
