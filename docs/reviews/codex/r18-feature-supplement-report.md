# R18 功能补充与工程项实施报告（v1.3.0）

## 1. 基线与范围

- 基线：`main` @ `e515214`，194 个跟踪文件，工作区开工干净；版本原为 `versionCode 14` / `v1.2.0`。
- `docs/CR/CR-0009-feature-supplement.md` 已入库；仓库无 `site/`。
- 本轮未改 7 个业务对象、状态机、指标、冻结 Prompt、`eval/**`、`app/src/fixtures/**` 或禁止的 `docs/**`；未执行 Git 写操作。

## 2. 改动与新增文件

| 文件 | 关键行 | 改动 |
|---|---:|---|
| `app/src/components/mistake-map.vue`（新） | L84–139、L139–230 | 四类错因计数/分布、按类型聚合 pattern、练习题跳转、今日复测候选与变式状态 |
| `app/src/components/profile-transfer.vue`（新） | L136–297、L303–345 | 四键匿名档案导出、严格导入校验、同 ID 写入、异 ID 二次确认与失败回滚 |
| `app/src/pages/log-page.vue` | L4–70 | 接入错因地图、匿名档案导入后的 learner 日志刷新 |
| `app/src/pages/retry-page.vue` | L31–161、L290–327 | 保存学生链快照，按 seq 生成未改/已改/新增/删除 diff；不展示参考内容 |
| `app/src/pages/practice-page.vue` | L3、L37、L715、L775 | 读取合法 `case` 查询参数；顶部文案改“验证通过” |
| `app/src/styles.css` | L772–931 | 错因地图、档案确认、diff 的 360px 响应式样式 |
| `scripts/offline/start-practice-lan.bat`（新） | GBK/CRLF | 去掉个人路径兜底，按 `%~dp0`/父目录/上两级查找 `server\main.py` |
| `scripts/offline/launcher.py` | L118–119 | 未设时补两个限额为 0，不覆盖已有值 |
| `scripts/offline/build_offline.ps1` | L4、L22–23、L68–99 | 版本化目录/zip，并加入 `start-practice-lan.bat` |
| `tests/test_smoke.py`（新） | L78–221 | 7 个 TestClient/临时 SQLite 冒烟 |
| `server/requirements-dev.txt`（新） | L1–3 | 开发依赖 pytest/httpx |
| `scripts/e2e/smoke.mjs`（新） | L222–281 | 本地 headless `/practice` 基本流程 |
| `scripts/e2e/r18-features.mjs`（新） | L321–505 | 错因地图、复测跳转、档案 roundtrip、diff 浏览器断言 |
| `.github/workflows/ci.yml`（新） | L1–50 | push/PR：Python 3.12、pytest、harness 断言、Node 20 构建 |
| `scripts/deploy/README.md` | L165–169 | 补充 XFF 私网信任边界与单进程限额风险 |
| `LICENSE`（新） | L1–21 | MIT 全文与 `Copyright (c) 2026 StepWhere contributors` |
| `scripts/export_hint_samples.py` | L40–191 | 新增 `--mode local|model` 与 `--out`；原 local 默认输出不变 |
| `scripts/export_verify_samples.py`（新） | L52–246 | 构造 12 条 verify 小样本，输出 local/model 口径表 |
| `app/android/app/build.gradle` | L32–33 | `versionCode 15` / `versionName "1.3.0"` |
| `README.md` | L7、L80–108、L156 | 测试/CI、hint/verify 导出、v1.3.0 与 MIT 窄同步 |
| `CODEOWNERS` | 文件末段 | 仅追加 CR-0009、tests、.github、LICENSE 四条 |

### `/workbench` 处理

`/workbench` 真实接口未做，静态演示页在工作区 site/workbench.html（不入库）。本轮没有新增 `/workbench` 路由、没有在仓库创建 `site/`，也没有把静态页写成真实诊断入口。

## 3. 实跑结果

### 3.1 local harness

```text
引擎模式：local
评估总数 n：20
步骤切分：20/20
k 命中率：8/13 = 61.54%
类型一致率：8/8 = 100.00%
误报率：2/7 = 28.57%
```

`python -m eval.harness.run` 退出 0，耗时 `215.9 ms`。

### 3.2 功能 E2E

`node scripts/e2e/r18-features.mjs` 退出 0，360×800 实测：

```json
{
  "mistakeMap": {
    "counts": [
      {"type": "概念", "count": "1"},
      {"type": "计算", "count": "0"},
      {"type": "审题", "count": "0"},
      {"type": "方法", "count": "0"}
    ],
    "empty": false,
    "retestIds": ["case_901", "case_903", "case_904", "case_905", "case_906", "case_907", "case_908", "case_909", "case_910"],
    "variantText": "case_901 未改对 变式：变式进行中",
    "scrollWidth": 360,
    "innerWidth": 360
  },
  "profile": {
    "exportedKeys": ["format", "exported_at", "learner_id", "practice"],
    "roundtripLearner": "anon_deadbeef01",
    "roundtripRecordCount": 2,
    "confirmationShown": true,
    "learnerAfterCancel": "anon_deadbeef01",
    "learnerAfterConfirm": "anon_fedcba9876",
    "emptyMapText": "暂无错因地图数据"
  },
  "practice": {
    "active": "case_904",
    "verifyLabel": true,
    "preservedRecords": ["case_901", "case_902"],
    "scrollWidth": 360,
    "innerWidth": 360
  },
  "rewriteDiff": {
    "labels": ["未改", "已改", "未改", "未改"],
    "changedCount": 1,
    "containsReference": false,
    "scrollWidth": 360,
    "innerWidth": 360
  },
  "consoleErrors": []
}
```

- 数据态四类计数真实来自临时库接口；`variant_status=assigned` 仅作为临时测试夹具预置，用于验证前端已有状态显示，不新增生产流程。
- 无数据态来自切换到一个没有任何错因 pattern 的匿名 learner，页面显示“暂无错因地图数据”。
- 档案导出下载后通过粘贴入口 roundtrip；不同 learner ID 时验证“取消不写、确认才写”。
- 重写只改第 2 步，diff 为 `未改/已改/未改/未改`，diff 卡中不含参考解文本。
- 文件选择导入分支已实现；自动化 roundtrip 使用粘贴分支。

### 3.3 基础 E2E

`node scripts/e2e/smoke.mjs` 退出 0：

```json
{
  "viewport": "360x800",
  "practiceCases": 10,
  "diagnosis": {
    "values": ["第 2 步", "第 2 步"],
    "verdict": "猜中"
  },
  "retryResult": "仍有错误：第 2 步与参考解不一致",
  "overflow": false,
  "consoleErrors": []
}
```

两个 E2E 都是本地临时 SQLite、关闭限流、关闭模型后的浏览器证据，不代表真机或模型效果。

### 3.4 pytest

```text
.......                                                                  [100%]
7 passed in 3.19s
```

覆盖：health、20 例、练习 seed 幂等、自建题 201/422、attempt→steps→diagnose→正确 retry、锁前 409、限流 429、health 豁免、限额 0 关闭、每日上限与非返还。

### 3.5 CI 与部署说明

PyYAML 解析 `.github/workflows/ci.yml` 成功：

```json
{
  "yaml_parses": true,
  "backend_job": true,
  "frontend_job": true,
  "python_312": true,
  "node_20": true,
  "no_secret_use": true,
  "model_off": true
}
```

CI 未在 GitHub Actions 上实际运行，不能记为 CI 绿色。CI 配置为 Python 3.12 安装 `server/requirements-dev.txt`、pytest、local harness 数值断言；Node 20 执行 `npm ci` 与 `npm run build`，不存 key、不调用模型。

`scripts/deploy/README.md` 已写明：私网/环回直连时可信任 XFF 最后一段，直接 `0.0.0.0` 暴露到局域网存在伪造风险；Compose 中 API 不对外发布可避免公网直连；限流/每日计数只在单进程内存，当前单 worker，不跨重启或多实例。

### 3.6 LAN 批处理、launcher 与文案

`scripts/offline/start-practice-lan.bat` 从指定工作区文件复制并保持 GBK、CRLF：

```text
HasHardcoded=False
HasTripleParent=True
CRLF=78
LoneLF=0
```

从 `scripts/offline/` 实际启动后：

```text
Health        : True
RootStatus    : 200
RootHasApp    : True
PracticeCase  : case_901
PracticeSteps : 4
STDERR_HAS_PARSE_ERROR=False
```

`launcher.py` 环境断言：

```json
{
  "unset_values": {
    "STEPWHERE_RATE_LIMIT_PER_MIN": "0",
    "STEPWHERE_DAILY_DIAGNOSE_LIMIT": "0"
  },
  "preserved_values": {
    "STEPWHERE_RATE_LIMIT_PER_MIN": "7",
    "STEPWHERE_DAILY_DIAGNOSE_LIMIT": "9"
  }
}
```

`practice-page.vue` 顶部汇总标签已改为“验证通过”；“改对了/没改对/重练未改对”等自评和重练语义未改，E2E 中 `verifyLabel=true`。

## 4. Hint 与 verify 导出

### 4.1 Hint local/model

默认 local 命令保持原行为：

```text
exported 13 local hint samples to docs/reviews/codex/r17-hint-samples.md（验收时脱敏：原输出为绝对路径，已改为仓库相对路径）
```

模型门禁在无 key、`STEPWHERE_MODEL_MODE=on` 下实测：

```text
模型口径未执行：需要 STEPWHERE_MODEL_MODE 允许且 DEEPSEEK_API_KEY 非空。
MODEL_EXIT=2
MODEL_OUTPUT_EXISTS=False
```

因此 `r18-hint-samples-model.md` **未执行、未生成**；没有伪造模型输出。脚本已实现 `--mode {local,model}`、`--out PATH`，模型模式只在 gateway 允许且 key 非空时运行，调用失败不写文件，输出列固定为 `case_id | k | error_type | hint_text | 口径(model)`。

### 4.2 Verify 12 条构造样本

命令：

```powershell
.venv\Scripts\python.exe scripts\export_verify_samples.py
```

实际输出：

```json
{"samples": 12, "local_matches": 8, "model": "未跑（无 key）", "model_matches": null}
```

结果文件 `docs/reviews/codex/r18-verify-samples.md`：

- 4 条参考链原文 → local `correct`；
- 4 条预置学生链 → local `incorrect`；
- 4 条删尾/断链构造 → local 实际为 `correct/incorrect`，与构造期望 `incomplete` 不一致；
- local 期望=实际 `8/12`；
- model 因无 key **未执行**，列中为“未跑”。

这些是构造样本、非真人重写；8/12 只说明这 12 条构造输入上的当前行为，不调整样本，也不把它写成 verify 准确率或模型结论。

## 5. 版本与产物

### 5.1 构建

```text
50 modules transformed
✓ built in 5.04s
```

Capacitor sync 成功；Gradle release 完整执行：

```text
BUILD SUCCESSFUL in 42s
116 actionable tasks: 45 executed, 71 up-to-date
```

### 5.2 APK

- 路径：`D:\WorkBuddy\2026-12-20-17-22-35\offline\StepWhere-release-v1.3.0.apk`
- 大小：`3,380,446` 字节
- SHA-256：`2cda005ebacb6347c925bcf48b7288d7639df49aa618a2c2fb8132459b304c16`
- `aapt2`：`versionCode='15'` / `versionName='1.3.0'`
- `apksigner`：v1/v2 验证通过，签名者 `CN=StepWhere`
- 未覆盖 v1.1.0/v1.2.0 旧 APK。

### 5.3 离线包

目录：`D:\WorkBuddy\2026-12-20-17-22-35\offline\StepWhere-Offline-win64-v1.3.0\`

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| `StepWhere-Offline.exe` | 46,405,078 | `f40e6aaded39302e175db2575390e4a586c798cf85694eec343d8f970907f9c3` |
| `quickstart.md` | 2,758 | `8ba67aada85369c931810a703c5c4c22554a031315f57184df33c8520edc1d8d` |
| `start-offline.bat` | 88 | `2f2f07bbeead29922022610c5860181997f00d0870919987141776f5cd91c909` |
| `start-offline-lan.bat` | 94 | `ae0c7390e575bb8e386eb2ff6a5656e1ca447861857b5b1d7b9479d2185a293e` |
| `start-practice-lan.bat` | 94 | `ae0c7390e575bb8e386eb2ff6a5656e1ca447861857b5b1d7b9479d2185a293e` |

Zip：

- 路径：`D:\WorkBuddy\2026-12-20-17-22-35\offline\StepWhere-Offline-win64-v1.3.0.zip`
- 大小：`45,987,735` 字节
- SHA-256：`896ed74c5c038d613306159d0312fd69ec0ef6210f3c91299a4177b7873db370`
- 清单为上述 5 个文件，无额外项。
- 未覆盖旧的无版本 zip 或目录。

exe 在 PATH 仅含 Windows 系统目录、无模型 key 的临时配置下：

```text
Health        : True
RootStatus    : 200
RootHasApp    : True
PracticeCase  : case_901
PracticeSteps : 4
PythonInPath  : False
EXE_SMOKE_OK
```

## 6. LICENSE 与 CODEOWNERS

- `LICENSE` 为 MIT 全文，版权行为 `Copyright (c) 2026 StepWhere contributors`，未写真实姓名、学校或学院。
- README 原先“未声明开源许可证”已窄同步为“MIT，见 LICENSE”。
- CODEOWNERS 仅追加 CR-0009、`/tests/**`、`/.github/**`、`/LICENSE` 四条。

## 7. R19 可用的本地性能/流量基线

以下为当前开发机本地回环、关闭模型与限流的单次观测，不是公网 SLA：

| 接口 | 观测耗时 | 响应字节 |
|---|---:|---:|
| `GET /api/health` | 5 次中位 `0.98 ms` | 11 |
| `GET /api/cases` | 5 次中位 `3.52 ms` | 4,749 |
| `GET /api/cases/case_001` | 5 次中位 `15.35 ms` | 1,529 |
| `POST /api/attempts` | `35.36 ms` | 1,670 |
| `PUT /api/attempts/{id}/steps` | `27.14 ms` | 1,673 |
| `POST /api/attempts/{id}/diagnose` | `50.77 ms` | 1,618 |

- local harness 总耗时：`215.9 ms`
- 前端最终构建：`5.04 s`
- pytest：`3.19 s`
- APK：3,380,446 字节
- 离线 exe：46,405,078 字节
- 离线 zip：45,987,735 字节

## 8. 未验证与未做

- GitHub Actions 未在 GitHub 上实际运行；只完成本地 YAML 解析与结构断言。
- Docker 构建未验证：本机无 docker 命令；公网、真实域名、TLS、4G 均未验证。
- v1.3.0 APK 未真机复测；离线 exe 只做本机无 Python PATH 冒烟，未测另一台 Windows。
- 模型 hint 导出未执行；verify model 口径未执行。未使用真实 key，无模型效果结论。
- 真人小验证、verify 准确率、hint 正式质量/不泄题评分、4.4/4.5 均未做。
- 匿名档案文件选择分支未单独做自动化；粘贴导入、导出下载、同/异 ID 写入口径已实测。
- 随包 `quickstart.md` 属 DS 冻结文档，正文仍使用无版本文件名示例；实际发放 zip 为版本化文件名，后续由文档 owner 决定是否窄同步。

## 9. 阻塞与风险

- 无本轮构建阻塞；真实 Docker 与公网验证仍受当前环境限制。
- 构造 verify 样本显示 local 对 4 条删尾/断链没有标成 `incomplete`，这是当前行为记录，不是本轮调参目标；不得据此宣称 verify 准确率。
- `/workbench` 真实接口已砍；工作区静态展示页不能当作真实诊断入口。
- 离线包依赖 PyInstaller 收集隐式模块，体积增至约 46MB，应在发放前保留本轮无 Python PATH 冒烟步骤。
- 档案导入只替换 `stepwhere_learner_id` 与 `stepwhere_practice_v1`；异 ID 必须保留二次确认，取消路径已测试不写。

## 10. 验收复跑补记（WorkBuddy，2026-12-27 17:25）

- 验收环境进程内已有 `DEEPSEEK_API_KEY`；WorkBuddy 以 `STEPWHERE_MODEL_MODE=on .venv/Scripts/python.exe scripts/export_hint_samples.py --mode model` 实跑了模型口径 hint 导出，产出 `docs/reviews/codex/r18-hint-samples-model.md`（13 条：case_001–008、016–020）。
- 同一环境下重跑 `scripts/export_verify_samples.py`，`docs/reviews/codex/r18-verify-samples.md` 的 model 栏由「未跑」更新为实跑结果：**model 期望=实际 11/12**（仅 12 号 case_017 断链构造样本 model 判 correct）；local 仍 **8/12**。
- 以上仍是 12 条构造样本 + 13 条模型 hint 的原始输出，非金标、非真人重写、非准确率结论；本节覆盖第 8 节「模型 hint 导出未执行；verify model 口径未执行」的状态描述，其余未验证项不变。
