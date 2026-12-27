# R17 公网加固与默认地址实施报告

## 1. 基线与改动

- 基线：`main` @ `6824b15`，178 个跟踪文件，工作区开工干净；`versionCode 14` / `versionName 1.2.0`。
- `docs/CR/CR-0008-online-hardening.md` 存在并作为本轮依据。
- 本轮未改 7 个业务对象、状态机、指标、冻结 Prompt、`eval/**`、`app/src/fixtures/**` 或版本号；未构建 APK，未执行 Git 写操作。

| 文件 | 关键行 | 改动 |
|---|---:|---|
| `server/guard.py`（新） | L24–228 | 每 IP 令牌桶、全局每日 diagnose/retry 上限、受信代理 XFF 解析、HMAC 内存键、429 与 ASGI 中间件 |
| `server/main.py` | L13、L38–39 | 先注册限流、再注册 CORS，使 429 经外层 CORS 处理 |
| `app/src/server-config.js` | L10–37、L75 | 手动值优先于构建时 `VITE_DEFAULT_API_BASE`，清除手动值后回落内置默认或同源 |
| `app/src/components/server-settings.vue` | L6、L26–77 | 三类地址来源显示、恢复默认后按实际源探活、跨在线/演示挂载保留结果状态 |
| `Dockerfile`（新） | L1–26 | Node 20 多阶段前端构建 + Python 3.12 运行镜像，同源静态托管，关闭访问日志 |
| `docker-compose.yml`（新） | L1–57 | `api` 仅内部 expose 8000，`caddy` 对外 80/443，持久化数据与健康检查 |
| `Caddyfile`（新） | L1–3 | 域名变量占位与反向代理，无访问日志配置 |
| `.dockerignore`（新） | L1–18 | 排除 `.venv`、Node/Android、签名、offline、运行 DB 与 `.env` |
| `scripts/deploy/README.md`（新） | L5–160 | 按 CR 的 9 步部署、DNS、HTTPS、蜂窝验收、备份/回滚/证书手册 |
| `scripts/export_hint_samples.py`（新） | L27–113 | 只走 local 引擎导出有 FirstError 的四列 hint 样本 |
| `.env.example` | L1–9 | 部署变量占位；删除未使用的 VLM 配置项 |
| `.gitignore` | L22–23 | 追加 `/data/` 运行数据规则 |
| `README.md` | L40–82 | 公网 Compose、环境变量表、默认地址构建与 hint 导出说明 |
| `CODEOWNERS` | L41 | 仅追加 CR-0008 归属行 |

## 2. 环境开关与部署件

### 2.1 限流配置

- 默认每来源 IP `30` 次/分钟；每秒补充 `配额 / 60`，桶容量等于配额。
- 默认全进程每日 `1000` 次，仅统计 `POST /api/attempts/{id}/diagnose` 与 `/retry`，按服务器本地日期归零。
- `/api/health` 与 `/health` 豁免；两个变量设为 `0` 时各自关闭。
- 客户端地址在直连对端为私有/环回地址时才读取 `X-Forwarded-For` 最后一段；否则忽略头部。
- 分桶键使用进程内随机盐的 HMAC-SHA256；429 仅返回固定中文 `detail`，不含客户端地址或桶状态。
- Uvicorn 容器命令带 `--no-access-log`，Caddyfile 未配置访问日志。

### 2.2 静态检查

用 PyYAML 解析 `docker-compose.yml` 并对部署文件做结构断言，全部为 true：

```json
{
  "Dockerfile_multi_stage": true,
  "Dockerfile_build_runtime": true,
  "dockerignore_required": true,
  "compose_api": true,
  "compose_caddy": true,
  "caddyfile": true,
  "deploy_readme_9_steps": true
}
```

- `api` 无 `ports`，仅 `expose: ["8000"]`；`caddy` 发布 80/443 并依赖 `api` 健康。
- 运行时镜像显式复制 `server/`、`eval/cases/` 与前端构建结果，不复制 `.env`、签名、Android、离线包或 SQLite。
- `.env.example` 的 7 个有效赋值键与预期完全一致；VLM 配置赋值行已删除，注释明确其未使用。

Docker 命令只读检查结果为空。按要求明确记录：

**Docker 构建未验证：本机无 docker 命令。**

该结论不代替真实镜像构建；未执行 `docker compose config`、`up` 或 TLS 验证。

## 3. 实跑验收

### 3.1 local harness 回归

```text
- 引擎模式：local
- 评估总数 n：20
- 步骤切分评测数 n：20；命中数：20
- 首错 localize 评测数 n：13；k 命中数：8
- k 命中率：8/13 = 61.54%
- 类型一致率：分母 n_k_hit=8，分子=8；8/8 = 100.00%
- 误报率：2/7 = 28.57%
```

harness 直接调用引擎，不经过请求中间件，结果保持不变。

### 3.2 TestClient 限流与 CORS

以下断言使用临时 SQLite 与 `fastapi.testclient.TestClient`，未显示或记录客户端地址。

```json
{
  "normal_and_ip_limit": {
    "statuses": [200, 200, 200, 429],
    "limited_detail": "请求过于频繁，请稍后再试。",
    "cors": "允许的开发 Origin",
    "health_codes": [200, 200, 200, 200],
    "plain_health": 200
  },
  "ip_isolation": {
    "source_a": [200, 200, 429],
    "source_b_first_after_a_exhausted": 200
  },
  "untrusted_xff": {
    "first": 200,
    "second_with_changed_xff": 429
  },
  "trusted_xff_last_segment": {
    "first": 200,
    "spoofed_prefix_same_last": 429,
    "different_last": 200
  },
  "daily_diagnose": {
    "first_4xx": 404,
    "second_4xx": 404,
    "third": 429,
    "third_detail": "今日诊断次数已达上限，请明天再试。",
    "third_cors": "允许的开发 Origin",
    "other_get_after": 200
  },
  "daily_retry": {
    "first_4xx": 422,
    "second": 429,
    "second_detail": "今日诊断次数已达上限，请明天再试。"
  },
  "global_across_sources": {
    "different_sources": [404, 429]
  },
  "limits_disabled": {
    "requests": 35,
    "all_200": true
  },
  "defaults_enabled": {
    "first": 200,
    "thirtieth": 200,
    "thirty_first": 429,
    "configured_defaults": [30, 1000]
  },
  "concurrent_capacity_5": {
    "requests": 20,
    "200": 5,
    "429": 15
  }
}
```

补充边界：

- 注入时钟验证：令牌耗尽后经过 60 秒恢复 1 个令牌，可再次通过。
- 注入本地日期验证：每日上限 1 时，当日第二次为 `daily`，跨日后恢复可通行。
- 429 响应 JSON 仅含 `detail`，CORS 头由外层中间件附加；业务 4xx 仍消耗每日命中计数，不返还。

### 3.3 默认 API 地址

先把 `VITE_DEFAULT_API_BASE` 设为任务指定的临时本地测试地址（带多个末尾 `/`），执行 `npm.cmd run build`，再用不同 Origin 的静态页与临时后端做 360×800 headless：

```json
{
  "initial": {
    "label": "当前生效地址：内置默认（在线）：<临时地址>",
    "manualStored": null,
    "panel": {"left": 16, "right": 344},
    "scrollWidth": 360,
    "innerWidth": 360
  },
  "invalidResult": {
    "error": "服务器地址格式不正确，请输入 http:// 或 https:// 开头的 host[:port]，不要包含路径或查询。",
    "manualStored": null
  },
  "manual": {
    "label": "当前生效地址：手动设置：<临时地址>",
    "stored": "<去掉末尾斜杠的临时地址>",
    "status": "连接成功。"
  },
  "restored": {
    "label": "当前生效地址：内置默认（在线）：<临时地址>",
    "stored": null,
    "status": "内置默认地址连接成功。"
  },
  "network": {
    "all_api_requests_to_builtin": true,
    "relative_health_request_seen": false
  },
  "failedRestore": {
    "label": "当前生效地址：内置默认（在线）：<临时地址>",
    "status": "内置默认地址连接失败，仍处于演示模式。",
    "sourceNotSameOrigin": true
  },
  "consoleErrors": []
}
```

随后移除 `VITE_DEFAULT_API_BASE` 重新构建，最终 `app/dist` 未检出临时地址。无该变量的最终构建实测：

```json
{
  "sameOriginDefault": {
    "label": "当前生效地址：同源（当前页面）",
    "manualStored": null,
    "noDemo": true
  },
  "allApiRequestsSameOrigin": true,
  "temporaryDefaultFound": false
}
```

最终无变量构建退出 0：`48 modules transformed`、`14.97s`。

### 3.4 hint 样本导出

执行：

```powershell
.venv\Scripts\python.exe scripts\export_hint_samples.py
```

真实输出：

```text
exported 13 local hint samples to C:\Users\hopeautumn\Desktop\StepWhere\docs\reviews\codex\r17-hint-samples.md
```

校验结果：

```json
{
  "hint_rows": 13,
  "required_notice": true,
  "only_four_case_columns": true
}
```

导出文档含固定说明：“本地规则输出、非金标、供 DS 评分；不是评测结论，不以有 hint 代替 hint 质量通过”。脚本对每个 fixture 只取 `case`、`reference_steps`、`student_raw_input`；`force_local=True`，不联网、不写库、不修改夹具。

### 3.5 锁前修改 409

TestClient 对 `case_001` 执行创建、保存步骤、诊断与改动 k 前步骤后的重试：

```json
{
  "create_attempt": 200,
  "save_steps": 200,
  "diagnose": 200,
  "first_error_k": 2,
  "retry": 409,
  "detail": "k 之前的步骤不可修改"
}
```

业务状态约束未修改。

## 4. 按 CR-0008 §6 验收对照

1. 仅修改允许路径；CODEOWNERS 已追加 CR-0008；版本保持 `14 / 1.2.0`；未构建 APK。**符合。**
2. 未设新变量时健康/CORS/模型/种子路径不变；local harness 仍为 20/20、8/13、8/8、2/7。**符合。**
3. IP 桶、每日上限、0 关闭、独立来源、XFF 信任边界、健康豁免、4xx 计数、跨日归零、429 中文与 CORS、并发不超发、无 IP 明文输出均已覆盖。**符合。**
4. 无构建变量保持同源；有变量时手动优先、清除后回落内置默认、三类来源和恢复后成功/失败文案均实测。**符合。**
5. 已导出 13 条四列 local hint 样本；锁前 409 已用 TestClient 复现。**符合。**
6. 本机无 Docker；已做部署件静态结构检查，并明确记录“Docker 构建未验证：本机无 docker 命令”。**未做真实 Docker 验证，结论如实。**

## 5. 未验证与未做

- Docker 构建未验证：本机无 docker 命令。
- 未实际执行 `docker compose config/up`、容器健康检查、Caddy TLS 证书签发或续期。
- 未配置真实域名、公网服务器、防火墙或 DNS，未做公网 HTTPS 访问。
- 未做 4G/蜂窝网络手机验收，不能写成“公网已上线”“Docker 已验证通过”或“4G 已验收”。
- 未构建 APK；`VITE_DEFAULT_API_BASE` 的 APK 打包结果留给后续。
- 未用真实模型 key；本轮无模型质量结论。
- hint 样本只供 DS 评分，未做 hint 不泄题/质量评分，也不能替代评测结论。

## 6. 阻塞与风险

- 当前唯一构建阻塞是运行环境没有 Docker；部署文件静态协议一致，但未经过镜像构建证明。
- 限流状态仅在单进程内存中，当前 Compose 使用单 Uvicorn worker；多 worker 或水平扩容时限额不共享。
- CORS 与 HTTPS 最终配置依赖部署者设置的真实域名/来源；不应把 `.env.example` 占位值当成生产配置。
- 公网部署仍应设置真实 key 管理、日志留存、主机补丁、备份权限与告警策略；本轮未新增监控平台或账号系统。
