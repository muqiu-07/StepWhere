# R19 残留问题修复与 v1.3.1 报告

## 1. 范围

- 基线：`main` @ `bd2435d`，`v1.3.0`，工作区干净。
- 本轮完成仓库内可执行的残留修复：verify 完整性、真实 `/workbench`、离线打包精简与随包 quickstart、自动化回归和 v1.3.1 重建。
- 本轮未主动调用模型；上一轮测试未隔离模型环境，在含 key 机器上会走模型（已由 `tests/conftest.py` 修复）；任务 D 的模型口径复测为显式执行。

## 2. 修复内容

### 2.1 verify 完整性门禁

修改 `server/engine/verify.py`：

- 在任何模型结果之前先执行确定性结构对齐；
- `Align.status=failed`、空 mappings，或存在 `unmatched_reference_step_ids` 时统一返回 `incomplete`；
- 模型路径不能把缺尾/断链步骤链覆盖成 `correct`；
- 只有结构完整且全部映射为 `match` 才返回 `correct`。

新增 `tests/test_verify.py`，覆盖：

- 4 条参考链 → `correct`；
- 4 条预置错误链 → `incorrect`；
- 4 条缺尾/中间断链 → `incomplete`；
- 模型声称 `correct` 时也不能覆盖结构缺失；
- 模型函数在结构缺失时不会被调用。

12 条原构造样本的 local 结果由 `8/12` 修正为 **`12/12`**（修复误判，不是能力提升），结果序列为：

```text
correct, incorrect, incomplete, correct,
incorrect, incomplete, correct, incorrect,
incomplete, correct, incorrect, incomplete
```

历史 `r18-verify-samples.md` 和 `verify-small-sample.md` 保留为修复前记录，不覆盖历史模型结果。修复后 verify 口径以本报告 §2.1（local 12/12）为准。

任务 D 显式模型口径复测：

```powershell
$env:STEPWHERE_MODEL_MODE = "on"
.venv\Scripts\python.exe scripts\export_verify_samples.py --mode model --out docs\reviews\codex\r19-verify-samples-v131-model.md
```

退出码 0；local 期望=实际 **12/12**，model 期望=实际 **12/12**。4 条缺尾/断链样本由结构门禁直接返回 `incomplete`，不会触发模型调用；其余 8 条为单次 `temperature 0` 模型输出。结果见 `r19-verify-samples-v131-model.md`，不外推为模型 verify 正确性结论。

### 2.2 真实 `/workbench`

新增 `app/src/pages/workbench-page.vue` 与 `/workbench` 路由：

- 复用现有 `getCases/createAttempt/saveSteps/diagnose/retry/assignVariant`；
- 单页五步：贴题校对、定位首错、最小提示、重写验证、变式沉淀；
- 不修改默认 `/ → /capture`，不替换既有五页；
- 采集页提供“五步工作台”入口；
- 不新增后端字段、接口或模型参数。

浏览器 E2E 使用 `case_001` 完成：

```text
切分 → 定位到第 2 步 → 展示提示 → 参考链重写 correct → 展示变式卡
```

360×800 无横向溢出，无 console error。

### 2.3 离线包精简与 quickstart

`scripts/offline/build_offline.ps1`：

- 去掉对 FastAPI/Pydantic/Starlette 的整套 submodule 宽收集，保留 Uvicorn 动态入口与静态 `server.main`；
- 打包时把 quickstart 中的旧 zip 名替换为当前版本化文件名；
- 新 exe 从约 46.4MB 降到约 41.1MB，且无 Python PATH 冒烟仍通过。

### 2.4 文档与版本文案

- README 更新到 v1.3.1，并加入 `/workbench` 与 verify 完整性说明；
- Android 版本升为 `versionCode 16` / `1.3.1`；
- 离线包默认版本与输出名同步为 v1.3.1。

## 3. 验证结果

### pytest

```text
KEY_PRESENT=True MODE_UNSET=True
18 passed in 7.37s

KEY_PRESENT=True MODE=off
18 passed in 7.49s
```

18 passed 在 `STEPWHERE_MODEL_MODE=off` 或进程无 `DEEPSEEK_API_KEY` 的环境下成立；修复测试隔离前，在含 key 且未设 MODE 的机器上为 16 passed / 1 failed（`test_preset_wrong_student_chain_is_incorrect` 走入模型返回模型 reason）。`tests/conftest.py` 已把每个测试固定为本地口径，耗时数字仅为 CODEX 机器观测。

覆盖原 7 个 API/限流/主链冒烟、10 个 verify 结构与模型门禁回归，以及新增的 retry `incomplete` 不新增 MistakePattern 路由测试。

新增路由测试：

```text
tests/test_retry_incomplete.py::test_incomplete_retry_does_not_add_mistake_pattern PASSED
```

断言值：诊断后 counts 为 `{"概念": 1, "计算": 0, "审题": 0, "方法": 0}`；缺尾 retry 返回 HTTP 200、`result="incomplete"`、`first_error=null`、`hint=null`；再次查询 counts 完全相同，1 条 pattern 内容也完全相同。

### verify 构造样本

- local 12/12；
- model 12/12（单次，temperature 0）；
- 结果文件：`docs/reviews/codex/r19-verify-samples-v131-model.md`；
- 构造样本不是真人重写，不作为准确率或质量结论。

### export_verify_samples.py CLI 安全自测

- `--help --out <临时路径>`：退出码 0，目标文件未创建；help 在读取 fixture、调用模型或写文件前退出。
- 默认目标已存在且未传 `--force`：退出码 2，中文提示要求显式 `--force`；原文件 SHA-256 前后均为 `6996e3e95b9f76abd5e97f0c1a84fb346928d3fe5e4e4d0de14a0275bd09c42d`，未覆盖。
- `--mode model --out <临时路径>` 且无 key：退出码 2，文件未创建，未伪造模型输出。
- `--mode local --out <临时路径> --force`：即使进程有 key 也固定 local 口径；退出码 0，12 行，表头与既有表一致，local 12/12。

### local harness

```text
引擎模式：local
评估总数 n：20
步骤切分：20/20
k 命中：8/13 = 61.54%
类型一致：8/8
误报：2/7
```

verify 修复不改变现有 n=20 指标。

### E2E

`node scripts/e2e/smoke.mjs` 与 `node scripts/e2e/r18-features.mjs` 均退出 0：

- `/practice`：10 题、猜 k、诊断、重写；
- 错因地图与今日复测；
- 匿名档案 roundtrip 与异 ID 二次确认；
- 重写 diff；
- `/workbench` 真实五步链路与变式卡；
- 360px 无溢出、`consoleErrors=[]`。

### 前端与 APK

```text
51 modules transformed
✓ built in 6.24s
```

Gradle release：

```text
BUILD SUCCESSFUL in 43s
116 actionable tasks: 45 executed, 71 up-to-date
```

APK：

- 路径：`D:\WorkBuddy\2026-12-20-17-22-35\offline\StepWhere-release-v1.3.1.apk`
- 大小：`3,384,660` 字节
- SHA-256：`694768ae8e8d0fad823c2bbf2cd230b3b5a703bb0d7e40ffccd672a644eb33b6`
- `versionCode='16'` / `versionName='1.3.1'`
- v1/v2 验证通过，签名者 `CN=StepWhere`

### 离线包

目录：`D:\WorkBuddy\2026-12-20-17-22-35\offline\StepWhere-Offline-win64-v1.3.1\`

- exe：41,122,287 字节；
- exe SHA-256：`d78f6c07bbccc3aafab7441b04ffe806ab39146c257f3bc194fcf1b929312b36`；
- zip：40,731,254 字节；
- zip SHA-256：`55d1cf87796edbe681b9afbb29ffeb255fae97272f0faca2cd9a1174ab8d463b`；
- 清单：exe、quickstart、3 个 bat；
- quickstart 已指向 `StepWhere-Offline-win64-v1.3.1.zip`；
- 无 Python PATH 冒烟：health、首页、`case_901` 均 200；`PythonInPath=False`。

旧 v1.3.0 APK 与离线 zip 未覆盖。

## 4. 仍未完成的外部验证

- 真实 Docker 构建、Compose/Caddy/TLS、公网域名与 4G 验收；本机仍无 docker 命令。
- v1.3.1 APK 真机安装、WebView、局域网与图片选择复测。
- GitHub Actions 已实际运行通过：push run `52090754958`（head `bd2435d`）的 `backend-and-harness` 与 `frontend-build` 均 success；本批提交推送后会再触发一次。
- 真实模型 key 下的 verify 回归已完成：命令退出码 0，local 12/12，model 12/12，输出文件 `docs/reviews/codex/r19-verify-samples-v131-model.md`。结构门禁只保证缺失链不会被模型覆盖，不等于模型 verify 正确性已证明。
- 真实用户、4.4/4.5、hint 正式质量与学习收益。
- 自建题编辑/删除、步骤合并/拆分、OCR/VLM 等后续产品能力。

## 5. 遗留与待同步

1. `server/engine/verify.py` 模型口径对“结构完整但内容错”的链仍直接采用模型返回的 `result/reason`，未做交叉校验；后续需另走 CR 设计模型与本地结果的仲裁策略。
2. 待 DS 窄同步（不得由 CODEX 修改）：`docs/project-plan.md` L150/L151、`docs/quality/test-report.md` L23/L58/L86、`docs/BLUEPRINT.md` L81/L112 与 §6 文件表、`docs/materials/engineering-evidence.md` L41、`docs/materials/site-copy.md` L35、`docs/offline/quickstart.md` L7、`eval/reports/README.md`、`docs/materials/feature-roadmap.md`、`docs/materials/ppt-outline.md`；`site/index.html` 归 WorkBuddy。
3. v1.3.1 真机 5+1 项与 `docs/materials/device-test-log.md` 待负责人实测。
4. `docs/quality/test-report.md` 与 `eval/reports/verify-small-sample.md` 中的 verify 8/12 为修复前快照，不覆盖历史记录。

