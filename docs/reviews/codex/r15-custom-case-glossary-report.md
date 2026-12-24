# R15 自建订正题与概念小卡实施报告

## 1. 基线与范围

- 基线：`main` @ `9a16d4a`，`versionCode 12` / `v1.0.12`。
- 本轮目标：F1 自建订正题、F5 概念小卡，版本升至 `versionCode 13` / `v1.1.0`。
- DS 并行文件 `app/src/fixtures/glossary.json`、`docs/CR/CR-0006-custom-case-glossary.md`、`docs/materials/**` 以及 DS 对 `docs/BLUEPRINT.md`、`docs/project-plan.md` 的改动保持只读。
- 本轮未改 7 个业务对象字段、状态机、指标口径、冻结 prompt、`eval/**`、`server/prompts/**` 或 `app/src/fixtures/**`，未执行任何 git 写操作。

## 2. 改动与新增文件

| 文件 | 关键行 | 职责 |
|---|---:|---|
| `server/schemas.py` | L228–284 | `CaseCreateRequest` 请求模型与 trim/去重校验 |
| `server/storage.py` | L380–468 | `create_custom_case()` 在单一 `BEGIN IMMEDIATE` 事务中分配 ID、写 Case 和参考 Step |
| `server/routes.py` | L116–127 | `POST /api/cases`，Pydantic 校验失败由 FastAPI 返回 422，成功返回 201 |
| `app/src/api-client.js` | L116–122 | `createCustomCase(payload)` |
| `app/src/pages/capture-page.vue` | L86–125、L141–219 | 折叠自建题表单、创建后刷新并自动选中、`自建 ·` 前缀与本地规则提示 |
| `app/src/components/hint-card.vue` | L16–130、L145–184 | 动态加载并校验 glossary、文本匹配、排序去重、最多 4 张、chip 展开/关闭 |
| `app/src/pages/diagnose-page.vue` | L18–24、L104 | 将第 k 步学生原文传给 `HintCard` |
| `app/src/pages/retry-page.vue` | L40–43、L174–179 | 将当前可编辑的第 k 步原文传给 `HintCard` |
| `app/src/app-root.vue` | L65–68、L154–159 | 演示模式仅在存在示例 FirstError 与 Hint 时展示概念卡，并传学生第 k 步原文 |
| `app/src/styles.css` | L274–311、L473–542 | 自建题表单与概念卡样式；360px 无横向溢出 |
| `app/android/app/build.gradle` | L32–33 | `versionCode 13` / `versionName "1.1.0"` |
| `README.md` | L7、L40–52 | v1.1.0 标识，以及“自建题”“概念小卡”边界说明 |
| `CODEOWNERS` | L39 | 追加 `/docs/CR/CR-0006-custom-case-glossary.md @ds` |

## 3. CR-0006 口径补丁落点

1. `subject` 默认 `other`：`server/schemas.py` L232–234；前端表单另行显式默认 `calculus`，见 `app/src/pages/capture-page.vue` L25 和 L106。
2. `title` 仅在省略时为 `自建题`；提供后 trim 为空会触发 422，trim 后限 1–120：`server/schemas.py` L231、L263–273；存储默认只在 `None` 时生成默认值：`server/storage.py` L416。
3. `tags` 不限 5 个，`None -> []`，逐项 trim 后 1–40 且去重：`server/schemas.py` L236、L275–286；不再自动写入 `custom`：`server/storage.py` L405、L423。
4. 请求验证交由 FastAPI/Pydantic，失败为 422；成功为 201：`server/routes.py` L116–127。存储写入在 Pydantic 校验之后，并使用事务：`server/storage.py` L397–468。
5. 自建 ID 在写事务内取最小未占用整数 `N >= 1001`：`server/storage.py` L397–404。
6. 参考步骤 ID 为 `step_ref_<数字后缀>_<seq>`：`server/storage.py` L408–411。
7. 概念卡匹配规则：`app/src/components/hint-card.vue` L16–130；调用点均要求 `firstError && hint`，并使用学生第 k 步而非参考步骤：diagnose L18/L104、retry L40/L174、演示 L65/L154。
8. 自建题下拉与提示：数字 ID `>=1000` 显示 `自建 · `，选中时显示本地规则可能不准、建议在线模型的提示：`app/src/pages/capture-page.vue` L39–44、L213–220。

## 4. 实跑命令与结果

### 4.1 语法检查与 local harness

```text
python syntax ok
```

执行：

```powershell
.venv\Scripts\python.exe eval\harness\run.py
```

关键输出：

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

`eval/**` 未修改，自建题不进入 n=20。

### 4.2 临时数据库 API 实跑

用临时 `STEPWHERE_DB_PATH` 启动 uvicorn，不设置模型 key，结果如下（结构摘要）：

```json
{
  "created": [
    {
      "status": 201,
      "case_id": "case_1001",
      "title": "自建题",
      "subject": "other",
      "difficulty": "medium",
      "tags": [],
      "reference_step_ids": ["step_ref_1001_1", "step_ref_1001_2"]
    },
    {
      "status": 201,
      "case_id": "case_1002",
      "title": "自建题",
      "subject": "other",
      "difficulty": "medium",
      "tags": [],
      "reference_step_ids": ["step_ref_1002_1", "step_ref_1002_2"]
    }
  ],
  "list_status": 200,
  "list_contains": ["case_1001", "case_1002"],
  "no_conflict_with_020_or_901_910": true,
  "attempt_chain": {
    "create_attempt": 200,
    "save_steps": 200,
    "diagnose": 200,
    "diagnosis_status": "auto",
    "first_error_k": 2,
    "hint_scope": "step_only"
  },
  "six_tags_status": 201
}
```

同一轮对以下请求均得到 422，且失败发生在存储调用之前：

```text
empty_reference_steps -> 422 (reference_steps List min_length=1)
blank_reference_step  -> 422 (Value error, 参考步骤第 2 行为空)
blank_title           -> 422 (Value error, 标题不能为空)
extra_field           -> 422 (Extra inputs are not permitted)
```

最小未占用 ID 另用临时库验证：`case_1001`、`case_1002` 占用后，删除测试库中的 `case_1001`，下一次创建重新得到 `case_1001`，参考步骤 ID 为 `step_ref_1001_1`。

### 4.3 360×800 headless

离线演示：

- `/diagnose` 显示 `等价无穷小` 概念 chip；
- 点击后展开术语、一句话定义、条件、自查例，点击“关闭”后详情消失；
- `scrollWidth = 360`、`innerWidth = 360`，概念面板 `left = 37`、`right = 344`；
- 网络记录只有 `GET /api/health`，无 POST；
- `consoleErrors = []`、`exceptions = []`。

在线自建题（临时后端）：

```json
{
  "caseCount": 21,
  "selected": "case_1001",
  "selectedLabel": "自建 · case_1001 · Headless custom case · medium",
  "warningVisible": true,
  "warningExact": true,
  "noDemoBanner": true,
  "scrollWidth": 360,
  "innerWidth": 360,
  "consoleErrors": []
}
```

### 4.4 前端构建、Capacitor 同步与 release 构建

`npm.cmd run build` 退出 0，`46 modules transformed`，耗时 `5.45s`。末尾输出：

```text
dist/assets/polyfills-legacy-Dc1pNSwr.js  215.47 kB │ gzip: 82.85 kB
dist/index.html                             3.11 kB │ gzip:  1.42 kB
dist/assets/index-C8BoDNRs.css              7.17 kB │ gzip:  2.19 kB
dist/assets/glossary-DsEWfuOs.js            7.69 kB │ gzip:  3.49 kB
dist/assets/index-CYB3GBdB.js             136.94 kB │ gzip: 51.51 kB
✓ built in 5.45s
```

```text
√ Copying web assets from dist to android\app\src\main\assets\public in 8.90ms
√ Creating capacitor.config.json in android\app\src\main\assets in 677.70μs
√ copy android in 16.70ms
√ Updating Android plugins in 879.60μs
√ update android in 331.24ms
[info] Sync finished in 0.359s
```

Gradle `assembleRelease --no-daemon --console=plain` 完整执行，未使用排除任务：

```text
BUILD SUCCESSFUL in 44s
116 actionable tasks: 45 executed, 71 up-to-date
```

## 5. APK 产物

- 路径：`D:\WorkBuddy\2026-12-20-17-22-35\offline\StepWhere-release-v1.1.0.apk`
- 字节数：`3,351,724`
- SHA-256：`58ad0f1c8b5c5184951b9476575fc56df4aef5887d998405fba4f16e8d9f1ae5`
- `aapt2 dump badging`：`package: name='com.stepwhere.app' versionCode='13' versionName='1.1.0'`
- `apksigner verify --verbose --print-certs`：`Verifies`；v1=true、v2=true；签名者 `CN=StepWhere, OU=StepWhere, O=StepWhere, L=Nanjing, ST=Jiangsu, C=CN`
- 复制前后 SHA-256 一致；未覆盖任何旧 APK。

## 6. 未验证与未做

- 自建题的模型路径质量未评；本轮未调用模型，不宣称任意题诊断效果。
- 自建题不入 `eval/cases`、n=20 或任何指标；以上 API 主链只验证结构和管线，不构成准确率证据。
- 未验证术语表文件实际删除时的浏览器表现；已实现 `import.meta.glob` 无 loader 与动态 import `try/catch` 空列表回退。未修改 DS 的 glossary 来做破坏性测试。
- APK 未做真机复测，留给负责人；本轮只验证 Web headless 与 Android release 构建/签名。
- 未生成公网部署或离线 exe；当前基线无 R13 离线 exe，本轮未重建，也不包含本轮改动。
- 既有五页、演示模式、本地/在线切换、n=20 harness 均回归；未新增 OCR、题目编辑/删除、图片上传、模型概念生成或对话。

## 7. 阻塞与风险

- 无构建或接口阻塞。
- CR-0006 已按补丁口径实现；前端自建题表单显式选择 `calculus` 是 UI 默认，不改变请求模型的后端默认 `other`。
- 本地规则无法识别语义改写或同义数学表达；自建题页面已明确提示可能不准。
- 概念卡是静态术语子串匹配，不是完整讲解或答案；词表粒度与真实命中质量仍需人工评估。
- 工作区中 `docs/BLUEPRINT.md`、`docs/project-plan.md`、`app/src/fixtures/glossary.json`、`docs/CR/CR-0006-custom-case-glossary.md`、`docs/materials/**` 为 DS 本轮并行文件，不属于 CODEX 改动。
