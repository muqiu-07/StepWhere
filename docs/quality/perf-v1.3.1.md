# StepWhere v1.3.1 本地性能与数据流量复测

> 测量日期：2027-01-01。结果仅描述当前开发机本地回环、单进程、单请求串行、关闭模型与提高限流上限后的观测值，不是公网或 SLA 结论。

## 1. 环境

| 项目 | 实跑值 |
|---|---|
| OS | Windows-11-10.0.26300-SP0 |
| CPU | Intel64 Family 6 Model 183 Stepping 1, GenuineIntel；逻辑核 24 |
| 内存 | 15.71 GB |
| Python | 3.13.14 |
| Uvicorn | 0.54.0 |
| FastAPI / Pydantic | 0.162.5 / 2.14.2 |
| 网络 | 本地回环 `127.0.0.1` |
| 服务形态 | 单进程、单请求串行、并发=1 |
| 模型 | `STEPWHERE_MODEL_MODE=off`，`DEEPSEEK_API_KEY` 为空；模型路径未测 |
| 基准组限流 | `STEPWHERE_RATE_LIMIT_PER_MIN=100000`、`STEPWHERE_DAILY_DIAGNOSE_LIMIT=100000` |
| 数据库 | 临时目录 SQLite；每个基准组使用独立临时库，结束后清理 |

## 2. 方法

- 默认执行 `python scripts/bench.py`，脚本通过 `sys.executable -m uvicorn server.main:app --port <空闲端口>` 启动本地服务并等待健康检查。
- 每个接口 warmup 5 次、正式采样 30 次；用 `time.perf_counter()` 记录单次请求到响应体读取完成的墙钟耗时。
- P50/P95 使用最近秩法；Min/Max 为正式样本极值；毫秒保留 2 位小数。
- JSON 请求体按 UTF-8 紧凑序列化；请求字节与响应字节均取正式样本的中位数。
- 测量接口为题目要求的 7 条（含 `GET /api/learners/{id}/mistakes`），另增加已有状态读取路径 `GET /api/attempts/{id}`，合计 8 条。
- 用 `case_001` fixture 的 `student_raw_input` 走本地规则路径；未读取或使用 gold 参与调用。
- 另起一个默认限流进程（移除两个限流覆盖变量，恢复默认 30/min、1000/day），预先准备已审核 attempt 后连续调用 diagnose，记录首次 429 的调用序号。
- harness 以 `.venv` 当前 Python 执行 `-m eval.harness.run` 3 次取中位；pytest 执行 `-m pytest -q` 并解析 passed 数。

## 3. 第一轮结果（主表）

| 请求 / 指标 | P50 (ms) | P95 (ms) | Min (ms) | Max (ms) | 响应字节 | 请求字节 |
|---|---:|---:|---:|---:|---:|---:|
| `GET /api/health` | 15.72 | 32.77 | 1.26 | 32.94 | 11 | 0 |
| `GET /api/cases` | 11.27 | 33.86 | 1.92 | 34.45 | 4,749 | 0 |
| `GET /api/cases/case_001` | 16.34 | 30.55 | 2.12 | 31.34 | 1,529 | 0 |
| `POST /api/attempts` | 20.13 | 38.55 | 9.68 | 40.63 | 1,671 | 218 |
| `PUT /api/attempts/{id}/steps` | 23.41 | 39.70 | 10.76 | 39.97 | 1,674 | 247 |
| `POST /api/attempts/{id}/diagnose` | 45.76 | 66.53 | 29.05 | 68.06 | 1,618 | 0 |
| `GET /api/attempts/{id}` | 17.71 | 38.04 | 6.05 | 38.74 | 3,289 | 0 |
| `GET /api/learners/{id}/mistakes` | 3.62 | 31.40 | 1.87 | 33.07 | 438 | 0 |

### 与 v1.3.0 六个旧值的差值

旧值来源：`docs/reviews/codex/r18-feature-supplement-report.md` §7（5 次观测）。以下仅列本轮第一轮 P50 与旧值的复测差值，不作归因。

| 请求 | v1.3.0 旧值 (ms) | v1.3.1 第一轮 P50 (ms) | 差值 (ms) | 差值比例 |
|---|---:|---:|---:|---:|
| `GET /api/health` | 0.98 | 15.72 | +14.74 | +1504.08% |
| `GET /api/cases` | 3.52 | 11.27 | +7.75 | +220.17% |
| `GET /api/cases/case_001` | 15.35 | 16.34 | +0.99 | +6.45% |
| `POST /api/attempts` | 35.36 | 20.13 | -15.23 | -43.07% |
| `PUT /api/attempts/{id}/steps` | 27.14 | 23.41 | -3.73 | -13.74% |
| `POST /api/attempts/{id}/diagnose` | 50.77 | 45.76 | -5.01 | -9.87% |

## 4. 复跑与稳定性标注

第二轮按相同参数独立重启服务、临时数据库和 30 次正式采样：

| 请求 / 指标 | P50 (ms) | P95 (ms) | Min (ms) | Max (ms) | 响应字节 | 请求字节 |
|---|---:|---:|---:|---:|---:|---:|
| `GET /api/health` | 2.81 | 24.84 | 1.99 | 29.80 | 11 | 0 |
| `GET /api/cases` | 5.14 | 30.36 | 1.91 | 31.40 | 4,749 | 0 |
| `GET /api/cases/case_001` | 3.57 | 24.73 | 1.94 | 33.59 | 1,529 | 0 |
| `POST /api/attempts` | 23.67 | 40.58 | 10.79 | 44.77 | 1,671 | 218 |
| `PUT /api/attempts/{id}/steps` | 21.35 | 43.91 | 12.45 | 49.03 | 1,674 | 247 |
| `POST /api/attempts/{id}/diagnose` | 41.38 | 76.94 | 27.94 | 79.17 | 1,618 | 0 |
| `GET /api/attempts/{id}` | 7.19 | 34.35 | 6.00 | 40.07 | 3,289 | 0 |
| `GET /api/learners/{id}/mistakes` | 4.75 | 32.76 | 1.85 | 34.19 | 438 | 0 |

两轮 P50 差异：

| 请求 | 第一轮 P50 | 第二轮 P50 | 差值 | 相对第一轮 | 差异 >30% |
|---|---:|---:|---:|---:|---|
| `GET /api/health` | 15.72 | 2.81 | -12.91 ms | -82.12% | 是 |
| `GET /api/cases` | 11.27 | 5.14 | -6.13 ms | -54.39% | 是 |
| `GET /api/cases/case_001` | 16.34 | 3.57 | -12.77 ms | -78.15% | 是 |
| `POST /api/attempts` | 20.13 | 23.67 | +3.54 ms | +17.59% | 否 |
| `PUT /api/attempts/{id}/steps` | 23.41 | 21.35 | -2.06 ms | -8.80% | 否 |
| `POST /api/attempts/{id}/diagnose` | 45.76 | 41.38 | -4.38 ms | -9.57% | 否 |
| `GET /api/attempts/{id}` | 17.71 | 7.19 | -10.52 ms | -59.40% | 是 |
| `GET /api/learners/{id}/mistakes` | 3.62 | 4.75 | +1.13 ms | +31.22% | 是 |

两轮间有 5 条指标的 P50 差异超过 30%，主要出现在轻量读取路径；两轮 P95 均可见约 25–34 ms 的尾部波动。这里只陈述观测差异，未做 OS/服务端 profiling，不对波动原因作确定归因，也不以任一单轮结果外推稳定性能。

### 直接入口复核（第三轮）

随后直接以 `python scripts/bench.py` 再执行一次，用于核对完成标准中的直接入口；该次同样退出 0：

| 请求 / 指标 | P50 (ms) | P95 (ms) | Min (ms) | Max (ms) | 响应字节 | 请求字节 |
|---|---:|---:|---:|---:|---:|---:|
| `GET /api/health` | 1.70 | 27.36 | 0.97 | 34.12 | 11 | 0 |
| `GET /api/cases` | 4.70 | 27.28 | 1.99 | 31.77 | 4,749 | 0 |
| `GET /api/cases/case_001` | 2.07 | 12.36 | 1.93 | 17.88 | 1,529 | 0 |
| `POST /api/attempts` | 12.89 | 29.01 | 10.81 | 35.03 | 1,671 | 218 |
| `PUT /api/attempts/{id}/steps` | 10.90 | 19.92 | 8.92 | 26.87 | 1,674 | 247 |
| `POST /api/attempts/{id}/diagnose` | 40.77 | 65.74 | 28.25 | 72.99 | 1,618 | 0 |
| `GET /api/attempts/{id}` | 23.30 | 39.52 | 6.00 | 43.69 | 3,289 | 0 |
| `GET /api/learners/{id}/mistakes` | 2.14 | 21.17 | 1.82 | 25.02 | 438 | 0 |

第三轮 Harness 3 次为 `173.88 / 168.03 / 168.48 ms`、中位 `168.48 ms`；pytest 为 `18 passed`、`4298.91 ms`；服务 RSS 为 `55.16 MB`；默认限流仍为第 31 次 diagnose 开始 429。第三轮进一步显示轻量读取 P50 在轮次间存在明显离散，因此主表保留第一轮并同时列出第二、三轮，不挑选单轮作为稳定承诺。

### 验收复核（第四轮，WorkBuddy 2027-01-01）

> 验收方用 `python scripts/bench.py` 原样复跑一次，核对可复跑性与离散程度；未改动前文任何原始表。原始输出：8 接口 P50 分别为 health 1.43、cases 3.76、case_001 3.19、attempts 17.63、steps 26.08、diagnose 49.70、attempt-state 21.84、mistakes 3.43（ms）；harness 中位 348.91 ms；pytest 18 passed、5217.02 ms；RSS 58.88 MB；默认限流仍为第 31 次 diagnose 开始 429；响应字节与前表一致。

四轮 P50 汇总（含验收复核）：

| 请求 | 第一轮 | 第二轮 | 第三轮 | 第四轮（验收） | 中位 | 区间 |
|---|---:|---:|---:|---:|---:|---:|
| `GET /api/health` | 15.72 | 2.81 | 1.70 | 1.43 | 2.26 | 1.43–15.72 |
| `GET /api/cases` | 11.27 | 5.14 | 4.70 | 3.76 | 4.92 | 3.76–11.27 |
| `GET /api/cases/case_001` | 16.34 | 3.57 | 2.07 | 3.19 | 3.38 | 2.07–16.34 |
| `POST /api/attempts` | 20.13 | 23.67 | 12.89 | 17.63 | 18.88 | 12.89–23.67 |
| `PUT /api/attempts/{id}/steps` | 23.41 | 21.35 | 10.90 | 26.08 | 22.38 | 10.90–26.08 |
| `POST /api/attempts/{id}/diagnose` | 45.76 | 41.38 | 40.77 | 49.70 | 43.57 | 40.77–49.70 |
| `GET /api/attempts/{id}` | 17.71 | 7.19 | 23.30 | 21.84 | 19.78 | 7.19–23.30 |
| `GET /api/learners/{id}/mistakes` | 3.62 | 4.75 | 2.14 | 3.43 | 3.53 | 2.14–4.75 |

- 引用口径：轻量读取接口 P50 轮次离散大（health 1.43–15.72 ms，约 10 倍），**不要用第一轮单轮 15.72 ms 当作 v1.3.1 的稳定值**；主诊断 `POST diagnose` 四轮 40.77–49.70 ms、中位 43.57 ms，相对稳定；响应字节四轮完全一致。对外材料引用区间/中位，并注明“本地回环、单机、串行、非 SLA”。

## 5. 附加项

| 项目 | 第一轮 | 第二轮 |
|---|---:|---:|
| Harness 3 次耗时 | 189.38 / 190.98 / 188.96 ms | 190.01 / 192.82 / 188.55 ms |
| Harness 中位耗时 | 189.38 ms | 190.01 ms |
| pytest | 18 passed；4311.78 ms | 18 passed；4309.30 ms |
| 服务进程常驻 RSS | 55.15 MB | 55.34 MB |
| 默认限流首次 429 | 第 31 次 diagnose | 第 31 次 diagnose |
| 默认限流状态计数 | 200=30，429=1 | 200=30，429=1 |
| 429 detail 匹配 | True | True |

- 默认限流对照均在独立短生命周期进程中执行：前 30 次 diagnose 为 200，第 31 次开始 429，响应文案为“请求过于频繁，请稍后再试。”。
- RSS 为实际 Uvicorn 服务工作进程的 WorkingSetSize；Windows venv 启动器子进程已计入。
- 模型路径未测：本轮 `STEPWHERE_MODEL_MODE=off` 且 key 为空。

## 6. 口径与局限

- 本地回环、单机、单进程、单请求串行、30 次正式采样；不是公网、并发或长时稳定性结论。
- 未测并发吞吐、连接复用吞吐、长时稳定性、真实网络 RTT、移动端流量、模型延迟和模型费用。
- 响应/请求字节是 HTTP body 字节数，不包含 TCP/TLS/HTTP 头开销，也不等于运营商计费流量。
- P50/P95、Min/Max 与两轮差异均来自本轮本地实测；不得写成 SLA 或稳定承诺。
- 旧 v1.3.0 数据是 5 次观测快照，与本轮 30 次采样的环境和时点不同；差值只陈述事实，不作原因判断。

## 7. 复现命令

```powershell
.venv\Scripts\python.exe scripts\bench.py
.venv\Scripts\python.exe scripts\bench.py --samples 30 --warmup 5 --json-out <临时路径>
.venv\Scripts\python.exe scripts\bench.py --base-url http://127.0.0.1:8000
```

脚本默认启动临时服务；结束时终止子进程并清理临时数据库。`--base-url` 用于连接已经启动且限流设置足以完成采样的服务。
