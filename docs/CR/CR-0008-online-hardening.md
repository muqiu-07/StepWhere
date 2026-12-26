# CR-0008 公网部署与加固 + 八点材料包

| 项目 | 内容 |
|---|---|
| 状态 | 已批准（预批准，R17 直接执行） |
| 提出者 / 执行 owner | DS（内容与规格）；实现由 CODEX 负责 |
| 裁决者 | 负责人 |
| 日期 | 2026-12-26 |
| 开始前实测基线 | `main` @ `1f2c30d`，工作区 clean；tag `r14` 指向父提交 `0e9c2ae`（HEAD 是其后 1 个 R16 会签 docs 提交）；`versionCode 14` / `v1.2.0`；`docs/materials/` 有 `custom-case-and-glossary.md`、`feature-roadmap.md`；`docs/demo/demo-script.md` 存在；CR 到 CR-0007。 |
| 本轮性质 | 公网部署件、限流/每日上限、默认 API 地址和证据导出的范围与验收规格；同时落四份材料、更新演示稿和 AI 记录。`v1.2.0` 不变，不构建 APK；预批准不等于已实现或验收通过。 |

## 1. 目标与不改变项

在不提高版本、不改七步主链与既定契约的前提下，为单机 FastAPI + Vue 应用补齐可复现的公网部署件、基本防滥用边界、可选内置默认地址和 hint 样本导出。目标是让后续执行方能按本文件实现并留下可核对的 R17 报告；本 CR 自身不是部署完成或公网可用的证据。

**不改变项（CODEX 实现时必须保持）**：

- 七步主链、7 个业务对象的字段、状态机、指标口径、冻结 Prompt、`eval/cases/**` 与金标、既有评测报告和 `eval/harness` 语义均不改。
- 不改 `versionCode 14` / `v1.2.0`，不构建 APK；不把 `VITE_DEFAULT_API_BASE` 的代码支持写成新 APK 已交付。
- 不设新增环境变量时，启动、CORS、模型开关/网关、种子与既有静态托管行为与 `1f2c30d` 一致；限流是 R17 的新默认行为（默认 30 次/分钟、每日 1000 次，见 §3），可用环境变量设为 `0` 关闭。
- 不加入登录、账号、云端同步、OCR/VLM 识别、支付、监控平台或新的业务对象；不把部署件写成公网可用、真实用户通过或学习收益的声明。
- 本轮不要求真实模型 key；`DEEPSEEK_API_KEY` 仍只从进程环境读取，示例文件只留空值。

## 2. 部署件与运行手册（CODEX）

### 2.1 `Dockerfile`

- 多阶段构建：Node 构建阶段执行前端构建产出 `app/dist`；运行阶段用 `python:3.12-slim`，只保留运行所需内容。
- 运行镜像包含 `server/`、`eval/cases/`、`app/dist`、`server/requirements.txt` 安装的 Python 依赖；启动入口为 `server.main:app`，容器内监听 `0.0.0.0:8000`，应用根目录须能导入 `server`。
- 不把 `.env`、真实密钥、`keystore.properties`、签名材料、运行时 SQLite 或 `data/` 打进镜像；显式 COPY 需要的路径即可。
- 运行阶段提供同源前端所依赖的 `app/dist`。不要求容器构建 APK；`app/android/**` 不进入运行镜像。

### 2.2 `docker-compose.yml` 与 `Caddyfile`

- 服务至少为 `api` 与 `caddy`；`api` 构建自本仓库，挂载 `./data:/data`，设置 `STEPWHERE_DB_PATH=/data/stepwhere.sqlite3`，并把 `STEPWHERE_STATIC_DIR` 指向镜像内的 `app/dist` 绝对路径，使 Caddy 反代后可同源打开前端。
- `api` **不得**用 `ports` 向宿主机发布 8000；只在 Compose 内部网络供 Caddy 访问（如 `expose: 8000`）。对外入口只由 `caddy` 映射 80/443。
- `api` 通过 Compose 的环境变量接收 `.env` 中的 `DEEPSEEK_API_KEY`、`STEPWHERE_CORS_ORIGINS`、两个限流变量及必要的部署变量；不要将密钥写进 Dockerfile、Caddyfile 或 Compose 明文。
- `caddy` 使用官方 Caddy 2 镜像，持久化 Caddy 的证书/配置数据卷；`Caddyfile` 的站点地址使用 `{$STEPWHERE_DOMAIN}`，把请求 `reverse_proxy api:8000`，由 Caddy 自动处理 HTTPS 与证书续期。`api` 只信任来自 Caddy 内网的转发信息，不得无条件信任任意客户端伪造的 `X-Forwarded-For`。
- `.gitignore` 追加 `data/`（或等效项）等运行数据规则，保证 SQLite、备份与环境文件不入库。

### 2.3 `scripts/deploy/README.md`

运行手册按以下顺序给出可执行步骤，所有域名/IP 用占位符，不写真实个人信息、不写价格承诺（费用以服务商页面为准）：

1. 准备可公网访问的服务器并购买/开通（不写价格承诺）。
2. 配置防火墙：只开放 `22`、`80`、`443`（说明各自用途即可，其余默认拒绝）。
3. clone 仓库到服务器，进入仓库根目录。
4. 以 `.env.example` 为模板创建 `.env`，设置 `STEPWHERE_DOMAIN`、密钥与允许的前端来源等；不提交 `.env`。
5. 执行 `docker compose up -d --build`，查看两服务启动/健康状态；若本机无 Docker，明确记录「Docker 构建未验证及原因」。
6. 配置域名 DNS A 记录指向服务器，等待解析生效；说明 Caddy 首次签发证书依赖 DNS 与 80/443 可达。
7. `curl https://<STEPWHERE_DOMAIN>/api/health`，核对返回 JSON 健康响应（应为 `{"ok":true}` 形状；实际输出以报告为准）。
8. 用 4G/蜂窝网络的手机访问 HTTPS 站点做一次验收（关闭 Wi-Fi，避免只测同机回环）；做哪些检查、实际结果和未测项写进 R17 报告。
9. 说明 SQLite/`./data` 与 `.env` 的备份、恢复/回滚步骤、`docker compose` 的停止/重建方式，以及 Caddy 证书自动续期的检查方法与 Caddy 数据卷需要保留。只写实际命令，不写未验证的「已自动成功」。

R17 实施报告路径固定为 `docs/reviews/codex/r17-online-hardening-report.md`；报告须列出实际执行命令、退出码/关键输出、未验证项与原因。DS 落笔前只读探测到本机无 `docker` 命令（`docker: command not found`）；执行时若仍不可用，报告必须原样写明 **「Docker 构建未验证：本机无 docker 命令」** 及原因，不能用 YAML 审阅或本地 Python 启动代替 Docker 构建通过。

### 2.4 `.env.example` 部署变量表

保留 `DEEPSEEK_API_KEY=`；新增/写明以下变量与示例值（只作占位，不写真实值）。`VLM_API_KEY`、`VLM_BASE_URL` 当前代码未被引用，从示例中删除并在示例注释或本 CR/R17 报告注明「未使用」。

| 变量 | `.env.example` 示例/默认 | 说明 |
|---|---|---|
| `DEEPSEEK_API_KEY` | 空 | 运行期密钥；仅从环境读取，不写文档/日志/仓库 |
| `STEPWHERE_DOMAIN` | `api.example.com` | Caddy 站点域名占位，实际值由部署者替换 |
| `STEPWHERE_CORS_ORIGINS` | `https://localhost,http://localhost,capacitor://localhost` | 允许的前端来源；未设置时仍沿用现有两个 5173 开发来源 |
| `STEPWHERE_RATE_LIMIT_PER_MIN` | `30` | 每来源 IP 每分钟令牌桶配额；`0` 关闭 |
| `STEPWHERE_DAILY_DIAGNOSE_LIMIT` | `1000` | 全局每日诊断上限；`0` 关闭 |
| `VITE_DEFAULT_API_BASE` | 空（可选） | Vite 构建时读取；仅前端默认地址，Docker 同源部署无需设置 |

## 3. 限流与每日诊断上限（`server/guard.py` + `server/main.py`）

- 新建 `server/guard.py`，作为 FastAPI 中间件接入 `create_app()`；仅在 HTTP API 进程生效，**不修改** `eval/harness` 或直接 import 引擎的调用路径。
- **按来源 IP 令牌桶**：默认每分钟 30 次（`STEPWHERE_RATE_LIMIT_PER_MIN`）；每个桶容量为该分钟配额，按「配额/60 秒」匀速补充，每次非豁免请求消耗 1 个令牌；无令牌返回 429。`0` 关闭该限流。来源 IP 取直连 `request.client.host`；经 Caddy 时必须只信任来自 Caddy 的受信代理转发并恢复来源，测试覆盖不同 IP 互不影响与伪造头不能绕过。用于分桶的 IP 只作带随机盐的摘要键，只在内存，不落盘、不写日志明文。
- **全局每日诊断上限**：默认 1000 次（`STEPWHERE_DAILY_DIAGNOSE_LIMIT`），进程内跨 IP 聚合，按服务器本地日期跨日归零；`0` 关闭。只对 `POST /api/attempts/{id}/diagnose` 与 `POST /api/attempts/{id}/retry` 计数（每次命中路径的请求消耗 1 次，不因后续业务返回 4xx 而返还）；其他接口不计入。
- **豁免**：`/api/health` 与 `/health` 不消耗令牌、不占每日诊断额度；除此之外的路径按上述规则处理，不新增豁免。
- **429 响应**：返回 JSON，`detail` 为中文说明。例如 IP 超限 `{"detail":"请求过于频繁，请稍后再试。"}`；每日超限 `{"detail":"今日诊断次数已达上限，请明天再试。"}`。响应不得包含 IP、密钥或内部桶状态。
- **顺序与 CORS**：在 `create_app()` 中限流中间件先于 `CORSMiddleware` 注册（使 CORS 处理在外层）；验证带允许 `Origin` 的 429 仍带 CORS 响应头。健康检查等豁免路径不因限流被挡。
- **并发与多个请求**：桶表与每日计数用同一把锁（或等效同步）保护，要求并发请求下不会超发/丢计数；状态仅在当前进程内存，因此本轮部署使用单 worker，不承诺多 worker 共享限额。
- **不记录 IP 明文**：日志、报告、429 响应均不得出现客户端 IP；Uvicorn 默认访问日志含客户端地址，容器启动时须关闭访问日志或改为不含地址的格式，Caddy 也不开启含 IP 的访问日志。
- **回归**：环境不设置时默认 30/1000 生效，设为 `0` 才分别关闭；既有 local harness 直接调用引擎不经中间件，20 例结果不变。

## 4. 默认 API 地址（`app/src/server-config.js` + `app/src/components/server-settings.vue`）

- `getApiBaseUrl()`：返回 `localStorage` 中手动保存的值（非空时优先）|| 规范化后的 `import.meta.env.VITE_DEFAULT_API_BASE`（`trim()` 并去掉末尾全部 `/`）|| `''`。手动值仍由既有 `setApiBaseUrl` 校验规则约束（`http/https`、host[:port]、端口 1–65535、无路径/查询/空白）；不改变 `setApiBaseUrl` 的校验和 localStorage key。
- `clearApiBaseUrl()` 仍只删除手动值；清除后 `getApiBaseUrl()`/`apiUrl()` 回落到内置默认（若构建时设置了 `VITE_DEFAULT_API_BASE`），否则回落到 `''`（同源）。未设置该变量时，行为与 `1f2c30d` 完全一致，包括空串同源。
- `server-settings.vue` 的当前生效地址须区分并显示三类来源：手动设置的值、**内置默认（在线）地址**、**同源（当前页面）**；`草稿` 输入框与「保存并重试」「恢复默认」入口保留。点「恢复默认」在 `clearApiBaseUrl()` 后 `await probeBackend()` 探活，并按实际结果提示成功/失败；存在内置默认时不能把状态文案误写成同源。
- 360px 窄屏仍无横向溢出；无默认变量的现有部署和不带环境变量的构建保持原行为。本轮不构建 APK；内置默认地址的实际 APK 打包验证留待后续。

## 5. 证据导出与回归要求

### 5.1 `scripts/export_hint_samples.py`

- 对 `eval/cases` 的 20 例按既有 local 规则执行 `split → align → localize → hint`，只导出 **localize 实际产出 `FirstError`** 的题目；每例写 `case_id`、`k`、`error_type`、`hint_text` 四项，不写金标或其他字段，不修改夹具/指标。
- 输出固定为 `docs/reviews/codex/r17-hint-samples.md`，开头标注：**「本地规则输出、非金标、供 DS 评分；不是评测结论，不以有 hint 代替 hint 质量通过」**。若某例没有首错则不导出该例；实际导出数量与运行命令写入 R17 实施报告，不预写数字。
- 脚本只能用现有引擎与网关 local 路径，不联网调用模型、不读 gold 作为 hint 输入、不把导出样本写回 `eval/cases`。

### 5.2 `TestClient` 复现锁前 409

- R17 实施报告需记录一次 `fastapi.testclient.TestClient` 复现：创建 attempt → 保存已审核步骤 → diagnose 获得 `FirstError.k` → 把第 k 步之前的任一学生步骤改动后 POST `/api/attempts/{id}/retry` → 断言 HTTP `409`，detail 为现有「k 之前的步骤不可修改」。
- 该行为来自现有状态约束（`server/routes.py`）；本轮只要求复现并记录，不改业务规则、不绕过 409。

## 6. 验收清单（R17 报告逐项给实测结果）

1. CR-0008 允许的新增/修改 path 与 `CODEOWNERS` 追加行已落盘；不触及禁止路径；版本仍 `14` / `1.2.0`，无新 APK。
2. 不设任何新变量时，健康检查、CORS 默认来源、模型开关/网关与种子行为与 `1f2c30d` 一致；local harness 结果仍为 20/20、k 8/13、类型 8/8、误报 2/7（这是既有工程集回归，不是新能力）。
3. 限流：IP 桶默认/`0` 关闭、不同 IP 独立、健康检查豁免、每日仅计 diagnose/retry、按日重置、超限 429 的中文 detail 与 CORS 头、并发不超发、日志无 IP 明文；harness 不经过中间件。
4. 默认地址：未设 `VITE_DEFAULT_API_BASE` 时同源行为不变；设默认值时手动值优先、清除后回落默认、面板对三类来源的显示正确、恢复默认后探活；既有地址校验不变。
5. `scripts/export_hint_samples.py` 生成 `r17-hint-samples.md` 并标明非金标；TestClient 复现 409 记录在案。
6. 若本机无 Docker：R17 报告必须写明「Docker 构建未验证及原因」，并列出未验证项；不得把构建成功、TLS 签发、公网访问或 4G 验收写成已通过。若实际完成，也只写报告记录的实测命令与输出。

## 7. 影响面、回退与未验证边界

- **影响面**：新增部署与文档件；FastAPI 请求层多一层限流，不改变引擎函数与 harness；`server-config.js` 在未设构建变量时行为不变，设置后仅当无手动地址时改变默认请求基址；`server-settings.vue` 只改当前地址来源显示与恢复默认后的状态。运行时会多一份 `./data` SQLite 与限流内存状态；不新建对象或表字段。
- **回退**：删除 CR-0008、四份新材料与 R17 CODEX 报告/导出文件；将 `docs/demo/demo-script.md` 与 `docs/reviews/ds/ai-assisted-dev-log.md` 恢复到 R17 前版本；撤销 `docs/BLUEPRINT.md` 状态/日期/§2.4 段与 §6 追加行，恢复 `docs/project-plan.md` L14 原文。实现侧删除 Dockerfile/docker-compose.yml/Caddyfile/scripts/deploy/README.md/server/guard.py/scripts/export_hint_samples.py，恢复 `.env.example`、`.gitignore`、`server/main.py`、`app/src/server-config.js`、`app/src/components/server-settings.vue`、README 与 CODEOWNERS 的 R17 前内容（保留 `./data` 数据，不在回退时删除）；若只想暂时停用限流，把两个限流变量设为 `0`。回退/清理由有写权限的 owner 执行，DS 不执行 Git 写操作。
- **未验证边界（截至本 CR 落笔）**：公网 HTTPS、域名、证书签发/续期、4G 手机访问、Docker 构建（本机无 Docker 命令）、R17 限流/每日上限、默认地址代码与 hint 导出均待 CODEX 实现和验收；不得写成已实现或已通过。既有边界保持：真人小验证未做、hint 质量/不泄题评分未做、verify 判定准确率未评、4.4/4.5 未测；模型路径只有单次自建 n=20 工程集结果（k 13/13、类型 11/13、误报 0/7），不代表普遍能力；本地规则回归为切分 20/20、k 8/13、类型 8/8、误报 2/7。R16 会签的条件与未验证项（朋友电脑、`--lan` 手机、v1.2.0 APK 真机、真实 key、公网等）不因本 CR 自动关闭。

## 8. 归属与文件清单（新增/修改）

| 归属 | 路径 | 本轮状态 |
|---|---|---|
| DS | `docs/CR/CR-0008-online-hardening.md` | 本步已创建 |
| DS | `docs/materials/positioning.md`、`loop-and-architecture.md`、`differentiation.md`、`engineering-evidence.md` | 本步已创建 |
| DS | `docs/demo/demo-script.md`、`docs/reviews/ds/ai-assisted-dev-log.md`、`docs/BLUEPRINT.md`、`docs/project-plan.md` | 本步更新/窄同步 |
| CODEX | `Dockerfile`、`docker-compose.yml`、`Caddyfile`、`scripts/deploy/README.md` | 待 R17 落盘 |
| CODEX | `server/guard.py`、`server/main.py`、`app/src/server-config.js`、`app/src/components/server-settings.vue`、`scripts/export_hint_samples.py` | 待 R17 落盘 |
| CODEX | `.env.example`、`.gitignore`、`README.md`、`CODEOWNERS` | 待 R17 修改 |
| CODEX | `docs/reviews/codex/r17-hint-samples.md`、`docs/reviews/codex/r17-online-hardening-report.md` | 待 R17 生成 |

`CODEOWNERS` 由 CODEX 追加 `/docs/CR/CR-0008-online-hardening.md @ds`；DS 本轮不改 `CODEOWNERS`、README、server/**、app/**、scripts/**、eval/**、docs/contracts/**、docs/offline/** 或冻结报告。

## 9. 窄同步清单（落笔时实测）

| 文件 | 改动 |
|---|---|
| `docs/BLUEPRINT.md` | L6 状态改为“已冻结（2026-12-21）；CR-0007 已落盘；CR-0008 已批准（预批准，实现待 R17 验收）”；L10 最后更新改为 2026-12-26；§2.4 末尾 L79 新增“公网部署与加固”段（写明实现待 R17 验收、当前不写成已实现或公网通过）；§6 表 L263–275 追加行 92–104 共 13 个新文件（DS 的 CR 与四份材料 5 项标“本步已创建（R17）”；CODEX 的 Dockerfile、compose、Caddyfile、部署 README、guard、export 脚本、hint 样本、R17 报告 8 项标“待 R17 落盘/生成”）。 |
| `docs/project-plan.md` | 仅 L14 增加 CR-0008 部署件与边界一句并压缩同段措辞；全文汉字 **4980**（≤5000，`[\u4e00-\u9fff]` 计数），总字符 10527，114 行。 |
| 四份新材料 | `positioning.md` 34 行（≤80）；`loop-and-architecture.md` 68 行（≤90）；`differentiation.md` 34 行（≤70）；`engineering-evidence.md` 36 行（≤80）。 |

除上述窄同步行、DS 本轮新建的 CR/材料与本记录追加外，未改其他 BLUEPRINT/计划书正文。
