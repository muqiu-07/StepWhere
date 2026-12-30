# StepWhere 实施蓝图（BLUEPRINT）

| 项目 | 内容 |
|---|---|
| 版本 | v1.0 |
| 状态 | 已冻结（2026-12-21）；CR-0007 已落盘；CR-0008 已落盘；CR-0009 已落盘（R18，2fe8693；补记 34ab044；v1.3.0）；R19 已落盘（cc89bfa86，v1.3.1） |
| 写入者 | DS |
| 会签 | CODEX（已会签：`docs/reviews/codex/feasibility.md`） |
| 依赖 | `docs/COLLAB.md` v1.0、`docs/contracts/data_model.md` v1.0 |
| 最后更新 | 2026-12-26 |

> 本文件是计划，不是完成声明。除文件清单标为“本步已创建”的文档外，代码、评测数据、Android 构建、模型接入和指标仍按各自证据范围判断。**模型路径状态**：2026-12-22 已用 `deepseek-chat` 在自建 n=20 工程集单次真实运行（split 20/20、k 13/13、类型 11/13、误报 0/7；见 `eval/reports/p0-model-local.md`）；仅单次、非盲测/留出集、无重复稳定性，fallback 真跑未触发（仅离线 mock），hint/verify 质量、4.4/4.5 与真实用户效果仍未验证。文件归属以 `docs/COLLAB.md` 为准；冲突时以 COLLAB 为准并记入 DS 审查。

## 1. 目标、口径与范围

StepWhere 要让学习者完成一条可追溯的学习闭环：

> 拍照或手动输入手写推导 → 切成步骤链 → 校对 → 与参考解对齐 → 定位第一个不成立步骤 `k` → 只给第 `k` 步提示 → 重写验证 → 1 道变式 → 失误统计。

**七步主链**在本蓝图中固定为以下七个编号，便于验收与追责：

1. 采集（capture）
2. 切分（split）
3. 校对（review）
4. 对齐（align）
5. 定位首错（localize）
6. 第 k 步提示（hint）
7. 重写验证（verify）

**“1 道变式”和“失误统计”是七步之后的收尾支线**，由 `app/retry` 与 `app/log` 承担，不占用七步编号。这样既保留原产品闭环，也不会把九个动作硬压成七个。

范围外：登录、账号体系、云同步、跨设备同步、排行榜、教师端、OCR 模型训练。P0 只做规格与仓库地基；P1 只做 Web 端文本主链；P2 才做拍照/OCR、Android、变式和统计；P3 只做验证、收口与提交。

## 2. 模块清单与职责边界

### 2.1 app 五页（Vue3 + Vite + Capacitor）

| 模块 | 负责 | 明确不负责 |
|---|---|---|
| `app/capture` | 选题、手动输入、拍照/相册选图仅本机预览（不上传、不识别、不持久化、不参与诊断）、创建 `Attempt`（仅 `case_id`/`learner_id`/`raw_input`）、发起切分；在服务不可用时进入演示模式 | 不做 OCR/VLM、不把图片写入 `Attempt`/数据库、不做步骤切分、不猜 `k`、不生成提示 |
| `app/review` | 展示并校对 `Step` 链：改文、增删、合并、拆步、排序；保存后进入对齐 | 不改参考解、不定位首错、不生成提示、不验证重写 |
| `app/diagnose` | 展示 `FirstError` 的 `k`、`error_type`、`evidence`、`confidence`；展示只针对 `k` 的 `Hint`；置信度低时提供用户选步 | 不自行推断 `k`、不改 `Hint` 文本、不给完整解答 |
| `app/retry` | 展示提示、只读 `k` 之前步骤、允许重写 `k` 及之后步骤、提交子 `Attempt`、触发验证、展示变式入口 | 不让改 `k` 之前步骤、不判对错、不自行生成 `FirstError` |
| `app/log` | 展示当前匿名学习者的 `MistakePattern`、失误次数、关联题目和变式状态 | 不展示跨学习者排名、不编辑历史、不替代引擎诊断 |

所有页面通过 `app/src/api-client.js` 访问 FastAPI；不直接读写 SQLite。演示模式入口和醒目标识只在后端不可用时启用。

### 2.2 server engine 五环节

| 模块 | 输入 | 输出 | 职责边界 |
|---|---|---|---|
| `server/engine/split` | 手动文本；或 P2 的 `Attempt.image_ref` | 有序 `Step`（`owner_type=student`） | 文本归一化、手写转写（P2）、切分；不判断对错、不生成提示 |
| `server/engine/align` | 学生步骤链、`Case.reference_step_ids` 对应参考步骤 | `Align` | 只做映射和缺口标记；不输出 `k` |
| `server/engine/localize` | `Align`、学生步骤、参考步骤 | `FirstError`，或“未发现错误” | 定位首个不成立步骤及类型；不生成提示、不改步骤 |
| `server/engine/hint` | `FirstError` 与第 `k` 步内容 | `Hint` | 只生成第 `k` 步提示，`scope=step_only`；不验证、不泄露完整解答 |
| `server/engine/verify` | 子 `Attempt` 的重写链、提示上下文 | `Attempt.result`（`correct` / `incorrect`） | 只判重写结果；不生成提示；失败时由路由再次调用 `localize` |

所有模型/OCR 访问只经过 `server/gateway.py`；引擎模块不直接读 UI、不直接访问数据库，便于 `eval/harness` 用替身网关做离线回归。引擎的失败不得用“假装正确”或伪造结果掩盖。

### 2.3 eval harness

- 只读加载 `eval/cases/**` 与金标，运行受测引擎，输出逐例结果和指标，不修改 case、gold 或业务数据库。
- `eval/harness/run.py` 负责调度，`metrics.py` 负责指标一至三；它不修复业务 bug，只报告。
- 默认可用替身网关做离线回归；真实模型只在环境变量提供密钥且显式开启时调用。输出必须带样本数、分母和排除项。
- 不声称评测结果代表真实用户效果；P3 的真实 7 日留存无法在三天内验证，只能验证埋点与计算口径。

### 2.4 支撑边界

`server/routes.py` 做用例编排与降级，`server/storage.py` 管理 SQLite（运行时库不提交），`server/schemas.py` 对齐数据契约，`server/gateway.py` 封装模型/OCR。二维码、账号、登录、同步不在本阶段。

**R11 网络与签名支撑（状态：v1.0.10 已真机通过（2026-12-22，release 包，本地规则路径；手机在线模型路径/在线图片入口终测未测），`7c8cdd7`，tag `r11`）**：后端地址可配置（设置面板存 localStorage，留空=同源）；服务端 CORS 由 `STEPWHERE_CORS_ORIGINS` 控制（`*` 时放开）；Android 明文 HTTP 与混合内容仅局域网演示用途（`server.cleartext`/`android.allowMixedContent`、`network_security_config`），不作生产或公网方案。release 签名读取 `keystore.properties`（缺失则回退 debug 签名），签名证书 `CN=StepWhere`（SHA-256 `9c5eb8df…5791`），密钥材料不提交。headless 模拟跨源与真机局域网在线均已通过；“恢复默认”可回演示。`^` 上标仅显示层渲染（v1.0.11 起，用户真机确认；v1.0.12 独立复验修连续指数链与在线面板滚动，并经真机复测正常），存储与引擎输入不变。

**自建订正题（CR-0006，已实现（v1.1.0））**：学生在已有答案或参考解的前提下，提供题干与 1–30 条有序参考步骤，即可进入现有诊断链；复用 `Case`/`Step`，`source=user_input`、`case_type=main`，仅存本机运行库，不进入 `eval/cases` 或 n=20 指标，不做 OCR、不生成答案。本地规则只做字面/数值对齐，不保证效果；建议在线模型模式，但模型路径效果尚未验证。

**概念小卡（CR-0006，已实现（v1.1.0））**：`app/src/fixtures/glossary.json` 只提供术语解释（定义、适用条件、最小反例/自查例）。提示卡在现有 `Hint` 下方按 `hint_text` 与第 k 步学生步骤原文匹配 `term`/`aliases`，最多展示 4 张；只展示，不改 `Hint.hint_text` 或 `Hint` 契约，不新增业务对象/字段，不进行自由对话，不提供本题答案。

**离线演练包（CR-0007，已实现（v1.2.0，R16））**：在无外网、无域名、无 key 条件下用本地规则和本机演练库练习既有 10 题，后端同源托管前端并提供 /practice 四步；练习记录仅存本机、可在题库页清空，不写入 `eval/**`、不计入任何评测报告。正式演示仍用在线版。**离线演练包（v1.2.0）为交付体验，不构成猜想证据。**

**公网部署与加固（CR-0008，已实现（v1.2.0，R17））**：Dockerfile / docker-compose.yml / Caddyfile 与 `scripts/deploy/README.md` 部署件、按来源 IP 限流与每日诊断上限、`VITE_DEFAULT_API_BASE` 默认地址和 hint 样本导出已按 CR-0008 落盘；不改变七步主链、7 个对象、状态机、指标与冻结 Prompt。**Docker 构建未验证（本机无 docker），公网 HTTPS、域名/TLS 与 4G 手机未验证；部署件、限流、默认地址与样例只作交付与运维能力，不计证据。**

**R18–R19 功能补充与工程项（CR-0009，已实现 v1.3.1（R19，cc89bfa86））**：错因地图+今日复测、重写 diff、匿名档案码与 `/workbench` 真实五步接口属前端产品体验，另含 pytest/E2E/CI、离线启动器限额置零、`scripts/offline/start-practice-lan.bat`、演练文案与 v1.3.0/v1.3.1 重建等工程项；不改 7 个对象字段、状态机、指标口径、冻结 Prompt、`eval/cases` 与既有报告。**R18 三项为产品体验、不计证据**；练习与演练记录不并入 n=20、4.4、4.5；R19 verify 结构门禁（12 条构造样本 local/model 均 12/12）、`/workbench` 真实接口、pytest 18 passed、CI 两次 push run 实际通过（E2E 未进 CI）、MIT LICENSE 已落盘。

## 3. 七步链路

| 步骤 | 所属模块 | 输入 | 输出 | 失败降级 |
|---|---|---|---|---|
| 1. 采集 | `app/capture`、`server/routes` | `Case.case_id`、手动文本或本地对照图片（仅前端预览，不进入接口）、匿名 `learner_id` | `Attempt`（`status=submitted`）、`raw_input`；`image_ref` 本轮未使用 | 相机/相册不可用或失败→手动输入；后端不可用→演示模式（只读） |
| 2. 切分 | `server/engine/split` | `Attempt.raw_input` 或 `Attempt.image_ref`、`Case.case_id` | 有序学生 `Step`、`Attempt.step_ids` | 手写不稳、OCR 置信度低、切分失败→转手动输入/手动补步骤，不自动进入对齐 |
| 3. 校对 | `app/review` | `Step` 链、题干与学生步骤 | 用户确认的 `Step` 链（`status=reviewed`）、更新后的 `Attempt.step_ids` | 链为空→允许手动增步；低置信度步骤高亮并等待确认；拒绝确认则回到采集 |
| 4. 对齐 | `server/engine/align` | 已校对的 `Attempt.step_ids`、`Case.reference_step_ids` | `Align`（`mappings` 与两侧未匹配项） | 对齐失败或整体置信度低→用户选步/手动确认映射（`manual_review` 或 `ask_user_select_step`），不盲测；后端不可用→演示模式 |
| 5. 定位首错 | `server/engine/localize`、`app/diagnose` | `Align`、学生步骤、参考步骤 | `FirstError`（`k`、`error_type`、`evidence`、`confidence`、`fallback`），或“未发现错误” | 置信度低→`fallback=ask_user_select_step`，用户选定步骤；无法判定→`manual_review`；后端不可用→演示模式 |
| 6. 第 k 步提示 | `server/engine/hint`、`app/diagnose` | `FirstError`、第 `k` 步内容 | `Hint`（`scope=step_only`、`target_step_id`、`hint_text`） | 模型超时/输出越界→模板提示（`source=template`）；仍失败→不显示并标记待重试；后端不可用→演示模式 |
| 7. 重写验证 | `app/retry`、`server/engine/verify` | `Hint`、父 `Attempt`、重写后的子 `Attempt`（`parent_attempt_id`） | `Attempt.result`；成功后可进入变式；失败时由路由再调用 `localize` 产出新的 `FirstError` | 验证超时→保持 `pending`，禁止自动判对；后端不可用→演示模式；修改发生在 `k` 之前→拒绝提交并退回校对 |

### 3.1 七步之后的收尾支线

| 动作 | 所属模块 | 输入 | 输出 | 失败降级 |
|---|---|---|---|---|
| 1 道变式 | `app/retry`、`server/routes`、`server/storage` | `MistakePattern`、`Case.case_type=variant` 的变式池 | `MistakePattern.variant_case_id` 与 `variant_status` | 没有匹配变式→明确显示“暂无变式”，不生成假题；网络失败→稍后重试 |
| 失误统计 | `app/log`、`server/storage` | `Attempt`、`FirstError`、`MistakePattern` | 按匿名学习者聚合的次数、题目与变式状态 | 数据不足→显示空态，不补造数字 |

变式优先使用 DS 提供或已存在的 `variant` 题目；待 CODEX 会签决定是否在 P2 增加生成式变式。当前不为此新建一个引擎环节。

变式 no_error 收口（CR-0005）：变式题（`Case.case_type=variant`）的作答在 diagnose 阶段得到 `no_error`（无 `FirstError`）时，该 `Attempt.status=verified`、`Attempt.result=correct`；匹配到 `MistakePattern` 时，`variant_status=passed` 且写入 `variant_attempt_id`。该路径不触发 verify 引擎、不需要 retry。非变式的 `no_error` 保持 `diagnosed/pending`，不产生 `MistakePattern`；变式作答有错仍走 diagnose→retry→verify 原路径。

### 3.2 统一失败降级

- **手写不稳 / OCR 或切分置信度低**：回退到手动输入或手动补步骤，保留 `ocr_confidence`，不把低质量切分直接送入对齐。
- **对齐或定位置信度低**：用户选步；`FirstError.source=user_selected` 时仍需展示证据，不能把用户选择伪装成模型自动判断。
- **后端不可用**：进入只读演示模式，使用 DS 提供的 `app/src/fixtures/demo-case.json`，页面显著标注“演示模式 / 非真实诊断”；演示模式可切 tab 只读展示 demoCase 各区块（采集、校对、定位、重写、日志），不写 SQLite、不记入指标、不产生新 `Attempt`、不发 POST；恢复连接后可退出演示。演示模式 `/capture` 也提供拍照/相册本机图片预览入口（v1.0.9，仅本机预览，不上传、不写入数据库、不参与诊断、不发 POST）；真机 file chooser 已于 2026-12-22 复测通过（拍照调起系统相机、相册调起系统图库、预览与移除正常）。
- **模型超时或输出越界**：提示可退化为模板；其他环节返回可重试错误，不输出虚假的 `FirstError`/`Hint`。
- **无法完成**：保留 `pending` 或 `abandoned` 状态，并写明原因码；不伪造 `correct`。

### 3.3 作答状态流

主链：`capturing → submitted → reviewed → diagnosed → hinted → verified`；任一时刻可转 `abandoned`。第 7 步的重写是**新的子 `Attempt`**（`parent_attempt_id` 指向原作答），子作答走 `submitted → verified`；失败时不回填父作答。变式题在 diagnose 阶段得到 `no_error` 时直接收口为 `verified/correct`，不经过提示与重写；匹配的 `MistakePattern.variant_status` 置 `passed` 并写入 `variant_attempt_id`。非变式 `no_error` 仍保持 `diagnosed/pending`。

## 4. 接口契约索引

所有运行时对象以 `docs/contracts/data_model.md` 为准：

| 对象 | 定义位置 | 主要生产方 | 主要消费方 |
|---|---|---|---|
| `Case` | `docs/contracts/data_model.md` §2.1 | DS 种子/评测数据、`server/routes` | capture、review、split、align、harness |
| `Step` | §2.2 | split、review、DS 参考步骤 | review、align、localize、hint、verify、harness |
| `Align` | §2.3 | align | localize、harness |
| `FirstError` | §2.4 | localize | diagnose、hint、verify、log、harness |
| `Hint` | §2.5 | hint | diagnose、retry、harness |
| `Attempt` | §2.6 | capture、retry、verify | review、align、localize、retry、log、harness |
| `MistakePattern` | §2.7 | storage 聚合 | retry、log、harness |

字段级消费映射见该文件 §5；五个指标的分子、分母、口径和数据来源见 §4。

### 4.1 评测夹具包装（非第 8 个业务对象）

`eval/cases/<NNN>-<topic>-<NN>/case.json` 是评测夹具，不是运行时 API 的第八个对象。建议包装格式由 `eval/cases/README.md` 细化：

```json
{
  "case": {},
  "reference_steps": [],
  "student_raw_input": "手动输入或识别后的学生推导文本",
  "gold": {
    "student_steps": [],
    "first_error": null
  }
}
```

- `case`、`reference_steps` 使用 `Case`/`Step` 字段；`gold.first_error` 为 `{ "k": 2, "error_type": "计算" }` 或 `null`。
- 夹具用于步骤切分、首错定位与误报三类指标；变式夹具还可回归变式分配路径。
- 此包装属于 eval 数据约定，若需要变更影响指标口径，须走 CR；不新增业务对象。

## 5. 实施里程碑

| 阶段 | 日期 | 产出 | 可测验收（计划） |
|---|---|---|---|
| P0 地基 | 2026-12-20 ~ 2026-12-22 | CR-0001 引导；COLLAB、data_model、BLUEPRINT、DS 自审；CODEX 可行性审查、CODEOWNERS、AGENTS、README | 分支 `main`、首个提交存在、`git status --short` 为空；四份文档齐；文件清单 owner 唯一；无实现代码、无 `.env` 被追踪；CODEX 可行性审查明确列出环境与排期风险 |
| P1 文本主链 | 2026-12-23 ~ 2026-12-29 | FastAPI 文本链路、手动输入、校对、对齐、locate/hint/verify、SQLite、Web 四页骨架（capture/review/diagnose/retry，日志页在 P2）、四个模型 Prompt、10 个诊断夹具（含 2 例正确类 009/010）、harness 骨架、项目计划 v0.1 初稿 | 用 001–008 手动文本在 Web 完成七步，刷新/重启后数据仍在；接口对象通过 schema 检查；`Hint.scope=step_only` 且 `target_step_id` 等于 `FirstError.step_id`；harness 能运行并报告 001–010，报告须给出 n 与分母，首错指标分列 k 命中率与类型一致率，不伪造指标；`docs/project-plan.md` v0.1 初稿于 12-29 前落盘 |
| P2 完整闭环 | 2026-12-30 ~ 2027-01-05 | 相机/相册与 OCR（含手动兜底）、Android 壳、变式与日志页、演示模式、夹具补到 ≥20 例（正确解答类 ≥5 例）、指标 1–3 与埋点、降级路径；批量评测由 DS 使用 eval/harness 编排执行、报告写入 eval/reports/ | Android debug 包可构建并在 CODEX 确认的 JDK/SDK 环境安装；后端断开时显示演示模式且不写库；低置信度触发用户选步；夹具 ≥20 例且正确解答类 ≥5 例可运行；变式状态可写入 `MistakePattern`；三指标有 n/分母/排除项，k 命中率与类型一致率分列；质量门槛待 P1 基线后确定，不预先写死；报告写入 eval/reports/ |
| P3 收口与提交 | 2027-01-06 ~ 2027-01-11 | 最终 APK、项目计划书定稿、≥20 例评测报告（正确解答类 ≥5 例）、匿名检查、演示彩排、冻结 | 交付物无校名/姓名/学号/个人邮箱；项目计划书定稿与 Android 包齐备；最终评测报告覆盖 ≥20 例、正确解答类 ≥5 例，且只引用实际运行数字；从干净检出可复现；P3 不晚于 1/11；提交 1/12；1/13 高数期末 |

- 分工口径：代码/脚本/构建=CODEX；prompt/夹具/批量评测编排与报告=DS。
- 截止时间：2027-01-15 18:00；本项目计划在 1/12 提交，不把截止日当缓冲。
- 指标 4（提示后独立重做正确率）和指标 5（7 日留存）在 P3 前只能验证字段、查询和埋点；**没有真实用户样本，不能声称已达成留存**。
- 质量门槛不预先写死；P1 只出基线，待 P1 基线后由负责人结合 CODEX 会签确定最终门槛（CR-0002）。

## 6. 完整文件清单与 owner

本表列出计划创建的每个手工编写文件；“顺序”只表达依赖，不要求串行开发。`server/prompts/**`、`eval/cases/**`、`eval/reports/**`、`docs/**`、`app/src/fixtures/**` 为 DS；其余代码/配置归 CODEX。`server/prompts` 和 `app` 下的实现文件本轮均未创建。

| 顺序 | 路径 | 唯一 owner | 计划阶段 | P0 必须 | 本步已创建 |
|---:|---|---|---|---|---|
| 1 | `.gitignore` | CODEX | P0 | 是 | 是（DS 按 CR-0001 代建） |
| 2 | `.env.example` | CODEX | P0 | 是 | 是（DS 按 CR-0001 代建） |
| 3 | `docs/CR/CR-0001-ds-bootstrap.md` | DS | P0 | 是 | 是 |
| 4 | `docs/COLLAB.md` | DS | P0 | 是 | 是 |
| 5 | `docs/contracts/data_model.md` | DS | P0 | 是 | 是 |
| 6 | `docs/BLUEPRINT.md` | DS | P0 | 是 | 是 |
| 7 | `docs/reviews/ds/blueprint_review.md` | DS | P0 | 是 | 是（本步第 4 份） |
| 8 | `CODEOWNERS` | CODEX | P0 | 是 | 否 |
| 9 | `AGENTS.md` | CODEX | P0 | 是 | 否 |
| 10 | `README.md` | CODEX | P0 | 是 | 否 |
| 11 | `docs/reviews/codex/feasibility.md` | CODEX | P0 | 是 | 否 |
| 12 | `server/requirements.txt` | CODEX | P1 | 否 | 否 |
| 13 | `server/main.py` | CODEX | P1 | 否 | 否 |
| 14 | `server/routes.py` | CODEX | P1 | 否 | 否 |
| 15 | `server/schemas.py` | CODEX | P1 | 否 | 否 |
| 16 | `server/storage.py` | CODEX | P1 | 否 | 否 |
| 17 | `server/gateway.py` | CODEX | P1 | 否 | 否 |
| 18 | `server/engine/split.py` | CODEX | P1 | 否 | 否 |
| 19 | `server/engine/align.py` | CODEX | P1 | 否 | 否 |
| 20 | `server/engine/localize.py` | CODEX | P1 | 否 | 否 |
| 21 | `server/engine/hint.py` | CODEX | P1 | 否 | 否 |
| 22 | `server/engine/verify.py` | CODEX | P1 | 否 | 否 |
| 23 | `server/prompts/align.md` | DS | P1 | 否 | 否 |
| 24 | `server/prompts/localize.md` | DS | P1 | 否 | 否 |
| 25 | `server/prompts/hint.md` | DS | P1 | 否 | 否 |
| 26 | `server/prompts/verify.md` | DS | P1 | 否 | 否 |
| 27 | `server/prompts/transcribe.md` | DS | P2 | 否 | 否 |
| 28 | `server/prompts/split.md` | DS | P2 | 否 | 否 |
| 29 | `app/package.json` | CODEX | P1 | 否 | 否 |
| 30 | `app/package-lock.json` | CODEX | P1 | 否 | 否 |
| 31 | `app/vite.config.js` | CODEX | P1 | 否 | 否 |
| 32 | `app/index.html` | CODEX | P1 | 否 | 否 |
| 33 | `app/src/main.js` | CODEX | P1 | 否 | 否 |
| 34 | `app/src/app-root.vue` | CODEX | P1 | 否 | 否 |
| 35 | `app/src/router.js` | CODEX | P1 | 否 | 否 |
| 36 | `app/src/api-client.js` | CODEX | P1 | 否 | 否 |
| 37 | `app/src/styles.css` | CODEX | P1 | 否 | 否 |
| 38 | `app/src/pages/capture-page.vue` | CODEX | P1 | 否 | 否 |
| 39 | `app/src/pages/review-page.vue` | CODEX | P1 | 否 | 否 |
| 40 | `app/src/pages/diagnose-page.vue` | CODEX | P1 | 否 | 否 |
| 41 | `app/src/pages/retry-page.vue` | CODEX | P1 | 否 | 否 |
| 42 | `app/src/components/step-chain.vue` | CODEX | P1 | 否 | 否 |
| 43 | `app/src/components/step-editor.vue` | CODEX | P1 | 否 | 否 |
| 44 | `app/src/components/hint-card.vue` | CODEX | P1 | 否 | 否 |
| 45 | `app/capacitor.config.js` | CODEX | P2 | 否 | 否 |
| 46 | `app/src/pages/log-page.vue` | CODEX | P2 | 否 | 否 |
| 47 | `app/src/components/mistake-summary.vue` | CODEX | P2 | 否 | 否 |
| 48 | `app/src/demo-mode.js` | CODEX | P2 | 否 | 否 |
| 49 | `app/src/components/demo-banner.vue` | CODEX | P2 | 否 | 否 |
| 50 | `app/src/fixtures/demo-case.json` | DS | P2 | 否 | 否 |
| 51 | `eval/harness/run.py` | CODEX | P1 | 否 | 否 |
| 52 | `eval/harness/metrics.py` | CODEX | P1 | 否 | 否 |
| 53 | `eval/harness/README.md` | CODEX | P1 | 否 | 否 |
| 54 | `eval/cases/README.md` | DS | P1 | 否 | 否 |
| 55 | `eval/cases/001-limit-01/case.json` | DS | P1 | 否 | 否 |
| 56 | `eval/cases/002-limit-02/case.json` | DS | P1 | 否 | 否 |
| 57 | `eval/cases/003-derivative-01/case.json` | DS | P1 | 否 | 否 |
| 58 | `eval/cases/004-derivative-02/case.json` | DS | P1 | 否 | 否 |
| 59 | `eval/cases/005-integral-01/case.json` | DS | P1 | 否 | 否 |
| 60 | `eval/cases/006-integral-02/case.json` | DS | P1 | 否 | 否 |
| 61 | `eval/cases/007-series-01/case.json` | DS | P1 | 否 | 否 |
| 62 | `eval/cases/008-series-02/case.json` | DS | P1 | 否 | 否 |
| 63 | `eval/cases/009-correct-01/case.json` | DS | P1 | 否 | 否 |
| 64 | `eval/cases/010-correct-02/case.json` | DS | P1 | 否 | 否 |
| 65 | `eval/cases/011-variant-limit-01/case.json` | DS | P2 | 否 | 否 |
| 66 | `eval/cases/012-variant-integral-01/case.json` | DS | P2 | 否 | 否 |
| 67 | `docs/project-plan.md` | DS | P1 初稿 / P3 定稿 | 否 | 否 |
| 68 | `eval/cases/013-correct-03/case.json` | DS | P2 | 否 | 否 |
| 69 | `eval/cases/014-correct-04/case.json` | DS | P2 | 否 | 否 |
| 70 | `eval/cases/015-correct-05/case.json` | DS | P2 | 否 | 否 |
| 71 | `eval/cases/016-derivative-03/case.json` | DS | P2 | 否 | 否 |
| 72 | `eval/cases/017-integral-03/case.json` | DS | P2 | 否 | 否 |
| 73 | `eval/cases/018-series-03/case.json` | DS | P2 | 否 | 否 |
| 74 | `eval/cases/019-derivative-04/case.json` | DS | P2 | 否 | 否 |
| 75 | `eval/cases/020-integral-04/case.json` | DS | P2 | 否 | 否 |
| 76 | `eval/reports/README.md` | DS | P1 | 否 | 否 |
| 77 | `eval/reports/p1-baseline-local.md` | DS | P1 | 否 | 否 |
| 78 | `eval/reports/hint-rubric.md` | DS | P2 | 否 | 是 |
| 79 | `docs/reviews/ds/p2a-countersign.md` | DS | P2 | 否 | 是 |
| 80 | `app/src/fixtures/glossary.json` | DS | P3 | 否 | 是（本步已创建） |
| 81 | `docs/CR/CR-0006-custom-case-glossary.md` | DS | P3 | 否 | 是（本步已创建） |
| 82 | `docs/materials/custom-case-and-glossary.md` | DS | P3 | 否 | 是（本步已创建） |
| 83 | `docs/reviews/codex/r15-custom-case-glossary-report.md` | CODEX | P3 | 否 | 已落盘（R15） |
| 84 | `app/src/fixtures/practice-cases.json` | DS | P3 | 否 | 是（本步已创建） |
| 85 | `docs/CR/CR-0007-offline-practice.md` | DS | P3 | 否 | 是（本步已创建） |
| 86 | `docs/offline/quickstart.md` | DS | P3 | 否 | 是（本步已创建） |
| 87 | `docs/materials/feature-roadmap.md` | DS | P3 | 否 | 是（本步已创建） |
| 88 | `scripts/offline/launcher.py` | CODEX | P3 | 否 | 已落盘（R16，0e9c2ae） |
| 89 | `scripts/offline/build_offline.ps1` | CODEX | P3 | 否 | 已落盘（R16，0e9c2ae） |
| 90 | `app/src/pages/practice-page.vue` | CODEX | P3 | 否 | 已落盘（R16，0e9c2ae） |
| 91 | `docs/reviews/codex/r16-offline-report.md` | CODEX | P3 | 否 | 已落盘（R16，0e9c2ae） |
| 92 | `docs/CR/CR-0008-online-hardening.md` | DS | P3 | 否 | 本步已创建（R17） |
| 93 | `docs/materials/positioning.md` | DS | P3 | 否 | 本步已创建（R17） |
| 94 | `docs/materials/loop-and-architecture.md` | DS | P3 | 否 | 本步已创建（R17） |
| 95 | `docs/materials/differentiation.md` | DS | P3 | 否 | 本步已创建（R17） |
| 96 | `docs/materials/engineering-evidence.md` | DS | P3 | 否 | 本步已创建（R17） |
| 97 | `Dockerfile` | CODEX | P3 | 否 | 已落盘（R17，18dbed5） |
| 98 | `docker-compose.yml` | CODEX | P3 | 否 | 已落盘（R17，18dbed5） |
| 99 | `Caddyfile` | CODEX | P3 | 否 | 已落盘（R17，18dbed5） |
| 100 | `scripts/deploy/README.md` | CODEX | P3 | 否 | 已落盘（R17，18dbed5） |
| 101 | `server/guard.py` | CODEX | P3 | 否 | 已落盘（R17，18dbed5） |
| 102 | `scripts/export_hint_samples.py` | CODEX | P3 | 否 | 已落盘（R17，18dbed5） |
| 103 | `docs/reviews/codex/r17-hint-samples.md` | CODEX | P3 | 否 | 已落盘（R17，18dbed5） |
| 104 | `docs/reviews/codex/r17-online-hardening-report.md` | CODEX | P3 | 否 | 已落盘（R17，18dbed5） |
| 105 | `docs/CR/CR-0009-feature-supplement.md` | DS | P3 | 否 | 本步已创建 |
| 106 | `eval/reports/p0-model-repeat.md` | DS | P3 | 否 | 本步已创建 |
| 107 | `eval/reports/p0-user-trial-simulated.md` | DS | P3 | 否 | 本步已创建（合成、非证据） |
| 108 | `docs/materials/ppt-outline.md` | DS | P3 | 否 | 本步已创建 |
| 109 | `docs/materials/site-copy.md` | DS | P3 | 否 | 本步已创建 |
| 110 | `app/src/components/mistake-map.vue` | CODEX | P3 | 否 | 已落盘（R18，2fe8693） |
| 111 | `app/src/components/profile-transfer.vue` | CODEX | P3 | 否 | 已落盘（R18，2fe8693） |
| 112 | `app/src/pages/workbench-page.vue` | CODEX | P3 | 否 | 已落盘（R19，cc89bfa86） |
| 113 | （工作区 `site/workbench.html`，不在仓库内，不入库） | — | — | — | 仓库外静态演示页，由工作区维护 |
| 114 | `scripts/offline/start-practice-lan.bat` | CODEX | P3 | 否 | 已落盘（R18，2fe8693） |
| 115 | `tests/test_smoke.py` | CODEX | P3 | 否 | 已落盘（R18，2fe8693） |
| 116 | `scripts/e2e/smoke.mjs` | CODEX | P3 | 否 | 已落盘（R18，2fe8693） |
| 117 | `.github/workflows/ci.yml` | CODEX | P3 | 否 | 已落盘（R18，2fe8693） |
| 118 | `docs/reviews/codex/r18-feature-supplement-report.md` | CODEX | P3 | 否 | 已落盘（R18，2fe8693） |
| 119 | `LICENSE` | CODEX | P3 | 否 | 已落盘（R18，2fe8693） |
| 120 | `server/requirements-dev.txt` | CODEX | P3 | 否 | 已落盘（R18，2fe8693） |
| 121 | `scripts/export_verify_samples.py` | CODEX | P3 | 否 | 已落盘（R18，2fe8693） |
| 122 | `scripts/e2e/r18-features.mjs` | CODEX | P3 | 否 | 已落盘（R18，2fe8693） |
| 123 | `docs/reviews/codex/r18-hint-samples-model.md` | CODEX | P3 | 否 | 已落盘（R18，2fe8693） |
| 124 | `docs/reviews/codex/r18-verify-samples.md` | CODEX | P3 | 否 | 已落盘（R18，2fe8693） |
| 125 | `eval/reports/hint-rubric-scores-model.md` | DS | P3 | 否 | 本步已创建 |
| 126 | `eval/reports/verify-small-sample.md` | DS | P3 | 否 | 本步已创建 |
| 127 | `docs/quality/test-report.md` | DS | P3 | 否 | 本步已创建 |
| 128 | `docs/materials/final-pack-outline.md` | DS | P3 | 否 | 本步已创建 |
| 129 | `tests/conftest.py` | CODEX | P3 | 否 | 已落盘（R19，cc89bfa86） |
| 130 | `tests/test_verify.py` | CODEX | P3 | 否 | 已落盘（R19，cc89bfa86） |
| 131 | `tests/test_retry_incomplete.py` | CODEX | P3 | 否 | 已落盘（R19，cc89bfa86） |
| 132 | `docs/reviews/codex/r19-residual-fixes-report.md` | CODEX | P3 | 否 | 已落盘（R19，cc89bfa86） |
| 133 | `docs/reviews/codex/r19-verify-samples-v131-model.md` | CODEX | P3 | 否 | 已落盘（R19，cc89bfa86） |
| 134 | `docs/materials/device-test-log.md` | DS | P3 | 否 | 本步已创建 |

生成物说明：`app/android/**` 由 Capacitor 生成，整体归 CODEX，不逐文件纳入本表；`app/package-lock.json` 由 npm 生成，归 CODEX；运行时 SQLite 文件不入库（具体位置与忽略规则待 CODEX 会签）。

## 7. 待 CODEX 会签

1. **[待 CODEX 会签]** P0–P3 的 3/7/7/6 天排期、P1 全链路与 P2 Android/OCR 是否能在单人条件下完成，需要给出不可行项及替代优先级。
2. **[已核实]** 本机 Android SDK（platforms/android-35、build-tools/35.0.0、platform-tools adb 37.0.3）与 JDK 21 已存在，且无 emulator/system-images。构建与真机安装以 CODEX R6 报告 `docs/reviews/codex/p2b-env-report.md` 为准；报告已落盘（待会签），记录 Capacitor 安装被 registry 连接阻断、APK 未构建且未安装，会签前不写已验证。
3. **[待 CODEX 会签]** `CODEOWNERS` 的角色句柄如何映射为平台可识别的 owner；这份表以 COLLAB 为最终依据。
4. **[待 CODEX 会签]** Android 最低 API、Capacitor 版本与构建产物路径，不凭猜测写入项目计划。
5. **[待 CODEX 会签]** 模型/OCR 供应方、调用方式、超时/重试和离线替身；Prompt 文件由 DS 提供，密钥只从环境变量读取。
6. **[已裁决：≥20 例、门槛后置]** 夹具规模与质量门槛（负责人批准，CR-0002）；P1 先出基线，P2 补到 ≥20 例且正确解答类 ≥5 例。
7. **[待 CODEX 会签]** 运行时 SQLite 的存放位置与忽略规则、P2 生成式变式是否纳入；本步不修改 CR-0001 限定的 `.gitignore`。
8. **[已确认（负责人批准）]** `app/src/fixtures/**` 归 DS；它只放演示用非代码数据。

## 8. 本阶段明确不做

- 不写业务代码、不装依赖、不接真实模型、不做 OCR、登录或同步（本轮）。
- 不创建 `app/`、`server/`、`eval/`、`scripts/` 目录（本轮）。
- 不做跨设备同步、教师端、排行榜、账号体系。
- 不用校名、学院、姓名、学号、个人邮箱或手机号；不提交密钥；不伪造指标、测试、命令输出或 commit。
