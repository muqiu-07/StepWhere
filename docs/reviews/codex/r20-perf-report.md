# R20 性能复测交付报告（v1.3.1）

## 1. 范围与改动文件

基线与门禁：`main` @ `4251719`，工作区 clean，标签前 3 为 `r20 / v1.3.1 / r19`，218 个跟踪文件。本轮只测量和记录，未修改功能代码、夹具、指标口径或提示词；未执行 Git 写操作。

| 文件 | 关键位置 | 说明 |
|---|---|---|
| `scripts/bench.py`（新） | L138–228 起服务；L231–331 测量；L334–446 接口组；L449–488 默认限流；L516–628 附加项；L690–836 CLI | 本地可复跑基准：默认 spawn、临时 DB、warmup/正式采样、8 接口、P50/P95/Min/Max、响应/请求字节、harness、pytest、RSS、默认限流 |
| `docs/quality/perf-v1.3.1.md`（新） | L5–29 环境/方法；L32–56 首轮及旧值差值；L58–86 复跑；L88–118 附加项/局限/命令 | 完整性能与数据流量复测记录 |
| `docs/quality/test-report.md` | L53–71 §4；L88 §6 | 仅替换 v1.3.0 性能段为 v1.3.1 复测，并在复现入口增加一行 `scripts/bench.py` |
| `docs/reviews/codex/r20-perf-report.md`（新） | 本文件 | 执行摘要、产物与未测项 |

## 2. 基准脚本

- 默认不传 `--base-url` 时，以 `sys.executable -m uvicorn server.main:app --port <空闲端口>` 启动临时服务。
- 子进程：`STEPWHERE_MODEL_MODE=off`、`DEEPSEEK_API_KEY` 置空、临时目录 SQLite、两个限额覆盖为 `100000`。
- 支持 `--base-url`、`--samples`（默认 30）、`--warmup`（默认 5）、`--json-out`。
- 每个接口 warmup 5 次 + 正式 30 次；计时使用 `time.perf_counter()`；P50/P95 使用最近秩法；响应与请求字节取正式样本中位数。
- 接口共 8 条：题目要求的 7 条（含 `GET /api/learners/{id}/mistakes`）及已有的状态读取 `GET /api/attempts/{id}`。
- 默认限流对照在独立短生命周期进程中运行：沿用已准备的已审核 attempt，仅对 diagnose 连续请求计数。
- RSS 读取实际 Uvicorn 服务工作进程的 WorkingSetSize；处理了 Windows venv 启动器与子进程差异。

## 3. 实跑命令

两轮正式复跑均使用默认 30 次正式样本、5 次 warmup、临时数据库和本地回环：

```powershell
.venv\Scripts\python.exe scripts\bench.py --json-out <临时路径>
.venv\Scripts\python.exe scripts\bench.py --json-out <临时路径>
```

两轮 `BENCH_EXIT` 均为 0。临时 JSON/Markdown 仅在系统临时目录用于比较，未入库。

为核对完成标准中的直接入口，随后又执行一次原样命令：

```powershell
python scripts/bench.py
```

`DIRECT_PYTHON_BENCH_EXIT=0`；该轮完整结果也列入 `docs/quality/perf-v1.3.1.md` 的“直接入口复核（第三轮）”，未从报告中隐藏或替换前两轮。

## 4. 第一轮结果摘要

| 请求 | P50 (ms) | P95 (ms) | Min (ms) | Max (ms) | 响应字节 | 请求字节 |
|---|---:|---:|---:|---:|---:|---:|
| `GET /api/health` | 15.72 | 32.77 | 1.26 | 32.94 | 11 | 0 |
| `GET /api/cases` | 11.27 | 33.86 | 1.92 | 34.45 | 4,749 | 0 |
| `GET /api/cases/case_001` | 16.34 | 30.55 | 2.12 | 31.34 | 1,529 | 0 |
| `POST /api/attempts` | 20.13 | 38.55 | 9.68 | 40.63 | 1,671 | 218 |
| `PUT /api/attempts/{id}/steps` | 23.41 | 39.70 | 10.76 | 39.97 | 1,674 | 247 |
| `POST /api/attempts/{id}/diagnose` | 45.76 | 66.53 | 29.05 | 68.06 | 1,618 | 0 |
| `GET /api/attempts/{id}` | 17.71 | 38.04 | 6.05 | 38.74 | 3,289 | 0 |
| `GET /api/learners/{id}/mistakes` | 3.62 | 31.40 | 1.87 | 33.07 | 438 | 0 |

第一轮与 v1.3.0 六个旧 P50 的差值（仅事实记录，不作归因）：

```text
health:   0.98 -> 15.72 ms (+14.74 ms, +1504.08%)
cases:    3.52 -> 11.27 ms (+7.75 ms, +220.17%)
case_001: 15.35 -> 16.34 ms (+0.99 ms, +6.45%)
attempts: 35.36 -> 20.13 ms (-15.23 ms, -43.07%)
steps:    27.14 -> 23.41 ms (-3.73 ms, -13.74%)
diagnose: 50.77 -> 45.76 ms (-5.01 ms, -9.87%)
```

## 5. 两轮差异

第二轮 P50：

| 请求 | 第一轮 P50 | 第二轮 P50 | 差值 | 差异 >30% |
|---|---:|---:|---:|---|
| `GET /api/health` | 15.72 | 2.81 | -82.12% | 是 |
| `GET /api/cases` | 11.27 | 5.14 | -54.39% | 是 |
| `GET /api/cases/case_001` | 16.34 | 3.57 | -78.15% | 是 |
| `POST /api/attempts` | 20.13 | 23.67 | +17.59% | 否 |
| `PUT /api/attempts/{id}/steps` | 23.41 | 21.35 | -8.80% | 否 |
| `POST /api/attempts/{id}/diagnose` | 45.76 | 41.38 | -9.57% | 否 |
| `GET /api/attempts/{id}` | 17.71 | 7.19 | -59.40% | 是 |
| `GET /api/learners/{id}/mistakes` | 3.62 | 4.75 | +31.22% | 是 |

两轮有 5 条指标 P50 差异超过 30%，集中在轻量读取路径；两轮 P95 同时出现约 25–34 ms 尾部波动。报告只记录本地短样本观测，未做 OS/服务端 profiling，不对波动原因作确定归因。两轮完整 P95/Min/Max/字节表见 `docs/quality/perf-v1.3.1.md`。

第三轮直接入口的 P50 进一步为：health 1.70 ms、cases 4.70 ms、case_001 2.07 ms、attempts 12.89 ms、steps 10.90 ms、diagnose 40.77 ms、attempt state 23.30 ms、mistakes 2.14 ms。三轮并列说明本地轻量接口 P50 存在明显轮次离散；本轮不据此选择或承诺一个固定值。

## 6. 附加项与限流

| 项目 | 第一轮 | 第二轮 |
|---|---:|---:|
| Harness 3 次耗时 | 189.38 / 190.98 / 188.96 ms | 190.01 / 192.82 / 188.55 ms |
| Harness 中位 | 189.38 ms | 190.01 ms |
| pytest | 18 passed；4311.78 ms | 18 passed；4309.30 ms |
| 服务进程常驻 RSS | 55.15 MB | 55.34 MB |
| 默认限流首次 429 | 第 31 次 diagnose | 第 31 次 diagnose |

默认限流进程恢复默认配置启动，前 30 次 diagnose 返回 200，第 31 次返回 429；响应 detail 为“请求过于频繁，请稍后再试。”，匹配 True。两轮结果一致。

直接入口第三轮的同项数据：Harness 中位 168.48 ms；pytest 18 passed、4298.91 ms；RSS 55.16 MB；默认限流仍为第 31 次 diagnose 开始 429。

最终独立回归也按 `STEPWHERE_MODEL_MODE=off` 执行：

```text
pytest: 18 passed in 3.79s
harness:
- 评估总数 n：20
- 步骤切分评测数 n：20；命中数：20
- k 命中率：8/13 = 61.54%
- 类型一致率：分母 n_k_hit=8，分子=8；8/8 = 100.00%
- 误报率：2/7 = 28.57%
- 步骤切分指标：20/20 = 100.00%
HARNESS_EXIT=0
```

## 7. 未测与局限

- 模型路径未测：本轮 `STEPWHERE_MODEL_MODE=off` 且 key 为空。
- 仅本地回环、单机、单进程、单请求串行、30 次正式采样；不是公网、并发或长时稳定性结论。
- 未测并发吞吐、连接复用吞吐、长时稳定性、真实网络 RTT、移动端流量、模型延迟与模型费用。
- HTTP body 字节不包含 TCP/TLS/HTTP 头开销，不是运营商计费流量。
- 两轮短样本存在明显波动，不能用任一单轮数字承诺稳定表现；本轮只陈述复测值与差值，不作归因。
