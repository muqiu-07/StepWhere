# R17 公网加固与默认地址 CODEX 报告 DS 会签

| 项目 | 内容 |
|---|---|
| 会签对象 | `docs/reviews/codex/r17-online-hardening-report.md`（R17 实施报告） |
| 对应实现 | `18dbed5`，tag `r15`；`versionCode 14` / `v1.2.0` |
| 会签结论 | **有条件通过（无阻塞；部署件/限流/默认地址/样例为交付与运维能力，不计证据）** |
| 日期 | 2026-12-27 |
| 会签人 | DS / 2026-12-27 |

## 1. 基线、范围与核对方法

- 落笔前只读核对：`main` @ `18dbed5`，tag `r15` 指向同一提交，工作区 clean，187 个跟踪文件；`app/android/app/build.gradle` 为 `versionCode 14` / `versionName "1.2.0"`；`docs/reviews/codex/r17-online-hardening-report.md`、`docs/reviews/codex/r17-hint-samples.md` 已落盘。
- 阅读 `6824b15..18dbed5` 的 16 个改动文件、R17 实施报告、CR-0008、`server/guard.py`、`server/main.py`、`app/src/server-config.js`、`app/src/components/server-settings.vue`、`scripts/export_hint_samples.py`、`Dockerfile`、`docker-compose.yml`、`Caddyfile`、`scripts/deploy/README.md`、`.env.example`、`.dockerignore`、`.gitignore`、README 与样例公开文件。
- 核对 `git diff --name-only 6824b15..18dbed5`：未见对 `eval/cases/**`、`server/prompts/**`、`app/src/fixtures/**`、`docs/contracts/**`、`docs/CR/**`、`docs/materials/**`、`docs/demo/**`、`docs/offline/**`、`docs/reviews/ds/**` 或既有冻结报告的改动；版本未变，未构建 APK。
- 本会签只核对 R17 的部署件、限流、默认地址与 hint 样例交付；不重评七步主链、模型质量或既有 n=20 指标。DS 未改代码、未改 `eval/cases`、未执行 Git 写操作。
- 报告表格中的少数行号区间是粗略引用（例：`server/guard.py` 实际 210 行，报告写 L24–228；`docker-compose.yml` 实际 55 行，报告写 L1–57；`scripts/deploy/README.md` 实际 163 行，报告写 L5–160）；本会签按落盘文件的实际行号核对，功能项无缺失，不以此判阻塞。
- `.dockerignore` 是 R17 新增的 Docker 构建上下文配套文件（报告 L18），未逐项列在 CR-0008 §8 的表格中，但属于部署件范围，未见越界；建议下次文件清单补记。

## 2. 逐项核对报告与代码

### 2.1 令牌桶、每日上限与 429（`server/guard.py`、`server/main.py`）

- **按来源 IP 令牌桶**：`guard.py` L24–25 的默认值为 30 次/分钟、1000 次/日；L31–39 解析环境变量，`0` 被保留，非法/负值回落默认；L28 的 `_DIAGNOSE_PATH` 仅匹配 `^/api/attempts/[^/]+/(?:diagnose|retry)$`。`RequestGuard.check` L137–149 的容量为配额、按配额/60 每秒补充、每次消耗 1 个令牌，不足即返回 `rate`。实现与报告 §2.1、§3.2 一致。
- **全局每日上限**：L122 只把 `POST` 且匹配上述路径的请求标为诊断/重试；L128–135 按本地日期（`today: date.today`，L89、L99、L129–132）跨日归零，达到上限即返回 `daily`，否则计数 +1。其他 GET/其他路径不进入计数，已由代码路径与 DS 的补充测试交叉核对。
- **豁免**：L188–194 只对 `/api/` 应用限流，`/api/health` 与 `/health` 直接放行；DS 在令牌桶耗尽后分别请求两路径，均返回 200（见 §3.2）。非 `/api/` 静态资源不进入请求守卫。
- **429 文案**：L26–27 定义 `请求过于频繁，请稍后再试。` 与 `今日诊断次数已达上限，请明天再试。`；L208–210 用 `JSONResponse(status_code=429, content={"detail": detail})` 返回固定中文 JSON，不含 IP 或桶状态。DS 断言 detail 与模块常量一致。
- **CORS 头**：`main.py` L36–45 先 `add_middleware(RequestGuardMiddleware)`（L38），再 `add_middleware(CORSMiddleware, …)`（L39–45）；按 Starlette 的反向包装顺序，CORS 位于外层。DS 实测带允许 `Origin` 的 429 返回了 `access-control-allow-origin`（见 §3.2）。
- **IP 不明文落盘**：`guard.py` L96 生成进程内随机盐，L102–107 用 HMAC-SHA256 把地址转为 bytes key，L98 的桶只以该 digest 为键；模块内无 logging/print，429 仅固定 `detail`。未观察到明文 IP 写入文件、日志或响应；Uvicorn 的 `--no-access-log` 与 Caddy 未配置访问日志也与报告一致。
- **并发**：L97 一把 `threading.Lock`，L127–149 同时保护日期计数与桶更新；DS 未重跑并发压测，报告 §3.2 记录 `concurrent_capacity_5` 为 5 个 200、15 个 429；本会签按代码与报告记录，不把它扩写成独立复压结论。

### 2.2 默认 API 地址（`app/src/server-config.js`、`server-settings.vue`）

- `server-config.js` L6–12 在模块加载时 `trim()` 并去掉末尾 `/` 读取 `VITE_DEFAULT_API_BASE`；L14–20 读取 localStorage 手动值；L26–38 的优先级为 `manual`（手动值）→ `built-in`（内置默认）→ `same-origin`（同源），`getApiBaseUrl()` 返回手动值 || 内置默认 || `''`。L40–64 的原保存校验（http/https、host[:port]、端口 1–65535、无路径/查询/空白）未放宽；L66–72 的清除只删手动值。
- `server-settings.vue` L37–45 分别显示“手动设置：…” / “内置默认（在线）：…” / “同源（当前页面）”；L67–81 的恢复默认先清除手动值，再重新读取实际地址与来源、按来源名称提示并 `await probeBackend()`；L49–65 的保存同样在探活前刷新当前来源。`api-client.js` L74 与 `demo-mode.js` L40 均继续经 `apiUrl()`，报告 §3.3 的内置默认/手动/恢复默认/失败探活有具体 headless 记录。DS 做了代码审阅，未重跑前端构建或 headless。
- 未设置构建变量的同源默认、既有手动地址校验和 localStorage key 均保持原行为。

### 2.3 Dockerfile、Compose、Caddyfile 与部署手册

- `Dockerfile` L1–7 为 Node 20 构建阶段（`npm ci` 后 `npm run build`）；L10–26 为 `python:3.12-slim` 运行阶段，安装 `server/requirements.txt`，复制 `server/`、`eval/cases/` 与前端构建结果，`STEPWHERE_STATIC_DIR=/app/web`，启动命令带 `--no-access-log`。与报告 §1、§2.2 一致。未将 `.env`、签名、APK、运行时 DB 或离线包复制入镜像。
- `docker-compose.yml` L1–55：`api`（L2–35）用 `.env`、设 `/data/stepwhere.sqlite3` 与 `/app/web`、挂 `./data:/data`、仅 `expose: ["8000"]` 而无 `ports`，健康检查走 `/api/health`；`caddy`（L37–51）发布 80/443，挂载 `Caddyfile` 与 `caddy_data`/`caddy_config`，依赖 api 健康。`Caddyfile` L1–3 使用 `{$STEPWHERE_DOMAIN}` 并 `reverse_proxy api:8000`。静态核对符合 CR-0008 的对外 8000 不发布要求。
- `scripts/deploy/README.md`（163 行）覆盖服务器准备、22/80/443、clone、`.env`、`docker compose config/up -d --build`、DNS A、`curl .../api/health`、4G 手机（关 Wi-Fi）验收、SQLite 备份/恢复、应用回滚与 Caddy 证书续期检查；写明无 Docker 时不得以静态审阅代替构建，不写价格承诺，未把手册写成上线证明。
- `.env.example` 含 `DEEPSEEK_API_KEY`、`STEPWHERE_DOMAIN=api.example.com`、`STEPWHERE_CORS_ORIGINS=https://localhost,http://localhost,capacitor://localhost`、限流/每日上限、`STEPWHERE_MODEL_MODE` 与 `VITE_DEFAULT_API_BASE`；VLM 配置不再作为赋值项，注释说明未使用。`.dockerignore` 与 `.gitignore` 覆盖运行数据/密钥；未见把真实密钥写入仓库。
- **构建边界**：报告 §2.2 与 §5 写明 **「Docker 构建未验证：本机无 docker 命令。」**；DS 再次只读探测 `docker` 也返回 command not found，未执行 `docker compose config/up`、容器健康检查或 TLS 验证。因此本会签只通过部署件的静态核对，不写 Docker 构建通过。

### 2.4 hint 样本导出与锁前 409 记录

- `scripts/export_hint_samples.py` L38–83 遍历排序后的 20 个 fixture，只读取 `case`、`reference_steps`、`student_raw_input`，以 `force_local=True` 调 align/localize/hint；无首错的跳过；L75–82 只写 `case_id`、`k`、`error_type`、`hint_text` 四键，不导出 gold。L27 的固定输出路径为 `docs/reviews/codex/r17-hint-samples.md`；L28–31 的固定提示注明“本地规则输出、非金标、供 DS 评分；不是评测结论…”。
- 实际核对样例：13 条数据行、4 列（`case_id`、`k`、`error_type`、`hint_text`）、提示存在；`export_rows()` 重新计算得到的 `render_markdown` 与落盘文件一致。DS 未改写样本。13 条中 001–008 与 gold 对齐；010、015 的 gold 首错为 null；016、017、019 的本地 k/type 与 gold 不一致（详见 `eval/reports/hint-rubric-scores.md`）。
- 锁前 409：报告 §3.5 记录 `case_001` 的创建/保存/诊断均 200、`first_error_k=2`、改 k 前步骤后 retry=409、detail=`k 之前的步骤不可修改`；`server/routes.py` 的状态约束未被 R17 改动。DS 本轮未另行复跑该 409 流程，按报告与代码记录。

## 3. DS 独立复跑

### 3.1 local harness（2026-12-27）

在 clean 的 `18dbed5` 上执行 `.venv\Scripts\python.exe eval/harness/run.py --mode local`，退出码 **0**，生成时间 `2026-12-27T15:18:52+08:00`：

```text
- 引擎模式：local
- 评估总数 n：20
- 步骤切分评测数 n：20；命中数：20
- 首错 localize 评测数 n：13；k 命中数：8
- k 命中率：8/13 = 61.54%
- 类型一致率：分母 n_k_hit=8，分子=8；8/8 = 100.00%
- 误报率：2/7 = 28.57%
```

结论：切分 **20/20**、k **8/13=61.54%**、类型 **8/8**、误报 **2/7**，与既有本地基线一致。它是自建 n=20 工程集的 local 回归，不是 R17 新指标、学习效果或模型证据；harness 直接调用引擎，不经过请求守卫。

### 3.2 限流断言（临时 SQLite + FastAPI TestClient）

只记录状态码与固定文案，不打印或记录客户端 IP；使用临时数据库，没有触碰开发库或样例文件。

| 断言 | DS 实测（只记状态/文案） | 结果 |
|---|---|---|
| `STEPWHERE_RATE_LIMIT_PER_MIN=3`，前三次非豁免请求后第 4 次超限 | `GET /api/cases` 前三次 `[200,200,200]`，第 4 次 `429`；detail 与 `RATE_LIMIT_DETAIL` 完全一致 | 通过 |
| 429 带 CORS 响应头 | 第 4 次带允许 `Origin`，返回 `access-control-allow-origin` 等于该测试来源 | 通过 |
| 令牌桶耗尽后 health 豁免 | `/api/health` `200`、`/health` `200` | 通过 |
| 补充：每日上限 1、IP 限流 0 | 第一次 `POST /api/attempts/not-a-real-id/diagnose` 为 `404`，第二次为 `429`；`detail` 等于 `DAILY_LIMIT_DETAIL`；随后 `GET /api/cases` 仍为 `200` | 通过 |
| 补充：两个上限均为 0 | 35 次 `GET /api/cases` 全部 `200` | 通过 |

- 复位/日期/并发/来源隔离/XFF 信任边界等报告 §3.2 其余断言，DS 本轮没有逐项复跑；XFF 已知局限见 §4，其余按报告与代码核对。报告所述 429 响应在 CORS 外层附加、业务 4xx 仍计入每日次数等边界与代码一致。

## 4. 已知局限与风险（非阻塞）

- **X-Forwarded-For 信任边界**：`server/guard.py` L52–68 在直连对端为私有或环回地址时，读取 `X-Forwarded-For` 的**最后一段**作为客户端地址。Compose 下 `api` 只 `expose` 给内部网络、不向公网发布 8000；正常公网路径经 Caddy 转发，API 不直接暴露。但若用 `uvicorn --host 0.0.0.0` 在局域网/私有网段直接暴露 API，私有网段的客户端可以伪造该头并改变最后一段，从而绕过按 IP 令牌桶。**全局每日诊断上限仍按进程内跨来源计数，不因此失效。**建议在部署手册风险段明确此限制，或后续收紧为只信任已知 Caddy 源、而非所有私有/环回对端；本轮 DS 不改 `scripts/deploy/README.md`。
- 限流状态为单进程内存，报告 §6 已声明 Compose 当前为单 Uvicorn worker；多 worker 或水平扩容不共享限额。CORS/HTTPS 的真实配置仍需部署者填真实域名和来源，`.env.example` 的 `api.example.com` 等只是占位值。
- `.env.example` 的限流默认值不是生产容量承诺；1000 次/日按进程本地日期计算（容器时区影响边界），本轮没有做多实例或时区专项测试。

## 5. 未验证清单

1. **Docker 构建**：本机无 `docker` 命令；未构建镜像、未执行 `docker compose config/up`、容器健康检查或 Docker 镜像内运行验证。
2. **域名/DNS/防火墙**：未配置真实服务器、域名、A 记录、22/80/443 防火墙或公网访问。
3. **Caddy/TLS**：未实际签发或续期证书，未验证 Caddy 日志与 HTTPS 握手。
4. **公网 HTTPS 与 4G 手机验收**：未做真实公网访问或手机关闭 Wi-Fi 的蜂窝网络验收。
5. **APK 与默认地址**：未构建 v1.2.0 APK；带 `VITE_DEFAULT_API_BASE` 的 APK 打包结果未验证（本轮只有 Web 构建/headless 报告，DS 未重跑前端构建）。
6. **真实 key / 模型**：未使用真实 `DEEPSEEK_API_KEY`；模型质量、失败回退在线行为和 hint 评分未由此验证。
7. **真人/质量/指标**：真人小验证未做；hint 质量结论未评（`eval/reports/hint-rubric-scores.md` 是本地 13 条辅助评分，非正式指标，不能外推到模型）；verify 判定准确率未评；4.4 提示后独立重做与 4.5 七日留存未测。
8. R16 的未验证项保持：朋友电脑、`--lan` 手机真机、v1.2.0 APK 真机、真实 key、公网等未因 R17 自动关闭。

## 6. 会签结论、条件与窄同步

**会签结论：有条件通过（无阻塞；部署件/限流/默认地址/样例为交付与运维能力，不计证据）。**

条件：本会签只把 Dockerfile/Compose/Caddyfile、`scripts/deploy/README.md`、`server/guard.py`、默认地址代码/hint 样例视为 R17 的交付与运维能力；不得据此写成公网可用、Docker 构建通过、真实用户验证、能力或学习收益结论。以上未验证项不得由静态检查、headless、报告或辅助评分推断为已完成。

本次窄同步（落笔时实测）：

- `docs/BLUEPRINT.md` L6 状态：`CR-0007 已落盘；CR-0008 已落盘`；L79 段：标题从“已批准（预批准），实现待 R17 验收”改为“已实现（v1.2.0，R17）”，并保留 Docker 构建、公网 HTTPS/域名/TLS/4G 未验证及“只作交付与运维能力，不计证据”；L268–275 行 97–104 的 8 项改为“已落盘（R17，18dbed5）”。L10 最后更新未在本轮窄同步清单内，保持 2026-12-26。
- `docs/project-plan.md` L14：CR-0008 段改为“已实现（R17）、交付与运维能力、不计证据；Docker 构建与公网仍未验证”；全文汉字 **4996**（≤5000，`[\u4e00-\u9fff]` 计数），总字符 10553，114 行。
- 本轮新增 `docs/reviews/ds/r17-countersign.md` 和 `eval/reports/hint-rubric-scores.md`；未改其他禁止路径、未改 `hint-rubric.md` 正文或样例。
