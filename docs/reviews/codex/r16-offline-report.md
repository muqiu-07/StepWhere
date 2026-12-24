# R16 离线演练包实施报告（v1.2.0）

## 1. 基线与范围

- 基线：`main` @ `af96ab7`，tag `r13`，168 个跟踪文件，`versionCode 13` / `v1.1.0`，开工工作区干净。
- 只读前置 `docs/CR/CR-0007-offline-practice.md`、`app/src/fixtures/practice-cases.json`、`docs/offline/quickstart.md` 均存在。
- 本轮未改七步主链、7 个业务对象字段、状态机、指标口径、`eval/**`、`server/prompts/**`、`app/src/fixtures/**` 或任何冻结文档；未执行 git 写操作。

## 2. 改动与新增文件

| 文件 | 关键行 | 职责 |
|---|---:|---|
| `server/gateway.py` | L39–56、L151 | `STEPWHERE_MODEL_MODE=off|auto|on`；`off` 在读取 key 前返回 False，模型入口不发请求 |
| `server/main.py` | L50–59 | 启动时调用演练题 seed；在 API/health 路由后按 `STEPWHERE_STATIC_DIR` 挂载 `StaticFiles(..., html=True)` |
| `server/storage.py` | L35–36、L212–349 | 演练文件严格校验；`seed_practice_cases()` 幂等写入 `case_901–910` 与参考步骤 |
| `scripts/offline/launcher.py` | L26–112、L168–206 | 源码/frozen 资源定位、用户演练库、端口顺延、环境隔离、子进程服务、浏览器与 LAN 提示 |
| `scripts/offline/build_offline.ps1` | L21–95 | PyInstaller onefile 构建、素材打入、目录包、bat、quickstart、zip |
| `app/src/pages/practice-page.vue` | L15–727、L733–1050 | 10 题四步演练、猜测对照、重写、折叠参考、自评、进度、汇总和下载 |
| `app/src/router.js` | L7、L18 | 新增 `/practice`，原五页与导航未改 |
| `app/src/pages/capture-page.vue` | L138–140 | 在线采集页增加“离线演练”入口 |
| `app/src/app-root.vue` | L130–142、L183–190 | 演示采集页增加入口；演示直开 `/practice` 给出后端提示 |
| `app/src/api-client.js` | L92–101 | 非 2xx 错误保留 HTTP `status`，供题库 404 判别 |
| `app/src/styles.css` | L312–319、L583–790 | `/practice` 与入口的 360px 响应式样式、44px 点击区 |
| `app/android/app/build.gradle` | L32–33 | `versionCode 14` / `versionName "1.2.0"` |
| `.gitignore` | L13–17 | 追加仓库内离线构建中间物规则，不忽略源码或 `docs/offline` |
| `CODEOWNERS` | L40 | 仅追加 `/docs/CR/CR-0007-offline-practice.md @ds` |
| `README.md` | L40–47 | 新增“离线演练”说明、边界和使用方式 |

## 3. 实跑命令与结果

### 3.1 local harness

```text
- 引擎模式：local
- 评估总数 n：20
- 步骤切分评测数 n：20；命中数：20
- 首错 localize 评测数 n：13；k 命中数：8
- k 命中率：8/13 = 61.54%
- 类型一致率：分母 n_k_hit=8，分子=8；8/8 = 100.00%
- 误报率：2/7 = 28.57%
```

### 3.2 模型 off、静态托管、演练 seed 与兼容

使用临时 SQLite、`STEPWHERE_MODEL_MODE=off`、假 `DEEPSEEK_API_KEY` 和本地 mock 端点实测：

```json
{
  "static_root": {
    "status": 200,
    "has_app_mount": true,
    "content_type_html": true
  },
  "health": [200, {"ok": true}],
  "practice_case": {
    "status": 200,
    "case_id": "case_901",
    "tags": ["practice", "limit"],
    "step_ids": ["step_ref_901_1", "step_ref_901_2", "step_ref_901_3", "step_ref_901_4"]
  },
  "list": {
    "contains_901_910": true,
    "no_gold_field": true,
    "count_after_restart": [30, 30]
  },
  "diagnose_off": {
    "http": 200,
    "elapsed_ms": 71.3,
    "status": "manual_review",
    "mock_outbound_calls": 0
  },
  "custom": {
    "status": 201,
    "case_id": "case_1001"
  }
}
```

- 未设置 `STEPWHERE_PRACTICE_FILE` 时，临时库仍只有默认 20 题，演练题加载数为 0。
- 合法文件含 1 个有效项和 1 个多出 `gold` 的非法项时，只写入有效 `case_901`；非法 `case_902` 记 warning 并跳过；重复 seed 返回第二次加载 `0`。
- 模型开关单测：`off + 假 key = false`、`auto + 假 key = true`、`on + 无 key = false`。

### 3.3 `/practice` 360×800 headless

用临时后端、`STEPWHERE_MODEL_MODE=off`、同源 `app/dist` 与真实练习题库实跑：

```json
{
  "viewport": "360x800",
  "initial": {"caseButtons": 10, "scrollWidth": 360, "innerWidth": 360},
  "stepCount": 4,
  "diagnosis": {
    "values": ["第 2 步", "第 2 步"],
    "verdict": "猜中",
    "evidence": true
  },
  "referenceBefore": {
    "open": false,
    "summary": "查看参考步骤（默认折叠）",
    "steps": 4
  },
  "referenceOpen": true,
  "foreignMode": {
    "referenceHidden": true,
    "revealButton": true
  },
  "afterAssess": {
    "active": "case_902",
    "stats": ["1/10", "1", "0", "0 秒"],
    "scrollWidth": 360,
    "innerWidth": 360
  },
  "afterReload": {
    "stats": ["1/10", "1", "0", "0 秒"],
    "storedCases": ["case_901"],
    "activeCaseId": "case_902"
  },
  "consoleErrors": [],
  "exceptions": []
}
```

补充断言：

- 页面常驻文案“离线演练 · 练习数据仅存本机，不计入评测”实际存在。
- 诊断页存在 `hint` 提示；证明“只针对第 2 步”文本实际渲染。
- 错误链重写返回“仍有错误”并显示证据；把第 2 步之后改为参考步骤后再次提交，返回“重写验证正确”。
- 未加载演练题库的普通后端下直开 `/practice`，页面实际显示：“当前后端未加载离线演练题库，请用离线启动器启动”。

### 3.4 Web 与 Android 构建

```text
vite v7.3.8 building client environment for production...
✓ 48 modules transformed.
✓ built in 15.12s
```

Capacitor sync：

```text
√ Copying web assets from dist to android\app\src\main\assets\public in 10.06ms
√ update android in 331.92ms
[info] Sync finished in 0.366s
```

Gradle release 完整执行，未排除任务：

```text
BUILD SUCCESSFUL in 43s
116 actionable tasks: 45 executed, 71 up-to-date
```

## 4. 离线 exe 与 zip

PyInstaller 6.22.3 安装并使用 onefile 构建成功。打包素材包含 `app/dist`、`eval/cases`、`server/prompts`、`practice-cases.json`，并收集 `uvicorn/fastapi/pydantic/starlette` 隐式模块。

目录包 `StepWhere-Offline-win64`：

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| `StepWhere-Offline.exe` | 41,910,851 | `1cebf2137a8161455beec7e36f2c2297067a4e4f63d0fd6668b4dd9f912f285f` |
| `start-offline.bat` | 88 | `2f2f07bbeead29922022610c5860181997f00d0870919987141776f5cd91c909` |
| `start-offline-lan.bat` | 94 | `ae0c7390e575bb8e386eb2ff6a5656e1ca447861857b5b1d7b9479d2185a293e` |
| `quickstart.md` | 2,758 | `8ba67aada85369c931810a703c5c4c22554a031315f57184df33c8520edc1d8d` |

`StepWhere-Offline-win64.zip`：

- 路径：`D:\WorkBuddy\2026-12-20-17-22-35\offline\StepWhere-Offline-win64.zip`
- 大小：`41,516,721` 字节
- SHA-256：`e8312dfad6e52f850dead6020f141a2188a6428b737966688b24ec4f8c0a14c5`
- 清单：上述 4 个文件，无额外文件。

### exe 独立冒烟

把 PATH 限制为 `C:\Windows\System32;C:\Windows`，清空 `DEEPSEEK_API_KEY`，使用临时 `LOCALAPPDATA` 直接启动 exe：

```text
Health        : True
RootStatus    : 200
RootHasApp    : True
PracticeCase  : case_901
PracticeSteps : 4
PythonInPath  : False
EXE_SMOKE_OK
```

exe 的实际首屏输出（按 Windows 控制台编码解码）：

```text
StepWhere 离线演练 · 本地规则 · 练习数据仅存本机，不计入评测
模式：本地规则（模型关闭）
打开：http://127.0.0.1:<port>/#/practice
```

`--lan --no-browser` 也已启动验证，实际打印：

```text
局域网地址：http://<局域网地址>:<port>/#/practice
同一 Wi-Fi/热点，手机浏览器打开
```

## 5. APK 产物

- 路径：`D:\WorkBuddy\2026-12-20-17-22-35\offline\StepWhere-release-v1.2.0.apk`
- 大小：`3,370,274` 字节
- SHA-256：`5bb70187b86f7f11a32e7401e1ed104b441f112e6886c1f24595fe0da1c38352`
- `aapt2`：`versionCode='14' versionName='1.2.0'`
- `apksigner`：v1=true、v2=true，签名者 `CN=StepWhere`
- 未覆盖既有 `StepWhere-release-v1.1.0.apk`。

## 6. 未验证与未做

- 未在“朋友的另一台 Windows 机器”解压、双击验证；只在当前 Windows 以无 Python PATH 方式冒烟。
- 未用手机真机通过 `--lan` 访问；已实测 exe 监听启动与局域网地址打印，未验证防火墙/访客隔离/不同路由器。
- v1.2.0 APK 未真机复测，留给负责人/WorkBuddy。
- 未逐一清空并验证浏览器在本机清理数据库后的异常恢复；`quickstart.md` 已写明先关闭程序再删演练库。
- 未通过交互终端自动注入 Ctrl+C 验证退出；冒烟测试清理了两个子进程，启动器代码包含 KeyboardInterrupt 捕获与子进程回收。
- `--with-model` 未用真实 key 跑模型；本轮只验证其默认关闭路径及 `STEPWHERE_MODEL_MODE` 三种模式的启用判定。
- 演练进度、guess、自评只存本机，不进入 n=20、任何评测报告、模型运行或学习效果结论。
- 未改 OCR、登录、在线模型配置、既有五页或自建题/概念卡契约。

## 7. 阻塞与风险

- 无阻塞；exe、zip、静态 Web 与 APK 均已产出。
- PyInstaller 首次下载较慢，最终安装 6.22.3 并构建成功；exe 约 42MB，体积主要来自 FastAPI/uvicorn/Pydantic 与隐式依赖收集。
- 离线包允许局域网 HTTP 使用，应只在可信 Wi-Fi/热点内运行；正式公网仍需 HTTPS。
- 本地规则仅作练习判断，不保证任意题正确；参考步骤与自评用于局部对照，不进评测。
