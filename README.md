# 第几步 StepWhere

> 别人告诉你答案错了，我们告诉你**从第几步开始错的**。

StepWhere 是一个面向高等数学推导的**步骤级首错诊断 + 最小提示**学习工具：把学生的推导切成有序步骤，校对后与参考解对齐，定位第一个不成立的步骤 `k`，只给第 `k` 步的一条最小提示（不泄题、不给完整解答），学生重写后再验证是否修正，并把失误模式沉淀为变式题与匿名失误统计。

- **Android 端**：Capacitor 封装，release 签名 APK（v1.3.1）
- **Web 端**：Vue 3 + Vite
- **服务端**：FastAPI + SQLite；规则引擎（离线可解释、可降级）+ 可选 DeepSeek 模型路径（严格 JSON 校验，失败自动回退本地）

## 七步主链

| 步骤 | 名称 | 目标 |
|---:|---|---|
| 1 | 采集 capture | 手动输入或拍照/相册选图对照（图片仅本机预览） |
| 2 | 切分 split | 把推导整理成有序步骤链 |
| 3 | 校对 review | 学生修改、增删步骤后确认 |
| 4 | 对齐 align | 把学生步骤映射到参考解步骤 |
| 5 | 定位首错 localize | 找到第一个不成立的步骤 `k` 并给出证据 |
| 6 | 第 k 步提示 hint | 只给第 `k` 步的检查点提示，不直接给答案 |
| 7 | 重写验证 verify | 学生重写并提交新的子作答，验证是否修正 |

七步之后还有两条收尾支线：按失误模式分配 1 道变式题、按匿名学习者查看失误统计。

## 本地运行

```powershell
# 后端（仓库根目录）
.venv\Scripts\python.exe -m uvicorn server.main:app --port 8000

# 前端（另开终端）
cd app
npm.cmd run dev            # http://127.0.0.1:5173
```

- 有 `DEEPSEEK_API_KEY` 环境变量时，诊断优先走 `deepseek-chat`（temperature 0、20s 超时、失败重试 1 次后回退本地）；没有 key 时走本地规则引擎。
- 离线评测：`.venv/Scripts/python.exe eval/harness/run.py`（local）；`--mode model` 需要 key。
- 手机端：安装 `StepWhere-release.apk`，无后端时自动进入只读演示模式；需要完整诊断时在「服务器地址」填入同一 Wi-Fi 下电脑的 `http://<电脑IP>:8000`（演示用明文 HTTP，正式部署应改 HTTPS）。

## 公网部署（Compose）

仓库提供多阶段 `Dockerfile`、`docker-compose.yml`、`Caddyfile` 和 `scripts/deploy/README.md`：Node 阶段构建前端，Python 阶段同源托管 `app/dist` 与 API；Caddy 接收 80/443 并反向代理内部 `api:8000`，API 不向宿主机直接发布端口。

```powershell
Copy-Item .env.example .env
# 编辑 .env，替换 STEPWHERE_DOMAIN 和可选 DEEPSEEK_API_KEY
docker compose up -d --build
docker compose ps
```

部署前检查 `scripts/deploy/README.md` 中的防火墙、DNS、HTTPS、备份与回滚步骤。仓库开发环境没有 Docker，因此当前只完成部署文件的静态核对；**Docker 构建未验证：本机无 docker 命令**。真实域名、TLS 证书签发、公网访问和 4G 手机验收均未执行。

常用环境变量：

| 变量 | 默认/示例 | 说明 |
|---|---|---|
| `STEPWHERE_MODEL_MODE` | `auto` | `off` 强制本地规则，`auto/on` 仍需进程中有 `DEEPSEEK_API_KEY` |
| `STEPWHERE_STATIC_DIR` | Docker 中 `/app/web` | 后端同源托管的构建后前端目录 |
| `STEPWHERE_PRACTICE_FILE` | 未设置 | 显式指向演练题库时才 seed `case_901–910` |
| `STEPWHERE_CORS_ORIGINS` | 开发默认两个 5173 来源 | 逗号分隔的允许来源；`*` 仅用于受控演示 |
| `STEPWHERE_RATE_LIMIT_PER_MIN` | `30` | 每来源 IP 每分钟令牌桶配额，`0` 关闭 |
| `STEPWHERE_DAILY_DIAGNOSE_LIMIT` | `1000` | 全进程每日 diagnose/retry 上限，`0` 关闭 |
| `STEPWHERE_DAILY_WRITE_LIMIT` | `2000` | 全进程每日 POST/PUT `/api/**` 上限，`0` 关闭 |
| `STEPWHERE_TRUSTED_PROXIES` | `127.0.0.1,::1` | 可信直连代理的 IP/CIDR 白名单；仅这些对端允许用 XFF 最后一段，空串不信任 |
| `STEPWHERE_MODEL_BUDGET_S` | `25` | 单次模型补全全部尝试的总预算秒数，非法值回退默认 |
| `STEPWHERE_MODEL_FAIL_THRESHOLD` | `3` | 连续失败的补全次数达到阈值后熔断，`0` 关闭 |
| `STEPWHERE_MODEL_COOLDOWN_S` | `300` | 熔断后暂停模型尝试的秒数 |
| `VITE_DEFAULT_API_BASE` | 空 | 前端构建时可选内置 API 地址；不设置时保持同源 |
| `DEEPSEEK_API_KEY` | 空 | 仅从进程环境读取，不写入仓库或日志 |

需要给 Web 构建设置内置 API 地址时，只能使用占位示例替换成实际地址：

```powershell
$env:VITE_DEFAULT_API_BASE = 'https://api.example.com'
cd app
npm.cmd run build
Remove-Item Env:VITE_DEFAULT_API_BASE
```

手动在页面保存的服务器地址仍优先于内置默认；点“恢复默认”会回到内置默认，未配置该构建变量时则回到同源。

导出本地 hint 样本供材料评分：

```powershell
.venv\Scripts\python.exe scripts\export_hint_samples.py
.venv\Scripts\python.exe scripts\export_hint_samples.py --mode model
.venv\Scripts\python.exe scripts\export_verify_samples.py
```

`export_hint_samples.py` 默认仍走 local 引擎并写 `r17-hint-samples.md`；`--mode model` 只有在模型开关允许且进程已有 key 时才写 `r18-hint-samples-model.md`。`export_verify_samples.py` 构造 12 条非真人 verify 小样本并如实记录 local 结果。两者都不是金标、不是评测结论，也不证明 hint/verify 质量通过。

## 离线演练

- 面向无外网、无 Python/Node、无模型 key 的 Windows，可解压版本化离线包（当前 release 为 `StepWhere-Offline-win64-v1.3.1.zip`）后双击 `StepWhere-Offline.exe`。启动器只监听本机，默认用本地规则与 `case_901`–`case_910` 十道演练题，数据库放在 `%LOCALAPPDATA%\StepWhere-Offline\`。
- 浏览器自动打开 `http://127.0.0.1:<端口>/#/practice`；也可在页面的“离线演练”入口直接进入。端口默认 8000，占用时顺延到 8020。
- 同一 Wi-Fi/热点体验手机浏览器时运行 `start-offline-lan.bat`；它会监听局域网并打印访问地址。离线演练不读取模型 key，不联网请求模型；只有源码启动并显式传 `--with-model` 且进程本身已有 key 时才保留模型入口。
- 演练进度只保存在当前浏览器 `localStorage`，作答只写入本机演练库；不进入 n=20、模型报告或任何评测证据。题库没有 `gold`，结果只作本地练习，参考步骤为准。
- 边界：朋友机器、手机局域网真机和离线 APK 仍需人工复测；正式在线演示继续使用 APK。图片仍只做本机对照预览，不做 OCR。

## 测试与 CI

```powershell
.venv\Scripts\python.exe -m pytest -q
node scripts/e2e/smoke.mjs
node scripts/e2e/r18-features.mjs
```

- `pytest` 通过 TestClient 与临时 SQLite 覆盖健康检查、20 例、练习 seed、自建题校验、诊断/重写、锁前 409、限流和每日上限，不调用模型或外网。
- 两个 E2E 脚本使用本地 headless Chrome/CDP、临时数据库与关闭限流后的服务；结果只是本地浏览器冒烟，不代表真机或模型效果。
- `.github/workflows/ci.yml` 在 push/PR 上运行 pytest、local harness 结果断言与 Node 20 前端构建，不保存 key、不调用模型。仓库没有把尚未在 GitHub 上实际执行的 Actions 记作绿色。

## 五步工作台

`/#/workbench` 提供真实接口单页工作台，复用现有题目、Attempt、诊断、提示、重写和变式 API。该入口不替换五页主链，也不修改默认首页；适合演示从贴题校对到变式沉淀的完整链路。

verify 在模型调用前执行确定性完整性检查：对齐失败、无映射或存在未覆盖参考步骤时统一返回 `incomplete`，避免缺尾/断链被本地或模型误判为已修正。

## 自建题

- 在采集页展开「自建题（贴入参考步骤）」，填写题干和一行一个参考步骤，即可创建仅保存在本机运行库中的自建题；创建后自动选中，并继续走原有的切分、校对、对齐、首错、提示和重写主链。
- 自建题只增不改，不提供编辑、删除或按内容去重；ID 从 `case_1001` 起分配。它们不写入 `eval/cases/**`，不进入 n=20 指标或冻结报告。
- 本地规则只按字面/数值对齐，不能保证识别同义改写或判断任意题的数学正确性；页面建议在可用的在线模型模式下诊断，但自建题的模型路径质量尚未评测。
- 边界：不接入 OCR/识图，不上传图片，不自动生成答案或参考步骤。

## 概念小卡

- 提示卡下方会从静态 `app/src/fixtures/glossary.json` 中匹配提示文本与第 k 步学生原文里出现的术语，最多显示 4 个概念 chip；点击可查看术语的一句话定义、适用条件和一个不与本题答案绑定的自查例。
- 词卡只用于解释术语，不改变提示文本，不提供本题答案，不写入数据库，也不触发额外模型请求；无命中、术语表缺失或结构不符合约定时不展示概念卡。
- 边界：仅做术语与别名的子串匹配（ASCII 字母不区分大小写），不做语义扩展、拼音、自由对话或学习效果评价。

## 评测摘要（n = 20，单次运行，团队自建工程集）

| 指标 | 本地规则 | 模型路径（单次） |
|---|---|---|
| 步骤切分 | 20/20 | 20/20 |
| 首错 k 命中 | 8/13 = 61.54% | 13/13 = 100.00% |
| 类型一致 | 8/8 | 11/13 = 84.62% |
| 误报 | 2/7 = 28.57% | 0/7 = 0.00% |

**边界**：n=20 为团队自建工程集，非盲测/留出集；模型路径只跑过一次，类型一致率两列分母不同（8 与 13）不能直接比较；结果不代表真实用户准确率或学习效果。4.4 提示后独立重做正确率、4.5 七日留存、提示质量/不泄题评分、verify 判定准确率尚未评测。

## 目录

```text
app/                  Web 前端（Vue 3 + Vite）与 Android 工程（Capacitor）
server/               FastAPI 后端、规则引擎、prompts、SQLite 存储
eval/                 harness、评测夹具（cases 001–020）、评测报告
docs/                 项目计划书、蓝图、数据契约、CR、评审与会签、演示脚本
scripts/              构建与模型探针脚本
```

## 文档

- [项目计划书](docs/project-plan.md)
- [技术蓝图](docs/BLUEPRINT.md)
- [数据契约](docs/contracts/data_model.md)
- [评测报告：n=20 终版](eval/reports/p2-final-local.md)
- [评测报告：模型路径单次运行](eval/reports/p0-model-local.md)
- [3 分钟演示脚本](docs/demo/demo-script.md)
- [AI 辅助开发记录](docs/reviews/ds/ai-assisted-dev-log.md)

## 开源与第三方说明

- 自研部分：服务端引擎、评测 harness、前端页面、评测用例、脚本与文档为原创。
- 开源组件：Vue、vue-router、Vite、Capacitor、FastAPI、uvicorn、pydantic 等，许可证以各项目为准。
- 模型：`deepseek-chat` 为闭源商业 API，未使用开源模型权重；评测用例为自建，未使用第三方数据集。
- 本仓库为参赛作品源码，采用 MIT 许可证，见 [LICENSE](LICENSE)；引用请注明出处。

## 未实现 / 未验证

- OCR/VLM 未接入：图片只在本机对照预览，不上传、不识别、不参与诊断。
- 校对页暂不支持合并/拆步；数学渲染仅支持 `^` 上标（不渲染分式/根号/LaTeX）。
- 手机在线走真实模型密钥路径、其他机型/Android 版本、长时间稳定性、HTTPS 正式部署尚未验证。
- 学习效果（4.4/4.5）尚无数据。
