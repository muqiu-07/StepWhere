# CR-0009 R18 功能补充与工程项

| 项目 | 内容 |
|---|---|
| 状态 | 已批准（预批准，R18 直接执行） |
| 提出者 / 执行 owner | DS（内容与规格）；实现由 CODEX 负责 |
| 裁决者 | 负责人 |
| 日期 | 2026-12-27 |
| 开始前实测基线 | `main` @ `d577648`，tag `r16` 指向同一提交；工作区 clean；189 个跟踪文件；`versionCode 14` / `v1.2.0`；CR 最新 CR-0008；`docs/materials/` 有 6 份材料；`docs/demo/demo-script.md` 存在；无 `eval/reports/p0-model-repeat.md`、无 `docs/materials/ppt-outline.md`、无 `docs/materials/site-copy.md`、无 `docs/quality/`。 |
| 本轮性质 | 三项前端体验 + 可选 `/workbench` + 工程质量补强；DS 写规格与材料，CODEX 实现并重建产物。`v1.3.0` / `versionCode 15` 只由 R18 实现与构建产生，当前尚未落盘。 |

## 1. 目标、范围与不改变项

R18 要改善“错因回看、重写前后可见、匿名记录可带走”的体验，并补上可重复的测试/CI/离线打包工程项。四项功能为：

1. **F3 精简版：错因地图 + 今日复测**（仅前端，不新增接口/字段）。
2. **重写 diff**（仅前端 `retry-page.vue`；只比学生自己两次内容）。
3. **匿名档案码**（仅前端导出/导入本地 JSON，不叫账号、不上传）。
4. **`/workbench` 真实接口（可选，允许 CODEX 砍）**：新增 `/workbench` 路由单页五步、复用 api-client；若砍掉，保留静态 `site/workbench.html` 并在报告写明未做。

**不改变项**：七步主链、7 个业务对象字段、状态机、指标口径、冻结 Prompt、`eval/cases/**` 金标与 README、既有冻结报告与样例均不改；不新增业务对象、接口字段或数据库表。演练与练习记录不并入 n=20、4.4、4.5；离线/浏览器实测不写模型效果；`/workbench` 不接模型新调用参数。本轮 **Docker 构建、公网、真人、verify、4.4/4.5 边界不变**。

## 2. F3 精简版：错因地图 + 今日复测

### 2.1 落点与数据源

- 只改前端：`app/src/pages/log-page.vue`，新增 `app/src/components/mistake-map.vue`；不新增 API、不改 `server/**`、不新增请求参数。保留现有 `MistakeSummary` 与刷新日志。
- 数据**只来自现有** `GET /api/learners/{learner_id}/mistakes` 返回的 `error_type_counts`（概念/计算/审题/方法四类）与 `mistake_patterns` 中每条的 `error_type`、`concept_tag`、`occurrence_count`、`case_ids`、`variant_status`、`last_seen_at`。其他已有字段可作行 key，但不要求写入新字段。
- 仅展示现有值：不重算或归一化出新的分数、排名、预测或能力画像；不补造空数据。无记录时显示“暂无错因地图数据”空态。

### 2.2 错因地图展示

- 以四类错因分组呈现 `error_type_counts` 与对应 patterns（`concept_tag`、出现次数、关联题 `case_ids`、最近 `last_seen_at`）；可沿用 `MistakeSummary` 的现有中文状态映射（`not_assigned/assigned/passed/failed`）。如需排序，仅按现有 `occurrence_count` 降序、`last_seen_at` 降序，不改原值。
- 变式**只展示状态**：不新增“分配变式”、变式重试或跳转流程，不调用 `POST /api/attempts/{id}/variant`；只有已有变式卡片继续由 `/retry` 负责。
- 360px 下无横向溢出；加载/错误/空态沿用日志页现有模式，不把接口错误显示成零数据。

### 2.3 今日复测

- 读现有 localStorage `stepwhere_practice_v1`（`{version:1, activeCaseId, records}`；records 为 `case_901`–`case_910` 的记录）。候选条件严格为：

```text
未练 = !records[caseId]
待复测 = 未练 || (record.selfAssessment !== 'correct' && record.retryResult !== 'correct')
```

- 候选按 `case_901 → case_910` 固定顺序显示；读取缺失、解析失败或 records 非对象时按全部“未练”处理，但不得写回或伪造数据。全部已改对/通过时显示空态，可另给“去 /practice”入口，但不能伪造候选。
- 点击候选行→跳 `/practice?case=<caseId>`：为承接该跳转，`practice-page.vue` 在 `onMounted` 读取合法 `case` 查询参数（只允许 `case_901`–`case_910`），以现有 `resetQuestion`/`loadProgress` 流程选中该题并保留已有 records；未知/缺失参数时保持当前 storedActive/第一题行为。
- “今日复测”不做按日期过滤，不新增今日字段；**绝不按错因给题库打标签**：`app/src/fixtures/practice-cases.json` 不回填 `error_type`，也不从 `mistake_patterns` 给练习候选建映射。候选只依赖本地练习记录条件。
- 本功能与练习记录均为产品体验，不计入 n=20、模型报告、4.4、4.5 或学习收益；不新增后端字段/接口。

## 3. 重写 diff（仅 `app/src/pages/retry-page.vue`）

- 仅前端、不调新接口。进入重写区时（`loadAttempt()` 完成并 `splitAtFirstError()` 建立可编辑链后，或 retry 返回 `incorrect` 后以 `submittedSteps` 重排新一轮时）保存**快照** `baseline = fullChainPayload()`（学生自己的 locked + editable 整链，序号与去首尾空白后的内容）；用户编辑不更新快照。
- 提交时把实际发送的 `submittedSteps` 作为 after，与快照按 `seq` 做并集对比（不要求 LCS/语义对齐）；两边都有且 `content` 去首尾空白后完全相同→`未改`；两边都有但不同→`已改`；只在快照有→`已改（删除）`；只在提交有→`已改（新增）`。界面状态以“未改/已改”为主，新增/删除用后缀标注。因按 seq 对齐，插入或删除造成后续 seq 内容移位会如实记为已改，不暗中按文本对齐。
- 收到 retry 响应后显示本次 diff（correct/incorrect/incomplete 均可展示）；不改变原 result/route/错误判定逻辑。未收到响应、网络失败时不显示虚假 diff。
- **只比较学生自己的快照与提交内容**；不得读取、混入或展示参考步骤、标准答案、Hint 之外的解答内容，不新增 `/api/reference` 类调用。`lockedSteps` 只是快照一部分，不会凭空变化。
- 无新 API、无新持久化、不改服务端 verify/重试约束。

## 4. 匿名档案码（仅前端，本地 JSON）

### 4.1 导出格式（定稿）

在 `/log` 新增“匿名档案”区（`app/src/components/profile-transfer.vue`，可内联小组件），只读 localStorage 与 `getLearnerId()`。导出文件名 `stepwhere-profile-<YYYYMMDD>.json`（本地日期，例 `stepwhere-profile-20261227.json`）；顶层仅包含以下四个键：

```json
{
  "format": "stepwhere-profile-v1",
  "exported_at": "2026-12-27T09:00:00.000Z",
  "learner_id": "anon_0123456789",
  "practice": {
    "version": 1,
    "activeCaseId": "case_901",
    "records": {
      "case_901": {
        "startedAt": "2026-12-27T08:50:00.000Z",
        "elapsedMs": 37000,
        "guessedK": 2,
        "systemK": 2,
        "guessOutcome": "hit",
        "retryResult": "correct",
        "selfAssessment": "correct",
        "completedAt": "2026-12-27T08:50:37.000Z"
      }
    }
  }
}
```

- `exported_at` 为 ISO 8601 时间字符串；`practice` 是 `stepwhere_practice_v1` 的**记录本体**（`version/activeCaseId/records` 与八字段记录），不是练习页的汇总 payload。没有练习记录时导出空骨架 `{version:1, activeCaseId:"", records:{}}`；存储内容损坏（无法解析）时报错，不伪造。
- `learner_id` 用 `getLearnerId()`，必须匹配 `^anon_[0-9a-f]{10}$`。导出不含姓名、校名、学号、联系方式、账号、设备信息、参考步骤或提示内容；不上传、不发任何网络请求。

### 4.2 导入校验、写入与确认

- 用户选择 `.json` 后先解析/校验**整份**；错误时中文提示且**不改**任何 localStorage。校验项：
  1. 顶层对象、`format === "stepwhere-profile-v1"`、`learner_id` 匹配 `^anon_[0-9a-f]{10}$`、`exported_at` 为可解析的 ISO 时间字符串。
  2. `practice` 为对象：`version === 1`；`activeCaseId` 为 `""` 或 `case_901`–`case_910`；`records` 为普通对象，键只能是那十个 case，值必须是含八个字段的普通对象。
  3. `elapsedMs` 为有限非负数；`guessedK/systemK` 为 `null` 或正整数；`guessOutcome ∈ {"", "hit", "miss", "no_error", "manual_review", "skipped"}`；`retryResult ∈ {"", "correct", "incorrect", "incomplete"}`；`selfAssessment ∈ {"", "correct", "almost", "missed", "skipped"}`；时间/文本字段为字符串（`completedAt` 可空）。
- 有效档案且 `learner_id` 等于当前 `getLearnerId()`：用户点导入后写 `stepwhere_learner_id` 与 `stepwhere_practice_v1`（后者为规范化后的 `practice` JSON），提示“已导入匿名档案”，并刷新当前日志展示。
- **learner_id 不同：必须在解析后弹出独立的二次确认**，显示当前与文件中的匿名 ID，并明确“将替换本机匿名标识与练习记录”。只有再次确认后才写 `stepwhere_learner_id` 与 `stepwhere_practice_v1`；取消则一律不写。不得仅静默切换，也不得写到服务端。
- 仅写这两个 localStorage 键；不改 `stepwhere_attempt_id`、服务器数据库或其他键，不上传。若写入失败要报错且不能虚报成功；导入后页面必须让新 learner 的日志重新加载。
- 文案称“匿名档案码/匿名档案”，**不叫账号**；它不是登录、云同步或身份认证。

## 5. `/workbench` 真实接口（可选，允许砍）

- 若实现：在 `app/src/router.js` 增加 `/workbench`，新增 `app/src/pages/workbench-page.vue`，作为单页五步向导复用现有 `api-client` 与已有端点（贴题校对→定位首错→最小提示→重写验证→变式沉淀）；不替换现有五页或 `/practice`，不改默认 `/` 重定向，不新增模型参数/接口/字段。
- 若砍掉：不新增路由，只保留静态 `site/workbench.html` 作为展示，并在 `docs/reviews/codex/r18-feature-supplement-report.md` 明写“`/workbench` 真实接口未做”；不得把静态页说成真实诊断入口。两种选择都要写进报告。

## 6. 同轮工程项（CODEX）

### 6.1 离线启动器与 LAN 辅助

- `scripts/offline/launcher.py` 的子进程环境设置 `STEPWHERE_RATE_LIMIT_PER_MIN=0` 与 `STEPWHERE_DAILY_DIAGNOSE_LIMIT=0`（防止 R17 默认限额卡练习流）；不改其它既有环境逻辑与 `--with-model` 语义，不新增内置 key。
- 把现有可用的 `start-practice-lan.bat` 收进 `scripts/offline/start-practice-lan.bat`，在 `scripts/offline/` 下仍能正确定位仓库根/素材；保持设练习题库、`STEPWHERE_STATIC_DIR`（否则手机打开首页可能 404）、`STEPWHERE_CORS_ORIGINS=*` 与两个限额 0 的行为，并打印局域网地址。生成/重建的离线包与说明与它一致；不写真实个人信息。
- `app/src/pages/practice-page.vue` 顶部汇总的“改对”标签改为“验证通过”（只改该顶部文案；自评按钮“改对了”等其它语义保持，避免把系统验证与自评混读）。

### 6.2 自动化冒烟、E2E 与 CI

- `tests/` 增加 pytest 冒烟（至少 `tests/test_smoke.py`）：用临时 SQLite/TestClient、无真实 key、无外网模型请求；覆盖 health、cases、自建题 201 与无效输入 422、diagnose、锁前 retry 409、限流 429、practice 种子可用性等。测试依赖如需新增仅列开发依赖，不改运行依赖语义。
- `scripts/e2e/` 增加至少一个本地 headless/CDP 冒烟脚本（如 `scripts/e2e/smoke.mjs`）：在本地启动、临时 DB、关闭限流的条件下打开页面，覆盖 `/practice` 可进题与基本流程；无真实模型/公网/真实 key，失败必须有非零退出。其结果只属浏览器/本地演练证据，不写成模型效果或真机通过。
- `.github/workflows/ci.yml` 在 push/PR 运行无密钥的自动化：安装依赖、pytest、`npm` 前端构建，可加 local harness；不调用真实模型、不存 key。R18 报告记录实际 CI 运行状态与结果；未运行或失败不得写成 CI 绿。
- `docs/reviews/codex/r18-feature-supplement-report.md` 写清实际落盘功能、是否砍 `/workbench`、每项命令/结果、测试与 CI 状态、未验证项与遗留风险；不得只写“已完成”。

### 6.3 重建产物与版本

- `app/android/app/build.gradle` 升为 `versionCode 15` / `versionName "1.3.0"`；重建离线 exe/zip 与 v1.3.0 APK。新产物放工作区约定 offline 目录，不提交二进制、不覆盖 v1.2.0 旧产物；报告写字节数、SHA-256、构建/测试范围（例如真机是否重测）。
- 不新增模型调用参数；原 R17 的 Docker/公网未验证边界保持。重建只是把已实现 R18 变更打进产物，不把 Docker 或公网写成已验证。

## 7. 边界、验收与未验证

- **不改**：7 个业务对象字段、状态机、指标口径、冻结 Prompt、`eval/cases/**` 金标/README、`eval/reports/p0-model-local.md`、既有冻结报告；不新增 API、数据库字段或表。练习/演练记录不入 n=20、4.4、4.5；离线/浏览器测试不写模型效果。
- **验收重点**：错因地图只用现有字段且变式无新流程；今日复测条件/查询参数跳转/不写题库标签；diff 快照、seq 并集与新增/删除标注、只用学生内容；档案格式、校验、同/不同 learner 的写入口径与取消不写；工程项文件、版本、产物、测试报告。R18 验收轮另写 `docs/reviews/ds/r18-countersign.md`（本轮 DS 不创建）。
- **未验证（截至本 CR 落笔）**：R18 所有功能/工程项尚未实现；不写已实现。既有真人小验证未执行、verify 判定准确率未评、hint 正式质量未评、4.4/4.5 未测、Docker 构建未验证（本机无 docker）、公网 HTTPS/域名/TLS/4G 未测、v1.2.0 APK 真机未复测；模型仅自建 n=20 三次（同团队、非盲测）且类型有波动；hint 辅助评分非正式。

## 8. 归属与文件清单

| 归属 | 路径 | R18 状态 |
|---|---|---|
| DS | `docs/CR/CR-0009-feature-supplement.md`、`docs/project-plan.md`（v2）、`docs/BLUEPRINT.md`（窄同步）、`docs/materials/feature-roadmap.md`（仅 F3/F6 状态） | 本步已创建/更新 |
| DS | `eval/reports/p0-model-repeat.md`、`eval/reports/p0-user-trial-simulated.md`、`eval/reports/README.md`（追加命名说明）、`docs/materials/ppt-outline.md`、`docs/materials/site-copy.md` | 本步已创建/更新 |
| CODEX | `app/src/pages/log-page.vue`、`app/src/pages/retry-page.vue`、`app/src/pages/practice-page.vue`、`app/src/router.js`（仅做 `/workbench` 时）、`scripts/offline/launcher.py`、`app/android/app/build.gradle`、`README.md`、`CODEOWNERS` | 待 R18 落盘 |
| CODEX | `app/src/components/mistake-map.vue`、`app/src/components/profile-transfer.vue`、`app/src/pages/workbench-page.vue`、`site/workbench.html`、`scripts/offline/start-practice-lan.bat`、`tests/test_smoke.py`、`scripts/e2e/smoke.mjs`、`.github/workflows/ci.yml`、`docs/reviews/codex/r18-feature-supplement-report.md` | 待 R18 落盘（`/workbench` 相关可选；报告写实际） |

CODEX 在 `CODEOWNERS` 追加 `/docs/CR/CR-0009-feature-supplement.md @ds`；README 由 CODEX 按实现窄同步。DS 本轮不改 CODEOWNERS、README、server/**、app/**、scripts/**、tests/**、.github/**、docs/contracts/**、docs/quality/**、冻结报告与样例，也不创建 `docs/reviews/ds/r18-countersign.md`。

## 9. 窄同步清单（落笔时实测）

| 文件 | 改动 |
|---|---|
| `docs/BLUEPRINT.md` | L6 状态追加 `CR-0009 已批准（预批准，实现待 R18 验收）`；§2.4 末尾新增 L81 段（R18 三项为产品体验、不计证据，未验收不写成已实现）；§6 L278–291 追加行 105–118 共 14 项：DS 5 项“本步已创建”，CODEX 9 项“待 R18 落盘”。L10 不在本轮清单内，保持 2026-12-26。 |
| `docs/project-plan.md` | 全文重排为 v2（129 行，汉字 3201，≤5000）：L39/62/66/100/110/116–117/119/124/129 写明 R18 体验为产品能力、待 R18 实现/复测；不引用模拟稿。 |
| `docs/materials/feature-roadmap.md` | 仅 L26 F3 与 L29 F6 的“状态”列由 `未做` 改为 `待 R18 落盘`。 |

## 10. 回退、影响面与未验证边界

- **影响面**：新增 3 个前端只读/本地功能与可选 `/workbench`；localStorage 新增导入会覆盖 `stepwhere_learner_id` 与 `stepwhere_practice_v1`（不同 id 有二次确认）；不改服务器 API/字段/状态机。工程项新增 pytest/E2E/CI 与启动器环境（两限额 0）、离线脚本、版本 v1.3.0 及重建产物。模型/评测数字不被 R18 功能改变。
- **回退**：前端删除新增组件/档案逻辑与 `practice-page.vue` 的查询参数分支，恢复 `log-page`/`retry-page`/`practice-page` 原行为与“改对”文案，去掉 `/workbench` 路由；移除 `tests/`、`scripts/e2e/`、`.github/workflows/ci.yml`、`scripts/offline/start-practice-lan.bat`，恢复 `launcher.py` 原环境与 `build.gradle` 版本；删除新构建产物（不覆盖旧包），保留用户本地数据；撤销 BLUEPRINT L6/§2.4/§6 追加行、计划书恢复 v1.0、roadmap 状态恢复 `未做`。回退由有写权限的 owner 执行，DS 不执行 Git 写操作。
- **未验证边界**：R18 功能/工程项待 CODEX 落盘与验收；真人小验证、verify、hint 正式质量、4.4/4.5、Docker 构建、公网 HTTPS/域名/TLS/4G、v1.2.0 APK 真机均保持未验证；模型仅三次自建 n=20（非盲测）且类型 11/13→9/13→9/13，hint 辅助评分非正式、非金标，不外推模型。R18 的练习/演练/离线/辅助评分不进入 n=20 或学习收益结论。
